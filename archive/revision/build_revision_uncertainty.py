"""Connect frozen audit counts and conditional metric bounds after integration.

Never adjudicates or changes labels. Inputs must all exist before execution.
The audit measures disagreement under the common operational criterion, not a
confirmed AI error rate. Metric bounds are outer point-estimate bounds, not CIs.
"""
from pathlib import Path
from collections import Counter
import argparse
import csv
import hashlib
import json
import math
import sys

sys.dont_write_bytecode = True
from validation_error_statistics import audit_interval
from unresolved_metric_bounds import contributions, ratio_bounds

HERE = Path(__file__).resolve().parent
POS, NEG, WRITE = '가능성 높음', '아님', '반복 쓰기'
LABEL_CATEGORY = {POS: 'POS', NEG: 'NEG', WRITE: 'WRITE'}
TOOLS = ['analyzer', 'analyzer_s1', 'depth0', 'ext_n1detect',
         'ext_goone', 'ext_goperf', 'ext_qcontroller']
PROVENANCE_STRESS_PACKETS = ('RV-007', 'RV-008', 'RV-009', 'RV-012')


def read_csv(path, delimiter=','):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_by_unit(rows, context):
    require(all(r.get('unit_id') for r in rows), f'{context}: missing unit_id')
    result = {r['unit_id']: r for r in rows}
    require(len(result) == len(rows), f'{context}: duplicate unit_id')
    return result


def provenance_stress_units(comparison):
    """Packet selection is an explicit evidence limitation, not relabelling."""
    mapping = {}
    for packet in PROVENANCE_STRESS_PACKETS:
        matching = [r for r in comparison if r.get('source') == 'primary_validation'
                    and r.get('packet_id') == packet]
        require(len(matching) == 1 and matching[0].get('unit_id'),
                f'Provenance stress packet must map to exactly one primary unit: {packet}')
        mapping[packet] = matching[0]['unit_id']
    require(len(set(mapping.values())) == len(mapping),
            'Provenance stress packets must identify distinct units.')
    return mapping


def audit_from_comparison(comparison, design):
    primary = [r for r in comparison if r['source'] == 'primary_validation']
    unique_by_unit(primary, 'primary comparison')
    require(all(r['original_label'] in (POS, NEG) for r in primary),
            'Primary original labels must belong to the frozen read frame.')
    require(all(r['candidate_label'] in ('', POS, NEG, WRITE) for r in primary),
            'Unexpected primary candidate label; explicit mapping is required.')
    counts = {}
    for name, label in [('original_positive', POS), ('original_negative', NEG)]:
        rows = [r for r in primary if r['original_label'] == label]
        counts[name] = dict(
            selected=len(rows),
            disagreement=sum(bool(r['candidate_label']) and
                             r['candidate_label'] != label for r in rows),
            unresolved=sum(not r['candidate_label'] for r in rows),
            agreement=sum(r['candidate_label'] == label for r in rows))
    # The imported finite-population function is specifically for this design.
    require((design['population_read_consensus'], design['positive_selected'],
             design['negative_selected']) == (424, 69, 60),
            'audit_interval only supports the frozen 69 + 60/355 design.')
    require(counts['original_positive']['selected'] == design['positive_selected']
            and counts['original_negative']['selected'] == design['negative_selected'],
            'Primary comparison does not contain the complete frozen sample.')
    p, n = counts['original_positive'], counts['original_negative']
    result = audit_interval(p['disagreement'], p['unresolved'],
                            n['disagreement'], n['unresolved'])
    # Rename the utility's historical error-count key for this estimand.
    result['negative_disagreement_population_count_ci95_envelope'] = result.pop(
        'negative_error_population_count_ci95_envelope')
    result.update(
        estimand='공통 운영기준에 따른 원판정과 검증 후보판정의 불일치율',
        confirmed_AI_error_rate=False,
        source='원판정_새근거_대조대장.csv: primary_validation rows',
        counts=counts,
        unresolved_policy='candidate_label 공란은 기존 final 유지 여부와 무관하게 미해결',
        limitation='해결 판정의 정확성에 조건부; RMW 기준 변경과 확정 AI 오류를 동일시하지 않음; 424 호출 프레임 한정')
    return result, {r['unit_id'] for r in primary if not r['candidate_label']}


