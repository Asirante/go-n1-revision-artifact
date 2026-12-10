"""Write source-review artifacts only; no application execution or rescoring."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
H = OUT.parent.parent
meta = [json.loads(x) for x in (OUT / 'source_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
def evidence(key, path, spans, observation):
    item = next(x for x in meta if x['local_copy'].replace('\\','/') == f'sources/{key}/{path}')
    raw = (OUT/item['local_copy']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == item['sha256']
    assert all(1 <= a <= b <= item['line_count'] for a,b in spans)
    return {**item, 'line_ranges':spans, 'observation':observation}
def ev(key,path,spans,text): return evidence(key,path,spans,text)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name, value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ledger=list(csv.DictReader((H/'최종통합/최종판정대장.csv').open(encoding='utf-8-sig')))
common={
 'review_type':'post_result_source_only_followup', 'review_date':'2026-12-10',
 'blinded':False, 'human_expert_review':False, 'model_identity':'unknown',
 'prior_results_accessed':True, 'application_execution_performed':False,
 'external_calls_performed':False, 'runtime_tests_created':False,
 'count_as_successful_execution':False, 'original_callsite_runtime_reach':'not_observed_in_this_followup',
 'satisfies_additional_execution_validation_request':False,
 'count_in_primary_validation_success_denominator':False,
 'statistical_role':'후속 소스 보조근거만; 주 검증성공 분모·통계·기존 라벨 변경 없음',
 'final_reference_label':None, 'previous_results_modified':False,
 'recommendation_scope':'고정 커밋의 원 지정 호출 단위에 대한 소스 기반 추천; 행정상 최종 라벨 변경이나 실행 검증 성공 처리 아님',
 'C2':'not_applicable_no_DB_query_from_target',
 'C3':'not_reassessed; no loop cardinality inference used',
 'C4':'not_required_for_C1_exclusion',
 'target_call_bound':None,
 'runtime_limitation':'기존 보조 helper 실행은 원 호출 도달 증거가 아니며 그 한계는 그대로 남는다. 이번 검토는 원 호출과 구체 구현을 정적으로 연결하여 C1 판단 근거를 보완한다.'
}
results=[]
def add(packet,batch,details,executor='executor_a'):
    p=H/'가림패킷'/f'{packet}.json'
    identity=json.loads(p.read_text(encoding='utf-8-sig'))
    c=H/'가림패킷'/f'{packet}_callsite.json'
    old=H/'독립검증'/batch/executor/packet/'result.json'
    prior=json.loads(old.read_text(encoding='utf-8-sig'))
    item={**common,'packet_id':packet,'target':{k:identity[k] for k in ('repository','commit','file','loop_line','call_line')},
      'callsite':json.loads(c.read_text(encoding='utf-8-sig')),
      'prior_result':{'status':prior['status'],'proposed_label':prior['proposed_label'],'path':str(old.relative_to(H)),'sha256':digest(old)},
      'prior_administrative_row':next(r for r in ledger if r['packet_id']==packet),
      'packet_sha256':digest(p),'callsite_identity_sha256':digest(c),**details}
    target=next(e for e in item['evidence'] if e['path']==identity['file'])
    assert target['sha256']==identity['full_source_sha256']
    dump(packet+'.json',item)
    results.append(item)

add('RV-003','batch01',{
 'concrete_types':['fs.WithEntity: package-level static function','entity: fs.Entity interface holding *fs.DbEntity from fs.NewEntity(*ent.Entity)','returned fs.Option: concrete fs.OptionFunc','normal consumer: *manager via NewFileManager(dep,nil) -> newStatelessFileManager'],
 'call_propagation':[
  'SlaveCreateArchiveTask.Do:625 -> fs.WithEntity(entity):530-534 returns a closure; no Entity method is invoked.',
  'Enclosing GetEntitySource:315-319 applies options; fs.OptionFunc.Apply:432-434 calls the exact closure, which only assigns o.Entity=e.',
  'GetEntitySource:326-329 uses the supplied Entity and skips its fallback GetEntity fetch. Remaining policy/driver/source work belongs to the enclosing call; not a callee of WithEntity.'
 ],
 'C1':'X', 'DB_access_from_designated_call':'none; neither immediate option construction nor the returned closure reads or writes a DB',
 'pure_conversion':False,'other_effects':'closure allocation/capture and later in-memory option field assignment',
 'recommended_label':'아님', 'recommendation_basis':'C1 불충족을 고정 원 호출 및 옵션 소비 경로로 확인; 인터페이스 Entity를 보관할 뿐 메서드 호출·사용자 콜백·DB 호출 없음',
 'source_closure_status':'closed_for_designated_call_including_returned_option_application',
 'limitations':['압축 작업 전체, GetEntitySource의 모든 다른 분기 또는 io.Copy의 DB·파일·원격 I/O 부재를 주장하지 않는다.','원 Do 함수의 실행 도달 및 정상 입력별 빈도는 검증하지 않았다.'],
 'evidence':[
  ev('cloudreve','pkg/filemanager/workflows/archive.go',[[565,577],[614,632]],'원 지정625는 GetEntitySource624의 인자인 WithEntity 호출이며 entity는 NewEntity로 생성된다.'),
  ev('cloudreve','pkg/filemanager/fs/fs.go',[[335,340],[432,434],[529,534],[744,750]],'구체 wrapper·OptionFunc·Apply·closure 전체가 닫힌다.'),
  ev('cloudreve','pkg/filemanager/manager/manager.go',[[154,185],[194,196]],'nil user인 정상 slave 호출에서 stateless *manager 및 *fs.FsOption 생성.'),
  ev('cloudreve','pkg/filemanager/manager/entity.go',[[315,345]],'option 적용과 Entity fallback 조회의 분기; enclosing operation과 대상 옵션 생성 구분.')
 ]
})
add('RV-035','batch02',{
 'concrete_types':['urls: []*fs.URI; loop url: *fs.URI','fs.URI.U: *net/url.URL','URL.User: *net/url.Userinfo; local output: strings.Builder'],
 'call_propagation':[
  'GetDirectLink(ctx, urls ...*fs.URI):117 -> (*fs.URI).String:111-113 -> (*net/url.URL).String:798-872.',
  'URL.String uses concrete Userinfo getters/String, EscapedPath/EscapedFragment, escape/unescape/validEncoded and strings.Builder operations.',
  'URL components are strings and concrete Userinfo, without user-implemented Stringer/driver/hook dispatch. The result is passed to ae.Add; earlier fs.Get/policy-driver work is not called by String.'
 ],
 'C1':'X','DB_access_from_designated_call':'none in pinned application plus inspected installed Go standard library; string assembly/escaping only',
 'pure_conversion':True,'recommended_label':'아님',
 'recommendation_basis':'정적 수신자와 내부 구체 URL 필드가 확정되며 지정 문자열 변환 호출에는 새 DB 읽기가 없다.',
 'source_closure_status':'closed_to_standard_string_and_memory_operations_for_inspected_Go_source',
 'limitations':['원 getEntityPolicyDriver 오류 분기의 실제 도달은 관측하지 않았다.','Cloudreve go.mod는 go1.26.0 및 toolchain go1.26.5를 기재하지만 확인한 설치 표준 라이브러리는 go1.27.1이다. 실제 배포 바이너리의 도구체인은 확인하지 않았다. 추천은 고정 앱 코드와 기록한 표준 라이브러리 구현 범위다.','nil 포인터에 의한 실패나 주변 파일·정책 조회를 새 DB 읽기 부재의 반례 또는 지정 호출의 DB 접근으로 혼합하지 않는다.'],
 'evidence':[
  ev('cloudreve','pkg/filemanager/manager/entity.go',[[60,75],[113,119]],'반복 수신자는 *fs.URI이며 정확한 대상은117줄 url.String()이다.'),
  ev('cloudreve','pkg/filemanager/fs/uri.go',[[3,9],[40,58],[111,113]],'concrete *url.URL 필드 및 직접 String 위임.'),
  ev('stdlib','src/net/url/url.go',[[106,178],[194,249],[276,307],[331,364],[687,724],[750,758],[798,872]],'URL.String 및 데이터 변환 하위 함수; 앱 콜백이나 DB API 호출 없음.'),
  ev('cloudreve','go.mod',[[1,5]],'앱 Go 지시문과 toolchain 선언.'),
  ev('stdlib','VERSION',[[1,2]],'실제로 확인한 설치 Go 소스 버전.')
 ]
})
add('RV-103','batch03',{
 'concrete_types':['m.newPipe returns *manager.pipe allocated as &pipe','pipe.stopped and pipe.withErrors: sync/atomic.Bool','pipe.wg: *sync.WaitGroup'],
 'call_propagation':[
  'scanCampaigns:465 receives p from newPipe:27,50-74; error exits that iteration. Queue default branch481 calls concrete (*pipe).Stop(false).',
  'Stop:161-172 reads p.stopped.Load; returns if already true; false argument skips withErrors.Store; otherwise p.stopped.Store(true). atomic.Bool methods operate on uint32 memory.',
  'Stop does not invoke cleanup or start a goroutine. newPipe earlier starts a goroutine waiting on wg, and the distinct subsequent call482 p.wg.Done releases it.',
  'cleanup:192-244 can perform DB work independently. It updates counts, checks stopped, and its ordinary GetCampaign read is after the stopped-return branch. This surrounding lifecycle is not a transitive function call of Stop(false).'
 ],
 'C1':'X','DB_access_from_designated_call':'none; only atomic memory load/store; no SQL, store interface, callback, goroutine start or cleanup call',
 'pure_conversion':False,'other_effects':'mutates an in-memory stop flag; may influence later worker/cleanup behavior',
 'recommended_label':'아님',
 'recommendation_basis':'호출 수신자를 newPipe의 구체 *pipe까지 연결하고 Stop 본문 전체를 확인하여 지정 호출의 C1 불충족을 소스로 입증한다.',
 'source_closure_status':'closed_to_atomic_memory_operations_for_designated_call',
 'limitations':['원 queue-full 분기의 실행 성공·빈도는 입증하지 않았다.','상태 변경은 후속 처리에 영향을 주므로 순수 함수 또는 앱 전체 DB 무접근이라고 표현하지 않는다. 비동기 cleanup 및 다른 store 호출의 효과를 지정 Stop 호출의 직접·전이 호출과 구분한다.','listmonk go.mod는 go1.26.1이며 확인한 표준 라이브러리는 go1.27.1이다. 실제 배포 바이너리의 도구체인은 확인하지 않았다.'],
 'evidence':[
  ev('listmonk','internal/manager/manager.go',[[450,486]],'지정481 Stop과 별도482 Done, 외부 주기 루프 및 내부 campaigns 루프.'),
  ev('listmonk','internal/manager/pipe.go',[[13,24],[27,75],[158,172],[189,244]],'구체 생성자, Stop 전체, 별도 goroutine/cleanup DB 작업.'),
  ev('stdlib','src/sync/atomic/type.go',[[9,22],[32,38]],'atomic.Bool은 uint32 메모리 값의 LoadUint32/StoreUint32 wrapper.'),
  ev('listmonk','go.mod',[[1,3]],'앱 Go 지시문.'),
  ev('stdlib','VERSION',[[1,2]],'확인한 표준 라이브러리 버전.')
 ]
})
add('RV-022','batch02',{
 'concrete_types':['dbfs.WithRequiredCapabilities is a package-level static function','argument is NavigatorCapabilityDownloadFile, a named int constant','returned fs.Option contains concrete dbfs.optionFunc; normal consumer *dbfs.DBFS'],
 'call_propagation':['GetDirectLink:71 -> dbfs.WithRequiredCapabilities:127-131 returns closure over capabilities slice.','Normal manager construction sets fs to dbfs.NewDatabaseFS -> *DBFS; DBFS.Get:371-375 calls dbfsOption.apply -> optionFunc.Apply -> closure assigns o.requiredCapabilities.','The later DBFS.Get navigator work is outside the option constructor and its callback.'],
 'C1':'X','DB_access_from_designated_call':'none; closure construction and subsequent assignment only',
 'pure_conversion':False,'other_effects':'creates an option closure; later assigns a capability slice to an option field',
 'recommended_label':'아님','recommendation_basis':'원 지정71줄은 DB 조회인 enclosing fs.Get68줄이 아닌 정적 옵션 생성이며 반환 콜백도 단순 필드 대입이다.',
 'source_closure_status':'closed_for_designated_call_including_returned_option_application',
 'limitations':['과거 원 호출 후 nil hash encoder 실패는 그대로 미완료 실행으로 보존한다.','이 추천은 지원하지 않는 파일시스템 authority 또는 깨진 하네스 입력을 정상 앱 입력으로 인정한 결과가 아니다.','실제 DBFS.Get 및 주변 파일 조회의 DB 접근 부재를 주장하지 않는다. enum 값 개수를 반복 상한으로 사용하지 않는다.'],
 'evidence':[
  ev('cloudreve','pkg/filemanager/manager/entity.go',[[60,75]],'지정 WithRequiredCapabilities와 enclosing Get을 구분한다.'),
  ev('cloudreve','pkg/filemanager/fs/dbfs/options.go',[[9,30],[33,53],[126,131]],'구체 optionFunc 생성·적용·필드 대입 전체.'),
  ev('cloudreve','pkg/filemanager/manager/manager.go',[[154,172]],'정상 사용자 manager의 fs 생성 경로.'),
  ev('cloudreve','pkg/filemanager/fs/dbfs/dbfs.go',[[45,65],[371,380]],'구체 DBFS 및 옵션 실행 이후 navigator 처리가 별도임을 확인.'),
  ev('cloudreve','pkg/filemanager/fs/dbfs/navigator.go',[[62,62],[80,88]],'지정 인자는 int 계열 상수이며 사용자 콜백이 아니다.')
 ]
},executor='executor_b')
registry=(OUT/'RV-088_registry_search.txt').read_text(encoding='utf-8')
registry_meta=json.loads((OUT/'RV-088_registry_search.json').read_text(encoding='utf-8'))
assert digest(OUT/'RV-088_registry_search.txt')==registry_meta['sha256']
add('RV-088','batch03',{
 'concrete_types':['migrations: []Migration initialized by 36 NewMigration calls','each NewMigration returns *migration','Migration.Description dispatches to (*migration).Description returning the description string field'],
 'call_propagation':['Migrate:179 indexes the package migrations slice;180 invokes Description on that entry.','All36 entries at78-113 are constructed by NewMigration69-70, whose sole result is &migration. Description54-56 only returns m.description.','Stored migrate callbacks are invoked only through Migrate59-60 by the distinct call181. Description does not call them.'],
 'C1':'X','DB_access_from_designated_call':'none; field getter for every registered concrete implementation',
 'pure_conversion':True,'recommended_label':'아님',
 'recommendation_basis':'등록 집합36개 전체가 단일 구체 *migration 생성자를 사용하며 정상 고정 앱에서 집합을 교체하는 경로가 발견되지 않아 Description의 C1 불충족이 닫힌다.',
 'source_closure_status':'closed_registered_dispatch_set_in_pinned_normal_application',
 'registry_closure':{'registered_entries':36,'all_factories':'NewMigration','only_concrete_type':'*migration','Description_implementations':1,'GetMigrations_production_callers':0,'search_artifact':'RV-088_registry_search.txt','search_sha256':registry_meta['sha256'],'search_command':registry_meta['command'],'finding':'package variable migrations의 정의·사용 검색에서 초기화 이후 재대입/append/요소교체 없음. GetMigrations는 슬라이스를 그대로 반환하지만 고정 운영 코드에 호출자가 없다.'},
 'limitations':['GetMigrations가 내부 슬라이스를 반환하므로 임의 외부 코드가 새로 연결되어 요소를 교체하는 일반 라이브러리 사용까지 보장하지 않는다. 결론은 고정 정상 앱이다.','기존 순차 migration N20 실패 및 원 실행 검증 미완료는 유지한다.','Migrate callbacks 및 버전 저장에는 DB 작업이 있으나 지정 Description getter의 호출 경로가 아니다.','36개 등록 집합을 닫힌 dispatch 증거로 사용했으며 B<20 배제나 새 C3 판정으로 사용하지 않았다.'],
 'evidence':[ev('answer','internal/migrations/migrations.go',[[33,71],[76,118],[141,144],[176,195]],'인터페이스·단일 getter·모든 등록·공개 반환·원 지정 호출 및 별도 DB migration 경계.')]
},executor='executor_b')
add('RV-018','batch02',{
 'concrete_types':['formatActivity(activityType string): package-level static function','result types: bool and string','all compared or returned named values are string constants'],
 'call_propagation':['GetObjectTimeline:133 obtains config before the target;139 extracts a string component.141 calls the fixed formatActivity function.','formatActivity:433-449 only compares its string argument to constants and returns a boolean plus a string; it calls no functions.','The earlier config read and later comment/user-info processing do not occur inside the designated formatActivity call.'],
 'C1':'X','DB_access_from_designated_call':'none for any string argument; no function call, interface dispatch, callback, DB handle or context in the complete target body',
 'pure_conversion':True,'recommended_label':'아님',
 'recommendation_basis':'정적 지정 함수 전체가 문자열 비교·선택뿐이므로 fake config ID 매핑에 의존하지 않고 소스로 C1 불충족을 확인한다.',
 'source_closure_status':'closed_complete_static_function_body_and_constant_definitions',
 'runtime_limitation':'과거 synthetic Config ID1->question.edited 실행의 비정상 입력 한계는 그대로 남는다. 이를 정상 원호출 실행 완료로 승격하지 않는다.',
 'limitations':['정상 config ID 및 초기 데이터 연결의 실제 실행 도달을 새로 입증하지 않았다.','GetObjectTimeline 전체나 다른 지정 호출의 N+1 여부를 판정하지 않는다.','새 실행 성공 또는 심사 요구 추가 실행 검증 충족으로 계수하지 않는다.'],
 'evidence':[
  ev('answer','internal/service/activity/activity.go',[[109,145],[433,449]],'원 지정 정적 호출 및 함수 전체; 입력 string에 따라 순수 분기 반환.'),
  ev('answer','internal/base/constant/acticity.go',[[20,37]],'참조하는 activity 값들이 const 문자열임을 확인.')
 ]
},executor='executor_b')
dump('completion.json',{
 'fixed_targets':[r['packet_id'] for r in results],'completed':len(results),
 'recommended_labels':{r['packet_id']:r['recommended_label'] for r in results},
 'basis':'source_only_C1_exclusion; not successful original-callsite execution',
 'evidence_references_validated':sum(len(r['evidence']) for r in results),
 'source_manifest_records':len(meta),
 'original_callsite_source_hashes_match_packets':True,
 'runtime_execution_count':0,'blinded':False,'human_expert_review':False,
 'satisfies_additional_execution_validation_request':False,
 'count_in_primary_validation_success_denominator':False,
 'prior_ledger_sha256':digest(H/'최종통합/최종판정대장.csv'),
 'prior_files_hashes_verified_unchanged':all(digest(H/r['prior_result']['path'])==r['prior_result']['sha256'] for r in results),
 'AGENTS':'출력 경로의 모든 상위 경로 및 세 고정 Git tree에서 AGENTS.md 없음',
 'incidental_exposure':['기존 result.json에 테스트 파일명 및 과거 helper 로그 문구가 포함되어 읽음; 원 테스트 파일이나 하네스는 읽거나 실행하지 않음','운영·표준 라이브러리 소스 주석의 테스트 및 go:generate 언급을 보았으나 실행하지 않음','Go 위치 확인을 위해 이전 허용 후속 검토의 외부 소스 manifest를 읽음; 다른 대상의 판정은 읽지 않음'],
 'read_failures':['Cloudreve pinned AGENTS.md absent','/usr/local/go/VERSION absent; actual /home/researcher/.local/go/VERSION read successfully','non-login WSL command -v go returned no path; no Go executable run'],
 'result_hashes':{r['packet_id']:digest(OUT/(r['packet_id']+'.json')) for r in results}
})
print(json.dumps({'completed':len(results),'evidence_refs':sum(len(r['evidence']) for r in results),'execution_count':0,'output':str(OUT)},ensure_ascii=False))
