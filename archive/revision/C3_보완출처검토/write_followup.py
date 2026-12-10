import pathlib,json,hashlib,datetime
S=pathlib.Path(__file__).resolve().parent
H=S.parent
B=S/'최종통합'/'후속_소스'
OUT=H/'최종통합'/'C3_후속_다른기준_근거.json'
ids=[5,6,9,11,17,27,28,33,36,46,51,55,67,74]
packets={n:json.loads((S/'packets'/f'C3-{n:03}.json').read_text(encoding='utf-8-sig')) for n in ids}
source_records={}
for line in (B/'sources.jsonl').read_text(encoding='utf-8').splitlines():
 r=json.loads(line);source_records[(r['repository'],r['path'])]=r
external={}
for line in (B/'external_sources.jsonl').read_text(encoding='utf-8').splitlines():
 r=json.loads(line);external[pathlib.Path(r['local_copy']).name]=r
def ev(n,path,a,z,note):
 p=packets[n];r=source_records[(p['repository'],path)];f=B/p['repository'].replace('/','__')/path;raw=f.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==r['sha256'] and r['commit']==p['commit']
 assert 1<=a<=z<=len(raw.decode('utf-8').splitlines())
 return dict(kind='pinned_repository_source',repository=p['repository'],commit=p['commit'],path=path,lines=[a,z],sha256=r['sha256'],local_copy=str(f.relative_to(H)),supports=note)
def dep(label,a,z,version,note):
 r=external[label];f=B/r['local_copy'];raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];assert 1<=a<=z<=len(raw.decode('utf-8').splitlines())
 return dict(kind='read_only_dependency_source',version=version,path=r['path'],lines=[a,z],sha256=r['sha256'],local_copy=str(f.relative_to(H)),supports=note)
R={}
def row(n,c1,c1note,c2,c2note,c4,evs,bound=None,limits=None,concrete=None):
 p=packets[n];primary=ev(n,p['file'],p['loop_line'],min(p['call_line']+6,len((B/p['repository'].replace('/','__')/p['file']).read_text(encoding='utf-8').splitlines())),'패킷 지정 호출과 제어 흐름')
 assert primary['sha256']==p['source_sha256']
 R[n]=dict(packet_id=p['packet_id'],target={k:p[k] for k in ['repository','commit','file','loop_line','call_line','column','callee','expression']},
 C1=dict(status=c1,source_observation=c1note),C2=dict(status=c2,source_observation=c2note),
 C4=dict(batch_preload_equivalence='not_established',source_observation=c4),target_call_bound=bound,
 concrete_implementation=concrete,evidence_files=[primary]+evs,limitations=(limits or [])+['소스 구조 근거이며 실제 SQL/호출 횟수 실행 검증이 아니다.'],
 review_type='source_only_followup',C3_reassessment=False,final_reference_label=None)

row(5,'uncertain','Echo v4.15.3 context.Render는 등록 Renderer에 템플릿을 실행시키고 HTML 응답을 쓴다. 앱의 concrete tplRenderer는 html/template.ExecuteTemplate에 값·번역기를 전달한다. 확인한 구현에 직접 DB 호출은 없지만 전체 템플릿 함수/배포 템플릿 경로까지 폐쇄하지 않아 보편적 C1=X로 확정하지 않음.',
 'not_applicable','지정 호출 자체의 SQL 인자는 확인되지 않으며 잘못된 UUID는 분기 선택에만 쓰인다.',
 '지정 Render 호출은 return 표현식이므로 해당 validation loop에서 최대 1회. 동일 요청에서 유효 UUID 순회가 길어져도 이 호출이 반복 DB 읽기 N회가 되는 구조는 없다.',
 [ev(5,'cmd/public.go',108,120,'앱 concrete renderer'),ev(5,'cmd/public.go',353,371,'즉시 반환'),ev(5,'cmd/init.go',934,948,'renderer 등록'),ev(5,'cmd/init.go',1079,1109,'템플릿 함수 구성'),ev(5,'static/public/templates/message.html',1,10,'기본 message 템플릿'),ev(5,'go.mod',25,30,'Echo 의존성 고정'),dep('echo-v4.15.3-context.go',473,489,'github.com/labstack/echo/v4 v4.15.3','등록 renderer 호출 및 HTML 출력')],1,
 ['반복 호출 부재 근거는 C1 미확정과 별개로 성립한다. 응답 출력은 순수 변환이 아니다.'],concrete='Echo *context → 앱 *tplRenderer → ExecuteTemplate')