def bound_metric(rows, unresolved, metric, tool, weights, comparator=None):
    base_x = base_y = 0.0
    options = []
    option_units = []
    fixed_excluded = 0
    for row in rows:
        unit = row['unit_id']
        weight = weights[unit]
        require(math.isfinite(weight) and weight >= 0, f'Invalid weight: {unit}')
        prediction = 1 if tool == 'A_likely' else int(row[tool])
        other = int(row[comparator]) if comparator else 0
        choices = contributions(metric, prediction, weight, other)
        if unit in unresolved:
            options.append(choices)
            option_units.append(unit)
            continue
        # Dynamic pending labels outside condition 1 remain excluded, exactly
        # as in the main estimator. They become variable in condition 2.
        label = '' if row['how'].startswith(('동적 미확정', '재심 미확정')) else row['final']
        category = LABEL_CATEGORY.get(label)
        if category is None:
            fixed_excluded += 1
            continue
        selected = next(c for c in choices if c[0] == category)
        base_x += selected[1]
        base_y += selected[2]
    common = dict(metric=metric, tool=tool, comparator=comparator,
                  fixed_numerator=base_x, fixed_denominator=base_y,
                  selected_units=len(rows), unresolved_units=len(options),
                  unresolved_nonzero_weight_units=sum(weights[u] > 0 for u in option_units),
                  fixed_excluded_units=fixed_excluded,
                  interpretation='conditional_point_estimate_outer_bounds_not_confidence_intervals',
                  shared_loop_joint_constraints_applied=False)
    if base_y == 0:
        possible_y = sum(max(c[2] for c in choices) for choices in options)
        if possible_y == 0:
            return dict(common, status='undefined_for_all_completions',
                        lower=None, upper=None, undefined_completion_possible=True)
        return dict(common, status='conservative_metric_range_zero_fixed_denominator',
                    lower=-1.0 if metric == 'recall_difference' else 0.0,
                    upper=1.0, undefined_completion_possible=True,
                    limitation='분모 양수인 완성에 대한 보수 범위; 분모 0인 완성도 가능')
    result = ratio_bounds(base_x, base_y, options)
    endpoints = {}
    for side in ('minimum', 'maximum'):
        endpoint = result[side]
        endpoints[side] = {k: v for k, v in endpoint.items() if k != 'witness_categories'}
        endpoints[side]['witness_category_counts'] = dict(Counter(endpoint['witness_categories']))
    return dict(common, status='outer_bounds_over_independent_admissible_categories',
                lower=result['minimum']['estimate'], upper=result['maximum']['estimate'],
                undefined_completion_possible=False, endpoints=endpoints)


def successful_repository_points(truth, status):
    """Mirror run_compare.py:181-191 success semantics without executing it."""
    def successful(row):
        note = row.get('note', '')
        return not (note.startswith('timeout') or row.get('exit') == '124' or
                    note.startswith('memory')) and row.get('parsed') == '1'
    result = []
    for tool in [t[4:] for t in TOOLS if t.startswith('ext_')]:
        recorded = [r for r in status if r['tool'] == tool]
        require(bool(recorded), f'Missing recorded execution status for {tool}')
        require(len({r['repo'] for r in recorded}) == len(recorded),
                f'Duplicate recorded repository for {tool}')
        successes = {r['repo'] for r in recorded if successful(r)}
        selected = [r for r in truth if r['in_B'] == '1' and r['repo'] in successes]
        known = [r for r in selected if not r['how'].startswith(('동적 미확정', '재심 미확정'))
                 and r['final'] in (POS, NEG)]
        positives = [r for r in known if r['final'] == POS]
        total = lambda rows: sum(float(r['weight']) for r in rows)
        for detector in ('analyzer', 'ext_' + tool):
            detected = [r for r in known if r[detector] == '1']
            true_positive = [r for r in positives if r[detector] == '1']
            tp, positive, detection = map(total, (true_positive, positives, detected))
            result.append(dict(comparator=tool, detector=detector,
                scope='recorded_successful_repositories',
                successful_repository_count=len(successes),
                successful_repositories=sorted(successes),
                selected_B_units=len(selected), observed_read_units=len(known),
                raw_positive_units=len(positives), raw_detected_read_units=len(detected),
                raw_true_positive_units=len(true_positive), weighted_tp=tp,
                weighted_positive=positive, weighted_detected_known=detection,
                weighted_recall=tp/positive if positive else None,
                weighted_precision=tp/detection if detection else None,
                confidence_interval_produced=False,
                interpretation='수정 truth 및 기존 B 가중치에 조건부인 사후 실행 성공 영역 점추정; 도구별 영역이 달라 도구 간 순위 비교 불가'))
    return result


