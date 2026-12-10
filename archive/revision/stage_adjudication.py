"""Stage explicit administrator decisions against frozen execution evidence.

Does not read old labels, modify final_truth, or compute disagreement/performance.
Source decisions remain administrator (unblinded), not a human-expert review.
"""
from prepare import *
POS={5,6,10,28,31,32,33,36,38,40,42,43,45,48,52,55,56,57,58,61,85,90,97,104,106}
NEG={1,4,7,9,13,17,19,21,23,24,25,26,27,47,51,53,59,68,77,89,92,95,96,100,102,111,114,115,118,125,126,129}
WRITE={8,14,16,29,30,34,37,39,49,74,83,99,116}
UNRESOLVED={2,3,11,12,15,18,20,22,35,41,44,46,50,54,76,84,86}
assert len(POS|NEG|WRITE|UNRESOLVED)==87
assert len(POS)+len(NEG)+len(WRITE)+len(UNRESOLVED)==87
POS.update({65,75,79,81,93,94,105,108,112,121,123})
POS.update({64,70,82})
NEG.update({91,101,107,110,122,124})
NEG.update({62,67,69,71,72,78,80,87})
WRITE.add(60)
WRITE.add(73)
UNRESOLVED.update({98,103,109,119,120,127,128})
UNRESOLVED.update({63,66,88})
assert len(POS|NEG|WRITE|UNRESOLVED)==len(POS)+len(NEG)+len(WRITE)+len(UNRESOLVED)
HOLD={54,76,86,113,117}
notes={
2:'고정된 활동 유형의 캐시 경로만 관측하여 d=1이다. 다른 유효한 유형 경로의 C2를 검증하지 못했다.',
3:'보조 옵션 생성 함수의 직접 실행과 원 지정 호출의 도달을 구분한다. 원 호출 실행 검증은 미확정이다.',
12:'대체 SQLite 의존성과 기본 지원 환경의 차이 때문에 보조 관측으로만 보존한다.',
15:'실행된 external-link 경로의 조회는 같은 attachment 삭제에 연결된다. 미실행 local-path/thumbnail 경로의 다른 읽기 및 상태 의존이 남아 전체 호출의 읽기/쓰기 범주를 확정하지 않는다.',
16:'기존 메뉴만 주어진 실행에서 삽입이 없었어도, 같은 키 조회 후 없으면 생성하는 코드는 기존 동적 규약3.4의 RMW다. 조건부 쓰기를 소스 기준으로 처리한다.',
30:'정확한 First 호출은 조회지만, 같은 반복에서 같은 name/path가 없으면 생성한다. 규약3.4는 같은 행/키 후속 쓰기가 호출 밖이어도 포함한다.',
34:'SCIM 사용자 조회 후 그 사용자 행의 groups를 UpdateUser로 고친다. 별도 소유자 행 조회는 아니며 같은 행 RMW로 분류한다.',
35:'URI.String의 보조 직접 실행은 원 지정 GetDirectLink 경로 실행과 구분한다.',
49:'config_key로 읽은 같은 config 행을 같은 반복에서 Save한다. 직접 읽기 호출이라는 이유만으로 RMW에서 빼지 않는다.',
50:'제공 entity/policy의 slave 경로에서는 SQL0이지만 모든 설정 제공자·클라우드 생성자 경로의 폐쇄성은 입증하지 못했다. 전체 호출 음성으로 확정하지 않는다.',
55:'각 소유자 안에서는 이미 일괄 조회한다. 검증 N은 소유자 수이며 선택한 all-organizations 경로의 소유자별 조회를 근거로 한다.',
58:'갱신할 root entity 조회는 RMW다. 별도 child/attachment 조회는 다른 행이고 해당 CSV 갱신에서 같은 행을 고쳐 쓰는 경로가 아니다. 해당 개별 템플릿 증가 조건을 근거로 읽기 경로를 채택한다.',
60:'원 비동기 topic 삭제 경로가 같은 topic을 읽고 상태를 고친 후 다시 읽는다. 실제 이벤트 완료를 기다렸으며 주변 housekeeping SQL과 구분한다.',
62:'운영 등록이 닫힌 두 삭제 콜백을 순회하므로 C3 고정 목록 제외를 적용한다. 빈 플러그인 배포에서 SQL이 없었다는 관측을 모든 플러그인의 비조회 증명으로 쓰지 않는다.',
64:'MoveOrCopy의 file·metadata 읽기와 쓰기는 분리한다. 변경하지 않는 entity/연결 행 조회 두 템플릿이 각각 두 반복에서 q=d=(1,5,20)을 충족했다. 실제 빈 owned-folder 복원 경로에 한정한 다른 행 읽기 근거다.',
67:'정확한 GetLangByCtx 호출은 컨텍스트 값을 읽는 비조회 동작이다. 원 오류 생산 경로의 단일 필드 목록과 실제 해당 호출 도달을 확인했다.',
69:'원 삭제 경로의 StorageDiff.Merge는 메모리 맵 병합이다. 원 navigator 그룹 I=C=1 예외와 선행 실제 삭제 SQL을 구분한다.',
70:'기존 actor-key 조회는 조건부 같은 키 생성 경로와 연결되지만 followers 조회는 변경되지 않는 다른 행이다. followers의 개별 SQL 증가를 읽기 경로 근거로 쓴다. 모든 claim 변경은 반복 전에 끝나며 실제 비동기 완료를 기다렸다.',
71:'선택한 첫 FileQuery.Where는 메모리 질의 빌더다. 원 페이지 크기30000을 유지한 실행의 I=N+1 종료 probe와 뒤 All/UPDATE SQL을 구분한다.',
72:'페이지별 Limit/Offset 조회이므로 C4 페이지네이션 제외를 적용한다. 바인딩 인자 d=1과 SQL 리터럴 offset 변화는 별도 관측이며, 인자 중복 자체를 음성 근거로 쓰지 않는다.',
73:'사용자 삭제 뒤 comment/auth_identity 조회가 있고, 남은 행이 있으면 같은 행을 삭제하는 조건부 정리 경로다. 빈 조회 결과인 실행에서도 코드상 같은 행 RMW를 적용한다. 앞선 전체 merge 단계와 현재 반복을 구분한다.',
78:'정확한 UpdatedAt용 formatTime은 시각 변환이다. 인접 CreatedAt 변환 및 원 마이그레이션 SQL을 섞지 않는다.',
79:'원 관리자 목록 처리에서 각 collection의 글 수를 실제 MySQL로 조회했다. 운영 설정 MaxBlogs=0의 제한 없는 경로이며 외부 인증 transport 검증은 주장하지 않는다.',
80:'고정 운영 호출처의 WithConflictBehavior 옵션은 필드 대입이다. 임의 외부 옵션이나 전체 Token 함수의 비조회 증명으로 확대하지 않는다.',
87:'원1초 타이머마다 현재 모니터 상태를 조회하는 시간 반복이다. C4 시간·상태 의존 제외이며, 빈 설정 실행만으로 모든 하위 분기의 읽기를 부정하지 않는다.',
68:'원 Rollback의 AST 처리 경로에서 지정 NewImport 생성자에 도달했다. 임의 AST 입력을 실제 빌드된 프로그램의 의미로 확대하지 않는다.',
83:'변하는 permission 및 해당 permission_rule 키 조회는 같은 권한의 갱신·정책 재구성에 연결된다. 고정 스키마 메타데이터 조회는 인자 증가 조건을 충족하지 않는다.',
81:'지정 읽기는 space 및 space_member 행이다. 원 권한 확인 반복에는 쓰기가 없고 뒤에서 삭제하는 attachment는 다른 행이다. 권한 확인 목적만으로 같은 행 RMW로 분류하지 않는다. 전체 공개 API transport 실행 범위는 주장하지 않는다.',
82:'duration 조회와 후속 같은 행 삭제는 RMW다. 별도 heartbeat/language_mapping 조회는 변경되지 않는 다른 행이고 각각 q=d=N을 충족한다. 기존 사용자 목록에서 큐에 넣은 작업이며 단일 worker 실행 범위와 완료 관측 보완을 명시한다.',
84:'MakeTranslator의 누락 번역 경로만 실행했다. 외부 UserConfig/Translator.Fn 및 초기화된 GlobalTrans 경로를 완전히 닫지 못했으므로 전체 호출 음성은 미확정이다.',
90:'가장 가까운 반복문은 조회된 사용자 통계 목록의 range다. 콜백의 작업자 전달을 채널 수신 반복문으로 바꾸어 해석하지 않는다.',
97:'attachment 바인딩·삭제가 완료된 뒤 시작하는 별도 읽기 반복문이다. 해당 반복 안의 같은 행 후속 쓰기가 아니며 이전 쓰기를 넘겨 이동시킨다는 주장은 하지 않는다.',
99:'부재 자식 name/path 조회 후 같은 키로 생성한다. 새 부모ID를 쓰는 삽입과 첫 조회 키를 구분하되 RMW 범주는 규약3.4를 적용한다.',
104:'memo 스냅샷을 읽은 뒤 지우는 것은 attachment 행이다. 같은 트랜잭션이라는 이유만으로 다른 행 읽기를 RMW로 처리하지 않는다.',
116:'사이트 이름의 존재 확인 후 같은 이름을 생성하거나 URL을 갱신하는 조건부 RMW다.',
119:'원 구독자 호출과 실제 썸네일 생성은 관측했다. 반복의 취소/수신 probe로 I 선형 조건이 맞지 않으며, 고정 그룹 조회·같은 attachment 갱신 후 읽기 외의 경로는 닫지 못했다. 현재 실행만으로 전체 호출의 양성/음성/반복 쓰기를 확정하지 않는다.',
91:'원 sitemap 생성 반복의 시각 문자열 변환 호출이다. 반복 앞의 category 조회를 지정 호출 SQL로 세지 않는다.',
94:'첨부 파일 소유·존재 검증 함수의 각 UUID 조회다. 실행한 검증 반복 안에는 같은 행 쓰기가 없다. 공유 하네스 빌드와 수정의 겹침은 별도 provenance와 바이너리 근거로 공개한다.',
101:'원 archive Walk 콜백의 File.Size 필드 getter는 DB 읽기가 아니다. 바깥 지정 반복 I=1, 콜백 C=N으로서 N 증가 반복 검증과 구분한다.',
105:'원 호스트 설정 목록에서 각각 지정한 credential을 읽는 경로다. 실제 DB와 역직렬화를 사용했고 외부 연결이나 배포는 수행하지 않았다.',
107:'정확한49행 호출은 모두 고정 msg 필드를 전달하며 반복 항목 channel은 실행 분기에만 쓰인다. 실행하지 않은 이메일 경로를 일반화하지 않고 지정 호출의 C2 반복 변수 의존 부재로 분류한다. 자연 singleton 입력만 실행했다.',
108:'원 BackupDB.load의 integration별 추출 설정 조회다. 빈 조회 결과도 실제 SQL·인자·호출 도달로 확인했다.',
110:'매60초 현재 DB 상태를 다시 읽는 시간 반복으로 C4의 상태·시점 의존 제외를 적용한다. 빈 syncs 실행의 고정 인자만으로 모든 하위 경로의 C2를 단정하지 않는다. I=N+1의 마지막 종료 회차를 별도 기록한다.',
112:'세 메타데이터 템플릿은 고정 인자이며, 별도 permission policy 템플릿의 q=d=N만 증가 근거로 쓴다.',
121:'원 admin 목록 렌더링에서 각 topic의 vote를 읽는 호출이다. 인접 BuildVote 호출의 SQL을 섞지 않는다. 하네스 빌드 단계 복원 범위는 provenance 기록을 따른다.',
122:'실제 읽기 전용 SQLite 오류 경로의 error.Error 변환 호출이다. I=C=1 자연 실행으로 비조회 동작만 확인했다.',
123:'원 topic 렌더링의 user/category/topic-tag 조회가 각각 증가했다. 첫 level-config 조회는 상수다. 하네스 빌드 단계 복원 범위와 빈 tag 결과·cold cache 조건을 보존한다.',
124:'원 cron 반복에서 누락 계정에 따른 sql.ErrNoRows.Error 호출을 실제 실행했다. 선행 DB 읽기·SetRun 쓰기는 지정 오류 문자열 호출에 귀속하지 않는다.',
127:'신규 memo 경로는 INSERT 뒤 같은 memo를 읽어 생성 전 일괄 조회로 옮길 수 없다. 다른 replacement/parent/space/attachment 경로를 닫지 못하여 전체 호출을 반복 쓰기나 음성으로 확정하지 않는다.'
}
exception={4:'closed_literal_natural_count',13:'I=N+1_pure_target_exception',25:'I=N(N+1)_pure_target_exception',
102:'closed_registry_natural_count',125:'I=C=1_real_error_branch'}
exception.update({101:'outer_I=1_callback_C=N_pure_getter',107:'natural_singleton_invariant_call_arguments',110:'temporal_I=N+1_C=N_real_timer',122:'I=C=1_real_error_branch'})
exception.update({62:'closed_callbacks_I=C=2',67:'natural_error_list_I=C=1',69:'natural_group_I=C=1_pure_merge',71:'pagination_I=C=N+1_pure_builder',72:'pagination_I=C=N+1_literal_offset',80:'closed_options_I=C=1',87:'temporal_I=N+1_C=N'})
results={};reviews={};templates={}
for batch in sorted((HERE/'독립검증').glob('batch*')):
 qp=batch/'quality_review/packet_reviews.json'
 if qp.exists():
  for q in json.loads(qp.read_text(encoding='utf-8-sig')).get('packets',[]):reviews[q['packet_id']]=(q,qp)
 tp=batch/'quality_review/per_template_read_checks.json'
 if tp.exists():
  for t in json.loads(tp.read_text(encoding='utf-8-sig')).get('packets',[]):templates[t['packet_id']]=(t,tp)
 for p in batch.glob('executor_*/RV-*/result.json'):results[p.parent.name]=(json.loads(p.read_text(encoding='utf-8-sig')),p)