row(6,'O','GORM v1.31.2 FirstOrCreate는 Limit(1).Find를 먼저 수행하고 결과가 없을 때 Create한다. 기본 Query callback은 DryRun이 아니면 ConnPool.QueryContext를 호출한다. 따라서 정상 live ORM 경로에 읽기-생성 구조가 있다.',
 'O','WHERE의 Path=v.RelativePath, Action=v.HttpMethod가 반복 항목에서 온다. Handle은 Attrs 값이며 조회 조건과 구분한다. 서로 다른 항목이 반드시 서로 다른 키라는 보장은 확인하지 않았다.',
 '동일 (Path,Action)이 뒤 항목에 재등장하면 앞의 Create가 뒤 Find 결과를 바꿀 수 있다. 목록 전체를 미리 읽는 변환은 이 상태 의존과 동시성/충돌 처리를 보존한다는 별도 증명이 필요하다.',
 [ev(6,'app/admin/service/sys_api.go',120,132,'조회 키와 기본 생성값'),ev(6,'go.mod',31,35,'GORM 버전'),dep('gorm-v1.31.2-finisher_api.go',358,387,'gorm.io/gorm v1.31.2','Find 후 조건부 Create'),dep('gorm-v1.31.2-query.go',14,27,'gorm.io/gorm v1.31.2','live QueryContext 실행')],limits=['DryRun/custom callback 교체까지 모든 ORM 구성을 폐쇄한 것은 아니다. C3 uncertain이나 호출자 목록 출처는 다시 판정하지 않았다.'],concrete='*gorm.DB.FirstOrCreate → Find → Query callback; missing row → Create')

for n in (9,36):
 row(n,'X','지정 호출은 config.Log() 자체이며 뒤의 .Error(...)가 아니다. 캐시된 *SentryLogger를 반환하거나 New로 logger/handler 객체를 만들어 저장한다. 확인한 NewSentryHandler는 설정과 빈 attrs/groups를 담은 객체를 반환하며 DB 읽기를 실행하지 않는다.',
  'not_applicable','config.Log()는 인자가 없고 heartbeat.UserID와 err는 뒤 .Error의 인자다. 이를 지정 Log 호출의 SQL 인자라고 세지 않는다.',
  '바깥 루프는 heartbeat 이벤트 채널을 소비하며 캐시 갱신·DB 조회/삭제가 함께 있지만 이 다른 호출의 효과를 지정 Log()에 귀속하지 않는다.',
  [ev(n,'config/sentry.go',25,58,'logger 캐시/생성 경로'),ev(n,'services/summary.go',56,75,'Log와 DB service 호출 분리'),ev(n,'go.mod',39,41,'slog-sentry 버전'),dep('slog-sentry-v2.11.0-handler.go',42,59,'github.com/samber/slog-sentry/v2 v2.11.0','핸들러 객체 초기화')],
  limits=['logger 전역 캐시 초기화가 있어 완전한 순수 함수로 부르지 않는다. 뒤 .Error의 외부 전송/handler 동작을 분석한 결과가 아니다.'],concrete='config.Log → cached logger or config.New → logger/handler construction')

