"""Read-only audit of independently authored execution evidence."""
from pathlib import Path
import json,hashlib,datetime
N=Path(__file__).resolve().parent.parent;H=N.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
entries=[]
for project,ident,label in [('semaphore','RV-020','양성'),('goploy','RV-063','음성')]:
 p=N/'semaphore_goploy'/project;result=p/'result.json';d=read(result)
 assert d['packet_id']==ident and d['status']=='execution_evidence_complete_proposed'
 packet=read(H/'가림패킷'/(ident+'.json'))
 assert packet['commit']==d['commit'] and packet['call_line']==d['target_line'] and packet['file']==d['target_file']
 assert sha(p/'copy'/packet['file'])==packet['full_source_sha256']==d['target_source_sha256']
 baseline=read(p/'source_baseline.json')['sha256']
 assert all(sha(p/'copy'/f)==v for f,v in baseline.items())
 assert {(r['N'],r['repetition']) for r in d['runs']}=={(n,k) for n in [1,5,20] for k in [1,2]}
 checks=[]
 for r in d['runs']:
  stem=f"n{r['N']}_r{r['repetition']}";log=p/'attempt1'/(stem+'.log');cov=p/'attempt1'/(stem+'.cover')
  assert sha(log)==r['log_sha256'] and sha(cov)==r['coverage_sha256']
  lt=log.read_text(encoding='utf-8');ct=cov.read_text(encoding='utf-8')
  assert '\nPASS\n' in lt or '\nPASS\r\n' in lt
  assert all(v['coverage'] in ct and v['count']==r['N'] for v in r['callsite_coverage'])
  events=[]
  for line in lt.splitlines():
   if line.startswith('{'):
    try:events.append(json.loads(line))
    except json.JSONDecodeError:pass
  summaries=[x for x in events if x.get('event')=='summary'];assert len(summaries)==1
  assert summaries[0]==r['summary']
  if ident=='RV-020':
   queries=[x for x in events if x.get('event')=='sql' and x.get('target') and x.get('read') and x.get('error')=='<nil>']
   assert len(queries)==r['N']
   rawargs=[json.loads(x['args']) for x in queries]
   args=[[v['Value'] if isinstance(v,dict) else v for v in a] for a in rawargs]
   assert {tuple(a) for a in args}=={(1,i) for i in range(1,r['N']+1)}
   assert len({x['sql'] for x in queries})==1
   assert all('GetIntegrationAliases' in x['stack'] and 'backup.go:258' in x['stack'] for x in queries)
   checks.append({'N':r['N'],'rep':r['repetition'],'read_count':len(queries),'distinct_real_bound_values':len({tuple(a) for a in args}),'exact_source_block_count':r['N']})
  else:
   target_logs=[x for x in events if x.get('event')=='target_error_log']
   assert len(target_logs)==r['N'] and lt.count('MYSQL_ERROR number=1792 type=*mysql.MySQLError')==r['N']
   assert all('deploy.go:118' in x['stack'] for x in target_logs)
   assert r['update_bound_args'] is None and r['cleanup_success'] is True
   assert summaries[0]['same_physical_session'] is True and summaries[0]['session_read_only']==1
   assert 'OWNED_DB_CLEANUP success=true' in lt
   checks.append({'N':r['N'],'rep':r['repetition'],'actual_prepare_errors':len(target_logs),'exact_source_block_count':r['N'],'SQL_attribution':'zero is concrete formatter source closure, not fabricated per-method measurement'})
 if ident=='RV-063':
  s=(p/'mysql_v1.5.0_errors.go.txt').read_text(encoding='utf-8')
  assert 'func (me *MySQLError) Error() string' in s and 'fmt.Sprintf' in s
 reason=('Actual driver-bound integration IDs, successful original backup caller and q=d=I=N in all six runs. C4 review: loop accumulates read results; no per-row DB mutation or fixed small bound.' if ident=='RV-020' else 'Actual original error branch and concrete mysql.MySQLError observed N times; closed Error formatter contains string formatting only. Supported READ ONLY session is a predeclared operational-error condition, not healthy deployment. No external deployment was run; do not generalize receiver coverage to arbitrary user Error implementations.')
 entry={'packet_id':ident,'accepted':True,'recommended_label':label,'result_file':result.relative_to(N).as_posix(),
        'result_sha256':sha(result),'strict_protocol_success':True,'reviewer':'root; different from executing author; unblinded AI evidence review',
        'human_expert_review':False,'reason':reason,'checks':checks,'pinned_files_verified':len(baseline),
        'scope_limitations':d['limitations'],'reviewed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 dump(N/'quality_review'/(ident+'.json'),entry);entries.append(entry)
dump(N/'quality_review/semaphore_goploy_approvals.json',{'entries':entries})
print(json.dumps({'accepted':[x['packet_id'] for x in entries],'source_and_log_hashes_checked':True}))
