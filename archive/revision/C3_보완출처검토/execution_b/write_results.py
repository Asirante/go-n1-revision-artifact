import pathlib,json,hashlib,datetime
B=pathlib.Path(__file__).resolve().parent
I=json.loads((B/'source_index.json').read_text(encoding='utf-8'))
P={int(p['packet_id'][3:]):p for p in I}
R={}
def make(n,c3,kind,bound,source,entries,checks,ev,lim='',call_bound=None,c1=None):
    p=P[n]; q=json.loads((B.parent/'packets'/f"{p['packet_id']}.json").read_text(encoding='utf-8-sig'))
    evidence=[]
    for f,a,z,claim in [(p['file'],max(1,p['loop_line']-3),p['call_line']+5,'패킷 지정 반복문 및 지정 호출')]+ev:
        local=B/'sources'/p['repository'].replace('/','__')/f
        raw=local.read_bytes(); lines=raw.decode('utf-8').splitlines(); assert 1<=a<=z<=len(lines)
        evidence.append(dict(repository=p['repository'],commit=p['commit'],path=f,lines=[a,z],sha256=hashlib.sha256(raw).hexdigest(),local_copy=str(local.relative_to(B)),supports=claim))
    R[n]=dict(packet_id=p['packet_id'],C3=c3,exclusion_kind=kind,proven_bound=bound,
        bound_scope='고정 커밋의 확인된 정상 앱 경로에서 해당 반복문 1회 진입의 목록 길이. 다른 커밋·외부 라이브러리 호출·직접 소스 변조로 일반화하지 않음.',
        variable_source=source,operating_entrypoints=entries,checked_alternative_paths=checks,evidence_files=evidence,
        assumptions=['정상 운영 코드와 패킷의 고정 커밋만 사용; 테스트/mock은 출처·상한 근거에서 제외.','C3는 반복 목록 출처/길이에 적용하고, 지정 호출의 return/break 상한은 target_call_bound에 별도 기록.'],
        target_call_bound=call_bound,C1_structural_observation=c1,
        limitations=['구조 분석만 수행했으며 앱·DB·테스트를 실행하지 않음. 실제 SQL 횟수나 최종 라벨은 판정하지 않음.']+([lim] if lim else []),
        target=dict(file=p['file'],loop_line=p['loop_line'],call_line=p['call_line'],callee=p['callee'],expression=q.get('expression'),column=q.get('column')),
        search_evidence=['searches.jsonl','continuation_searches.jsonl'],review_type='source_only',final_reference_label=None,model_identity='unknown',review_session='continuation_session.json')

make(2,'X','closed_fixed_list',22,
 'init에서 RankAllPrivileges의 22개 리터럴을 고정 level mapping으로 투영한 DefaultPrivilegeOptions[level2].Privileges.',
 ['Mentor.initDefaultRankPrivileges → DefaultPrivilegeOptions.Choose(PrivilegeLevel2)'],
 ['RankAllPrivileges/DefaultPrivilegeOptions 전체 운영 참조 검색. init만 기본 목록을 생성한다.','GetPrivilegesConfig의 로컬 append와 UpdatePrivilegesConfig의 CustomPrivileges는 기본 level2 목록 길이를 바꾸지 않는다.'],
 [('internal/schema/siteinfo_schema.go',508,595,'Choose 및 고정 기본 목록 생성'),('internal/base/constant/privilege.go',67,90,'22개 닫힌 권한 목록'),('internal/service/siteinfo/siteinfo_service.go',565,645,'런타임 사용자 설정 경로와 기본 목록을 구분')],
 '22는 B<20 제외가 아니다. 수치 크기와 무관한 코드상 닫힌 고정 출처로 제외한다.')
make(5,'O',None,None,'요청 바인딩으로 채우는 optinReq.ListUUIDs []string; 개수 검증 없음.',
 ['GET/POST /subscription/optin/:subUUID → App.OptinPage → c.Bind(&req)'],
 ['요청 l 필드 정의와 Bind부터 검증 루프까지 확인.','잘못된 UUID의 Render는 즉시 return하므로 지정 호출 최대 1회이나, 유효 UUID들을 순회하는 목록 길이는 제한하지 않는다.'],
 [('cmd/public.go',73,77,'요청 배열 출처'),('cmd/public.go',353,371,'바인딩 및 호출 뒤 즉시 return')],call_bound=1)
