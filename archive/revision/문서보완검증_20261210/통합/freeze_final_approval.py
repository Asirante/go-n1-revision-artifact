"""Record the root's explicit final14 authorization, without computing statistics."""
from pathlib import Path
import datetime,hashlib,json
D=Path(__file__).resolve().parent;N=D.parent;Q=N/'quality_review'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
current={'RV-012','RV-020','RV-022','RV-063','RV-088'}
draft=read(Q/'cumulative_approvals.draft.json')
assert {r['packet_id'] for r in draft['entries'] if r['execution_round']=='document_followup_20261210'}==current
assert len(draft['entries'])==14
for row in draft['entries']:
 assert sha(N/row['result_file'])==row['result_sha256']
 if row.get('quality_review_file'):assert sha(N/row['quality_review_file'])==row['quality_review_sha256']
assert not (Q/'approvals.json').exists(),'Do not overwrite frozen approval'
draft.update(status='root_final_set_authorized_and_hash_frozen',final_current_accepted_packets=sorted(current),
             root_authorization='REDACTED_37de1242cbd9',
             frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
dump(Q/'approvals.json',draft)
counts=[]
for packet,success,failure in [('RV-012',6,0),('RV-020',6,1),('RV-022',6,0),('RV-063',6,0)]:
 counts.append({'packet_id':packet,'accepted_current_round':True,'accepted_target_measurement_successes':success,'target_measurement_failures':failure,
                'auxiliary_initialization_successes':0,'auxiliary_initialization_failures':0,
                'source':'saved result/runs and root-reviewed execution accounting; successful series differs from initial failed measurement where present'})
r88=read(N/'answer/RV-088.json')
counts.append({'packet_id':'RV-088','accepted_current_round':True,
 'accepted_target_measurement_successes':r88['target_success_count'],'target_measurement_failures':r88['target_failure_count'],
 'auxiliary_initialization_successes':r88['historical_initialization_success_count'],'auxiliary_initialization_failures':r88['historical_initialization_failure_count'],
 'build_successes':r88['historical_build_success_count']+r88['target_build_success_count'],
 'build_failures':r88['historical_build_failure_count']+r88['target_build_failure_count'],'source':'answer/RV-088.json','source_sha256':sha(N/'answer/RV-088.json')})
r84=read(N/'answer/RV-084.json')
counts.append({'packet_id':'RV-084','accepted_current_round':False,'accepted_target_measurement_successes':0,'target_measurement_failures':0,
 'supplemental_provider_execution_successes':r84['new_target_execution_count'],'auxiliary_initialization_successes':0,'auxiliary_initialization_failures':0,
 'scope':'Finite official-provider supplement only; original scope unresolved, never admitted as primary validation success.','source':'answer/RV-084.json','source_sha256':sha(N/'answer/RV-084.json')})
totals={k:sum(r.get(k,0) for r in counts) for k in ['accepted_target_measurement_successes','target_measurement_failures','supplemental_provider_execution_successes','auxiliary_initialization_successes','auxiliary_initialization_failures']}
totals['all_recorded_application_processes_including_auxiliary_and_supplemental']=sum(totals.values())
assert totals['accepted_target_measurement_successes']==30 and totals['all_recorded_application_processes_including_auxiliary_and_supplemental']==42
inventory={'status':'final_root_reviewed_execution_inventory','current_round_accepted_units':5,'previous_round_accepted_units':9,
 'previous_round_new_execution_units':7,'previous_round_existing_execution_reuse_units':2,
 'unit_counts_are_not_process_counts':True,'cases':counts,'totals':totals,
 'compilation_and_utility_events_separate_from_application_processes':{
  'RV012':{'build_successes':1,'build_failures':0},'RV020':{'build_successes':2,'build_failures':0},
  'RV022':{'build_successes':1,'build_failures':0,'preparation_utility_errors':1,'result_read_encoding_utility_errors':1},
  'RV063':{'build_successes':1,'build_failures':1},'RV088':{'build_successes':4,'build_failures':0},
  'RV084':{'build_successes':1,'build_failures':1,'scope':'supplemental unaccepted provider build'},
  'RV015_RV119_shared_Homebox':{'build_successes':1,'build_failures':0,'application_executions':0},
  'review_utility_errors':'Windows/WSL source-link, NamedValue parsing and RV088 quality JSON schema reading corrections read saved evidence only; not scientific application failures.'},
 'provenance_stress_policy':'Keep historical frozen RV007/RV008/RV009/RV012 set for comparability; current RV012 is resolved, not current unresolved/provenance-deficient.',
 'no_new_application_execution_during_integration':True}
dump(Q/'current_round_execution_inventory.json',inventory)
dump(D/'승인동결.json',{'approval_file':'quality_review/approvals.json','approval_sha256':sha(Q/'approvals.json'),
 'accepted_current_packets':sorted(current),'cumulative_accepted_units':14,'root_final_set_authorized':True,
 'execution_inventory_sha256':sha(Q/'current_round_execution_inventory.json')})
print(sha(Q/'approvals.json'))
