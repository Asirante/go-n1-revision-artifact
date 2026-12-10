"""Assemble documentary findings from retained source metadata; no application run."""
import pathlib,json,datetime,hashlib
O=pathlib.Path(__file__).resolve().parent
M=json.loads((O/'source_manifest.json').read_text(encoding='utf-8'))
def evidence(local,ranges,note):
 e=next(x for x in M['entries'] if x.get('local_file')==local)
 assert hashlib.sha256((O/local).read_bytes()).hexdigest()==e['sha256']
 assert all(1<=a<=b<=e['lines'] for a,b in ranges)
 return {**e,'line_ranges':ranges,'observation':note}
docs=[
 {'title':'고정 앱 README','url':'https://github.com/apache/answer/blob/6744295fa888e0621fc9f9a8ace04f1a4daf8554/README.md','scope':'고정 커밋; Docker2.0.3, plugins 문서·카탈로그 링크; Go>=1.25'},
 {'title':'공식 플러그인 사용','url':'https://answer.apache.org/docs/plugins/','last_updated_display':'2025-03-27','scope':'현재 웹 문서; --with 버전 지정·로컬 경로·ANSWER_MODULE·재컴파일·관리자 활성화 지원. 예제 툴체인은 고정 앱 go.mod보다 오래됨'},
 {'title':'공식 플러그인 목록','url':'https://answer.apache.org/plugins/','scope':'현재 웹 목록; vector-search-memory 및 여섯 다른 벡터 저장소를 확인'},
 {'title':'공식 플러그인 GitHub','url':'https://github.com/apache/answer-plugins','scope':'현재 main 0ba77650e7ed0601477359ae886c2424e913200e (2026-12-07)와 앱 시점 이전 main 27f129f9ef49d2e49b0fae20292ab36963cd016a (2026-07-23)를 별도 보존'},
 {'title':'공식 업그레이드','url':'https://answer.apache.org/docs/upgrade/','last_updated_display':'2025-01-07','scope':'기존 DB·설정 백업 후 upgrade; -f/--from 강제 시작 버전 지원. 최신 초기 DB를 과거 상태로 복원한다는 보장은 없음'},
 {'title':'공식 설치','url':'https://answer.apache.org/docs/installation/','last_updated_display':'2026-12-08','scope':'현재 문서; SQLite/MySQL/PostgreSQL, init/install 후 DB·사이트 초기 설정. 고정 앱 뒤 수정된 문서임'},
 {'title':'공식 설정 파일','url':'https://answer.apache.org/docs/configfile/','last_updated_display':'2024-07-01','scope':'DB/cache 설정 경로 안내; 캐시 제거를 연구 입력 생성 규칙으로 승인하는 문서가 아님'},
 {'title':'공식 DB 스키마 설명','url':'https://answer.apache.org/docs/database/','scope':'version 테이블의 업그레이드 버전 기록 설명; 역사적 전체 fixture 제공으로 해석하지 않음'}]
