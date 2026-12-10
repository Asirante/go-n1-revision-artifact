"""Collect new evidence without changing reference labels or computing accuracy.

Reviewer acceptance concerns evidence, not a final study adjudication. Incomplete,
auxiliary and structure-only work must remain visible in the frozen denominator.
"""
from pathlib import Path
import csv, json, hashlib
from collections import Counter
from datetime import datetime, timezone, timedelta

H = Path(__file__).resolve().parent
B = H.parent.parent
R = B / '심사의견_20261210'

def stamp():
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def cell(x):
    return json.dumps(x,ensure_ascii=False) if isinstance(x,(dict,list)) else str(x or '')

def csvwrite(p, rows, fields):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

with (H/'검증표본_관리자대조표.csv').open(encoding='utf-8-sig',newline='') as f:
    frozen=list(csv.DictReader(f))
assert len(frozen)==129 and len({r['packet_id'] for r in frozen})==129
results={}; quality={}; assigned=set()
for batch in sorted((H/'독립검증').glob('batch*')):
    assignment=batch/'배정기록.json'
    if assignment.exists():
        a=read(assignment)
        for key,value in a.items():
            if key.startswith(('execution_','executor_')) and isinstance(value,list): assigned.update(value)
    review=batch/'quality_review'/'packet_reviews.json'
    if review.exists():
        q=read(review)
        for row in q.get('packets',[]):quality[row['packet_id']]=(row,review)
    for p in sorted(batch.glob('executor_*/RV-*/result.json')):
        d=read(p);pid=d['packet_id']
        assert pid not in results, ('duplicate final result',pid)
        assert pid==p.parent.name
        results[pid]=(d,p)

rows=[]; manifest=[]; counts=Counter(); proposed=Counter()
for item in frozen:
    pid=item['packet_id']; packet=H/'가림패킷'/f'{pid}.json'
    assert sha(packet)==item['packet_sha256'], ('frozen packet changed',pid)
    d,p=results.get(pid,({},None)); q,qp=quality.get(pid,({},None))
    consistency=q.get('final_result_consistency_review')
    reviewed=bool(consistency)
    if isinstance(consistency,dict) and consistency.get('result_sha256'):
        reviewed=bool(p and consistency['result_sha256']==sha(p))
    state='미착수'
    if pid in assigned:state='배정·착수 대기'
    if any((H/'독립검증').glob('batch*/executor_*/'+pid+'/plan.json')):state='검증 진행 중'
    if p:state='결과 작성·검토 대기'
    if p and reviewed:
        state={'execution_complete':'실행 근거 검토 완료','structure_only':'구조 근거만 확보','unresolved':'미확정'}.get(d.get('status'),'범위 확인 필요')
        if d.get('status')=='execution_complete' and q.get('decision')!='accepted_evidence':state='근거 보완 필요'
    counts[state]+=1
    if p and reviewed:proposed[d.get('proposed_label','미기재')]+=1
    rel=str(p.relative_to(H)) if p else ''
    rows.append(dict(packet_id=pid,status=state,**{k:cell(d.get(k)) for k in ['C1','C2','C3','C4']},
        verification_label='',execution_log=rel,coverage_evidence=cell(d.get('runs',d.get('observations'))),
        source_evidence=cell(d.get('source_hashes')),harness_sha256='',toolchain='',
        model_identifier=cell(d.get('model_identity',d.get('model_identifier','미확인'))),
        blindness='원 라벨·도구 결과 가림; 상세 노출 이력 별도 기록' if p else '',
        failure_reason=cell(d.get('limitations')),review_notes=cell(q),
        executor_proposed_label=cell(d.get('proposed_label')),final_adjudication='미완료',
        result_sha256=sha(p) if p else '',quality_review_file=str(qp.relative_to(H)) if qp else ''))
    if p:
        snapshot=H/'검증결과_스냅샷'/pid
        snapshot.mkdir(parents=True,exist_ok=True)
        frozen_result=snapshot/(sha(p)+'.json')
        if frozen_result.exists():assert frozen_result.read_bytes()==p.read_bytes()
        else:frozen_result.write_bytes(p.read_bytes())
        if q:
            qb=json.dumps(q,ensure_ascii=False,sort_keys=True,indent=2).encode('utf-8')
            qhash=hashlib.sha256(qb).hexdigest()
            frozen_review=snapshot/('review_'+qhash+'.json')
            if frozen_review.exists():assert frozen_review.read_bytes()==qb
            else:frozen_review.write_bytes(qb)
        manifest.append(dict(packet_id=pid,file=rel,sha256=sha(p),quality_reviewed=reviewed,
            evidence_acceptance=q.get('decision'),execution_status=d.get('status'),
            proposed_label=d.get('proposed_label'),final_label=None))

fields=list(rows[0])
csvwrite(H/'검증결과_입력대장.csv',rows,fields)
summary=dict(updated_at=stamp(),frozen_sample=129,assigned=len(assigned),results_written=len(results),
    final_result_quality_reviewed=sum(x['quality_reviewed'] for x in manifest),
    statuses=dict(counts),reviewed_proposals=dict(proposed),final_labels_changed=0,
    interpretation='Execution evidence and proposals only. No original-label error rate or corrected performance calculated; unresolved cases remain in the frozen sample.',
    artifacts=manifest)
