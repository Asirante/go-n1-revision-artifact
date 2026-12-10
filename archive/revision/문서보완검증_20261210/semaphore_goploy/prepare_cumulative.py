"""Prepare cumulative evidence only. Does not execute statistics or change labels."""
from pathlib import Path
import json,hashlib,shutil
O=Path(__file__).resolve().parent;N=O.parent;H=N.parent;F=H/'후속검증_20261210'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
records=[]
def copy_exact(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():assert sha(dst)==sha(src), 'Existing destination differs: '+str(dst)
 else:shutil.copy2(src,dst)
 assert sha(dst)==sha(src)
 records.append({'source':str(src.relative_to(H)),'destination':str(dst.relative_to(N)),'sha256':sha(src)})
approval=F/'quality_review/approvals.json'
assert sha(approval)=='6b41e96f872b66bd9d50dfb5e63a086f3050358475de40b8de45f02bbc25814c'
copy_exact(approval,N/'quality_review/previous_round_approvals.json')
copy_exact(F/'quality_review/RV-109_관리자_예외판단.json',N/'quality_review/RV-109_관리자_예외판단.json')
old=[]
for row in read(approval)['entries']:
 if not row['accepted']:continue
 src=F/row['result_file'];assert sha(src)==row['result_sha256']
 copy_exact(src,N/row['result_file']);result=read(src)
 old.append({'packet_id':row['packet_id'],'result_file':row['result_file'],'result_sha256':row['result_sha256'],
             'execution_round':'previous_followup_20261210','counts_as_new_execution_in_document_round':False,'prior_status':result['status']})
 for item in result.get('source_evidence',[]):
  rel=Path(item['local_copy'].replace('\\','/'))
  copy_exact(F/'source_review'/rel,N/'source_review'/rel)
  assert sha(N/'source_review'/rel)==item['sha256']
 # Original reuse records already point to retained hashed logs under H. Preserve those references.
dest=N/'통합';dest.mkdir(exist_ok=True)
src=F/'통합/integrate_followup_statistics.py'
copy_exact(src,dest/'integrate_followup_statistics.py')
dump(N/'quality_review/previous_round_copy_manifest.json',{'copied_files':records,'all_exact':True,
 'retained_reuse_evidence':'RV003/RV018 file_relative_to_H references intentionally keep their original retained evidence paths; selected local source snapshots copied for F-relative gate checks.'})
dump(dest/'차수_준비메타.json',{'status':'prepared_only_awaiting_root_cumulative_quality_approval','old_accepted':old,
 'old_round_counts':{'accepted_units':9,'new_independent_execution_units':7,'reused_existing_execution_units':2},
 'current_round_proposals':['RV-020','RV-063'],'other_current_round_proposals':'Root quality review owns additional proposals such as RV-022.',
 'current_round_acceptance':None,'statistics_calculated':False,'truth_labels_updated':False,
 'preserved_prior_truth':{'path':str((F/'통합/data/final_truth.csv').relative_to(H)),'sha256':sha(F/'통합/data/final_truth.csv')},
 'copied_integrator_sha256':sha(dest/'integrate_followup_statistics.py'),
 'gate_adaptation_required':'After root approval, recognize quality-approved execution_evidence_complete_proposed status in new copied integrator; old result JSONs stay byte-identical. Keep round metadata separate so previous7+reuse2 are not reported as current new experiments.',
 'baseline':'Start from original H/최종통합 preserving original29 anchored set and RV109 protocol sensitivity; cumulative old9 plus current accepted units only.'})
print('Prepared exact copies of prior 9 approved results, approval evidence and required reuse source; no statistics run.')
