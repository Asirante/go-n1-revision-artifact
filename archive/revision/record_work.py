"""Append/update identifiable work records; never alter old label files."""
from prepare import *

ledger=B/'변경_검증대장.csv'
with ledger.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f);fields=reader.fieldnames;records=list(reader)
items=[
 ('REV-20261210-01','R3-02c','원자료 보존','원본 위치에 분산','865파일 사본·해시 및 저장소 커밋 보존','근거 유실 방지','원자료_파일목록.json','원자료 사본','없음','해시·고정 커밋 대조','22개 저장소 커밋 일치','완료'),
 ('REV-20261210-02','R1-01a;R3-02a2;R5-01c','기준 계산 재현','저장된 기존 통계','A 4행+B 216행 별도 사본 재계산','수정 전 기준선 확보','기준통계_재현결과.json','기준 통계','없음','220행 바이트 대조','220/220 일치; 라벨 정확성 검증은 아님','완료'),
 ('REV-20261210-03','R1-01a;R5-01a','기존 실행 근거 재검사','보관 SQL·커버리지 로그','49단위 98실행 재채점','기존 근거의 재사용 가능성 확인','실행로그_재채점결과.json','보관 실행 근거','없음','기존 분석기 재실행·원본 해시','98/98 일치; 3,106개 원본 해시 유지','완료'),
 ('REV-20261210-04','R1-01c;R5-01d','비교 조건 검토','실패·API 범위 차이 설명 보강 필요','100개 출력 해시 및 성공 저장소 범위 가중 점추정','비교 범위 명확화','비교조건_대조결과.json','방법·결과 보완안','보조 점추정만 추가','동일 라벨·기록된 출력 대조','100/100 일치; 조건부 점추정 확보','근거 완료·원고 반영 대기'),
 ('REV-20261210-05','R3-01a;R3-01b','C3 기준·영향 검토','AI와 실행 기준 차이','공통 운영 기준 v1·전체 위치 선별·17개 우선 근거 검토','정의 변경과 기존 오류 분리','C3_전체선별_결과.json','C3·참조 라벨','아직 없음','1,622단위/356루프 고정 AST 연결','위치 연결 완료; 859개 상한 검토는 미완료','진행 중'),
 ('REV-20261210-06','R3-02a1;R5-01a','추가 검증 표집','합의 라벨 독립 검증 없음','양성69 전수·음성355 중60 고정 추출','양성과 음성 모두 검증','검증표집_고정.json','추가 검증 표본','없음','시드·포함확률·가림 패킷 해시 보존','129개/86사례; 실패 대체 없음','표집 완료·검증 진행 중'),
 ('REV-20261210-07','R3-02a1;R5-01a','실행 준비 점검','재귀 분기 도달 불명확','3입력경로×3N×2회 실제 실행','테스트 도달과 귀속 점검','신규실행_관측검증.json','비가림 기술 점검','없음','18실행·72관측·412원본 Go 파일 대조','모두 통과; 가림 오류율에 포함하지 않음','완료'),
 ('REV-20261210-08','R1-01a;R3-02a1;R5-01a','가림 실행·품질 검토','실행 패킷만 준비','새 문맥 실행2·검토1 역할 분리','실행 근거 기반 추가 검증','가림검증_진행집계.json','129개 표본','최종 통합 전 변경 없음','호출 도달·SQL 귀속·C1~C4·재시도 대조','단위별 진행 집계 참조; 원 라벨 미변경','진행 중'),
 ('REV-20261210-09','R3-02b','독립성 해석 보완','개발 중복과 중간 확인 이력 존재','IV.2에 탐색적 평가 범위 명시','현재 근거 범위 명시','원고_진행본_검증.json','원고작업의 클린·수정표시 진행본 IV.2','없음','본문·수치 토큰·원본 해시 대조','진행본 반영; PDF 렌더링과 최종 수치 반영 미완료','부분 완료'),
 ('REV-20261210-10','R3-02c','재현 자료 제공 준비','공개 접근 위치 없음','238파일 로컬 ZIP·해시','검토 가능한 제공 후보 작성','재현자료_후보묶음_검증.json','재현 자료','없음','ZIP 목록·해시 대조','로컬 묶음만 완료; 외부 공개 미완료','부분 완료'),
 ('REV-20261210-11','R1-01a;R3-02a1;R5-01a','원 AI 판정 보존 확인','원근거 존재 여부 점검 필요','859단위×3 원판정과 최종표 AI열 대조','원판정 유지 및 C3 검토 단서 확보','원판정_대조결과.json','원판정 근거','없음','42 CSV·2,577판정 대조','불일치0; C3 우선113단위·55루프','완료'),
 ('REV-20261210-12','전체','제출 기준본 확정','최상위 HWP의 제출 여부 확인 필요','사용자가 교수님 전달 업로드본임을 확인','수정 전후 비교 기준 고정','제출기준본_확정.json','최상위 MSDIQ_20261027.hwp 보존 사본','없음','사용자 확인·수정 날짜·SHA-256 보존','원본 미변경; 비교 기준 확정','완료'),
 ('REV-20261210-13','R1-01b;R1-01c;R3-02b','원고 진행본 작성','제출 HWP·편집 HWPX 보존','클린본·파란색 수정표시본에 두 문단 보완','평가 범위 및 도구 비교 조건 명시','원고_진행본_검증.json','원고작업/ IV.2·V.2','없음','본문·표 텍스트 및 그림 4개 해시·ZIP/XML 검증','텍스트와 그림 일치; 렌더링 검증 미완료','부분 완료'),
 ('REV-20261210-14','R3-01c;R3-02a2;R5-01c;R5-01d','수정 통계 계산 준비','원 통계 스크립트가 기존 수치를 단언','별도 입력 경로·수정 데이터 계산 옵션 추가','원 표집 설계와 비교 출력을 유지한 재계산 준비','수정라벨_계산준비_검증.json','recompute_revision.py','실제 연구 수치 변경 없음','기존 220행 재현·합성 라벨 1개 변경 계산 확인','자가검사 통과; 합성 결과는 연구 결과 아님','계산 준비 완료'),
 ('REV-20261210-15','R5-01b','오류율 불확실성 계산 준비','검증 미확정 사례의 처리 필요','원 합의층 유지·미확정 포함 구간 계산','성공 사례만으로 오류율을 낮게 추정하지 않음','오류율_집계방법_자가검사.json','validation_error_statistics.py','실제 오류율 아직 미산출','유한모집단 구간·전수 경계·미확정 경계 검사','자가검사 통과; 최종 판정 대장 필요','계산 준비 완료'),
 ('REV-20261210-16','R3-01a;R3-01b','C3 영향 범위와 보완 출처 검토','원 C3 제외 단서와 실행 양성 범위 분산','조건부 영향 156단위 선별·추가75개 출처 검토 배정','정의 통일의 영향 범위를 추적','C3_변경영향_조건부선별.json','C3_보완출처검토','최종 라벨 변경 없음','원 기준 유지 조건·대상 중복·고정 코드 근거 대조','129개 실행 표본과 보완 출처 검토는 별도 집계','진행 중'),
 ('REV-20261210-17','R3-02a1;R5-01a','자동 분류 중단 기록','RV-054 준비 중 자동 보안 분류로 턴 중단','054 및 같은 경로076·086·113·117 미검증 보존','제어 중단을 실행 실패·음성으로 오인하지 않음','독립검증/batch03/executor_b/자동분류_중단기록.json','고정 표본 129개','없음','실행 로그 및 에이전트 상태 확인','재시도·대체 없이 분모 유지; 별도 허용 사례 진행','기록 완료'),
 ('REV-20261210-18','R3-02a2;R5-01c;R5-01d','미확정 사례 영향 범위 계산 준비','미확정 사례를 임의로 음성 처리할 수 없음','허용 범주별 성능 점추정 최소·최대 계산 함수','미확정 처리에 따른 도구 비교의 변화 점검','미확정_지표범위_자가검사.json','unresolved_metric_bounds.py','실제 지표 미산출','합성60사례 모든 조합 직접 계산 대조','차이0; 표집 신뢰구간과 구분','계산 준비 완료'),
 ('REV-20261210-19','R3-01b;R3-02a2;R5-01b','라벨 통합 초안','실행자 제안과 품질 검토 완료48개','원 기준의 대표 읽기 경로와 C4 출처를 적용한 관리자 초안','주변 쓰기만으로 읽기 경로를 제외하지 않음','라벨통합_관리자검토/batch01_02_통합판단_초안.json','최초48개 근거','원 라벨 변경 없음','실행·품질 검토 해시·혼합 경로 추가 근거 대조','단위별 초안·이전판 보존; 같은 행/키 RMW 추가 대조; 원 라벨 비교·최종 적용 전','통합 초안'),
 ('REV-20261210-20','전체','진행률 표시','단계와 단위 수 중심 현황','단계 위치와 세부 비율·퍼센트를 구분해 자동 표시','사용자가 실제 진행률을 확인할 수 있도록 개선','진행률_표시검증.json','로컬 대시보드','없음','브라우저 수치 대조·모바일 폭·페이지 오류 검사','비율 일치·모바일 넘침 없음·개인 체크 미변경','완료'),
]
byid={r['변경_ID']:r for r in records}
for ident,comments,kind,before,after,reason,evidence,location,numchange,method,result,status in items:
    row=dict.fromkeys(fields,'')
    row.update(zip(['변경_ID','관련_의견_ID','변경_유형','수정_전','수정_후','변경_이유'],[ident,comments,kind,before,after,reason]))
    row.update(근거_자료='dashboard/revision/'+evidence,영향_받는위치=location,의도한_수치변경=numchange,
        검증_방법=method,검증_결과=result,검증_기록위치='dashboard/revision/실행기록.jsonl',
        표시_방법='별도 근거 기록; 원고 표시본은 후속',최종_반영위치='원자료·원 라벨은 변경하지 않음',작업상태=status,최종확인일=stamp())
    byid[ident]=row
