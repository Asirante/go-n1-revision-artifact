"""Join completed evidence decisions to originals for explicit final integration.

This prepares a comparison ledger, not revised labels or performance estimates.
Human-readable change causes still require administrator review.
"""
from prepare import *

gate=json.loads((HERE/'통합준비_검사.json').read_text(encoding='utf-8-sig'))
assert gate['ready_for_original_label_comparison'], 'Complete and freeze review decisions first.'
admin=json.loads((HERE/'라벨통합_관리자검토/통합판단_진행대장.json').read_text(encoding='utf-8-sig'))
c3=json.loads((HERE/'라벨통합_관리자검토/C3_통합판단_진행대장.json').read_text(encoding='utf-8-sig'))
assert admin['administrator_reviewed']==129 and c3['reviewed']==75
assert all(not r['integration_gates'] for r in admin['entries'])
truth={r['unit_id']:r for r in readcsv(SUP/'data/final_truth.csv')}
selection={r['packet_id']:r for r in readcsv(HERE/'검증표본_관리자대조표.csv')}
c3selection={r['packet_id']:r for r in readcsv(HERE/'C3_보완출처검토/관리자_대조표.csv')}
leads={r['unit_id']:r for r in readcsv(HERE/'C3_원판정_우선검토대상.csv')}
rows=[]
for r in admin['entries']:
 m=selection[r['packet_id']];old=truth[m['unit_id']];new=r['administrative_candidate_label']
 assert old['final']==m['original_consensus_label']
 if new is None:category='검증 미확정; 일치로 집계하지 않음'
 elif new==old['final']:category='일치'
 elif r['criterion_basis']=='same_row_or_key_RMW':category='운영 해석 통일; 원 지침의 명시 범위 추가 검토'
 elif r['criterion_basis'] in ('C1','C2','C4'):category='기존 기준에서도 불일치; 원 근거 대조 필요'
 else:category='기준 변경과 원 판정 오류의 구분 필요'
 rows.append(dict(packet_id=r['packet_id'],unit_id=m['unit_id'],source='primary_validation',
   original_label=old['final'],original_how=old['how'],candidate_label=new or '',
   criterion=r['criterion_basis'],suggested_change_category=category,
   old_C3_lead=m['unit_id'] in leads,old_C3_values=leads.get(m['unit_id'],{}).get('original_C3_values',''),
   original_rule=old['rule'],sampling_probability=m['sampling_probability'],
   in_A=m['in_A'],in_B=m['in_B'],evidence_reason=r['reason'],
   final_label='',final_change_category='',final_integration_approved=False))
for r in c3['entries']:
 m=c3selection[r['packet_id']];old=truth[m['unit_id']]
 if r['C3']=='X':candidate='아님';category='공통 C3 제외 기준 적용'
 elif r['C3']=='O' and old['final']=='가능성 높음':candidate=old['final'];category='C3 포함; 기존 다른 기준은 유지'
 elif r['C3']=='O':candidate='';category='기존 C3 제외 근거 재검토; C1/C2/C4 별도 확인 필요'
 else:candidate='';category='C3 출처 미확정; 기존 근거 유지 가능 여부 확인 필요'
 rows.append(dict(packet_id=r['packet_id'],unit_id=m['unit_id'],source='supplemental_C3_source_only',
   original_label=old['final'],original_how=old['how'],candidate_label=candidate,
   criterion='C3_'+r['C3'],suggested_change_category=category,
   old_C3_lead=m['unit_id'] in leads,old_C3_values=leads.get(m['unit_id'],{}).get('original_C3_values',''),
   original_rule=old['rule'],sampling_probability='',in_A=bool(old['a_stratum']),in_B=old['in_B'],
   evidence_reason=r['reason'],final_label='',final_change_category='',final_integration_approved=False))
assert len(rows)==204 and len({r['unit_id'] for r in rows})==204
out=HERE/'최종통합';out.mkdir(exist_ok=True)
dest=out/'원판정_새근거_대조대장.csv'
if dest.exists():
 archive=out/'이전대조';archive.mkdir(exist_ok=True);shutil.copy2(dest,archive/(sha(dest)[:12]+'.csv'))
writecsv(dest,rows)
dump(out/'근거확정_스냅샷.json',dict(time=stamp(),primary=admin,c3=c3,
 original_truth_sha256=sha(SUP/'data/final_truth.csv'),reference_labels_modified=False,
 instructions='Review causes and inconclusive retention/exclusion explicitly before recalculation. Supplemental C3 is not an audit-error-rate sample.'))
log('확정한 근거 판단을 기존 라벨과 연결; 최종 원인 분류 전',dict(rows=len(rows),reference_labels_modified=False))
print('Comparison rows:',len(rows),'Original labels unchanged.')