for n in (8,14):
 make(n,'X','closed_fixed_list',36,'패키지 migrations 리터럴 36개; DB 버전은 시작 위치를 선택하고 ExpectedVersion은 고정 목록 길이.',
  ['CLI migrations.Migrate → GetCurrentDBVersion → ExpectedVersion → 고정 migration 목록 순회'],
  ['migrations, GetMigrations, minDBVersion 참조 전체 검색; 운영 append/재할당 없음.','upgradeToSpecificVersion은 동일 목록의 인덱스를 선택한다.','최신 버전 이상이면 0회; 비정상 음수 버전으로 목록을 늘릴 수 없고 인덱싱 실패 가능하므로 정상 입력 상한과 구분.'],
  [('internal/migrations/migrations.go',31,31,'minDBVersion=0'),('internal/migrations/migrations.go',76,143,'36개 리터럴 및 기대 버전 계산'),('internal/migrations/migrations.go',161,196,'업그레이드 위치 선택과 단조 증가')],
  '36은 작은 상한 제외가 아닌 닫힌 고정 목록 제외이다. C3-014의 오류 로그 후에는 계속 진행하므로 return 기반 1회 상한을 적용하지 않는다.')
make(11,'O',None,None,'PostgreSQL user_setting에서 user_id로 조회한 모든 DB 행. SELECT에는 LIMIT/키 allowlist가 없다.',
 ['DB.DeleteUser → collectDeleteUserTargets → listDeleteUserSettingKeys → rows.Next/Scan'],
 ['store.UpsertUserSetting → convertUserSettingToRaw는 6개 지원 키 외 입력을 거절한다. 이 경로와 driver.UpsertUserSetting 및 전체 user_setting SQL 참조를 확인.','LATEST 스키마는 key TEXT와 UNIQUE(user_id,key)만 제공한다. 기존 DB 전체가 현재 converter의 6개 키로만 구성된다는 전제는 삭제 경로에서 검증/강제하지 않는다.','enum 개수 또는 UNIQUE만으로 전체 저장 행의 상한을 만들지 않았다.'],
 [('store/db/postgres/user_delete.go',74,102,'정상 삭제 호출 연결'),('store/db/postgres/user_delete.go',238,263,'무제한 DB 키 조회'),('store/db/postgres/user_setting.go',13,25,'실제 upsert 키 저장'),('store/user_setting.go',44,62,'정상 Store writer'),('store/user_setting.go',679,731,'현재 writer의 6개 키 allowlist'),('store/migration/postgres/LATEST.sql',25,31,'TEXT 및 UNIQUE 스키마')],
 '현재 converter만으로 빈 DB를 유지하는 추가 전제 아래에는 사용자당 6개 키라는 조건부 상한이 가능하다. 기존 데이터까지 포함한 정상 삭제 입력의 강제 상한으로 입증하지 않아 proven_bound는 null; 알려진 DB 출처 기본 규칙 O 적용.',
 c1='rows.Scan은 루프 밖 QueryContext로 얻은 결과 행을 읽는 호출이다. 지정 Scan마다 새 DB 읽기 SQL을 실행한다고 입증한 것은 아니다.')
for n in (17,74):
 make(n,'O',None,None,'MetaPersonal/MetaFamily 업로드 충돌 처리에서 d.List로 얻은 원격 디렉터리 목록.',
  ['Yun139 업로드 충돌 처리 → List(dstDir) → getFiles/familyGetFiles → files 반복'],
  ['List의 타입별 dispatch를 확인. familyGetFiles는 API 페이지를 누적하고 결과가 끝날 때까지 진행한다.','일치 분기에서 Rename/Remove의 오류는 return, 성공은 break. 따라서 지정 줄 723의 stream.GetName 또는 Rename은 1회 이하. 줄 720의 다른 GetName 호출과 구분한다.'],
  [('drivers/139/driver.go',107,122,'원격 목록 생성 dispatch'),('drivers/139/driver.go',709,733,'가변 목록과 지정 호출의 별도 1회 상한'),('drivers/139/util.go',405,455,'원격 페이지 누적')],
  '호출 1회 상한은 전체 반복 길이/출처의 상한이 아니다. 외부 서비스의 문서화되지 않은 파일 수 제한은 가정하지 않음.',call_bound=1)