writecsv(ledger,list(byid.values()))

model_file=R/'모델_검증실행_기록양식.csv'
with model_file.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f);fields=reader.fieldnames;previous=list(reader)
records={r['실행_ID']:r for r in previous}
for batch in sorted((HERE/'독립검증').glob('batch*')):
    for p in sorted(batch.glob('executor_*/RV-*/result.json')):
        d=json.loads(p.read_text(encoding='utf-8-sig'));pid=d['packet_id'];packet=HERE/'가림패킷'/f'{pid}.json'
        info=json.loads(packet.read_text(encoding='utf-8-sig'))
        row=dict.fromkeys(fields,'');ident=f'{batch.name}-{p.parent.parent.name}-{pid}'
        row.update(실행_ID=ident,연결_의견_ID='R1-01a;R3-02a1;R5-01a',대상_unit_id=pid,
            검증_역할='고정 코드 테스트 작성·실행·근거 제안',모델_제공사='OpenAI',서비스_API_CLI='Codex 별도 에이전트',
            모델_표시명='정확한 모델 표시명 미확인',실제_모델_ID_스냅샷='미확인',버전_확인수준='현재 인터페이스에 정확한 스냅샷 미노출',
            클라이언트_버전='미확인',실행일시=d.get('finalized_utc',d.get('finalized_at','개별 command_log 참조')),
            노출된_추론설정='미확인',프롬프트_파일_해시=sha(HERE/'독립검증/batch01/검증자지침.txt'),
            기준_버전='추가검증 프로토콜 v1',저장소_커밋=info.get('commit',info.get('repository_commit','패킷 참조')),
            패킷_버전_해시=sha(packet),가림_범위='원 라벨·도구 출력·성능 가림; 설정 공유 이력 별도',
            테스트_파일_해시='단위 결과 source_hashes·하네스 보관 참조',실행환경='WSL 고정 코드 사본; 단위별 DB·도구 조건 참조',
            원로그_경로=str(p.relative_to(B)),자동판정_코드버전='최종 자동 통합 미실시',구조근거_경로=str(p.relative_to(B)),
            재시도_변경사유=json.dumps(d.get('limitations',[]),ensure_ascii=False),검토_상태='별도 quality_review 기록 참조')
        records[ident]=row
    qp=batch/'quality_review/packet_reviews.json'
    if qp.exists():
        review=json.loads(qp.read_text(encoding='utf-8-sig'))
        for q in review.get('packets',[]):
            if not q.get('final_result_consistency_review'):continue
            pid=q['packet_id'];packet=HERE/'가림패킷'/f'{pid}.json'
            ident=f'{batch.name}-quality_review-{pid}'
            row=dict.fromkeys(fields,'')
            row.update(실행_ID=ident,연결_의견_ID='R1-01a;R3-02a1;R5-01a',대상_unit_id=pid,
                검증_역할='새 실행 근거·운영 소스·귀속·재시도 품질 검토; 별도 실행 아님',모델_제공사='OpenAI',
                서비스_API_CLI='Codex 별도 에이전트',모델_표시명='정확한 모델 표시명 미확인',실제_모델_ID_스냅샷='미확인',
                버전_확인수준='인터페이스에 정확한 스냅샷 미노출',클라이언트_버전='미확인',
                실행일시=review.get('updated_utc','개별 검토 기록 참조'),노출된_추론설정='미확인',
                프롬프트_파일_해시=sha(HERE/'독립검증/batch01/검증자지침.txt'),기준_버전='추가검증 프로토콜 v1',
                패킷_버전_해시=sha(packet),가림_범위='원 라벨·도구 결과 가림; 제한적 새 설정 공유 이력은 별도',
                원로그_경로=str(qp.relative_to(B)),구조근거_경로=str(qp.relative_to(B)),
                자동판정_코드버전='품질 검토는 최종 라벨 자동 승인이 아님',
                재시도_변경사유=json.dumps(q.get('limitations',[]),ensure_ascii=False),검토_상태=q.get('decision','미확인'))
            records[ident]=row
