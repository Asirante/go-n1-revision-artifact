"""Non-blinded source review. C3 findings are NOT final N+1 labels."""
from prepare import *
from collections import Counter

direct={
 'V040':('작은 강제 상한',3,'sqlite.go:100–116의 지역 maxRetries=3과 i<maxRetries를 확인했다. 오류 조기 반환은 상한을 줄인다.'),
 'V061':('코드 고정 목록',1,'migrations/v7.go:26–35의 지역 builders 리터럴 1개를 그대로 순회한다.'),
 'V133':('코드 고정 목록',17,'CompatibleChannels 고정 17개 중 Azure를 건너뛰어 대상 호출은 16회이다. batch01 RV-004의 고정 소스·실행 근거와 일치한다.'),
 'V134':('코드 고정 목록',2,'vote_service.go:264–304 전체 함수에서 actions는 nil 또는 1·2개 리터럴이다. 루프 중 길이 변경이 없다.'),
 'V225':('코드 고정 목록',2,'spam.go의 전략은 init에서 EmailVerifyStrategy·CaptchaStrategy 두 개를 등록한다. PostFrequencyStrategy 등록은 주석이다.'),
 'V234':('코드 고정 목록',1,'migrations/v8.go:26–34의 지역 builders 리터럴 1개를 그대로 순회한다.'),
 'V237':('코드 고정 목록',3,'migrations/v17.go:76–81의 지역 defaultConfigTable 리터럴 3개를 순회한다.'),
 'V262':('코드 고정 목록',1,'seedForLanguage의 언어 분기 두 곳 모두 Categories 리터럴 1개를 반환한다. 이 결과를 초기 마이그레이션에서 순회한다.'),
 'V264':('운영 호출 경로 상한',2,'비공개 handleClient의 운영 호출은 인자 0·1·2개이다(authentication.go:66,73,78,100). 이 고정 저장소 운영 경로에 한정한다.'),
 'V269':('반환 길이 강제 상한',1,'UserRegisterByEmail:491–575 전체 반환 경로를 확인했다. nil 또는 새 errFields에 1개 추가 직후 반환한다.'),
 'V270':('코드 고정 목록',4,'reading_time.go:68–80의 지역 배열 리터럴 4개를 순회한다.'),
}
notes={
 'V001':'라우트 등록 호출 8개와 r.Routes() 순회를 확인했다. 라우터에 이미 들어온 목록·그룹의 의미를 포함한 최종 폐쇄성은 별도 확인한다.',
 'V011':'가변 슬라이스 포인터를 인자로 받으며 저장소에서 운영 호출 연결을 찾지 못했다. runtime.Router라는 형식명만으로 고정 목록을 확정할 수 없다.',
 'V032':'고정 router 생성 경로에서 추가 콜백은 1개이며 삭제 콜백 2개와 구분된다. 기존 근거의 수치 2를 1로 정정한다. 등록 객체의 운영 범위는 별도 기록한다.',
 'V043':'의존성 목록은 dependsOn(exporter) 반환이다. 반환 구현과 exporter 등록 집합의 폐쇄성을 확인해야 한다.',
 'V049':'채널 수신 반복에는 20 미만 상한이 없다. 스트리밍으로 미리 일괄 조회하기 어렵다는 설명은 C4 근거이며 C3 상한 근거로 쓰지 않는다.',
 'V050':'옵션 가변 인자라는 문법만으로 길이가 고정되지는 않는다. 모든 운영 호출처의 옵션 생성 경로 확인이 필요하다.',
 'V069':'queue.New의 opts는 가변 인자다. 선언부 자체에 상한은 없으며 운영 호출별 옵션 개수를 확인해야 한다.',
 'V091':'운영 Scopes 호출 1~2개 근거는 확보했으나 외부 GORM Scopes와 분리한 전체 인터페이스 호출 범위를 확인해야 한다.',
 'V093':'정적 권한 목록 22개와 B<20은 다른 제외 이유다. 직접 Update 호출이므로 최종 반복 쓰기/C1 분류도 별도로 확인해야 한다.',
 'V095':'CreateUploadSession의 opts 가변 인자와 알려진 호출의 옵션 1개를 구분한다. 특정 호출 개수로 메서드 자체 전역 상한을 주장하지 않는다.',
 'V096':'spec.fkCols의 정적 표 정의를 확보했다. 입력 row의 길이가 아니라 선택된 spec의 생성·변경 경로를 연결해야 한다.',
 'V097':'responseOk 실행 직후 return한다. 해당 호출은 함수 호출당 최대 1회이나 challengeMap 반복문 전체 길이의 상한을 증명한 것은 아니다.',
 'V111':'f.Editor는 WithMultiple로 늘릴 수 있고 별칭 확장 후 대입된다. 실제 운영 입력 1개라는 사실과 대상 함수 재호출 범위를 함께 확인해야 한다.',
 'V121':'UpgradePatches 등록 코드가 출처다. 지역 루프만으로 고정 목록이라고 하지 않고 등록 목록 및 변경 경로와 연결한다.',
 'V130':'Delete의 path는 슬라이스 인자다. 알려진 호출에서 URI 1개를 전달한다는 사실만으로 전체 운영 호출 상한을 확정하지 않는다.',
 'V137':'VoteService의 createVoteOperationInfo 경로에서는 getActivities가 최대 2개를 만든다. 다른 VoteOperationInfo 생성·전달 경로를 포함한 폐쇄성 확인이 남는다.',
 'V139':'설정 경로에서 읽은 Go 파일을 ParseFile한 AST이다. 입력 파일의 인자 수를 컴파일된 고정 목록의 길이로 취급할 수 없다.',
 'V145':'ko.Slices("smtp")는 설정에서 읽는다. 정적 배포 설정이라는 연구 범위와 수치로 강제된 길이 상한은 별개다.',
 'V147':'V137과 같은 최대 2개 생성 경로를 공유하지만 별도 대상 호출이다. 원소의 Rank 변경은 목록 길이 변경과 구분한다.',
 'V149':'마이그레이션 등록 목록과 ExpectedVersion(len(migrations))을 연결해야 한다. 버전 값이 바뀌는 반복과 고정 등록 집합을 구분한다.',
 'V150':'Update의 opts는 가변 인자다. 알려진 고정 옵션 호출만으로 전체 입력 영역의 길이를 정하지 않는다.',
 'V154':'getAndParseBuckets 반환을 순회한다. 설정에서 온 버킷 목록이라는 점만으로 고정 길이를 보장하지 않는다.',
 'V157':'호출부 GetFollows(...,10)와 서비스의 Limit(limit), 결과당 한 번 append를 확인했다. 저장소·조건 빌더의 제한 적용까지 연결하면 해당 경로 B=10 근거가 된다.',
 'V158':'pathMap의 dsts를 순회한다. 성공 시 반환해도 앞선 실패가 반복될 수 있어 호출 최대 1회라는 근거가 되지 않는다. 설정 매핑 길이도 별도 확인한다.',
 'V163':'RegisterApis는 가변 인자를 받는다. 운영 등록 호출들의 리터럴과 확장 인자·외부 플러그인 범위를 확인해야 한다.',
 'V165':'잘못된 UUID 분기에서 return c.Render한다. 대상 호출 최대 1회와 요청 ListUUIDs의 가변 길이를 구분한다.',
 'V166':'err.Error는 오류 반환문 안에서 호출된다. 대상 호출 최대 1회와 이메일 반복문의 길이를 구분한다.',
 'V167':'삭제 콜백 등록은 router.go:119–120 두 개이다. 추가 콜백 한 개를 검사한 V032와 혼동하지 않는다.',
 'V168':'운영 health.Register는 고정 이름 1곳이다. Register는 중복 이름을 거부한다. 저장소 밖 등록을 허용하는 라이브러리 전체 영역으로 확장하지 않는다.',
 'V171':'toRun의 출처는 getPendingMigrations다. migList와 필터 결과를 연결하여 고정 등록 집합임을 확인한다.',
 'V172':'같은 루프의 CheckRef와 오류 전용 호출을 구분해야 한다. 오류 뒤 return하는 호출의 제한을 루프 내 모든 호출에 적용하지 않는다.',
 'V187':'if 조건의 GetName과 분기 안 GetName·Rename·Remove는 실행 횟수가 다르다. break가 있다는 이유로 조건식 호출까지 최대 1회라고 할 수 없다.',
 'V194':'c.Algorithms는 구조체 필드다. 초기 기본 목록과 설정/필드 대입 경로를 확인해야 한다. MD5 변환의 C1은 별도 문제다.',
 'V200':'c.Algorithms가 비면 반환한다. 비어 있지 않은 경우에는 입력 길이와 대입 경로를 확인해야 하며 기본 목록만으로 전역 고정을 주장하지 않는다.',
 'V203':'공통 미들웨어 목록의 등록·변경 경로를 확인해야 한다. 실행 루프는 길이 상한을 직접 강제하지 않는다.',
 'V205':'로그인 사용자별 별칭을 넘기는 알려진 운영 경로에서는 affectedUsers 한 명이다. DeleteMulti가 받는 일반 임의 슬라이스와 이 경로를 구분한다.',
 'V207':'오류 응답 후 즉시 return하는 대상은 호출당 최대 1회다. 요청 이름 목록의 길이와는 별개다.',
 'V209':'TEXT+UNIQUE(user_id,key)는 열거형 7개 이내를 강제하지 않는다. 모든 쓰기·값 검증 경로 없이 B=7을 확정할 수 없다. Rows.Next/Scan의 C1을 별도로 확인한다.',
 'V214':'fields는 플러그인의 UserConfigFields()에서 온다. 인터페이스 반환이므로 고정 코드 필드 목록인지 생성 구현 확인이 필요하다.',
 'V219':'알려진 thumbnail 호출은 옵션 하나다. 해당 경로의 근거와 CheckCapability 가변 인자 메서드의 전체 입력 범위를 구분한다.',
 'V220':'PageSize=5 생성 경로 및 조회 구현의 limit 적용을 함께 연결해야 한다. 반환 후 answerlist가 늘어나는지도 확인한다.',
 'V222':'data.P2psubs는 데이터 파일에서 읽은 목록이다. 예시 파일의 현재 크기와 코드로 강제된 길이 상한은 다르다.',
 'V254':'InitData의 inits는 인자다. RegisterInit 목록·정렬·전달 경로를 연결하고 외부 초기화기 범위를 명시해야 한다.',
 'V268':'라우트 미들웨어 등록과 공통 미들웨어(V203)를 구분한다. 등록 함수의 확장 인자·런타임 변경 범위를 확인한다.',
}
excerpts=json.loads((HERE/'C3_우선대상_코드발췌.json').read_text(encoding='utf-8'))
rows=[]
for e in excerpts:
    case=e['case_id'];p=HERE/'고정코드'/e['repo'].replace('/','__')/e['file']
    known=case in direct
    kind,bound,note=direct[case] if known else ('구조·출처 후속 확인','',notes[case])
    rows.append(dict(case_id=case,repo=e['repo'],file=e['file'],loop_line=e['loop_line'],source_sha256=sha(p),
        review_scope='비가림 관리자 고정 코드 검토',C3_status='지정 범위 제외 근거 확인' if known else '추가 연결·범위 확인 필요',
        basis_type=kind,bound=bound,source_review_note=note,final_label_changed=False))