def build(root, design_path, status_path=None):
    paths = dict(truth=root/'data/final_truth.csv', meta=root/'data/sample_meta.json',
                 comparison=root/'원판정_새근거_대조대장.csv',
                 final_ledger=root/'최종판정대장.csv', design=design_path)
    if status_path is not None:
        paths['recorded_tool_status'] = status_path
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError('실행 대기: 최종 통합 입력이 준비되지 않았습니다: ' + ', '.join(missing))
    truth = read_csv(paths['truth'])
    by_unit = unique_by_unit(truth, 'final_truth')
    comparison = read_csv(paths['comparison'])
    ledger = read_csv(paths['final_ledger'])
    require(bool(ledger), 'Final ledger is empty; integration is not ready.')
    require(all('verification_status' in r and 'final_label' in r and
                r.get('unit_id') in by_unit for r in ledger),
            'Final ledger schema/unit linkage is incomplete.')
    for row in ledger:
        require(row['final_label'] == by_unit[row['unit_id']]['final'],
                f'Final ledger/truth label mismatch: {row["unit_id"]}')
    require({r['unit_id'] for r in comparison} <= {r['unit_id'] for r in ledger},
            'Final ledger does not cover every comparison unit.')
    meta = json.loads(paths['meta'].read_text(encoding='utf-8-sig'))
    design = json.loads(paths['design'].read_text(encoding='utf-8-sig'))
    audit, primary_unknown = audit_from_comparison(comparison, design)
    require(primary_unknown <= by_unit.keys(), 'Unresolved primary unit missing from truth.')
    revised_unknown = {u for u, r in by_unit.items() if r['how'].startswith('재심 미확정')}
    dynamic_unknown = {u for u, r in by_unit.items() if r['how'].startswith('동적 미확정')}
    new_unknown = primary_unknown | revised_unknown
    provenance_mapping = provenance_stress_units(comparison)
    provenance_unknown = set(provenance_mapping.values())
    require(provenance_unknown <= by_unit.keys(),
            'Provenance stress unit missing from final truth.')
    scenarios = [('new_validation_unresolved', new_unknown),
                 ('including_original_dynamic_unresolved', new_unknown | dynamic_unknown),
                 ('provenance_stress_including_original_and_new_unresolved',
                  new_unknown | dynamic_unknown | provenance_unknown)]
    br = [r for r in truth if r['in_B'] == '1']
    ar = [r for r in truth if r['a_stratum'] == 'likely']
    bweights = {r['unit_id']: float(r['weight']) for r in br}
    allocation = Counter(r['repo'] for r in ar)
    sizes = meta['A']['strata_sizes']['likely']
    require(bool(ar), 'A likely sample is empty.')
    require(set(sizes) == set(allocation), 'A allocation must cover all fixed strata.')
    require(all(0 < allocation[repo] <= sizes[repo] for repo in allocation),
            'Invalid A stratum allocation.')
    aweights = {r['unit_id']: sizes[r['repo']]/allocation[r['repo']] for r in ar}
    output = dict(
        schema_version='revision-uncertainty-v1',
        audit_disagreement=audit,
        inputs={name: dict(path=str(path.resolve()),
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                for name, path in paths.items()},
        unresolved_sources=dict(primary_candidate_blank=sorted(primary_unknown),
                                revised_pending=sorted(revised_unknown),
                                original_dynamic_pending=sorted(dynamic_unknown),
                                provenance_stress_packet_units=provenance_mapping),
        provenance_stress_policy=dict(
            limitation='지정 4개 RV는 실행 당시 하네스 스냅샷/해시를 확정하지 못했으며 현재 사본과 실행로그만 남아 있음',
            interpretation='판정 오류의 확정이 아닌 재현성 근거 한계에 대한 별도 보수 외측범위',
            frozen_primary_labels_changed=False,
            audit_disagreement_counts_or_denominators_changed=False),
        A_strata={repo: dict(N=sizes[repo], n=n) for repo, n in allocation.items()},
        limitations=[
            '미해결 집합 밖의 고정 라벨 오류는 평가하지 않음',
            '가중치와 도구 예측은 고정; B 기존 두 단계 가중치와 A 저장소별 N_h/n_h 유지',
            '각 미해결 호출에 POS/NEG/WRITE를 독립 허용하므로 공유 루프·증거 제약을 무시한 보수 외측범위',
            '지표별 극값의 완성 조합은 서로 다를 수 있으며 모든 극값이 동시에 달성된다는 뜻이 아님',
            '지표 외측범위는 표집 신뢰구간이 아니며 감사 불일치율 구간과 서로 다른 대상',
            '범주별 추가 제약이 있으면 범위를 줄일 수 있으나 이 스크립트는 새 판정을 하지 않음'],
        scenarios={})
    for name, unknown in scenarios:
        bmetrics = [bound_metric(br, unknown, metric, tool, bweights)
                    for tool in TOOLS for metric in ('precision', 'recall')]
        bmetrics += [bound_metric(br, unknown, 'recall_difference', 'analyzer',
                                 bweights, comparator=tool)
                     for tool in TOOLS if tool.startswith('ext_')]
        output['scenarios'][name] = dict(
            unresolved_unit_ids=sorted(unknown), unresolved_total=len(unknown),
            B=bmetrics, A=[bound_metric(ar, unknown, 'precision', 'A_likely', aweights)])
        if name == 'provenance_stress_including_original_and_new_unresolved':
            output['scenarios'][name]['provenance_units_added_beyond_scenario2'] = sorted(
                provenance_unknown - (new_unknown | dynamic_unknown))
    if status_path is not None:
        output['successful_repository_point_estimates'] = successful_repository_points(
            truth, read_csv(status_path, delimiter='\t'))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE/'최종통합')
    parser.add_argument('--design', type=Path, default=HERE/'검증표집_고정.json')
    parser.add_argument('--status', type=Path,
                        default=HERE/'원자료사본/eval/compare/out/status.tsv')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        output = build(args.root, args.design, args.status)
    except (FileNotFoundError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    target = args.out or args.root/'불확실성_조건부외측범위.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2,
                                 allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(output=str(target), label_edits=False,
                          audit_estimand=output['audit_disagreement']['estimand']),
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
