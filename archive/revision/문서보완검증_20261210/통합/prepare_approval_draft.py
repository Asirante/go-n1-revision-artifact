"""Assemble hash-checked cumulative approval draft; never execute statistics."""
from pathlib import Path
import argparse,ast,hashlib,json
DEST=Path(__file__).resolve().parent;N=DEST.parent;H=N.parent;Q=N/'quality_review'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ap=argparse.ArgumentParser();ap.add_argument('--include-rv088',action='store_true');args=ap.parse_args()
old_path=Q/'previous_round_approvals.json';old=read(old_path)
assert sha(old_path)=='6b41e96f872b66bd9d50dfb5e63a086f3050358475de40b8de45f02bbc25814c'
entries=[]
for r in old['entries']:
 if r['accepted']:
  assert sha(N/r['result_file'])==r['result_sha256']
  entries.append(dict(r,execution_round='previous_followup_20261210',counts_as_new_execution_in_document_round=False))
assert len(entries)==9
quality_sources=[]
for packet in ['RV-012','RV-020','RV-022','RV-063']+(['RV-088'] if args.include_rv088 else []):
 if packet=='RV-012':
  approval=Q/'RV-012_승인.json';row=dict(read(approval)['entries'][0]);review=N/row['quality_review_file']
 else:
  review=Q/(packet+'.json');raw=read(review);row=dict(raw)
  if 'result_file' not in row:
   source=(H/row['result_file_relative_to_H']).resolve();assert source.is_relative_to(N.resolve())
   row['result_file']=str(source.relative_to(N))
  row['recommended_label']=row.get('recommended_label',row.get('proposed_label'))
  row['quality_review_file']=str(review.relative_to(N));row['quality_review_sha256']=sha(review)
 assert row['packet_id']==packet and row['accepted'] is True
 result=N/row['result_file'];assert sha(result)==row['result_sha256']
 assert read(result)['packet_id']==packet and row.get('recommended_label')
 row.update(execution_round='document_followup_20261210',counts_as_new_execution_in_document_round=True,
            application_executions_during_approval_review=0)
 entries.append(row);quality_sources.append({'packet_id':packet,'file':str(review.relative_to(N)),'sha256':sha(review)})
assert len({r['packet_id'] for r in entries})==len(entries)
ast.parse((DEST/'integrate_followup_statistics.py').read_text(encoding='utf-8'))
draft={'status':'draft_awaiting_root_final_set_and_hash_authorization','baseline':'original H/최종통합, original primary unknown29 anchored set',
       'prior_approval_sha256':sha(old_path),'current_quality_sources':quality_sources,
       'excluded_pending_packets':['RV-015','RV-119','RV-084','RV-054','RV-076','RV-086','RV-113','RV-117'],
       'entries':entries}
path=Q/'cumulative_approvals.draft.json';dump(path,draft)
dump(DEST/'누적승인_준비검증.json',{'statistics_executed':False,'truth_updated':False,
 'cumulative_accepted_packets':sorted(r['packet_id'] for r in entries),'prior_accepted_units':9,'current_accepted_units':len(quality_sources),
 'draft_approval_file':str(path.relative_to(N)),'draft_approval_sha256':sha(path),
 'current_integrator_sha256':sha(DEST/'integrate_followup_statistics.py'),'syntax_checked':True,
 'requires_root_final_set_and_hash':True})
print(json.dumps({'draft':str(path),'sha256':sha(path),'accepted_units':len(entries),'current_units':len(quality_sources),'statistics_executed':False},ensure_ascii=False))
