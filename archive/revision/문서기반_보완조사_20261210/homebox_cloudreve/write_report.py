"""Format read-only documentation findings. Does not execute projects or revise labels."""
from pathlib import Path
import json,hashlib
from datetime import datetime,timezone
D=Path(__file__).resolve().parent;H=D.parent.parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
manifest=read(D/'고정출처_목록.json')
repos={'homebox':('sysadminsmedia/homebox','3d84c421a225e78eb9d71a533c5601a0b76aceb9'),'cloudreve':('cloudreve/Cloudreve','9f1e0b8333f5c7304a09e1dcb3f9c170dddd63f3')}
def ev(key,path,start,end,meaning):
 row=next(r for r in manifest if r['local_path'].replace('\\','/')=='pinned_sources/'+key+'/'+path)
 assert sha(D/row['local_path'])==row['sha256'] and 1<=start<=end<=row['lines']
 repo,commit=repos[key]
 return dict(path=path,line_start=start,line_end=end,sha256=row['sha256'],local_copy=str((D/row['local_path']).relative_to(H)),
  url=f'https://github.com/{repo}/blob/{commit}/{path}#L{start}-L{end}',observation=meaning)
web=[
 dict(id='H-README',url='https://github.com/sysadminsmedia/homebox',scope='현재 main README; 고정 커밋과 동일하다고 가정하지 않음',finding='SQLite와 내장 웹 UI, 이미지·문서 첨부 기능을 안내한다.'),
 dict(id='H-DEV',url='https://raw.githubusercontent.com/sysadminsmedia/homebox/main/docs/src/content/docs/en/contribute/development/index.mdx',scope='현재 main 공식 개발 문서',finding='Task 기반 준비, backend와 frontend의 별도 개발 서버, API 포트 7745를 안내한다.'),
 dict(id='H-CONTRIB',url='https://raw.githubusercontent.com/sysadminsmedia/homebox/main/CONTRIBUTING.md',scope='현재 main; 고정 CONTRIBUTING.md와 내용 차이 있음',finding='Go 단위테스트와 TypeScript 클라이언트 통합테스트를 구분하고 후자는 API 서버가 필요하다고 설명한다.'),
 dict(id='H-STORAGE',url='https://github.com/sysadminsmedia/homebox/blob/main/docs/src/content/docs/en/quick-start/configure/storage.mdx',scope='현재 main; 핵심 local-storage 설정은 고정 소스와 대조',finding='HBOX_STORAGE_CONN_STRING의 file:// 경로와 prefix, 사용자 지정 디렉터리의 존재·쓰기 권한을 요구한다.'),
 dict(id='C-README',url='https://github.com/cloudreve/Cloudreve',scope='현재 master README; v4 공식 문서로 연결',finding='로컬 저장소 지원과 quick start/build/contributing 안내 경로를 제공한다.'),
 dict(id='C-QUICK',url='https://docs.cloudreve.org/en/overview/quickstart',scope='현재 v4 공식 문서',finding='기본 포트 5212와 초기 사용자 등록 절차를 안내한다. 이번 조사에서 실행하지 않았다.'),
 dict(id='C-CONFIG',url='https://docs.cloudreve.org/en/overview/configure',scope='현재 v4 공식 문서',finding='운영 설정 파일과 DB 저장 애플리케이션 설정을 구분하며 SQLite 기본 지원을 설명한다.'),
 dict(id='C-BUILD',url='https://docs.cloudreve.org/en/overview/build',scope='현재 v4 공식 문서, 고정 go.mod보다 느슨한 도구 버전 설명',finding='백엔드/프런트엔드 분리와 frontend assets.zip 빌드를 안내한다. 웹 최소 Go 1.23 설명보다 고정 go.mod의 1.26.0/toolchain 1.26.5가 우선한다.'),
 dict(id='C-DEV',url='https://docs.cloudreve.org/en/api/contributing',scope='현재 v4 공식 개발 문서',finding='개발 백엔드 API와 별도 프런트엔드 서버를 구분한다. 명령을 이번에 실행하거나 의존성을 다운로드하지 않았다.'),
 dict(id='C-LOCAL',url='https://docs.cloudreve.org/en/usage/storage/local',scope='현재 v4 공식 문서',finding='로컬 Blob 저장 디렉터리와 상대 경로 기준, site URL 확인 항목을 설명한다.'),
 dict(id='C-URI',url='https://docs.cloudreve.org/en/api/file-uri',scope='현재 v4 공식 API 문서',finding='cloudreve scheme과 my/shared_with_me/trash 파일시스템 authority를 설명한다. 허용 URI와 사용자 문맥은 고정 소스로 다시 확인해야 한다.'),
 dict(id='C-HASH-PINNED',url='https://raw.githubusercontent.com/cloudreve/Cloudreve/9f1e0b8333f5c7304a09e1dcb3f9c170dddd63f3/pkg/hashid/hash.go',scope='고정 커밋 웹 원문 열람 성공',finding='생성자 명칭은 hashid.New(salt)이며 Encoder를 반환한다. NewHashID라는 이름을 고정 API로 사용하지 않는다.')]
