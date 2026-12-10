"""Draft reviewed batch03 decisions; never edit original labels or scores."""
from prepare import *
positive={52,90,97,104,106}
negative={51,53,92,95,96,100,102,111,114,115,118,125,126,129}
pending={49,50,54,76,86,99,116}
assert len(positive|negative|pending)==26
batch=HERE/'독립검증/batch03';qp=batch/'quality_review/packet_reviews.json'
reviews={q['packet_id']:q for q in json.loads(qp.read_text(encoding='utf-8-sig'))['packets']}
results={p.parent.name:(json.loads(p.read_text(encoding='utf-8-sig')),p) for p in batch.glob('executor_*/RV-*/result.json')}
notes={
49:'같은 config 행을 읽고 Save하는 경로다. 호출 밖 쓰기라는 이유만으로 일반 읽기로 확정하지 않고 기존 규약3.4의 같은 행/키 RMW 근거를 대조한다.',
50:'실행된 slave 제공-entity/policy 분기는 SQL0이다. 같은 지정 호출에서 다른 SQL 경로가 배제되는지 소스 폐쇄성을 추가 확인하기 전에는 음성으로 통합하지 않는다.',
90:'지정 호출의 가장 가까운 반복문은 이미 조회한 사용자 통계 목록의 range다. 콜백의 작업자 전달 자체를 채널 수신 반복문으로 오인하지 않는다. 인과적으로 생성된 프로젝트 조회의 귀속 기록을 따른다.',
97:'바인딩·삭제가 모두 끝난 뒤 시작하는 지정 읽기 반복문이다. 읽기를 해당 반복문 직전으로 모으는 것은 앞선 갱신 이전으로 옮기는 것이 아니다. 직렬화 격리·행 잠금의 의미 보존은 별도 한계다.',
99:'초기 자식 조회의 키와 새 부모ID를 요구하는 삽입을 구분한다. 현재 실행은 부재 자식 조회 후 삽입이므로 읽기-수정-쓰기 범주 경계가 남는다.',
102:'실제 정적 등록12개 중 ensureTables 제외11개를 실행했다. 입력20 강제 확장이나 일반 가변 반복 검증으로 설명하지 않는다.',
116:'서로 다른 사이트의 조회·생성은 관측했으나 원 기준의 읽기 대표 경로와 읽기-수정-쓰기 범주 경계가 남는다.',
125:'실제 query_only DB 오류로 Error 호출에 도달했다. I=C=1로 비례 증가 조건은 충족하지 않는다. 오류 문자열 함수의 비조회 동작과 실제 도달 근거로 범위를 한정한다.'
}
entries=[]
for n in sorted(positive|negative|pending):
 pid=f'RV-{n:03d}';d,p=results[pid];q=reviews[pid];c=q.get('final_result_consistency_review')
 assert c
 if isinstance(c,dict) and c.get('result_sha256'):assert c['result_sha256']==sha(p)
 lab='가능성 높음' if n in positive else '아님' if n in negative else None
 if lab:assert d['status']=='execution_complete' and q['decision']=='accepted_evidence'
 reason=notes.get(n,'지정 호출의 읽기·인자·출처 및 C4 구조 근거 확인.' if n in positive else
     '원 지정 호출의 실제 도달과 비조회 동작을 확인. 인접 SQL을 해당 호출에 귀속하지 않음.' if n in negative else
     '자동 제어 중단 또는 같은 경로 보류. 실행 실패·음성으로 해석하지 않고 미검증 유지.')
 entries.append(dict(packet_id=pid,administrative_candidate_label=lab,
   review_state='통합 판단 초안' if lab else '통합 미확정',reason=reason,
   executor_proposed_label=d.get('proposed_label'),evidence_status=d['status'],
   quality_decision=q['decision'],result_file=str(p.relative_to(HERE)),result_sha256=sha(p),
   quality_review_file=str(qp.relative_to(HERE)),
   quality_row_sha256=hashlib.sha256(json.dumps(q,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
   original_label_comparison_performed=False,change_cause=None,administrator_blinded=False,
   human_expert_review=False,reference_table_modified=False,final_integration_approved=False))
out=HERE/'라벨통합_관리자검토';out.mkdir(exist_ok=True)
report=dict(updated_at=stamp(),scope='26 reviewed batch03 packets, administrative draft only.',
 candidate_resolved=sum(e['administrative_candidate_label'] is not None for e in entries),
 candidate_unresolved=sum(e['administrative_candidate_label'] is None for e in entries),
 performance_computed=False,original_label_comparison_performed=False,entries=entries)
dump(out/'batch03_통합판단_초안.json',report)
log('batch03 검토26개 관리자 통합 초안', {k:v for k,v in report.items() if k!='entries'})
print(json.dumps({k:v for k,v in report.items() if k!='entries'},ensure_ascii=False))
