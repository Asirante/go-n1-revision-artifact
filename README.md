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
