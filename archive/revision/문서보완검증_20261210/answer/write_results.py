from pathlib import Path
import json,hashlib,datetime,re,difflib
O=Path(__file__).resolve().parent;H=O.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,data): (O/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def ev(path,start,end,root='copy'):
 f=O/root/path;assert len(f.read_text(encoding='utf-8').splitlines())>=end
 return {'path':str(f.relative_to(H)).replace('\\','/'),'sha256':sha(f),'line_start':start,'line_end':end}
def artifact(f):return {'path':str(f.relative_to(H)).replace('\\','/'),'sha256':sha(f)}
common={'recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'review_type':'post_result_document_assisted_followup','blinded':False,'human_expert_review':False,'exact_model_identity':'unknown','core_commit':'6744295fa888e0621fc9f9a8ace04f1a4daf8554','original_label_changed':False,'statistics_or_manuscript_changed':False,'independent_validation_claim':False}
def coverage(f,suffix,line):
 result=[]
 for l in f.read_text().splitlines()[1:]:
  m=re.match(r'(.+):(\d+)\.\d+,(\d+)\.\d+ (\d+) (\d+)',l)
  if m and m[1].endswith(suffix) and int(m[2])<=line<=int(m[3]):result.append({'block':l,'count':int(m[5])})
 assert len(result)==1,(f,suffix,line,result)
 return result[0]
runs=[]
for folder in sorted((O/'runs').glob('notification_*')):
 obs=json.loads((folder/'observation.json').read_text());cov=folder/'coverage.out';sql=json.loads((folder/'sql.json').read_text())
 target=coverage(cov,'/internal/schema/plugin_user_schema.go',66);controller=coverage(cov,'/internal/controller/user_plugin_controller.go',96);external=coverage(cov,'/notification-slack/slack_notification.go',150)
 assert target['count']==obs['field_count'] and controller['count']==1 and external['count']==0
 matched=[s for s in sql if 'GetUserPluginConfig' in s['stack'] and 'GetPluginUserConfigPage' not in s['stack']]
 assert len(matched)==1 and str(matched[0]['args'][0])=='10000000000000001' and matched[0]['args'][1]=='slack_notification'
 runs.append({'name':folder.name,**obs,'target_coverage':target,'controller_coverage':controller,'external_post_coverage':external,'caller_sql':[{k:s[k] for k in ['sql','args','error']} for s in matched],'artifacts':[artifact(f) for f in sorted(folder.iterdir()) if f.is_file()]})
manifest=json.loads((O/'original_manifest.json').read_text());changed=[]
for item in manifest['files']:
 f=O/'copy'/item['path']
 if sha(f)!=item['sha256']:changed.append({'path':item['path'],'original_sha256':item['sha256'],'current_sha256':sha(f)})
assert all(i['path'] in ['go.mod','go.sum'] for i in changed)
save('RV-084.json',{**common,'packet_id':'RV-084','status':'bounded_official_provider_execution_completed_original_scope_uncertain','proposed_label':'미확정','final_reference_label':None,'strict_protocol_success':False,'new_target_execution_count':4,'conditional_provider_structural_label':'음성','original_scope_closed':False,'plugin_commit':'27f129f9ef49d2e49b0fae20292ab36963cd016a','plugin_declared_version':'1.0.5','scope':'고정 코어 + 공식 앱 시점 notification-slack 한 개가 등록·활성화된 보완 빌드. 원 script/plugin_list와 다른 조건 확장이다. 원 코어의 모든 UserConfig 또는 사용자 지정 Translator.Fn 집합을 닫지 않는다.','source_findings':['실제 init 등록된 *slack_notification.Notification을 CallUserConfig가 전달하고 원 controller96이 원 schema66에 도달했다.','UserConfigFields는 notification=true일 때 webhook 1개+switch 7개, false일 때 tip 1개를 추가한다. 입력 행 수에 비례한 필드 복제는 없다.','7개 switch Label은 MakeTranslator로 생성된 번역 함수이고 나머지 Label은 nil 함수의 빈 문자열 반환이다. 실제 원 변환에 귀속된 SQL은 0이다.','controller100 이후 저장 설정 조회 SELECT 1회는 사용자 ID와 플러그인 slug 실제 인수로 기록되며 schema 반복 SQL로 귀속하지 않았다.','공식 플러그인 추가가 원 평가 빌드의 폐쇄 집합을 입증하지 못하므로 원 감사 미확정을 유지한다.'],'limitations':['N=1,5,20 일반 프로토콜을 수행하지 않았다. 8/9 필드 구조 예외의 한정된 실측이다.','인증 컨텍스트는 실제 middleware와 같은 entity.UserCacheInfo 형식의 로컬 fixture이며 전체 HTTP 인증을 시험하지 않았다.','SQLite에는 실제 config/plugin_config/plugin_user_config 테이블을 만들었다. 전체 설치·웹 UI·Slack 알림을 검증하지 않았다.','Go 1.27.1로 빌드했다. 플러그인은 core v1.7.0을 선언하지만 주 모듈은 지정한 고정 코어이며 실제 바이너리 모듈·체크섬을 별도 보존했다.','전체 go list -m all은 사용하지 않는 모듈의 오프라인 메타데이터 누락으로 실패했다. 빌드된 바이너리의 go version -m 정보로 실제 포함 의존성을 기록했다.'],'repair':json.loads((O/'RV084_repair.json').read_text()),'production_file_changes':changed,'evidence':[ev('internal/schema/plugin_user_schema.go',48,96),ev('internal/controller/user_plugin_controller.go',80,115),ev('plugin/plugin.go',152,178),ev('plugin/plugin.go',240,254),ev('internal/service/plugin_common/plugin_common_service.go',143,230),ev('internal/repo/plugin_config/plugin_user_config_repo.go',79,90),ev('user_config.go',62,141,'plugins/notification-slack'),ev('slack_notification.go',37,61,'plugins/notification-slack'),ev('config.go',29,53,'plugins/notification-slack')],'runs':runs,'administrative_acceptance_requested':False,'next_action':'원 평가 빌드의 허용 플러그인 범위가 별도로 확정되지 않는 한 감사 미확정 유지. 다른 공급자 전체로 일반화 금지.'})
save('RV-002.json',{**common,'packet_id':'RV-002','status':'source_linkage_review_completed_execution_precondition_unresolved','proposed_label':'미확정','final_reference_label':None,'new_target_execution_count':0,'strict_protocol_success':False,'findings':['GetObjectAllActivity는 OriginalObjectID로 활동 DB 행을 읽는다. enum 또는 UNIQUE를 활동 행 수 상한으로 간주하지 않았다.','원 timeline 반복의 act.ActivityType은 Config ID이며, 정상 HandleActivity는 ActivityTypeKey를 GetActivityTypeByConfigKey→GetConfigByKey로 매핑한 Config.ID를 저장한다. 숫자 type을 임의로 증가시키는 입력은 정당하지 않다.','질문 asked/edited/closed/reopened/answered 등의 서로 다른 정상 발생원이 확인되어 혼합 type 자체는 가능하다. 그러나 같은 timeline에서 정상 생성 가능한 20개 상이한 실제 Config ID와 전체 발생원의 폐쇄성을 이번 범위에서 확립하지 못했다.','GetConfigByID는 ID별 실제 메모리 캐시가 있으면 반환하고, miss에만 SQL을 수행한 뒤 ConfigCacheTime으로 저장한다. 같은 type 반복은 행 수 N과 새로운 SQL 키 수 d를 동일하게 만들지 않는다.','기존 단일 type 관측만으로 전체 혼합 type 도메인의 음성을 확정할 수 없다. 캐시 비활성화·새 Config ID 삽입·다른 객체 타입의 부당 혼합 없이 후속 N1/5/20의 판정 가능한 입력을 확보하지 못해 새 실행을 하지 않았다.'],'evidence':[ev('internal/service/activity/activity.go',109,145),ev('internal/repo/activity/activity_repo.go',52,65),ev('internal/service/activity_common/activity.go',67,90),ev('internal/repo/activity_common/activity_repo.go',61,95),ev('internal/repo/config/config_repo.go',48,72),ev('internal/service/content/question_service.go',186,220),ev('internal/service/content/answer_service.go',331,350)],'next_action':'전체 정상 발생원과 객체별 config 도메인·캐시 생명주기를 입증한 뒤 정당한 혼합 fixture를 사전 고정할 수 있을 때만 재개. 현재 미확정 유지.'})
doc=H/'문서기반_보완조사_20261210/answer/answer_문서조사.json'
save('RV-120.json',{**common,'packet_id':'RV-120','status':'held_real_embedding_service_unavailable','proposed_label':'미확정','final_reference_label':None,'new_target_execution_count':0,'strict_protocol_success':False,'findings':['공식 vector-search 공급자 구현은 존재한다. 기본 평가 빌드에 등록되지 않은 것과 구현 부재는 다르다.','실제 임베딩 생성·차원 확인·인덱싱/질의가 가능한 로컬 모델 서비스와 설정을 이번 허용 범위에서 확보하지 않았다.','외부 embedding API·별도 계정 연결을 하지 않았으며 임의 metadata/embedding/search mock으로 실제 플러그인 검증을 대체하지 않았다.'],'prior_documentary_evidence':artifact(doc),'next_action':'실제 로컬 임베딩 서비스·고정 모델·의존성 버전·네트워크 범위를 별도로 확보하기 전까지 보류.'})
print('RV084/002/120 results written')
