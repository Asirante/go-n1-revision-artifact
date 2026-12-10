"""Conditional impact screen, not a new independent validation of old labels."""
from prepare import *
from collections import Counter
truth=readcsv(SUP/'data/final_truth.csv')
prior={r['unit_id'] for r in readcsv(HERE/'C3_원판정_우선검토대상.csv')}
selected={r['unit_id'] for r in readcsv(HERE/'검증표본_관리자대조표.csv')}
out=[]
for r in truth:
    if r['auto_x']=='1':group='기존 C1 자동 음성 전제에서 C3 변경 영향 없음'
    elif r['final']=='가능성 높음':group='기존 양성: 새 C3 기준 확인 필요'
    elif r['final']=='아님' and r['unit_id'] in prior:group='C3 제외 근거가 포함된 음성: 상세 확인 필요'
    elif r['final']=='아님':group='기존 비C3 음성 근거 유지 전제에서 영향 없음'
    elif r['final']=='반복 쓰기':group='읽기 범위 밖 기존 반복 쓰기: 분류 우선순위 별도 유지'
    else:group='원 지표 미확정·미관측: 완료 라벨로 대체하지 않음'
    out.append(dict(unit_id=r['unit_id'],case_id=r['case_id'],repo=r['repo'],file=r['file'],loop_line=r['loop_line'],call_line=r['call_line'],
        old_final=r['final'],old_how=r['how'],conditional_C3_impact_group=group,old_C3_lead=r['unit_id'] in prior,
        in_blinded_validation=r['unit_id'] in selected,new_reference_label='',status='영향 선별; 새 판정·상한 증명 아님'))
writecsv(HERE/'C3_변경영향_조건부선별.csv',out)
counts=Counter(r['conditional_C3_impact_group'] for r in out)
summary=dict(time=stamp(),total_units=len(out),groups=dict(counts),
    assumptions='Existing C1/C2/C4 and repeated-write classification are held fixed only for this impact screen. This is not a claim that those old judgments are correct.',
    labels_changed=False)
dump(HERE/'C3_변경영향_조건부선별.json',summary)
log('C3 변경 영향과 원 라벨 독립 검증 범위 분리',summary)
print(json.dumps(summary,ensure_ascii=False,indent=2))