for n in (11,51):
 is_scan=n==11
 row(n,'X',
  '함수 앞의 tx.QueryContext가 한 SELECT의 Rows를 만든다. 설치 Go1.27.1의 Scan은 현재 row column 값을 dest에 대입하며, 이 지정 dest는 *string이다. 정상 PostgreSQL은 pq v1.12.3이며 RowsColumnScanner 구현이 검색되지 않아 lastcols 변환 경로에 해당한다. 새 읽기 SQL 발행이 아니다.' if is_scan else
  '함수 앞의 tx.QueryContext가 한 SELECT의 Rows를 만든다. 설치 Go1.27.1 Next→nextLocked는 driver.Rows.Next로 결과를 진행한다. 고정 pq v1.12.3 rows.Next는 현재 쿼리의 프로토콜 결과를 수신/디코드한다. 네트워크 수신은 가능하지만 각 Next가 새 SELECT를 발행하는 구조는 아니다.',
  'not_applicable','SQL의 userID 인자는 루프 전 QueryContext에서 한 번 전달된다. Scan dest/Next 진행을 항목마다 달라지는 새 SQL 인자로 해석하지 않는다.',
  '하나의 결과 스트림을 Next/Scan 순서로 소비한다. 같은 Rows의 반복은 SQL N회 선조회 문제와 구분해야 하며, 다른 함수의 SQL이나 삭제 작업은 이 지정 호출에 귀속하지 않는다.',
  [ev(n,'store/db/postgres/user_delete.go',238,263,'query-before-loop 및 고정 SQL 인자'),ev(n,'store/db/postgres/postgres.go',5,39,'lib/pq postgres driver 연결'),ev(n,'go.mod',3,3,'앱 Go 최소 요구 버전 1.27.0'),ev(n,'go.mod',22,22,'pq 버전 고정'),dep('Go-VERSION.txt',1,2,'go1.27.1','설치 소스 버전'),dep('go1.27.1-sql.go',3040,3106,'go1.27.1','Next driver 위임'),dep('go1.27.1-sql.go',3394,3453,'go1.27.1','Scan의 결과 변환'),dep('go1.27.1-convert.go',247,288,'go1.27.1','string/bytes → *string 직접 대입'),dep('pq-v1.12.3-rows.go',81,140,'github.com/lib/pq v1.12.3','기존 PostgreSQL 결과 수신/디코드')],
  limits=['앱 go.mod는 Go1.27.0 요구이고 읽은 설치 소스는 Go1.27.1이다. 실제 배포 바이너리의 툴체인까지 확인한 것은 아니다.','pq RowsColumnScanner/NextRow/ScanColumn 검색 결과 없음. 다른 DB driver 또는 임의 wrapper까지 일반화하지 않는다.'],concrete='database/sql.Rows + github.com/lib/pq rows')

row(17,'uncertain','일반 업로드는 FileStream이 model.Object를 포함하며 GetName은 Object.Name getter로 연결된다. ObjWrapName도 Name을 반환한다. 그러나 FileStreamer/Obj 인터페이스의 모든 정상 producer를 이 후속 검토에서 폐쇄하지 않아 전체 C1은 uncertain.',
 'not_applicable','지정 줄 723의 수신자는 반복 file이 아니라 동일 stream이다. 줄720/721의 file.GetName과 구분한다.',
 '첫 일치 분기에 들어가면 Rename/Remove 오류는 return, 성공은 break이므로 줄723의 stream.GetName은 최대1회.',
 [ev(17,'drivers/139/driver.go',714,733,'정확한 호출 및 종료 분기'),ev(17,'internal/model/object.go',23,25,'wrapper getter'),ev(17,'internal/model/object.go',41,54,'Object getter'),ev(17,'internal/model/obj.go',42,58,'FileStreamer 인터페이스'),ev(17,'internal/stream/stream.go',20,31,'Obj 임베딩'),ev(17,'server/handles/fsup.go',78,94,'정상 업로드 concrete Object 연결')],1,
 ['외부/복사/아카이브 등 모든 stream 구현을 순수 getter로 일반화하지 않는다. 최대1회는 concrete 구현과 무관한 호출 지점의 제어 흐름 근거.'],concrete='HTTP upload FileStream{Obj:*model.Object}; other Obj producers not exhaustively closed')