make(20,'X','closed_fixed_callsite_arguments',2,'비공개 handleClient의 checks variadic; 앱 인증 미들웨어가 0개, 1개, 2개 함수 리터럴 인자를 전달.',
 ['adminHandlers(2), RequireClient(0), RequireElevatedClient(1), RequireApplicationOrClient(0) → handleClient'],
 ['운영 handleClient 전체 참조 검색; 외부 입력 슬라이스를 확장 전달하는 경로 없음.','check 결과의 조기 return은 이미 2개 이하인 목록의 실행 횟수만 줄인다.'],
 [('auth/authentication.go',63,100,'모든 확인된 정상 호출처의 고정 인자'),('auth/authentication.go',186,226,'variadic을 그대로 닫아 반복하는 closure')],call_bound=2)
for n in (23,38):
 make(n,'O',None,1000,'DB file_record 페이지; pageSize=1000이며 페이지를 계속 바꾸어 전체 DB 결과를 처리.',
  ['예약 정리 작업 → FileRecordService.CleanOrphanUploadFiles → fileRecordRepo.GetFileRecordPage'],
  ['GetFileRecordPage는 DB 세션을 pager.Help에 전달.','48시간/브랜딩/아바타/기존 revision 분기는 호출 가능 항목을 거르지만 개수 상한을 만들지 않는다.','ObjectID가 0인지에 따라 두 revision 조회 분기를 구분했고 외부 page 루프는 page++로 계속된다.'],
  [('internal/service/file_record/file_record_service.go',94,158,'페이지 루프 및 각 지정 조회 분기'),('internal/repo/file_record/file_record_repo.go',55,65,'DB 페이지 생성'),('internal/base/pager/pager.go',30,39,'Limit(pageSize,startNum)으로 DB 페이지 제한'),('internal/base/pager/pagination.go',56,64,'양수 pageSize=1000 보존')],
  '한 내부 페이지 반복의 상한은 1000이며 B<20이 아니다. 바깥 페이지 순회 전체 호출 수의 상한으로 일반화하지 않음.')
make(26,'O',None,None,'요청의 ReferenceRelations를 복사·중복 제거해 만든 endpointIDs; CommentContextMemoID가 추가될 수 있다.',
 ['SetMemoRelations/CreateMemo/UpdateMemo → prepareMemoRelations → apply/createMemoWithMutation → Store.ApplyMemoMutation → SQLite endpoint 검증'],
 ['prepareMemoRelations는 타입·존재·읽기 권한·중복을 검사하고 개수 제한 없이 append한다.','Store.ApplyMemoMutation의 REFERENCE/자기 참조/중복 검증도 개수를 제한하지 않는다.','spaceID 존재 및 actor.Admin 분기는 지정 membership 조회의 도달 여부만 바꾼다.'],
 [('server/api/v1/memo_relation_service.go',16,100,'요청 출처와 준비 검증'),('server/api/v1/memo_attachment_service.go',156,188,'생성 mutation 연결'),('server/api/v1/memo_attachment_service.go',223,250,'갱신 mutation 연결'),('store/memo_attachment.go',144,165,'store 검증의 개수 제한 부재'),('store/db/sqlite/memo_relation_policy.go',20,98,'endpoint 목록 생성 및 반복')])
make(29,'X','closed_fixed_registration',1,'router 구성에서 새 UserChangeNotifier에 InitializeForUserID를 정확히 1회 등록한 callback 목록.',
 ['router 구성 → OnUserAdded(pluginManager.InitializeForUserID) → user 생성 fireUserAdded'],
 ['OnUserAdded/userAddedCallbacks 전체 운영 참조 검색; router의 한 등록문 외 writer는 등록 메서드뿐.','OIDC에도 같은 notifier를 전달하지만 추가 callback을 등록하지 않는다.','공개 OnUserAdded API를 외부 프로그램에서 반복 호출하는 라이브러리 사용은 현재 앱 상한 범위 밖.'],
 [('api/user.go',25,57,'등록 및 실행 배열'),('router/router.go',106,129,'새 인스턴스 및 유일한 정상 등록')],call_bound=1)