writecsv(R/'C3_우선55반복문_코드검토.csv',rows)
counts=Counter(r['C3_status'] for r in rows)
dump(HERE/'C3_우선코드검토_집계.json',dict(time=stamp(),loops=len(rows),status_counts=dict(counts),
    additional_pinned_files=184,old_votes_reconciled=2577,scope='113 prior-C3-X/structural candidates across55 loops; not all859 eligible units',
    final_labels_changed=0))
(R/'13_C3_근거구분_검토기록.txt').write_text('\n'.join([
    'C3 근거 구분과 우선 코드 검토 — '+stamp(),
    '원 판정 859단위×3모델=2,577개는 최종표 AI 열과 모두 일치했다.',
    '기존 C3-X 또는 구조 판정 관련 113단위·55반복문의 고정 코드를 읽고, 11개 저장소의 관련 파일 184개를 추가 확보했다.',
    *[f'- {k}: {v}개 반복문' for k,v in counts.items()],
    '', 'C3 제외 근거가 확인되었다고 해당 단위의 최종 참조 라벨 검증이 끝난 것은 아니다.',
    '표집된 가림 검증과 이 비가림 코드 검토를 구분한다. 기존 원판정·최종 라벨은 바꾸지 않았다.',
    '', '혼동을 피할 구분',
    '1. 코드에 닫힌 목록은 크기와 무관한 고정 출처이다. 작은 운영 상한 B<20과 별도 기록한다.',
    '2. 설정 목록·가변 인자·열거형·유일성 제약만으로 길이 상한을 확정하지 않는다.',
    '3. return/break 직전의 특정 호출 최대 1회는 반복문 전체 길이의 상한과 다르다. 같은 줄·같은 루프의 다른 호출로 확대하지 않는다.',
    '4. 스트리밍·읽기-수정-쓰기 등 일괄 조회 방해 구조는 C4와 연결한다. C3 상한 근거로 대신하지 않는다.',
    '5. 고정된 저장소의 실제 운영 호출 범위와 공개 함수가 이론적으로 받을 수 있는 모든 외부 입력을 구분한다.',
    '', '남은 작업',
    '우선 집합 밖의 단위까지 C3 공통 기준 적용을 확인하고, C1/C2/C4를 함께 고려해 영향 라벨을 확정해야 한다.',
    '55반복문 또는 113단위 검토를 859개 전체의 상한 증명 완료로 표현하지 않는다.',
    '상세 근거: C3_우선55반복문_코드검토.csv, dashboard/revision/C3_호출출처_추적/',
])+'\n',encoding='utf-8')
log('C3 우선55반복문 고정코드 검토 기록',{'reviewed_loops':len(rows),'status_counts':dict(counts),'final_labels_changed':0})
print(json.dumps(dict(counts),ensure_ascii=False))
