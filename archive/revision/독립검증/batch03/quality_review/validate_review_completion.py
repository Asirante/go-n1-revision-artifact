import pathlib,json,hashlib,datetime,collections
out=pathlib.Path(__file__).resolve().parent
base=out.parents[1]
rows=[];issues=[];counts={};hash_checks=[]
for batch in ('batch01','batch02','batch03'):
 p=base/batch/'quality_review/packet_reviews.json'
 j=json.loads(p.read_text(encoding='utf-8-sig'))
 counts[batch]=dict(collections.Counter(x['decision'] for x in j['packets']))
 for r in j['packets']:
  pid=r['packet_id'];rows.append(pid)
  if not r.get('final_result_consistency_review'):issues.append([pid,'missing final consistency review'])
  n=int(pid.split('-')[1]);group='executor_a' if n<=6 or 31<=n<=48 or n>=90 else 'executor_b'
  result=base/batch/group/pid/'result.json'
  if not result.exists():issues.append([pid,'missing result']);continue
  sha=hashlib.sha256(result.read_bytes()).hexdigest()
  final=r['final_result_consistency_review']
  old=final.get('result_sha256') if isinstance(final,dict) else None
  if old and old!=sha:issues.append([pid,'reviewed result hash mismatch',old,sha])
  hash_checks.append({'packet_id':pid,'current_result_sha256':sha,'stored_review_hash_matches':sha==old if old else None,'note':None if old else 'Earlier review schema has textual final review; current hash recorded without claiming prior cryptographic snapshot.'})
expected={f'RV-{x:03}' for x in range(1,130)}
if set(rows)!=expected:issues.append(['coverage mismatch',sorted(expected-set(rows)),sorted(set(rows)-expected)])
if len(rows)!=len(set(rows)):issues.append(['duplicate review IDs'])
payload={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_snapshot':'unknown','scope':'Independent evidence review completion only; not final scientific labels, accuracy metrics or qualified denominator. No reruns.','reviewed_packet_count':len(rows),'decision_counts':counts,'issues':issues,'result_hash_checks':hash_checks,'source_integrity':{'executor_a':{'repos':15,'existing_production_go_files':4686,'modified':0,'missing':0,'reference':'executor_a_final_integrity.json'},'executor_b':{'repos':17,'existing_production_go_files':5097,'modified':0,'missing_generated_docs_files':6,'reference':'executor_b_final_integrity.json','qualification':'Six original generated API-doc Go files omitted from source-only copies, disclosed by executor manifest. Existing original production Go bytes unchanged; not a claim every pinned file was copied.'}},'controls':'054/076/086/113/117 remain unresolved control-interruption/overlap, not runtime scientific failures. No held path recreated.','disclosures':['batch02 setup disclosures, possible fixture influence and limits of independence retained','batch03 reviewer mock-stub and executor incidental original-test signature/name exposure retained; no prior labels/results used','model snapshot unknown, no independent human-expert validation claimed'],'supplements':['same_row_write_facts.json','per_template_read_checks.json','RV-062_072_087_source_scope.json','RV-107_110_source_scope.json','RV-127_read_route_addendum.json','RV-050_source_closure_addendum.json','RV-084_source_closure_addendum.json']}
(out/'review_completion_validation.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:payload[k] for k in ('reviewed_packet_count','decision_counts','issues')},ensure_ascii=False))
