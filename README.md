# N1Trace — revision evidence, 2026-12-11

This directory supplements the original evaluation in this repository. It does not replace the original labels or alter the frozen detector. The new labels reflect additional execution/source checks and clarified operational rules.

## Recalculate the reported statistics

From this directory, using Python 3 and NumPy:

```sh
python -m pip install -r requirements.txt
python analysis/recompute_statistics.py --data data/revised --out recomputed --revised-data
python verify_statistics.py
```

`expected/` contains the two published A/B CSV tables (220 rows combined). The verifier compares their exact bytes against the newly computed files. `data/original/` preserves the original statistical inputs; use `--data data/original` without `--revised-data` for the original-label calculation.

## Main entry points

- `adjudication/final_ledger.csv`: 204 distinct units. Initial reasons and final reasons are separate; approved followups link to evidence and original/public hashes.
- `archive/revision/가림패킷/`: packets used to collect initial evidence with prior labels and detector outputs hidden.
- `archive/revision/독립검증/`: initial execution results, logs, coverage, harnesses and source excerpts.
- `archive/revision/후속검증_20261210/` and `archive/revision/문서보완검증_20261210/`: followup evidence and adjudication records. Followup is unblinded.
- `archive/revision/C3_보완출처검토/`: additional C3 source review and outcomes.
- `archive/original_submission/provenance/` and `archive/prior_candidate/recorded_procedures/`: fixed repository commits, labeling rules, dynamic protocol, comparison mapping and tool versions.
- `frozen-analyzer/`: the preserved analyzer-v0.2 implementation used for evaluation. The study does not tune the detector to the new labels.
- `provenance/`: source/public hashes, omitted files, and redaction counts. Do not compare a sanitized log directly to its original-byte hash.

## Findings and limits

Of 129 selected agreement labels, 114 were classified and 15 remain unresolved. Initial evidence collection was blinded; final integration and followup were unblinded AI-assisted work. Six of the initial 100 classifications differ from executor proposals. This is not independent human expert validation.

The 17 observed category differences in the classified agreement sample are reclassifications as repeated writes. They are not an estimate of pure AI reasoning errors. Across the combined review, 25 labels change: 18 to repeated writes and 7 originally negative units to unresolved. The seven C3-related changes alone do not change N1Trace's A/B point estimates; this does not imply no change to every comparator.

Revised weighted B recall/precision are 0.603/0.696. Depth 0 versus 3 gives recall 0.116/0.603; filtering gives precision 0.378/0.696 at the same recall. Some sensitivity intervals for the difference from goperf include zero. The evaluation remains exploratory and shares development repositories/call sites.

The goone comparison's 17 repositories with usable output include two partial analyses with compilation errors. See the original comparison mapping and status table. Its scope is not 17 entirely successful whole-repository builds.

## Sanitized evidence and exclusions

The package retains structured results and textual execution evidence. Complete application working copies, generated databases, caches, binaries, old manuscript/response files and image assets are omitted. Fixed upstream source can be obtained using repos.lock. Included source excerpts retain their original context; upstream notices are under `archive/revision/공개준비/고정저장소_라이선스/`.

Machine-local user paths, email literals in experimental material, credential-shaped literals and credential URL values are replaced with deterministic placeholders. Literal equality is preserved by the mapping; raw byte hashes refer to the original private archive. Data files used for statistics are copied unchanged. Tests depending on local fixture credentials may need configuration. This is a statistical reproduction and evidence-inspection package, not a claim that all applications can be rerun using one command. Do not execute historical helper scripts blindly; their original environment assumptions are documented in the logs.

No blanket license is assigned to all included material. Upstream code remains under its respective license; original notices are preserved. The project owner should set the license for their own code/data separately. This folder does not certify every upstream distribution condition.

This artifact was prepared on 2026-12-11. Preparation and authenticated repository access do not establish anonymous reviewer access. Check repository visibility and use an immutable commit or release URL when citing these materials. Provenance records describe the preparation state and are retained as historical records.

## Frozen detector versus repository HEAD

