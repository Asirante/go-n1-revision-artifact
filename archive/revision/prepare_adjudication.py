"""Administrator integration draft for reviewed evidence. No truth or score edits."""
from prepare import *
positive={5,6,10,28,31,32,33,36,38,40,42,43,45,48}
negative={1,4,7,9,13,17,19,21,23,24,25,26,27,47}
mixed_pending={8,14,15,16,29,30,34,37,39}
assert not positive & negative
# Korean workspace name is explicit; never include this directory in agent packets.
out=HERE/'라벨통합_관리자검토'
out.mkdir(exist_ok=True)
results={}; reviews={}
for batch_name in ['batch01','batch02']:
    batch=HERE/'독립검증'/batch_name
    qp=batch/'quality_review/packet_reviews.json'
    for q in json.loads(qp.read_text(encoding='utf-8-sig'))['packets']:
        reviews[q['packet_id']]=(q,qp)
    for p in batch.glob('executor_*/RV-*/result.json'):
        results[p.parent.name]=(json.loads(p.read_text(encoding='utf-8-sig')),p)
c4=HERE/'독립검증/batch02/quality_review/c4_write_context_review.json'
entries=[]
for n in range(1,49):
    pid=f'RV-{n:03d}';d,p=results[pid];q,qp=reviews[pid]
    assert q.get('final_result_consistency_review')
    consistency=q['final_result_consistency_review']
    if isinstance(consistency,dict) and consistency.get('result_sha256'):
        assert consistency['result_sha256']==sha(p)
    lab='가능성 높음' if n in positive else '아님' if n in negative else None
    if lab:
        assert d['status']=='execution_complete' and q['decision']=='accepted_evidence'
        reason=('원 지정 호출에 도달한 실행과 코드 폐쇄성 근거로 C1 불만족을 확인했다. '
                '인접 호출의 SQL 또는 변환·조회 구성 함수 이후의 SQL을 귀속하지 않는다.'
                if n in negative else
                '지정 호출의 읽기 경로·인자 변화와 C3 출처를 확인했다. '
                '검토한 유효 경로에 C4의 명시적 방해 구조가 없다는 범위이며 의미 보존 증명은 아니다.')
    elif n in mixed_pending:
        reason='기존 동적 규약3.4의 같은 반복·같은 행/키 RMW 예외와 해당 읽기 템플릿의 관계를 추가 검토한다. 다른 행 확인 경로와 구분한다.'
    else:
        reason='원 호출의 완전한 실행·허용 환경·분기 근거가 부족하다. 실패나 구조 보조 근거만으로 실행 검증 라벨을 확정하지 않는다.'
    if n in {14,16,30,34}:
        reason+=' 별도 C4 검토의 반복 간 독립성만으로 RMW 예외가 배제되지는 않는다. 같은 행/키의 후속 쓰기 여부를 추가 대조한다.'
    if n in {13,25}:
        reason+=' 원 반복 횟수는 문자 그대로의 I=N 조건과 다르므로 비례 증가 검증 완료로 설명하지 않는다. 실제 호출 도달과 순수 함수/비조회 동작 근거에 한정한다.'
    entry=dict(packet_id=pid,administrative_candidate_label=lab,
        review_state='통합 판단 초안' if lab else '통합 미확정',
        reason=reason,executor_proposed_label=d.get('proposed_label'),
        evidence_status=d['status'],quality_decision=q['decision'],
        result_file=str(p.relative_to(HERE)),result_sha256=sha(p),
        quality_review_file=str(qp.relative_to(HERE)),
        quality_row_sha256=hashlib.sha256(json.dumps(q,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
        c4_supplement_file=str(c4.relative_to(HERE)) if n in mixed_pending|{14,16,30,34} else None,
        original_label_comparison_performed=False,change_cause=None,
        administrator_blinded=False,human_expert_review=False,
        reference_table_modified=False,final_integration_approved=False)
    entries.append(entry)
report=dict(updated_at=stamp(),scope='First48 reviewed packets; administrative draft only.',
    candidate_resolved=sum(e['administrative_candidate_label'] is not None for e in entries),
    candidate_unresolved=sum(e['administrative_candidate_label'] is None for e in entries),
    performance_computed=False,original_label_comparison_performed=False,entries=entries)
dump(out/'batch01_02_통합판단_초안.json',report)
log('검토 완료48개 근거의 관리자 통합 초안',{'candidate_resolved':report['candidate_resolved'],
    'candidate_unresolved':report['candidate_unresolved'],'original_label_comparison_performed':False,
    'reference_table_modified':False,'criteria':'원 v1.1 대표 읽기 경로 규칙 및 공통 C3;17번 기록 참조'})
print(json.dumps({k:v for k,v in report.items() if k!='entries'},ensure_ascii=False))