common=dict(review_type='read_only_official_documentation_and_pinned_source_review',application_execution_performed=False,
 new_runtime_observations=0,server_started=False,network_dependency_downloaded=False,reference_labels_modified=False,
 statistics_modified=False,manuscript_modified=False,count_as_validation_success=False,
 previous_results_accessed=True,blinded=False,human_expert_review=False,administrative_status='미확정 유지; 재검증 선행조건 조사만')
cases=[
 dict(packet_id='RV-015',repository='homebox',target='backend/internal/data/repo/repo_entities.go:1563 AttachmentRepo.Delete',
  conclusion='보완에 직접 도움이 되는 공식 원 호출 테스트를 찾음. 실행 성공을 확인한 것은 아님.',
  previous_gap='이전 실행은 external-link 삭제 범위였고 local path·공유 path·thumbnail 분기는 실행되지 않았다.',
  required_changes=[
   '공식 TestEntityRepository_DeleteByGroupWithAttachments의 정상 EntityRepository.DeleteByGroup 경로를 새 fixture 설계의 기준으로 삼는다. 하위 AttachmentRepo.Delete 직접 호출만으로 대체하지 않는다.',
   '공식 TestMain의 실제 SQLite/Ent schema, group/user, eventbus, file:// 저장소 초기화를 참고하되 새 작업 전용 임시 디렉터리·DB로 격리한다.',
   'N별 로컬 첨부를 정상 업로드 경로로 만들고 실제 파일 존재·DB 첨부 관계를 확인한 뒤 원 1563줄 도달과 인자·실제 SQL을 기록할 설계가 필요하다.',
   '고유 path, 같은 path의 복수 참조, 마지막 참조, thumbnail 유무를 구분한다. 원본+thumbnail 파일과 FK관계의 정상 상태가 필요하다.'],
  uncertainties=[
   '공식 직접 테스트는 첨부 1개이고 TestMain에서 thumbnail이 비활성이다. N=1/5/20 각2회 및 thumbnail 분기를 검증한 자료가 아니다.',
   '공유 path 참조수는 앞선 삭제에 따라 달라진다. 일부 성공만으로 전체 호출을 음성 또는 반복쓰기로 확정하지 않는다.',
   'SetNillableThumbnailID(nil)를 실제 FK 해제로 가정하면 안 된다. 이전 고정 generated-source 검토 한계가 유지된다.'],
  official_web=['H-README','H-DEV','H-CONTRIB','H-STORAGE'],
  evidence=[ev('homebox','backend/internal/data/repo/repo_entities_test.go',606,642,'공식 DeleteByGroupWithAttachments 테스트와 실제 원 caller 호출630줄'),
   ev('homebox','backend/internal/data/repo/main_test.go',27,80,'실제 SQLite schema/group/user/file:// bootstrap, thumbnail 비활성'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments_test.go',131,138,'로컬 첨부 직접 삭제 테스트'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments.go',538,602,'원 target 전체의 local/shared-path/thumbnail 분기'),
   ev('homebox','backend/app/api/handlers/v1/v1_ctrl_entities.go',282,295,'실제 API handler에서 DeleteByGroup 호출'),
   ev('homebox','docs/src/content/docs/en/quick-start/configure/storage.mdx',6,17,'로컬 저장소 설정·권한 요구')]),
 dict(packet_id='RV-119',repository='homebox',target='backend/app/api/recurring.go:160 AttachmentRepo.CreateThumbnail',
  conclusion='공식 저장소·queue 초기화 문서는 도움이 되지만 동일 소비자 성공경로를 보장하는 공식 테스트는 찾지 못함.',
  previous_gap='기존 partial 실행의 소비자 도달과 별도로 실제 이미지 변환·저장·thumbnail 관계 갱신까지의 정상 성공 증거가 부족하다.',
  required_changes=[
   '정상 app startup의 repo/storage/thumbnail 설정과 recurring task 등록을 참고하고, 실제 업로드가 발행하는 thumbnails 메시지를 같은 in-memory pubsub 인스턴스에서 소비하도록 설계한다.',
   '존재하는 group와 attachment, 유효한 작은 이미지, 저장소 root/prefix와 일치하는 path, 양의 thumbnail width/height가 필요하다. 메시지의 group_id/attachment_id/title/path를 정상 업로드와 일치시킨다.',
   '외부 객체 저장소 없이 공식 file:// provider와 mem:// pubsub를 사용할 수 있으나 실제 worker의 160줄 및 SQL·파일·관계 생성 결과를 모두 관측해야 한다.',
   '종료를 위한 Receive 실패나 취소 반복은 실제 메시지 처리 수와 별도로 기록해야 한다. 단순 하위 함수 직접 호출은 원 소비자 검증을 대신하지 않는다.'],
  uncertainties=[
   '고정 Go 테스트 bootstrap은 thumbnail Enabled:false이고 공식 attachment API 테스트도 text 파일이다. 그대로 실행해도 이미지 thumbnail 성공을 증명하지 않는다.',
   '공식 export 테스트는 thumbnail row를 직접 만들어 export를 검사한다. 실제 CreateThumbnail 변환 실행 근거가 아니다.',
   'PNG/JPEG 등 하나의 정상 경로 성공을 다른 codec·크기 제한·오류·rollback 분기 전체 성공으로 확대할 수 없다.',
   '이미지 출력은 WebP encoder를 거친다. 정확한 로컬 도구·codec 의존성 지원 여부는 이번 읽기 조사로 실행 확인하지 않았다.'],
  official_web=['H-DEV','H-CONTRIB','H-STORAGE'],
  evidence=[ev('homebox','backend/app/api/recurring.go',125,167,'실제 subscription 소비자와 지정160줄'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments.go',398,429,'정상 첨부 생성의 thumbnail 메시지 발행·metadata'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments.go',621,665,'transaction·실제 blob provider 초기화'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments.go',848,866,'thumbnail INSERT·관계 UPDATE·commit 결과 확인 지점'),
   ev('homebox','backend/internal/data/repo/repo_item_attachments.go',1028,1073,'실제 resize·WebP encode·group조회·UploadFile'),
   ev('homebox','backend/internal/sys/config/conf.go',138,142,'thumbnail 기본 활성·500x500 설정'),
   ev('homebox','backend/internal/data/repo/main_test.go',60,67,'공식 테스트 thumbnail 비활성'),
   ev('homebox','backend/internal/core/services/service_exports_test.go',73,101,'직접 만든 thumbnail fixture이며 codec 성공 테스트가 아님')]),
 dict(packet_id='RV-022',repository='cloudreve',target='pkg/filemanager/manager/entity.go:71 dbfs.WithRequiredCapabilities',
  conclusion='nil encoder를 정상 초기화로 보완할 구체 API 근거를 찾음. 실제 반복 실행은 수행하지 않음.',
  previous_gap='과거 unsupported authority fixture에서 첫 옵션 호출 뒤 DBFS navigatorId의 nil hash encoder로 중단되었다.',
  required_changes=[
   '고정 API 명칭은 hashid.New(salt)이다. dependency.HashIDEncoder는 설정 provider의 HashIDSalt를 읽어 생성·캐시하고 WithHashIDEncoder는 명시 주입 지점이다.',
   '실제 dependency/config/DB/schema·설정 및 user/group 문맥을 갖춘 manager.NewFileManager를 사용하도록 새 harness 초기화 설계를 보완한다. 이 생성자가 DBFS와 manager 모두에 encoder를 전달한다.',
   '공식 cloudreve URI 규칙과 고정 DBFS navigator가 지원하는 authority·소유권을 사용하여 정상 파일 목록을 제공한다. unsupported authority 실패를 정상 lookup 성공으로 대체 해석하지 않는다.',
   '공식 backend build 문서의 frontend assets 절차와 API-only 개발 방식을 고정 코드에 맞춰 구분한다. 과거 inert assets.zip은 정상 bootstrap 완성 근거가 아니다.'],
  uncertainties=[
   'encoder 누락 해결은 다음 의존성·권한·DB fixture까지 모두 해결됨을 뜻하지 않는다.',
   '지정71줄은 옵션 생성이고 주변 fs.Get의 SQL과 구별해야 한다. 소스 C1 보조검토는 유지하되 새 실행성공으로 계상하지 않는다.',
   '고정 official *_test.go 검색에서 GetDirectLink/GetEntitySource 직접 통합테스트를 찾지 못했다. 미발견은 다른 이름의 간접 테스트가 없다는 증명은 아니다.'],
  official_web=['C-README','C-QUICK','C-CONFIG','C-BUILD','C-DEV','C-URI','C-HASH-PINNED'],
  evidence=[ev('cloudreve','pkg/hashid/hash.go',47,55,'실제 hashid.New 생성자'),
   ev('cloudreve','application/dependency/dependency.go',839,850,'정상 lazy HashIDEncoder 초기화'),
   ev('cloudreve','application/dependency/options.go',135,139,'WithHashIDEncoder 주입점'),
   ev('cloudreve','pkg/filemanager/manager/manager.go',154,172,'정상 user manager와 DBFS에 encoder 전달'),
   ev('cloudreve','cmd/server.go',20,39,'정상 CLI dependency→NewServer→Start 흐름; 읽기만 수행'),
   ev('cloudreve','pkg/filemanager/manager/entity.go',60,75,'정확한 원 옵션 호출과 surrounding Get 구분')]),
 dict(packet_id='RV-035',repository='cloudreve',target='pkg/filemanager/manager/entity.go:117 fs.URI.String',
  conclusion='정상 bootstrap만으로 지정117줄을 보장하지 못함. 문서 기반 보완 가능성과 도달 문제를 분리해야 함.',
  previous_gap='URI.String 보조 직접 실행은 있었으나 GetDirectLink 안의 정확한 정책/driver 오류분기117줄 실행이 없었다.',
  required_changes=[
   'RV022와 같은 정상 encoder·DBFS·user/group/파일/primary entity 초기화가 선행되어야 한다.',
   'RedirectedSource=false의 direct-source 경로에서 getEntityPolicyDriver가 오류를 반환하는 실제 지원 조건이 무엇인지 근거가 필요하다. 정상 local policy 성공은117줄을 건너뛴다.',
   '정상 API 입력·정책 상태로 원117줄이 도달하는 사례를 설명할 수 없으면 원 미확정을 유지한다. URI.String 직접 호출이나 unsupported URI의74줄 오류를117줄 증거로 바꾸지 않는다.'],
  uncertainties=[
   '현재 공식 로컬 저장소/URI 문서는 정상 성공 설정을 설명하며 특정117줄 오류 발생을 보장하지 않는다.',
   '인위적인 unsupported policy·깨진 외래키 fixture를 정상 앱 자료로 간주할 근거를 확보하지 않았다.',
   '소스상 문자열 변환의 C1 보조근거와 원 caller 실행 검증은 별개다. 이번 조사로 라벨을 변경하지 않는다.'],
  official_web=['C-URI','C-LOCAL','C-HASH-PINNED','C-DEV'],
  evidence=[ev('cloudreve','pkg/filemanager/manager/entity.go',99,129,'정확한117줄은 direct-source 정책/driver 오류 분기에만 있음'),
   ev('cloudreve','pkg/filemanager/manager/fs.go',65,89,'local driver 성공과 provider별 생성자 분기'),
   ev('cloudreve','pkg/filemanager/manager/fs.go',92,116,'정책조회/driver 생성 오류 반환 경로'),
   ev('cloudreve','pkg/filemanager/manager/manager.go',154,172,'정상 user manager bootstrap')]),
 dict(packet_id='RV-050',repository='cloudreve',target='pkg/filemanager/workflows/archive.go:624 manager.GetEntitySource',
  conclusion='공식 local provider는 한정된 추가 환경 확인에 도움. 미확정 사유인 전체 provider·설정 분기 범위를 닫지는 못함.',
  previous_gap='기존 slave task의 entity/policy 제공 경로에서는 실제 SQL0이지만 모든 provider·설정 조회 경로까지 입증되지 않았다.',
  required_changes=[
   '원 SlaveCreateArchiveTask.Do의 entity/policy state와 Node 문맥을 유지한다. manager를 임의로 다른 caller로 교체하지 않는다.',
   '공식 local policy와 작업 전용 임시 Blob 디렉터리를 사용하면 외부 저장소 없이 local driver 경로를 구성할 수 있다. 다만 master-local/slave-remote 정책 변환 규칙을 먼저 일치시켜야 한다.',
   '원624줄이 WithEntity와 WithPolicy를 함께 전달하므로 GetEntitySource의 DB 재조회 생략 여부는 실제 전달 policy ID와 entity PolicyID의 일치에 의존한다.',
   '정상 dependency의 Settings/MimeDetector/EncryptorFactory 등 lazy dependency 초기화가 실행 구간 안에서 DB를 읽는지 별도로 구분할 관측 설계가 필요하다.'],
  uncertainties=[
   '공식 local-storage 문서는 모든 cloud provider 생성자가 SQL을 읽지 않는다는 보장이 아니다.',
   '하나의 local 또는 slave 경로 추가 성공을 전체 지정 호출의 음성으로 확대하지 않는다. 기존 범위 미확정 이유를 그대로 유지한다.',
   '공식 직접 통합테스트 검색에서 이 target을 다루는 테스트를 찾지 못했다. 외부 provider나 운영자료에 접근하지 않았다.'],
  official_web=['C-LOCAL','C-CONFIG','C-DEV'],
  evidence=[ev('cloudreve','pkg/filemanager/workflows/archive.go',565,577,'원 slave task와 nil-user stateless manager'),
   ev('cloudreve','pkg/filemanager/workflows/archive.go',615,631,'원624줄 entity/policy 전달'),
   ev('cloudreve','pkg/filemanager/manager/entity.go',315,345,'Entity 제공 시 재조회 생략과 후속 dependency 생성'),
   ev('cloudreve','pkg/filemanager/manager/fs.go',31,62,'slave policy 변환 규칙'),
   ev('cloudreve','pkg/filemanager/manager/fs.go',65,116,'provider 선택과 policy override 일치조건'),
   ev('cloudreve','application/dependency/dependency.go',231,242,'EncryptorFactory의 설정 공급자 의존')])]
versions={
 'homebox':dict(commit=repos['homebox'][1],go_directive='1.26.0',ent='v0.14.6',note='고정 CONTRIBUTING의 Go1.19+와 Node16+는 오래된 일반 안내. 실제 커밋 go.mod/Taskfile를 우선하고 현재 main 지침을 동일 버전으로 가정하지 않는다.'),
 'cloudreve':dict(commit=repos['cloudreve'][1],module_major='v4',go_directive='1.26.0',toolchain='go1.26.5',note='현재 웹 build의 Go>=1.23 안내는 이 커밋의 구체 요구를 대체하지 못한다. main.go의 주석 처리된 옛 bootstrap이 아니라 cmd/server.go를 따른다.')}
for case in cases:
 case.update(common);case['commit']=repos[case['repository']][1]
 case['callsite_identity']=dict(path=str((H/'가림패킷'/f"{case['packet_id']}_callsite.json").relative_to(H)),sha256=sha(H/'가림패킷'/f"{case['packet_id']}_callsite.json"))
 selected_web=case.pop('official_web')
 case['web_sources']=[item for item in web if item['id'] in selected_web]
 case['version_scope']=versions[case['repository']]
 dump(D/f"{case['packet_id']}_문서조사.json",case)
report=dict(time=datetime.now(timezone.utc).isoformat(),scope_packets=[c['packet_id'] for c in cases],
 status='읽기 조사 완료; 실행 검증 성공 0건; 기존 미확정 유지',actions=common,version_scope=versions,
 official_web_sources=web,web_limitations=['일부 고정 커밋 GitHub/Raw URL은 브라우징 도구에서 접근 오류였다. 원문 파일·행·SHA는 로컬 git show COMMIT:path로 확인했다.',
 '웹 응답은 줄바꿈/공백 정규화가 있어 원바이트 SHA로 사용하지 않았다. manifest SHA는 고정 Git blob 사본의 해시다.',
 '현재 웹 문서는 조회시점 자료이며 고정 커밋의 내용과 동일하다고 주장하지 않는다.'],
 cases=cases,pinned_source_manifest='고정출처_목록.json',pinned_source_count=len(manifest),
 official_test_search='공식테스트_검색기록.json',licenses_preserved=['pinned_sources/homebox/LICENSE','pinned_sources/cloudreve/LICENSE'],
 excluded_work='RV054/076/086/113/117 및 동일 실행경로 재실행·우회 없음. 이번 범위의 앱/테스트/서버도 실행하지 않음.')
dump(D/'조사결과.json',report)
lines=['Homebox / Cloudreve 공식 문서 기반 보완 조사','상태: 읽기 조사 완료. 신규 실행 0건, 검증 성공 추가 0건. 원 라벨·통계·원고 변경 없음.','',
 '고정 커밋과 버전',*['- '+key+': '+str(value) for key,value in versions.items()],
 '', '공식 테스트·문서의 역할',
 'Homebox: task go:test는 Go 테스트, task test:ci는 실제 API 서버를 시작하는 TypeScript 통합테스트다. 이번에는 둘 다 실행하지 않았다. task setup/generate는 의존성 다운로드·생성물 변경을 포함하므로 읽기조사의 명령으로 실행하지 않았다.',
 'Cloudreve: 정상 생성자는 hashid.New이며 NewHashID가 아니다. 고정 소스의 dependency.HashIDEncoder와 WithHashIDEncoder, NewFileManager 연결을 확인했다.',
 '현재 문서의 실행 안내를 과거 하네스 성공으로 소급하지 않는다. 파일행은 고정 Git blob 기준이다.']
for case in cases:
 lines+=['',case['packet_id']+' — '+case['target'],case['conclusion'],'기존 공백: '+case['previous_gap'],'재검증 선행조건/필요 보완:']
 lines+=['- '+x for x in case['required_changes']]
 lines+=['남은 불확실성:']+['- '+x for x in case['uncertainties']]
 lines+=['고정 출처(파일·행·SHA256·원문URL):']
 for e in case['evidence']:lines+=[f"- {e['path']}:{e['line_start']}-{e['line_end']} | {e['sha256']} | {e['observation']}",e['url']]
 lines+=['공식 웹 대조:']+[w['url']+' — '+w['scope'] for w in case['web_sources']]
lines+=['','한계',*report['web_limitations'],report['excluded_work'],
 '코드 사본은 출처 보존용이며 실행가능 패키지나 전체 재현환경이 아니다. 프로젝트별 LICENSE 사본을 함께 보존했다.']
(D/'조사결과.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
dump(D/'조사산출물_검증.json',dict(scope_packets=report['scope_packets'],all_5_cases_have_pinned_line_hash_urls=True,
 pinned_source_count=len(manifest),pinned_source_hashes_verified=True,new_runtime_observations=0,
 reference_labels_statistics_manuscript_modified=False,files=[dict(path=p.name,sha256=sha(p)) for p in sorted(D.glob('*')) if p.is_file() and p.name!='조사산출물_검증.json']))
print('Read-only documentation report complete:',len(cases),'cases;',len(manifest),'pinned blobs; no application execution.')