row(27,'uncertain','fs.Get→fs.get은 가상 경로를 메모리 storage map에서 만들 수 있고, 실제 경로는 선택된 driver로 op.Get을 호출한다. op.Get은 optional Getter/GetRooter 또는 List(cache/driver)로 분기한다. 모든 bucket에 선택되는 concrete storage가 정해지지 않아 SQL 읽기 발생/부재를 확정할 수 없다.',
 'uncertain','b.Path가 반복 항목별 인자라는 것은 확인했으나, concrete driver의 SQL 및 그 인자가 닫히지 않았다.',
 '경로별 캐시와 virtual/root/direct Getter/List 분기가 달라진다. 메모리 저장소 선택 또는 원격 파일 조회를 곧바로 DB SQL 읽기라고 간주하지 않는다. 일괄화 의미 보존도 미입증.',
 [ev(27,'internal/fs/fs.go',45,53,'fs.Get wrapper'),ev(27,'internal/fs/get.go',14,38,'가상 파일 및 실제 storage 분기'),ev(27,'internal/op/path.go',15,29,'storage 선택'),ev(27,'internal/op/storage.go',388,436,'메모리 map 기반 virtual/balance 경로'),ev(27,'internal/op/fs.go',173,237,'driver 인터페이스 분기'),ev(27,'internal/op/fs.go',111,126,'List 캐시')],
 limits=['선택된 concrete driver의 읽기 경로가 필요하다. 기존 C3 결과나 설정 출처의 결론을 C1로 전이하지 않았다.'],concrete='fs.Get → op.Get → selected storage Getter/GetRooter/List (unresolved)')

for n in (28,74):
 row(n,'uncertain','선택된 MetaPersonal/MetaFamily 분기의 concrete 메서드는 원격 rename/delete 요청을 만든다. 직접 DB SELECT는 확인되지 않았지만 d.post 인증/갱신 등 모든 하위 부수 경로를 폐쇄하지 않았으므로 C1을 보편적으로 X로 단정하지 않음.',
  'uncertain','원격 변경 요청에는 일치한 file의 ID/경로가 쓰이지만 SQL 인자 경로는 확인되지 않았다.',
  '루프 밖 List 후 첫 일치 파일을 Rename한 뒤 Remove한다. 오류면 return, 성공이면 break. 지정 호출은 루프 진입당 최대1회이며, 새 호출을 항목 수에 비례한 반복 읽기로 셀 구조가 없다.',
  [ev(n,'drivers/139/driver.go',714,733,'첫 일치 후 종료'),ev(n,'drivers/139/driver.go',280,315,'personal Rename'),ev(n,'drivers/139/driver.go',345,378,'family Rename'),ev(n,'drivers/139/driver.go',454,498,'personal/family Remove')],1,
  ['원격 write 중심 동작이며 외부 서버 내부 DB 행위는 클라이언트 SQL 근거가 아니다. 한 호출 내부 부수 SQL 수까지 1로 제한한다는 뜻이 아니다.'],concrete='*Yun139.Rename or Remove → d.post remote mutation')