All 31 files in `frozen-analyzer/` match the Git blobs at evaluation commit `07a2d54`; the comparison is recorded in `provenance/frozen_analyzer_commit_check.json`. At the preparation baseline `e8f1af4b5efd940a2a37722bd3aa16d2724c380b`, the repository-root analyzer differs in `cmd/nplusone/main.go` and `sinks/sinks.go` and also contains a later test-set command. Use the frozen copy for the evaluation version. The root analyzer is not overwritten by this update.

`provenance/goone_partial_analysis_check.json` records hashes and compiler-error excerpts for the two partial analyses. It points to the original comparison logs; the partial-output scoring rule is preserved with the comparison mapping.

---

# N1Trace — 재심 보완 자료, 2026-12-11

이 자료는 기존 평가를 보완합니다. 원래 라벨과 평가에 사용한 고정 탐지기는 보존했으며, 수정 라벨에는 추가 실행·소스 검토와 명확히 정리한 운영 기준을 반영했습니다.

## 통계 재계산

이 폴더에서 Python 3와 NumPy를 사용하여 실행합니다.

```sh
python -m pip install -r requirements.txt
python analysis/recompute_statistics.py --data data/revised --out recomputed --revised-data
python verify_statistics.py
```

`expected/`에는 공개한 A·B 결과 CSV 두 개가 있으며, 합계 220행입니다. 검증 스크립트는 재계산 파일이 저장된 결과와 바이트 단위로 같은지 확인합니다. `data/original/`에는 원래 통계 입력이 있습니다. 원 라벨로 계산하려면 `--data data/original`을 지정하고 `--revised-data`를 생략합니다.

## 자료를 확인하는 순서

- `adjudication/final_ledger.csv`: 중복을 제외한 204개 단위의 최종 판정 원장입니다. 초기 사유와 최종 사유를 구분하며, 수용한 후속 검증은 근거 파일 및 원본·공개 사본의 해시와 연결합니다.
- `archive/revision/가림패킷/`: 기존 라벨과 탐지기 출력을 가리고 초기 근거를 수집할 때 사용한 패킷입니다.
- `archive/revision/독립검증/`: 초기 실행 결과, 로그, 커버리지, 테스트 하네스와 소스 발췌본입니다.
- `archive/revision/후속검증_20261210/`, `archive/revision/문서보완검증_20261210/`: 후속 검증 근거와 판정 기록입니다. 후속 검증은 기존 결과를 아는 상태에서 수행했습니다.
- `archive/revision/C3_보완출처검토/`: C3에 관한 추가 소스 검토와 결과입니다.
- `archive/original_submission/provenance/`, `archive/prior_candidate/recorded_procedures/`: 고정 저장소 커밋, 라벨 판정 기준, 실행 검증 절차, 비교 도구의 출력 대응 규칙과 버전입니다.
- `frozen-analyzer/`: 평가에 사용한 analyzer-v0.2 구현입니다. 수정 라벨에 맞춰 탐지기를 조정하지 않았습니다.
- `provenance/`: 원본·공개 사본의 해시, 제외 파일 목록, 정제 내역입니다. 정제한 로그의 해시는 원본 바이트의 해시와 구분해야 합니다.

## 결과와 해석 범위

선정한 합의 라벨 129개 중 114개를 분류했고, 15개는 미확정입니다. 초기 근거 수집은 기존 결과를 가린 상태에서 수행했지만, 최종 통합과 후속 검증은 기존 결과를 아는 AI 보조 작업입니다. 초기 100개 중 6개는 실행자의 제안과 최종 판정이 다릅니다. 사람 전문가의 독립 검증은 아닙니다.

분류된 합의 표본에서 발견한 범주 차이 17개는 모두 반복 쓰기로의 재분류입니다. 이를 순수 AI 추론 오류율로 해석하지 않습니다. 전체 검토에서는 25개 라벨이 바뀌었습니다. 18개는 반복 쓰기로, 기존 음성 7개는 미확정으로 변경했습니다. C3 관련 7개만 반영하면 N1Trace의 A·B 점추정치는 같지만, 모든 비교 도구의 지표가 불변이라는 뜻은 아닙니다.