for role in ['execution_a','execution_b','quality_review']:
    root=HERE/'C3_보완출처검토'
    for p in sorted((root/role/'results').glob('C3-*.json')):
        packet=root/'packets'/p.name
        ident=f'C3-source-{role}-{p.stem}';row=dict.fromkeys(fields,'')
        row.update(실행_ID=ident,연결_의견_ID='R3-01a;R3-01b',대상_unit_id=p.stem,
            검증_역할='고정 운영 코드의 C3 출처·강제 상한 검토; 실행 검증 아님',모델_제공사='OpenAI',
            서비스_API_CLI='Codex 별도 에이전트',모델_표시명='정확한 모델 표시명 미확인',실제_모델_ID_스냅샷='미확인',
            버전_확인수준='인터페이스에 정확한 스냅샷 미노출',프롬프트_파일_해시=sha(root/'검토지침.txt'),
            기준_버전='C3 공통 운영 기준 v1',패킷_버전_해시=sha(packet),가림_범위='원 라벨·선정 이유·도구 출력 가림',
            원로그_경로=str(p.relative_to(B)),구조근거_경로=str(p.relative_to(B)),
            자동판정_코드버전='최종 참조 라벨 통합 전',검토_상태='출처 검토 결과 작성; 관리자 통합 전')
        records[ident]=row
writecsv(model_file,list(records.values()))
log('변경 검증대장·모델 역할 기록 갱신',{'change_records':len(byid),'role_records':len(records),'original_labels_modified':False})
print(json.dumps({'change_records':len(byid),'role_records':len(records)},ensure_ascii=False))