cases=[
 {'packet_id':'RV-084','priority':1,'target':'internal/schema/plugin_user_schema.go:66 field.UIOptions.Label.Translate(ctx)',
  'prior_blocker':'기존 실행은 MakeTranslator fallback과 합성 필드 목록을 확인했지만 실제 UserConfig 공급자와 사용자별 확장 Fn의 폐쇄성을 입증하지 못했다.',
  'findings':['공식 구현은 실제 존재한다. notification-slack/dingtalk/lark/wecom 및 user-center-slack/wecom에 UserConfigFields 메서드가 있다. 이 중 notification-slack은 앱 고정 시점 이전 커밋까지 직접 확인했다.','고정 앱 UserPluginController.GetUserPluginConfig96 -> fn.UserConfigFields() -> SetConfigFields -> 지정66의 정상 전파를 연결할 수 있다. 이후100의 저장 사용자 설정 조회는 지정 Translator 호출의 하위 DB 읽기와 구분해야 한다.','구체 *Notification의 UserConfigFields는 webhook1+switch7 및 선택 tip1의 닫힌 8/9개 필드다. switch label은 MakeTranslator, 나머지 label은 zero Translator다. 임의 사용자 Fn이 이 구체 공급자에서 생성되는 근거는 없다.','플러그인 init은 실제 *Notification을 등록한다. 필드 조회와 알림 전송 Notify는 별도 경로이므로 필드 조회 확인을 위해 Slack 메시지를 보낼 필요는 없다.'],
  'prior_claim_assessment':'코어 기본 사본에서 producer 미확인이라는 제한은 유효하다. UserConfig 구현 자체가 생태계에 없다는 결론은 공식 소스로 반박된다. 기존 helper 실행을 정상 producer 실행으로 소급 변경하지 않는다.',
  'next_action':'별도 승인된 후속 계획에서 공식 notification-slack의 앱 시점 버전과 고정 core를 함께 고정하고, 정상 등록·활성 상태 및 실제 UserConfigFields 반환값으로 원 controller/schema 경로를 확인한다. Title·Description 등 인접 번역 호출과 정확66 Label 호출을 구분한다.',
  'pre_execution_conditions':['고정 앱과 플러그인 모듈의 빌드 호환성 확인 필요. 플러그인 go.mod는 answer v1.7.0·Go1.23을 요구하므로 고정 core6744... 유지 여부를 별도 점검해야 한다.','실제 공급자의 필드 수는8/9이므로 N=1,5,20을 만들려고 필드를 복제하거나 임의 Translator Fn을 주입하지 않는다. 닫힌 목록/구조 판정과 일반 I=N 실행 조건을 구별한 사전 계획이 필요하다.','사용자 인증·상태·번역 번들 초기화를 정상 방식으로 구성하고 원 호출 coverage와 인접 저장설정 SQL을 별도 귀속해야 한다.','다른 플러그인·사용자 작성 Translator Fn 전체에 일반화할 수 없다.'],
  'resolution_assessment':'구체 producer 누락은 문서·소스로 해소 가능성이 높다. 정상 경로 실행과 프로토콜 적합성은 아직 미확인; 감사 미확정 및 기존 라벨 유지.',
  'evidence':[
   evidence('pinned_sources/internal/controller/user_plugin_controller.go',[[80,115]],'실제 공급자 호출과 뒤의 사용자 저장설정 조회를 분리'),
   evidence('pinned_sources/internal/schema/plugin_user_schema.go',[[48,96]],'지정66 및 필드 반복'),
   evidence('pinned_sources/plugin/plugin.go',[[55,65],[231,254]],'등록 인터페이스·Translator Fn·MakeTranslator'),
   evidence('official_sources_at_app_date/notification-slack/slack_notification.go',[[37,61],[74,90]],'등록된 구체 *Notification과 별도 Notify'),
   evidence('official_sources_at_app_date/notification-slack/user_config.go',[[62,141]],'8/9 닫힌 필드 및 고정 MakeTranslator label'),
   evidence('official_sources_at_app_date/notification-slack/go.mod',[[1,10]],'앱 의존 버전 차이')],
  'official_documents':[docs[1]['url'],docs[3]['url']]},
 {'packet_id':'RV-088','priority':2,'target':'internal/migrations/migrations.go:180 migrationFunc.Description()',
  'prior_blocker':'최신 Mentor.InitDB 후 -from에 해당하는 강제 시작 옵션으로 과거 목록을 재생했으며 N20은 migration28에서 interface site info not found로 실패했다.',
  'findings':['공식 upgrade 문서는 정상 기존 DB 업그레이드와 -f 강제 시작 옵션을 지원한다. 고정 cmd의 --from/-f와 migrations.Migrate 인덱스 선택이 이 설명에 대응한다.','정확한 불일치가 있다. 최신 InitDB는 interface_settings/users_settings를 생성하지만 v27 이동 함수는 과거 interface/users 키를 읽는다. 따라서 단순 최신 초기화+과거 인덱스는 역사적 DB 상태를 재현하지 않는다.','지정 Description은 등록된 NewMigration의 *migration 문자열 필드 getter이며 실제 migration callback은 다음181줄의 별도 호출이다. 이 소스 폐쇄성 보조근거와 전체 migration replay 성공은 다른 조건이다.'],
  'prior_claim_assessment':'기존 N20 미완료 판단은 적절하다. 공식 강제 옵션 존재만으로 최신 DB가 모든 과거 migration에 유효하다고 가정할 수 없다. 현재 자료로 추가 실행 성공을 주장할 수 없다.',
  'next_action':'실행이 별도로 승인되면 고정 migration 목록에서 필요한 시작 인덱스를 계산하고 그 이전 실제 릴리스의 정상 설치/백업 DB로 시작하여 고정 최신 앱의 지원 upgrade 경로를 검토한다. 필요한 interface/users 등 기존 데이터가 원 설치 절차에서 생성되는지 먼저 확인한다.',
  'pre_execution_conditions':['N별 역사적 스키마·초기 사이트 데이터·version 값의 출처와 호환성 확보 필요. version 숫자만 되돌리거나 부족한 행을 임의 삽입하여 성공처럼 만들지 않는다.','강제 재생은 정상 업그레이드와 다를 수 있으므로 실제 스키마/데이터 상태를 먼저 맞추고 원 Description180의 도달을 별도로 기록해야 한다.','36개 등록 목록의 고정 소스 구조와 N20 완료 여부를 구별한다. source-only getter 검토는 감사 실행 성공으로 세지 않는다.'],
  'resolution_assessment':'실패 원인은 구체화됐고 공식 지원 경로도 확인했다. 역사적 DB 확보 여부 때문에 실행 해결 가능성은 중간/미확인; 현재 미확정 유지.',
  'evidence':[
   evidence('pinned_sources/cmd/command.go',[[49,51],[77,77],[144,161]],'--from/-f가 실제 Migrate로 전달됨'),
   evidence('pinned_sources/internal/migrations/migrations.go',[[41,70],[76,114],[161,195]],'구체 getter·등록 목록·강제 시작과 원180'),
   evidence('pinned_sources/internal/migrations/init.go',[[65,92],[168,210]],'최신 초기화의 실제 settings 키'),
   evidence('pinned_sources/internal/migrations/v27.go',[[41,82]],'역사적 interface/users 요구'),
   evidence('pinned_sources/internal/base/constant/site_type.go',[[20,44]],'과거와 현재 설정 키 구별')],
  'official_documents':[docs[4]['url'],docs[5]['url'],docs[7]['url']]},
 {'packet_id':'RV-120','priority':3,'target':'internal/controller/mcp_controller.go:447 answerRepo.GetAnswer(ctx,a.AnswerID)',
  'prior_blocker':'기존 코어 기본 등록 상태에는 활성 vector-search 공급자가 없어 SearchSimilar에서 종료했고 원447 도달은0이었다.',
  'findings':['공식 vector-search-memory 구현은 현재뿐 아니라 앱 고정 시점 이전 커밋27f129...에도 있다. 다른 공식 벡터 검색 구현도 카탈로그에 있다. 코어 기본 script/plugin_list에는 벡터 플러그인이 포함되어 있지 않다.','메모리 플러그인은 저장소를 프로세스 내 map으로 구현하지만 설정 probe, 색인 UpdateContent, SearchSimilar 모두 실제 GenerateEmbedding을 호출한다. 코어는 OpenAI 호환 HTTP CreateEmbeddings를 사용한다. README의 외부 저장소 불필요를 임베딩 서비스 불필요로 확대할 수 없다.','정상 metadata 생성 경로는 core PluginSyncer.GetQuestionsPage -> buildQuestionContents의 DB answer 조회 -> meta.Answers. question 단위 색인에서 N개의 실제 답변을 포함한 metadata가 생성되고 플러그인이 이를 보존해 반환하는 구조다.','원447 반복 크기는 검색 결과 topK가 아니라 개별 question metadata의 Answers 길이다. core answer 수집에는 해당 질의 LIMIT가 없고 comment Limit50은 다른 목록이다. topK10 기본값을 답변 반복 상한으로 오해하지 않는다.'],
  'prior_claim_assessment':'기존 result의 unmodified registered baseline에 활성 producer가 없다는 제한된 진술은 적절하다. 공식 구현이 존재하지 않거나 영구 실행 불가능하다는 일반화는 부적절하다.',
  'next_action':'별도 승인된 로컬 후속에서는 공식 메모리 플러그인의 시점 버전을 고정 core에 연결하고, 정상 question-level sync로 생성한 실제 metadata를 사용한다. 실제 로컬 OpenAI 호환 임베딩 모델이 이미 준비되는 경우에만 그 설정을 검토하고 원 MCP handler447 도달과 실제 answer ID의 SQL을 확인한다.',
  'pre_execution_conditions':['현재 실제 로컬 임베딩 서비스/모델의 가용성은 확인하지 않았다. 외부 API 호출이나 설치·서비스 실행은 이번 조사에서 하지 않는다.','설정 probe와 비동기 full sync가 완료되어야 한다. 가짜 SearchSimilar 결과·수작업 metadata·상수 임베딩을 정상 producer 증거로 대체하지 않는다.','question-level 색인이 필요하다. answer-level 경로는 원447의 question metadata 내부 반복과 다르다.','MCP 활성 설정, 실제 DB question/answer 상태, 정상 길이 ID, 번역/사이트 설정 및 버전 빌드 호환성 확인이 남는다.'],
  'resolution_assessment':'공식 producer 경로는 확인되어 후속 설계는 가능하다. 로컬 임베딩 공급자 및 통합 실행이 아직 없어 현재 실행 해결은 미확정; 라벨 변경 없음.',
  'evidence':[
   evidence('pinned_sources/script/plugin_list',[[1,4]],'기본 목록에 vector/UserConfig notification 없음'),
   evidence('pinned_sources/internal/controller/mcp_controller.go',[[392,418],[435,466]],'SearchSimilar와 정확한 내부447 반복'),
   evidence('pinned_sources/internal/repo/vector_search_sync/syncer.go',[[48,56],[72,110]],'정상 DB answer->metadata 생산자'),
   evidence('official_sources_at_app_date/vector-search-memory/memory.go',[[71,76],[108,188],[267,313]],'등록·보존metadata·query/content/probe embedding 호출'),
   evidence('official_sources_at_app_date/vector-search-memory/sync.go',[[29,88]],'실제 core syncer와 비동기 동기화'),
   evidence('pinned_sources/plugin/vector_search.go',[[137,183]],'실제 HTTP embedding client')],
  'official_documents':[docs[1]['url'],docs[2]['url'],'https://github.com/apache/answer-plugins/blob/27f129f9ef49d2e49b0fae20292ab36963cd016a/vector-search-memory/README.md']},
 {'packet_id':'RV-002','priority':4,'target':'internal/service/activity/activity.go:133 configService.GetConfigByID(ctx,act.ActivityType)',
  'prior_blocker':'정상 동일 activity type 반복의 기존 여섯 실행에서는 cold-cache 첫 조회1·나머지cache hit만 관측되어 서로 다른 정상 activity type20개의 성장 경로는 입증하지 못했다.',
  'findings':['공식 설정 문서는 실제 cache 저장 경로를 제공한다. 고정 GetConfigByID는 id별 cache hit를 우선하고 miss만 DB를 조회한 후1시간 cache를 저장한다. 같은 type 반복 q=1은 이 정상 동작과 일치한다.','원 반복은 GetObjectAllActivity의 DB 행 목록이며 해당 조회에는 LIMIT가 없다. activity type 상수 개수나 config unique key로 activity 행 수 상한을 추론할 수 없다.','문서 조사에서 단일 정상 timeline에 서로 다른20개 type이 도달한다고 보장하는 지침은 찾지 못했다. 기본 설정과 정상 생성자 연결을 추가 확인해야 한다.'],
  'prior_claim_assessment':'현재 미확정은 적절하다. 동일 키 q=1을 전체 음성이나 무한 증가 불가능의 증거로 바꾸지 않는다. 캐시를 매 반복 비우면 원 정상 실행 조건을 바꾸게 된다.',
  'next_action':'고정 기본 config ID/key와 정상 활동 생성 경로를 연결한 혼합-type timeline 후보를 먼저 소스로 열거하고, 한 객체의 이력에 동시에 허용되는 조합인지 확인한다. 정상 캐시와 유효 ID 형식을 유지한 후속 계획만 검토한다.',
  'pre_execution_conditions':['서로 다른 정상 type 도메인 및 단일 timeline 도달 조합을 입증해야 한다. enum/UNIQUE와 행 반복 상한은 구분한다.','상수형 type 값 대신 원 설정 매핑을 쓰고 cache를 임의 무력화하지 않는다.','정상 조합으로 d(20)>=20 조건을 충족할 수 없다면 일반 양성 실행 조건을 충족했다고 주장하지 않고 미확정을 유지한다.'],
  'resolution_assessment':'문서가 확인한 것은 정상 캐시 설정·동작이며 핵심 혼합 type 문제는 해결되지 않았다. 네 사례 중 실행 보완 우선순위가 가장 낮고 현재 미확정 유지.',
  'evidence':[
   evidence('pinned_sources/internal/service/activity/activity.go',[[109,145]],'원 DB 목록 반복과 지정133'),
   evidence('pinned_sources/internal/repo/activity/activity_repo.go',[[52,65]],'DB 전체 activity 목록; LIMIT 없음'),
   evidence('pinned_sources/internal/repo/config/config_repo.go',[[48,72]],'정상 id별 cache miss DB 조회'),
   evidence('pinned_sources/internal/base/constant/cache_key.go',[[35,45]],'정상1시간 cache')],
  'official_documents':[docs[6]['url'],docs[7]['url']]}
]
report={'review_type':'post_result_documentary_research_only','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'blinded':False,'human_expert_review':False,'model_identity':'unknown','prior_results_seen':True,'new_application_executions':0,'new_independent_validations':0,'external_application_or_embedding_calls':0,'label_changes':0,'statistics_or_manuscript_changes':0,'final_reference_label':None,'app_commit':M['pinned_app_commit'],'app_commit_date':M['app_commit_date'],'plugin_current_commit':M['official_plugin_commit'],'plugin_at_app_date':M['plugin_at_app_date'],'version_warning':'공식 웹 문서는 변경 가능한 현재판이다. 현재 플러그인 main과 앱 시점 이전 main을 구분했고 go.mod 요구는 core v1.7.0/Go1.23 대 pinned app Go1.25다. 실제 호환 빌드·실행을 하지 않았으므로 연결 가능성을 성공으로 단정하지 않는다.','official_documents':docs,'case_priority_order':[x['packet_id'] for x in cases],'cases':cases,'search_limitations':['웹 도구에서 GitHub API/일부 raw URL 열기가 실패한 경우 공식 API/raw에 읽기 전용 HTTP GET으로 보완해 commit·파일 SHA256을 보존했다.','공식 파일 목록에서 테스트 파일명을 우연히 보았고 검색결과에 테스트 변경 일부가 노출되었으나 테스트 파일을 연구 근거로 사용하거나 실행하지 않았다.','전체 공식 플러그인의 모든 사용자 정의 Fn을 폐쇄적으로 분석한 것이 아니다. 구체 notification-slack만 상세 producer/필드 경로를 대조했다.'],'source_manifest':'source_manifest.json','source_manifest_sha256':hashlib.sha256((O/'source_manifest.json').read_bytes()).hexdigest()}
(O/'answer_문서조사.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lines=['Apache Answer 문서 기반 보완 조사','과거 결과 열람 후 문서·소스 조사 / 2026-12-10','새 앱 실행0, 독립 검증0, 라벨·통계·원고 변경0. 현재 미확정 상태를 바꾸지 않는다.','',report['version_warning'],'','핵심: 공식 VectorSearch와 UserConfig 구현은 실제 존재한다. 기존 코어 기본 바이너리에 활성 공급자가 없다는 진술과 생태계에 구현이 없다는 진술을 구분해야 한다.','']
for c in cases:
 lines.extend([f"우선순위 {c['priority']} — {c['packet_id']}",c['target'],'기존 한계: '+c['prior_blocker'],*[f'- {x}' for x in c['findings']],'기존 판단 평가: '+c['prior_claim_assessment'],'다음 조치: '+c['next_action'],'실행 전 남는 조건:',*[f'- {x}' for x in c['pre_execution_conditions']],'해결 가능성: '+c['resolution_assessment'],'출처:'])
 for e in c['evidence']:lines.append(f"- {e['url']} / 줄 {e['line_ranges']} / SHA256 {e['sha256']}")
 lines.extend(['공식 문서: '+', '.join(c['official_documents']),''])
lines.extend(['공식 문서와 버전 범위:',*[f"- {d['title']}: {d['url']} — {d['scope']}" for d in docs],'','모든 저장 소스의 전체 SHA256·행 수·기존 copy와 고정 커밋 일치는 source_manifest.json에 보존했다. 위 조치들은 실행 제안이며 이번에 수행하지 않았다. 자동 승인 거절이나 도구 보류를 우회한 작업은 없다.'])
(O/'answer_문서조사.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('four-case documentary report written')
