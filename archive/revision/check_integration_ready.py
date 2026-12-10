"""Read-only gates before comparing frozen review decisions with old labels."""
from prepare import *

admin=json.loads((HERE/'라벨통합_관리자검토/통합판단_진행대장.json').read_text(encoding='utf-8-sig'))
c3=json.loads((HERE/'라벨통합_관리자검토/C3_통합판단_진행대장.json').read_text(encoding='utf-8-sig'))
pending=[]
for r in admin['entries']:
 if not r['administrator_reviewed']:pending.append({'id':r['packet_id'],'reason':'관리자 근거 판단 대기'})
 if r['integration_gates']:pending.append({'id':r['packet_id'],'reason':'; '.join(r['integration_gates'])})
 if r.get('result_file') and sha(HERE/r['result_file'])!=r['result_sha256']:
  pending.append({'id':r['packet_id'],'reason':'통합 초안 이후 결과 변경; 다시 검토 필요'})
for r in c3['entries']:
 if not r['reviewed']:pending.append({'id':r['packet_id'],'reason':'C3 관리자 출처 검토 대기'})
 elif r.get('evidence_snapshot') and sha(HERE/r['evidence_snapshot'])!=r['result_sha256']:
  pending.append({'id':r['packet_id'],'reason':'C3 근거 해시 불일치'})
original=SUP/'data/final_truth.csv'
freeze=json.loads((HERE/'검증표집_고정.json').read_text(encoding='utf-8-sig'))
original_unchanged=sha(original)==freeze['frozen_truth_sha256']
if not original_unchanged:pending.append({'id':'SOURCE','reason':'원 참조 라벨 해시 불일치'})
c3_consistency=json.loads((HERE/'C3_출처판정_일관성검사.json').read_text(encoding='utf-8-sig'))
if c3_consistency['source_records']!=75 or c3_consistency['issues']:
 pending.append({'id':'C3_CONSISTENCY','reason':'전체 반복문별 C3 기준 적용 일관성 확인 필요'})
assert len(admin['entries'])==129 and len(c3['entries'])==75
report=dict(time=stamp(),ready_for_original_label_comparison=not pending,
 original_truth_unchanged=original_unchanged,administrator_reviewed=admin['administrator_reviewed'],
 c3_source_reviewed=c3['reviewed'],pending=pending,
 note='Ready means evidence decisions and unresolved status can be frozen. It does not mean every label was validated or the paper is ready for submission.')
dump(HERE/'통합준비_검사.json',report)
print(json.dumps({k:v for k,v in report.items() if k!='pending'},ensure_ascii=False))
print('Pending gate records:',len(pending))