make(32,'X','closed_fixed_list',1,'seedForLanguage가 언어에 따라 반환하는 두 리터럴 모두 Categories 길이 1.',
 ['migrate_init → seedForLanguage → seed.Categories'],
 ['영문 분기와 기본 중국어 분기 모두 확인.','설정 Language는 내용 선택만 바꾸고 Categories 개수를 입력받지 않는다.','DB에 이미 존재하는 category 수는 목록 생성과 무관.'],
 [('migrations/000001_migration_script_init.go',50,55,'함수 내부 seed 생성'),('migrations/000001_migration_script_init.go',169,217,'언어별 닫힌 singleton 목록')],call_bound=1)
for n in (35,65):
 f=P[n]['file'];make(n,'X','closed_fixed_list',1,'함수 지역 builders []SQLBuilder 리터럴 1개. DB dialect 선택은 원소 수를 바꾸지 않는다.',
  ['oauthAttach' if n==35 else 'oauthInvites'],
  ['builders 선언부터 반복까지 append·외부 전달·대입으로 개수를 늘리는 경로 없음.','SQL 생성 ToSQL과 뒤의 tx.ExecContext는 별개 지정 호출이다.'],
  [(f,20,44,'지역 singleton builder와 실행 순서')],call_bound=1)
for n in (41,59,62):
 make(n,'uncertain','unresolved_plugin_producer',None,'GetUserPluginConfig가 선택한 plugin.UserConfig.UserConfigFields() 결과.',
  ['UserPluginController.GetUserPluginConfig → plugin.CallUserConfig → fn.UserConfigFields → GetUserPluginConfigResp.SetConfigFields'],
  ['UserConfigFields 전체 운영 검색 결과 인터페이스와 호출 연결은 확인되지만 concrete 구현/목록 생성은 저장소 안에서 확인되지 않음.','사용자 저장 configValue는 생성 후 Value만 덮어쓰므로 곧바로 fields 길이 출처로 취급하지 않는다.','Translator.Translate는 사용자 지정 Fn을 호출할 수 있어 모든 구현을 순수 번역이라고 단정하지 않는다.'],
  [('internal/controller/user_plugin_controller.go',80,113,'플러그인 목록 producer와 저장 값의 후속 적용'),('plugin/user_config.go',22,37,'목록 생성 인터페이스'),('plugin/plugin.go',231,254,'Translator의 함수 위임')],
  '실제 등록 플러그인의 고정/가변 field 생성 구현이 필요하다. 설정이라는 이름만으로 닫힌 목록 또는 B<20을 가정하지 않음.')
make(44,'X','enforced_small_bound',1,'UserRegisterByEmail의 errFields; 이메일 중복 또는 이름 오류 분기에서 한 원소를 append하고 즉시 반환.',
 ['UserController.UserRegisterByEmail → UserService.UserRegisterByEmail → errFields 번역'],
 ['생성 함수 전체 반환 경로 확인: 두 append는 서로 배타적이며 각자 return; 다른 실패/성공은 errFields nil.','사용자 요청의 필드 수나 일반 validator 오류 목록을 이 루프의 errFields로 혼동하지 않음.'],
 [('internal/service/content/user_service.go',491,574,'유일한 producer의 모든 반환 경로'),('internal/controller/user_controller.go',297,306,'producer 반환값 직접 소비')],call_bound=1)
make(47,'X','enforced_small_bound',1,'현재 앱의 Editor 필터는 HTTP query.Get(editor) 또는 editor badge의 단일 문자열로 생성된다.',
 ['ParseSummaryFilters → Filters.With(Editor,q) → SummaryService.Aliased → WithAliases','badge 필터 → NewFiltersWith(Editor,filterKey) → 동일 summary 경로'],
 ['운영 Filters 리터럴/With/WithMultiple/NewFiltersWith/NewFilterWithMultiple 및 Editor 대입 참조를 전체 검색.','공개 WithMultiple은 임의 길이를 받을 수 있으나 정상 앱의 Editor 생성에서는 singleton helper만 사용.','WithProjectLabels는 Project만 늘린다. WithAliases의 결과 Editor는 커질 수 있지만 hasResolvedAliases guard가 재확장을 막고 range는 확장 전 목록을 순회한다.'],
 [('helpers/summary.go',48,77,'query.Get 한 문자열만 전달'),('routes/utils/badge_utils.go',53,79,'badge singleton 생성'),('models/filters.go',48,79,'singleton helper와 append'),('services/summary.go',101,112,'정상 alias 처리 연결'),('models/filters.go',228,235,'재진입 확장 방지'),('models/filters.go',264,271,'입력 Editor와 출력 확장 분리'),('models/filters.go',311,322,'guard 설정 및 Project-only 확장')],
 '공개 모델 API에 임의 Editor 배열을 넣는 외부 사용에는 이 상한을 적용하지 않는다. 기존 테스트 fixture 노출은 exposure_log.json에 보존되어 있으며 이 근거에서 제외.',call_bound=1)