c3_root=H/'C3_보완출처검토'
c3_written=sum(len(list((c3_root/role/'results').glob('C3-*.json'))) for role in ['execution_a','execution_b','quality_review'])
summary['progress_ratios']={
    'assignment':dict(completed=len(assigned),total=129,percent=round(100*len(assigned)/129,1)),
    'result_records':dict(completed=len(results),total=129,percent=round(100*len(results)/129,1)),
    'quality_review':dict(completed=summary['final_result_quality_reviewed'],total=129,percent=round(100*summary['final_result_quality_reviewed']/129,1)),
    'execution_evidence':dict(completed=counts['실행 근거 검토 완료'],total=129,percent=round(100*counts['실행 근거 검토 완료']/129,1)),
    'supplemental_c3_written':dict(completed=c3_written,total=75,percent=round(100*c3_written/75,1))}
(H/'가림검증_진행집계.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
progress=read(R/'실무진행현황.json')
progress.update(updated_at=stamp(),headline='가림 실행과 별도 근거 검토를 진행 중입니다.',
    summary=f"고정 표본 129개 중 {len(assigned)}개 배정, {summary['final_result_quality_reviewed']}개 결과 검토. 실행·구조·미확정을 구분하며 최종 라벨과 수정 지표는 아직 확정하지 않았습니다.")
progress['facts']=[dict(label='기존 통계 재현',value='220 / 220'),dict(label='기존 실행 로그 재채점',value='98 / 98'),
    dict(label='검증 배정',value=f'{len(assigned)} / 129'),
    dict(label='결과 근거 검토',value=f"{summary['final_result_quality_reviewed']} / 129 ({summary['progress_ratios']['quality_review']['percent']}%)"),
    dict(label='C3 보완 검토 작성',value=f"{c3_written} / 75 ({summary['progress_ratios']['supplemental_c3_written']['percent']}%)")]
progress['progress_ratios']=summary['progress_ratios']
progress['stage_position']={'current':'T05','index':5,'total':11,'note':'현재 실무 단계의 위치이며 전체 작업량 완료율이 아님. T08~T10 일부 작업 병행.'}
progress['tasks']['T05']['detail']=progress['summary']
admin_path=H/'라벨통합_관리자검토/통합판단_진행대장.json'
if admin_path.exists():
    admin=read(admin_path)
    progress['tasks']['T06']['detail']=(f"관리자 통합 판단 {admin['administrator_reviewed']}/129개, 근거 조건을 충족한 후보 {admin['candidate_ready']}개. "
        '미확정 및 실행 범위 예외를 별도 기록. 원 라벨 비교·최종 적용 전이며 관리자는 가림 상태가 아님.')
(R/'실무진행현황.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lines=[f'가림 실행 검증 진행 기록 — {stamp()}',
    f'고정 표본 129개 / 배정 {len(assigned)}개 / 결과 작성 {len(results)}개 / 별도 결과 검토 {summary["final_result_quality_reviewed"]}개', '',
    *[f'- {k}: {v}개' for k,v in counts.items()], '',
    '검토 완료는 기록된 실행·구조 근거를 확인했다는 뜻이다. 최종 참조 라벨을 확정하거나 합의 오류율·수정 성능을 산출했다는 뜻이 아니다.',
    '운영 함수의 지정 호출 도달, SQL 귀속, C1~C4, 입력 범위, 재시도와 환경 이탈을 함께 확인한다.',
    '부분 실행·환경 실패·호출 미도달은 음성으로 대체하지 않는다. 기존 라벨과 출력은 변경하지 않았다.', '',
    '가림과 역할',
    '- 기존 라벨·도구 탐지·성능을 가린 새 문맥의 실행 담당 2명과 품질 검토 담당 1명이 작업했다.',
    '- 모두 AI 보조 역할이다. 서로 다른 모델 3종의 재투표 또는 사람 전문가 독립 판정으로 표현하지 않는다.',
    '- 품질 검토 담당은 새 실행 근거와 코드를 검토한다. 같은 모델 계열일 수 있으므로 오류의 완전한 독립성을 주장하지 않는다.',
    '- batch02에서 검토 담당이 다른 실행 담당의 새 테스트 설정 일부를 언급했다. 원 라벨/점수 노출과 구분하여 노출 내용·영향을 각 이력에 보존한다.',
    '- root는 원 라벨을 이미 읽은 관리자다. 표본·프로토콜을 고정한 뒤 근거 통합과 재계산을 맡는다.', '',
    '원본 기록: dashboard/revision/독립검증/batch01, batch02, batch03',
    '단위별 입력대장: dashboard/revision/검증결과_입력대장.csv',
    '집계·결과 파일 해시: dashboard/revision/가림검증_진행집계.json',
    '후속 순서: 남은 고정 표본 검증 → C3/오류/미확정 구분 → 동일 수정 라벨로 모든 도구 재계산 → 답변서·두 원고 반영']
(R/'12_가림실행검증_진행기록.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='artifacts'},ensure_ascii=False,indent=2))