same_path=HERE/'독립검증/batch03/quality_review/same_row_write_facts.json'
same=json.loads(same_path.read_text(encoding='utf-8-sig'))
same_rows={x['packet_id']:x for x in same['packets']}
addenda={
 50:'RV-050_source_closure_addendum.json',84:'RV-084_source_closure_addendum.json',
 62:'RV-062_072_087_source_scope.json',72:'RV-062_072_087_source_scope.json',87:'RV-062_072_087_source_scope.json',
 107:'RV-107_110_source_scope.json',110:'RV-107_110_source_scope.json',
 127:'RV-127_read_route_addendum.json'}
out=HERE/'라벨통합_관리자검토';out.mkdir(exist_ok=True)
snapshot=out/'근거스냅샷';snapshot.mkdir(exist_ok=True)
def freeze_obj(obj,prefix):
 data=json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2).encode('utf-8');digest=hashlib.sha256(data).hexdigest()
 p=snapshot/(prefix+'_'+digest+'.json')
 if p.exists():assert p.read_bytes()==data
 else:p.write_bytes(data)
 return str(p.relative_to(HERE)),digest
rows=[]
for n in range(1,130):
 pid=f'RV-{n:03d}';d,p=results.get(pid,({},None));q,qp=reviews.get(pid,({},None))
 label='가능성 높음' if n in POS else '아님' if n in NEG else '반복 쓰기' if n in WRITE else None
 classified=n in POS|NEG|WRITE|UNRESOLVED|HOLD
 gates=[]
 consistency=q.get('final_result_consistency_review')
 if not consistency:gates.append('품질 검토 미완료')
 if isinstance(consistency,dict) and consistency.get('result_sha256') and p and consistency['result_sha256']!=sha(p):
  gates.append('검토 후 결과 해시 변경')
 if label and (d.get('status')!='execution_complete' or q.get('decision')!='accepted_evidence'):gates.append('실행 근거 자격 미확인')
 t,tp=templates.get(pid,({},None))
 if n in POS|WRITE and not t.get('same_read_template_qualifies'):gates.append('개별 읽기 템플릿 증가 확인 대기')
 if n in WRITE and pid not in same_rows:gates.append('같은 행/키 근거 대기')
 if not classified:gates.append('관리자 통합 판단 대기')
 reason=notes.get(n,'기존 동적 규약3.4의 같은 반복·같은 행/키 조회와 쓰기 대응을 적용한다.' if n in WRITE else
   '지정 읽기 경로의 실행·개별 SQL 템플릿 증가·인자 변화 및 C3/C4 구조 근거에 한정한다.' if n in POS else
   '원 지정 호출의 실제 도달과 비조회 동작의 코드 근거를 확인했다. 인접 호출 SQL은 제외한다.' if n in NEG else
   '제어 중단/동일 경로 보류로 미검증 유지. 실행 실패나 음성으로 해석하지 않는다.' if n in HOLD else
   '환경·하네스·귀속·도달 근거가 부족하여 미확정으로 남긴다.' if n in UNRESOLVED else '대기')
 row=dict(packet_id=pid,administrative_candidate_label=label,administrator_reviewed=classified,
  criterion_basis=('C2' if n==107 else 'C4' if n in {72,87,110} else 'C3' if n==62 else 'C1' if n in NEG else
    'same_row_or_key_RMW' if n in WRITE else 'C1_C2_C3_C4_read_path' if n in POS else 'unresolved'),
  integration_gates=gates,reason=reason,execution_scope_exception=exception.get(n),
  result_file=str(p.relative_to(HERE)) if p else None,result_sha256=sha(p) if p else None,
  executor_proposed_label=d.get('proposed_label'),quality_decision=q.get('decision'),
  quality_snapshot=freeze_obj(q,pid+'_quality') if q else None,
  template_snapshot=freeze_obj(t,pid+'_template') if t else None,
  same_row_snapshot=freeze_obj(same_rows[pid],pid+'_same_row') if pid in same_rows else None,
  source_addendum_snapshot=freeze_obj(json.loads((same_path.parent/addenda[n]).read_text(encoding='utf-8-sig')),pid+'_source_scope') if n in addenda and (same_path.parent/addenda[n]).exists() else None,
  original_label_comparison_performed=False,change_cause=None,administrator_blinded=False,
  human_expert_review=False,reference_table_modified=False,final_integration_approved=False)
 rows.append(row)
summary=dict(updated_at=stamp(),frozen_sample=129,administrator_reviewed=sum(r['administrator_reviewed'] for r in rows),
 candidate_ready=sum(r['administrative_candidate_label'] is not None and not r['integration_gates'] for r in rows),
 original_label_comparison_performed=False,real_error_rate_computed=False,reference_table_modified=False,entries=rows)
dest=out/'통합판단_진행대장.json'
if dest.exists():
 old=dest.read_bytes();arc=out/'이전초안';arc.mkdir(exist_ok=True)
 (arc/('통합판단_'+hashlib.sha256(old).hexdigest()[:12]+'.json')).write_bytes(old)
dump(dest,summary)
log('관리자 통합 판단과 원 근거 스냅샷 연결', {k:v for k,v in summary.items() if k!='entries'})
print(json.dumps({k:v for k,v in summary.items() if k!='entries'},ensure_ascii=False))