row(33,'X','현재 앱은 chi.NewRouter의 *Mux를 apiRouter로 넘긴다. Options→handle은 inline middleware를 조합하고 tree.InsertRoute로 handler를 저장한다. 인증/relay Handler는 HTTP 요청용 closure를 반환하며 등록 시 ServeHTTP를 호출하지 않는다.',
 'not_applicable','route.Pattern은 라우팅 트리의 키이며 SQL 인자가 아니다. 등록된 콜백이 나중에 요청을 처리할 때의 조회와 구분.',
 '등록은 routing state를 갱신하지만 callback 실행 시점이 아니다. 이 루프에서 h.Post/인증 service의 나중 DB 읽기를 반복 SQL로 귀속할 수 없다.',
 [ev(33,'main.go',291,316,'concrete Chi router 전달'),ev(33,'routes/api/heartbeat.go',37,57,'group 및 callback 등록'),ev(33,'middlewares/authenticate.go',108,112,'인증 handler는 closure 반환'),ev(33,'middlewares/custom/wakatime.go',49,53,'relay handler는 closure 반환'),ev(33,'go.mod',21,21,'Chi 고정 버전'),dep('chi-v5.3.2-mux.go',167,169,'github.com/go-chi/chi/v5 v5.3.2','Options dispatch'),dep('chi-v5.3.2-mux.go',242,273,'github.com/go-chi/chi/v5 v5.3.2','Group은 inline Mux'),dep('chi-v5.3.2-mux.go',422,442,'github.com/go-chi/chi/v5 v5.3.2','handler 구성과 InsertRoute'),dep('chi-v5.3.2-chain.go',10,48,'github.com/go-chi/chi/v5 v5.3.2','조합과 요청 시 ServeHTTP 분리'),dep('chi-v5.3.2-tree.go',148,184,'github.com/go-chi/chi/v5 v5.3.2','트리 노드에 endpoint 저장')],
 limits=['공개 chi.Router 인터페이스의 임의 외부 구현에는 일반화하지 않음. C3 uncertain은 변경하지 않음.'],concrete='*chi.Mux.Options → handle → InsertRoute')

row(46,'X','email.New는 Emailer/map/auth/TLS 값을 생성하고 고정 smtppool v2.1.2 New를 부른다. pool.New는 옵션 검증과 channel/pool 할당 및 선택적 idle sweeper 시작만 한다. SQL 읽기 호출은 없으며 메일 전송 Send/newConn과 구분된다.',
 'not_applicable','반복 s의 설정 값은 SMTP 초기화 입력이며 SQL 인자가 아니다.',
 '생성자이며 map/channel/goroutine 상태를 생성하므로 순수 변환이라고 부르지 않는다. SQL 읽기 일괄 선조회 대상이라는 근거는 없다.',
 [ev(46,'cmd/init.go',675,698,'반복 설정과 지정 singleton constructor'),ev(46,'internal/messenger/email/email.go',64,123,'concrete email.New'),ev(46,'go.mod',27,27,'smtppool 버전'),dep('smtppool-v2.1.2-pool.go',110,131,'github.com/knadh/smtppool/v2 v2.1.2','pool 생성'),dep('smtppool-v2.1.2-pool.go',134,169,'github.com/knadh/smtppool/v2 v2.1.2','실제 Send는 별도 메서드')],concrete='email.New → smtppool.New')

row(55,'O','SummaryService.GetLatestBySingleUser는 repository.GetLastBySingleUser를 호출한다. 실제 SummaryRepository는 GORM Model(Summary).Select(max(to_time)).Where(user_id=?,userId).Scan을 실행한다.',
 'O','SQL user_id는 수신 heartbeat.UserID에서 온다. 이벤트가 같은 사용자를 반복할 수 있으므로 모든 이벤트에서 인자가 서로 다르다고 주장하지 않는다.',
 '끝이 정해진 배열이 아니라 sub.Receiver 채널이다. heartbeatCache miss/더 이른 시간 조건에서만 조회하고, 반환 시각에 따라 같은 사용자 summaries를 DeleteByUserAfter한 뒤 캐시 시간을 갱신한다. 뒤 이벤트의 분기·조회 상태가 앞 처리에 의존하므로 모든 이벤트의 선조회 의미 보존은 입증되지 않는다.',
 [ev(55,'services/summary.go',36,75,'채널·조건·삭제·캐시 갱신'),ev(55,'services/summary.go',279,295,'repository 위임'),ev(55,'repositories/summary.go',165,179,'concrete max(to_time) 읽기'),ev(55,'repositories/summary.go',201,208,'후속 삭제'),ev(55,'main.go',177,197,'concrete repository 주입'),ev(55,'services/heartbeat.go',358,365,'이벤트 producer'),ev(55,'go.mod',51,51,'GORM 버전'),dep('gorm-v1.31.2-query.go',14,27,'gorm.io/gorm v1.31.2','live query callback')],
 limits=['실제 발생 횟수·cache hit 비율·실행 순서·인자 distinct 수는 실행하지 않았다. 채널을 유한 배치로 치환하지 않았다.'],concrete='SummaryService → *SummaryRepository → GORM query')