make(50,'O',None,None,'Delete에 전달된 URI 목록을 navigator 객체별로 묶은 fileNavGroup map.',
 ['DBFS.Delete(path []*fs.URI) → getNavigator/getFileByPath → fileNavGroup → deleteFiles → n.Walk'],
 ['단순 file 수가 아니라 map의 navigator 그룹 수가 목표 루프 길이임을 확인.','navigatorId는 파일시스템 enum만이 아니라 URI ID도 포함한다. 따라서 파일시스템 enum 4개를 그룹 상한으로 쓰지 않음.','삭제 capability가 my/trash에 한정되는 것, my의 사용자 ID 검증, trash의 To 경로를 함께 확인했다. 전체 URI ID를 두 canonical 값으로 제한하는 강제 조건을 확인하지 못함.','Walk의 limit/depth MaxInt는 바깥 map 길이 상한과 별개.'],
 [('pkg/filemanager/fs/dbfs/manage.go',330,399,'실제 map 생성 및 삭제 전달'),('pkg/filemanager/fs/dbfs/dbfs.go',718,785,'navigator cache 및 ID 포함 key'),('pkg/filemanager/fs/dbfs/navigator.go',110,149,'파일시스템별 capability'),('pkg/filemanager/fs/dbfs/my_navigator.go',74,87,'my ID 검증'),('pkg/filemanager/fs/dbfs/trash_navigator.go',72,97,'trash 경로 처리'),('pkg/filemanager/fs/uri.go',132,141,'URI ID 출처')],
 '요청·경로 기반 그룹 출처에 대한 수치 상한 미입증. 파일시스템 종류 수나 내부 Walk 대상 파일 수를 바깥 루프 상한으로 대체하지 않았다.')
make(53,'X','closed_fixed_callsite_arguments',3,'manager.Update의 opts는 정상 앱 호출처에서 0,1,3개의 명시적 옵션.',
 ['thumbnail, archive, extract, remote download, upload workflow, WebDAV, explorer → manager.Update'],
 ['전체 운영 .Update 호출을 검색해 ORM 및 다른 객체 호출과 구분; manager 호출처를 다시 제한 검색.','최대 3개는 upload/extract의 WithNode, WithStatelessUserID, WithNoEntityType이며 가변 슬라이스 확장 전달 없음.','변하는 옵션 값이나 바깥 파일 작업 수는 이 옵션 루프 길이를 바꾸지 않는다.'],
 [('pkg/filemanager/workflows/upload.go',151,165,'3개 옵션 호출'),('pkg/filemanager/workflows/extract.go',790,805,'다른 3개 옵션 호출'),('pkg/filemanager/fs/fs.go',432,434,'OptionFunc 적용 wrapper')],
 '공개 variadic API의 외부 라이브러리 사용에는 3개 상한이 없다. 여기서는 고정 커밋 앱의 확인된 호출 그래프에만 적용.',call_bound=3)
make(56,'O',None,None,'admin ArticleList의 DB 페이지 결과 articles; 요청 limit이 페이지 크기에 사용됨.',
 ['ArticleList → ArticleService.FindPageByCnd(NewPagedSqlCnd) → articleBuildArticles'],
 ['GetPaging은 limit 누락/비양수에 20을 쓰며 양수 입력을 작은 수로 clamp하지 않는다.','20은 기본값이고 B<20이 아니다.','TagCache.GetList의 내부 tag 목록이 아니라 바깥 articles 길이가 대상 루프 출처임을 구분.'],
 [('internal/handlers/admin/article_handlers.go',67,94,'DB 조회에서 helper로 전달'),('internal/pkg/params/query_filters.go',33,37,'paging 전달'),('internal/pkg/params/params.go',219,228,'요청 limit 및 기본값 20')])
