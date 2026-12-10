from pathlib import Path
import hashlib,json,re,shutil
from run_review import O,H,CASES,dump,sha,integrity

results=[]
for packet,c in CASES.items():
 d=O/c['project'];a=d/'attempt1';runs=json.loads((a/'runs.json').read_text())
 assert len(runs)==6 and all(r['exit']==0 for r in runs)
 assert [(r['N'],r['repetition']) for r in runs]==[(n,r) for n in [1,5,20] for r in [1,2]]
 checks=[];pids=[]
 for r in runs:
  n=r['N'];log=a/r['log'];lines=log.read_text().splitlines();events=[json.loads(s) for s in lines if s.startswith('{')]
  summary=next(e for e in events if e.get('event')=='summary');pids.append(summary['pid'])
  cover=(a/r['coverage']).read_text().splitlines()
  entries=[]
  for line in cover[1:]:
   loc,statements,count=line.rsplit(' ',2)
   file,span=loc.rsplit(':',1);start,end=span.split(',')
   if file.endswith('/'+c['target']) and int(start.split('.')[0])<=c['line']<=int(end.split('.')[0]):
    entries.append({'coverage':line,'count':int(count)})
  assert entries and max(e['count'] for e in entries)==n
  check={'N':n,'repetition':r['repetition'],'pid':summary['pid'],'summary':summary,'callsite_coverage':entries,
         'log_sha256':sha(log),'coverage_sha256':sha(a/r['coverage'])}
  if packet=='RV-020':
   actual=[e for e in events if e.get('event')=='sql' and e['target'] and e['read']]
   assert len(actual)==n and all(e['error']=='<nil>' for e in actual)
   args=[json.loads(e['args']) for e in actual]
   values=[[v['Value'] for v in row] for row in args]
   assert len({json.dumps(v) for v in values})==n
   assert sorted(v[1] for v in values)==list(range(1,n+1))
   assert all('backup.go:258' in e['stack'] and 'GetIntegrationAliases' in e['stack'] for e in actual)
   assert summary['target_read_queries']==summary['distinct_target_read_args']==n
   check.update({'target_sql_execution_count':len(actual),'actual_driver_bound_values':values,'distinct_bound_values':len({json.dumps(v) for v in values})})
  else:
   errors=[e for e in events if e.get('error_type')=='*mysql.MySQLError']
   calls=[e for e in events if e.get('event')=='target_error_log']
   projects=[e for e in events if e.get('event')=='sql' and e.get('read') and 'Project.GetData' in e['stack']]
   assert len(errors)==len(calls)==len(projects)==n
   assert all('Error 1792:' in e['error'] and e['args'] is None and 'blindGPConn.Prepare' in e['stack'] and 'ProjectTask.SetRun' in e['stack'] for e in errors)
   assert all('deploy.go:118' in e['stack'] and 'Error 1792:' in e['message'] for e in calls)
   assert sorted(e['args'][0] for e in projects)==list(range(1,n+1))
   assert summary['same_physical_session'] and summary['session_read_only']==1
   assert 'OWNED_DB_CLEANUP success=true' in lines
   check.update({'prepare_error1792_count':len(errors),'original_error_log_call_count':len(calls),'preceding_project_read_ids':sorted(e['args'][0] for e in projects),
                 'update_bound_args':None,'update_bound_args_reason':'Prepare failed before statement execution/binding; no bound args invented',
                 'cleanup_success':True,'zero_target_reads_basis':'Concrete mysql.MySQLError.Error body has formatting only; q=0 is source closure supported by observed concrete receiver and exact original call coverage, not a direct per-method SQL counter.'})
  checks.append(check)
 assert len(set(pids))==6
 integrity(d)
 result={'packet_id':packet,'status':'execution_evidence_complete_proposed','proposed_label':'양성' if packet=='RV-020' else '음성',
         'final_reference_label':None,'requires_quality_approval':True,'blinded':False,'human_expert_review':False,'prior_results_seen':True,
         'new_independent_measurement_processes':6,'new_independent_experiment_units':1,'attempts':2,'simple_repairs':1,
         'commit':c['commit'],'target_file':c['target'],'target_line':c['line'],'target_source_sha256':sha(d/'copy'/c['target']),
         'plan_sha256':sha(O/'plan.json'),'repair_sha256':sha(d/'repair.json'),
         'production_source_preserved':True,'runs':checks,
         'scope':'Supported SQLite real integration/alias backup reads, actual converted SQL parameters.' if packet=='RV-020' else 'Real MySQL session READ ONLY operational error path only. Original error formatter call reached; not healthy deployment or normal-success path validation.',
         'limitations':(['Initial attempt failed before target because observer connected to a different empty SQLite DB. Sole repair uses supported Hostname and public DSN constructor.'] if packet=='RV-020' else ['First attempt failed before app execution because ignored web/dist compile asset absent. Sole repair reuses prior embed placeholder; UI not validated.','Prepare-stage UPDATE has SQL text and real error, but no executed/bound UPDATE args. Project IDs are independently observed in preceding real SELECTs.','Zero SELECT for err.Error derives from actual concrete mysql.MySQLError formatter source, with original callsite execution corroborated; no healthy deployment claim.']),
         'evidence':['attempt0','attempt1','source_baseline.json','source_integrity.json','harness_manifest.json','repair.json']}
 if packet=='RV-063':
  src=Path('/home/researcher/go/pkg/mod/github.com/go-sql-driver/mysql@v1.5.0/errors.go');dest=d/'mysql_v1.5.0_errors.go.txt';shutil.copyfile(src,dest)
  content=src.read_text().splitlines();start=next(i+1 for i,s in enumerate(content) if s.startswith('func (me *MySQLError) Error()'))
  result['concrete_receiver_source']={'module':'github.com/go-sql-driver/mysql','version':'v1.5.0','fixed_by':'copy/go.mod:11','file':dest.name,'sha256':sha(dest),'lines':[start,start+2],'method':'fmt.Sprintf on numeric Number and string Message fields, no database calls'}
 dump(d/'result.json',result);results.append({'packet_id':packet,'result_file':str((d/'result.json').relative_to(O.parent)),'result_sha256':sha(d/'result.json'),'proposed_label':result['proposed_label'],'scope':result['scope']})

dump(O/'results_index.json',{'status':'proposals_only_pending_quality_approval','new_application_measurement_processes':13,'successful_application_measurement_processes':12,'failed_application_measurement_processes':1,'failed_builds_before_application_execution':1,'new_experiment_units':2,'cases':results,
 'deferred':[{'packet_id':'RV-098','reason':'Fixed OSS workflow module is no-op; legitimate compatible Pro implementation unavailable.'},{'packet_id':'RV-128','reason':'Same Pro implementation constraint; different GetTask callsite still unverified.'},{'packet_id':'RV-103','reason':'No deterministic supported queue-full branch recipe; no queue mutation or new execution.'}],
 'labels_statistics_manuscript_dashboard_modified':False,'excluded_control_rejected_cases':['RV-054','RV-076','RV-086','RV-113','RV-117']})
print(json.dumps(results,ensure_ascii=False))