row(67,'X','concrete responseOk는 HTTP 200 헤더, fmt.Sprintf, stdout 출력과 ResponseWriter 본문 쓰기다. DB 조회 코드는 없다. 호출의 format은 %s이고 keyAuth는 challenge map 문자열 값이다.',
 'not_applicable','반복 keyAuth는 응답 본문 값이며 SQL 인자가 아니다.',
 '일치 분기 responseOk 직후 return하므로 해당 루프의 지정 호출 최대1회. HTTP 출력 부작용이 있어 순수 변환은 아니다.',
 [ev(67,'service/proxy.go',183,193,'즉시 return'),ev(67,'service/util.go',45,54,'concrete 응답 함수')],1,
 ['임의 외부 ResponseWriter 구현의 부수효과를 전부 일반화하지 않는다. 정상 HTTP 응답 쓰기 범위의 구조 근거이며 1회 호출 상한은 구현과 무관하다.'],concrete='service.responseOk → HTTP status/body output')

assert set(R)==set(ids)
out=dict(created_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review_type='source_only_followup',purpose='동결 C3 패킷의 다른 기준에 대한 관리자용 구조 근거. 추가 표본/실행 검증/사람 전문가 판정 아님.',model_identity='unknown',original_labels_read=False,final_reference_label=None,C3_results_modified=False,
 definitions=dict(C1='지정 호출이 새 DB 읽기 SQL을 실행하는 소스 구조. O는 live 정상 경로의 구조적 확인이며 실행 관측 아님.',C2='새 SQL 인자의 반복 항목 의존. 새 SQL이 없으면 not_applicable.',C4='일괄 선조회 의미 보존의 구조적 방해 요인만 기술; 최종 기준 합성 안함.',target_call_bound='한 번의 해당 루프 진입에서 지정 호출 지점의 최대 실행 횟수. 목록 길이 또는 호출 내부 모든 I/O 횟수 상한이 아님.'),
 dependency_limitations=['캐시 경로 버전은 pinned go.mod 요구와 대조했으며 각 인용 파일 SHA256을 보존했다. 모듈 전체를 go.sum과 재검증하는 명령은 실행하지 않았다.','Go 표준 라이브러리는 실제 설치 go1.27.1 소스이다. usememos go.mod 요구는1.27.0이며 배포 바이너리 toolchain을 확인한 것은 아니다.'],
 incidents=['WSL rg 미설치로 읽기 전용 grep -rnE(테스트/mock 제외) 사용.','smtppool 소스 읽기의 자동 승인 검토가 시간 초과되었고 허용된 동일 요청 1회 재시도로 성공.','의존성/운영 소스의 예제 주석 및 go.mod의 테스트/mock 의존성 이름이 부수 노출됨. 테스트 본문/결과나 원 라벨을 읽거나 실행하지 않음.','잘못 추정한 템플릿 경로 2건 git show 실패 후 기본 message 경로 확인; 실패는 C1 음성 근거로 쓰지 않음.'],
 evidence_logs=[str((B/'sources.jsonl').relative_to(H)),str((B/'external_sources.jsonl').relative_to(H)),str((B/'searches.jsonl').relative_to(H))],records=[R[n] for n in ids])
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
check=json.loads(OUT.read_text(encoding='utf-8'));assert len(check['records'])==14
count=0
for r in check['records']:
 assert r['final_reference_label'] is None and not r['C3_reassessment']
 for e in r['evidence_files']:
  raw=(H/e['local_copy']).read_bytes();assert hashlib.sha256(raw).hexdigest()==e['sha256'];assert e['lines'][1]<=len(raw.decode('utf-8').splitlines());count+=1
print(json.dumps(dict(output=str(OUT),records=14,evidence_refs_validated=count,original_label_access=False,runtime_execution=False),ensure_ascii=False))