수정된 B의 가중 재현율·정밀도는 0.603·0.696입니다. 호출 깊이 0과 3의 재현율은 0.116·0.603이며, 필터 적용 전후 정밀도는 0.378·0.696으로 증가하고 재현율은 같습니다. goperf와의 차이에 대한 일부 민감도 구간은 0을 포함합니다. 개발·평가 자료가 저장소와 일부 호출 지점을 공유하므로 탐색적 평가로 해석합니다.

goone의 출력 사용 가능 저장소 17개에는 컴파일 오류가 발생한 부분 분석 2개가 포함됩니다. 원래 비교 대응 규칙과 실행 상태표를 함께 확인해야 하며, 17개 모두 저장소 전체를 오류 없이 분석한 결과라는 뜻은 아닙니다.

## 공개 사본의 정제와 제외 범위

구조화된 결과와 텍스트 실행 근거를 포함했습니다. 전체 앱 작업 사본, 생성 DB, 캐시, 바이너리, 이전 원고·답변서와 이미지 자산은 제외했습니다. 고정한 원 소스는 `repos.lock`으로 확인할 수 있습니다. 포함한 소스 발췌본은 문맥을 유지했으며, 원 프로젝트의 고지는 `archive/revision/공개준비/고정저장소_라이선스/`에 보존했습니다.

로컬 사용자 경로, 실험 자료의 이메일 리터럴, 자격증명 형태의 리터럴 및 URL 내 자격증명 값은 일관된 대체 문자열로 바꿨습니다. 같은 값은 같은 문자열로 치환하며, 원본 해시는 비공개 원자료의 바이트를 가리킵니다. 통계 계산에 쓰는 데이터 파일은 그대로 복사했습니다. 로컬 테스트 자격증명에 의존하는 실행은 별도 설정이 필요할 수 있습니다. 이 자료는 통계 재현과 근거 열람을 위한 묶음이며, 모든 앱을 명령 하나로 재실행할 수 있다는 의미는 아닙니다. 과거 보조 스크립트를 실행할 때는 로그에 기록된 환경 전제를 먼저 확인하세요.

전체 자료에 일괄 라이선스를 부여하지 않았습니다. 원 프로젝트의 코드는 각각의 라이선스를 따르며 기존 고지를 보존했습니다. 프로젝트 소유자가 직접 작성한 코드·데이터의 라이선스는 별도로 정해야 합니다. 이 폴더가 원 프로젝트의 모든 배포 조건 충족을 인증하지는 않습니다.

이 자료는 2026-12-11에 준비했습니다. 자료 준비나 인증된 계정의 접근만으로 비로그인 심사자 접근이 확인되는 것은 아닙니다. 인용할 때는 저장소의 공개 상태를 확인하고 고정 커밋 또는 Release 주소를 사용하세요. 준비 당시의 상태를 기록한 provenance 자료는 이력으로 보존합니다.

## 평가 고정 분석기와 기존 저장소 최신 버전의 차이

`frozen-analyzer/`의 파일 31개는 평가 커밋 `07a2d54`의 Git 객체와 일치합니다. 대조 결과는 `provenance/frozen_analyzer_commit_check.json`에 있습니다. 준비 당시 기존 저장소의 커밋 `e8f1af4b5efd940a2a37722bd3aa16d2724c380b`는 `cmd/nplusone/main.go`, `sinks/sinks.go`가 다르고 이후에 추가한 평가 세트 명령도 포함합니다. 평가 당시 구현을 확인하려면 고정 사본을 사용하세요. 이번 자료 추가로 기존 저장소 루트의 분석기를 덮어쓰지 않았습니다.

`provenance/goone_partial_analysis_check.json`에는 부분 분석 2개의 원 로그 해시와 컴파일 오류 발췌가 있습니다. 부분 출력의 채점 규칙은 비교 대응 자료에 보존했습니다.