make(68,'X','closed_fixed_callsite_arguments',9,'queue.New opts는 dependency의 여섯 생성 경로에 명시된 7/8/9개 옵션.',
 ['dependency.ThumbQueue/MediaMetaQueue/IoIntenseQueue/RemoteDownloadQueue/EntityRecycleQueue/SlaveQueue → queue.New'],
 ['전체 queue.New 운영 참조 검색: 여섯 생성 경로. WithResumeTaskType의 내부 타입 수를 Option 개수와 구분.','런타임 queue setting은 옵션의 값만 바꾸며 인자 목록의 개수는 바꾸지 않는다.','reload는 새 생성 호출 횟수만 바꾸고 한 opts 반복문의 길이를 바꾸지 않는다.'],
 [('application/dependency/dependency.go',611,619,'7개 옵션'),('application/dependency/dependency.go',639,655,'8개 옵션'),('application/dependency/dependency.go',675,685,'9개 옵션'),('application/dependency/dependency.go',705,715,'9개 옵션'),('application/dependency/dependency.go',735,773,'9개 및 7개 옵션'),('pkg/queue/options.go',9,19,'옵션 함수 위임')],
 '큐에 등록된 task/worker 수와 무관한 생성 옵션 목록. 외부 라이브러리의 임의 variadic 호출은 상한 범위 밖.',call_bound=9,
 c1='확인된 정상 옵션 구현은 options 필드에 값을 대입한다. 해당 apply 호출에서 DB 읽기를 실행하는 근거가 없으며 실제 실행 검증은 하지 않음.')
make(71,'X','closed_fixed_list',2,'VoteService.getActivities가 question/answer의 두 action 또는 comment의 한 action 리터럴에서 생성한 Activities.',
 ['VoteUp/VoteDown → createVoteOperationInfo → getActivities → VoteRepo.Vote/CancelVote → getExistActivity'],
 ['VoteOperationInfo 생성/Activities 대입 및 voteRepo 호출 참조 전체 검색; 같은 이름의 AnswerActivityRepo는 다른 타입/경로로 구분.','설정 DB 값은 각 action의 Rank/ActivityType을 채울 뿐 목록 길이를 늘리지 않음; 실패는 continue로 원소 수를 줄인다.','DB 기존 activity 수와 지정 op.Activities 길이를 구분.'],
 [('internal/service/content/vote_service.go',108,120,'vote up 전달'),('internal/service/content/vote_service.go',163,175,'vote down/cancel 전달'),('internal/service/content/vote_service.go',249,304,'고정 action으로부터 최대 2개 생성'),('internal/repo/activity/vote_repo.go',131,140,'CancelVote 연결'),('internal/repo/activity/vote_repo.go',210,214,'Vote precheck 연결')],call_bound=2)

assert set(R)==set(P)
for n,r in R.items():
    assert r['review_type']=='source_only' and r['final_reference_label'] is None
    if r['exclusion_kind']=='enforced_small_bound': assert r['proven_bound']<20
    (B/'results'/f"C3-{n:03}.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
session=json.loads((B/'continuation_session.json').read_text(encoding='utf-8'))
new_exposures=[
 dict(scope='Pinned production store/db/postgres/user_delete.go:60-61 contains a DeleteUserFailpoint check, seen while reading normal DeleteUser entrypoint.',response='No test body/results read or failpoint executed; not used as cardinality evidence.'),
 dict(scope='Production SQL reference search included one SQLite demo seed INSERT from store/seed/sqlite/01__dump.sql. No seed executed.',response='Not used as PostgreSQL row bound evidence; no test results or old study labels accessed.')]
for e in new_exposures:
    if e not in session['new_exposures']: session['new_exposures'].append(e)
session['completed_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
session['result_count']=len(R)
(B/'continuation_session.json').write_text(json.dumps(session,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Wrote and schema-checked',len(R),'source-only results; final_reference_label=null throughout.')
