"""Independent point-sum audit and an explicitly ordered primary-only stage."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SUP = HERE.parent.parent.parent/'투고준비_20261101/04_재현자료_보관용/보충자료'
ROOT = HERE/'최종통합'
OUT = ROOT/'통계_별도단순합검사'
PRIMARY = ROOT/'단계비교_primary_only'
POS, NEG = '가능성 높음', '아님'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def effective(row):
    return '' if row['how'].startswith(('동적 미확정', '재심 미확정')) else row['final']


def number(value):
    return float(value) if value not in ('', None) else None


def same(actual, expected):
    assert (actual is None and expected is None) or (
        actual is not None and expected is not None and
        math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10)), (actual, expected)


def independently_sum(data, stats):
    truth = read(data/'final_truth.csv')
    b = [r for r in truth if r['in_B'] == '1']
    bstats = [r for r in read(stats/'S7_B_표집반영_지표.csv')
              if r['domain'] == 'all' and r['scenario'] == 'main']
    result = dict(B=[], A=None)
    for saved in bstats:
        tool, metric = saved['tool'], saved['metric']
        positives = [r for r in b if effective(r) == POS]
        true_positives = [r for r in positives if r[tool] == '1']
        detections = [r for r in b if effective(r) in (POS, NEG) and r[tool] == '1']
        total = lambda rows: math.fsum(float(r['weight']) for r in rows)
        if metric == 'recall_difference':
            x = math.fsum(float(r['weight'])*(int(r['analyzer'])-int(r[tool]))
                          for r in positives)
            y = total(positives)
        else:
            x = total(true_positives)
            y = total(positives if metric == 'recall' else detections)
        estimate = x/y if y else None
        same(x, number(saved['numerator_B_scale']))
        same(y, number(saved['denominator_B_scale']))
        same(estimate, number(saved['estimate']))
        result['B'].append(dict(tool=tool, metric=metric, numerator=x, denominator=y,
            estimate=estimate, raw_TP=len(true_positives), raw_positive=len(positives),
            raw_read_detections=len(detections), raw_FN=len(positives)-len(true_positives),
            ci95_low=number(saved['ci95_low']), ci95_high=number(saved['ci95_high']),
            ci_source='existing S7 CSV; variance not independently recomputed'))
    a = [r for r in truth if r['a_stratum'] == 'likely']
    allocation = Counter(r['repo'] for r in a)
    sizes = json.loads((data/'sample_meta.json').read_text(encoding='utf-8-sig'))['A']['strata_sizes']['likely']
    x = math.fsum(sizes[r['repo']]/allocation[r['repo']] for r in a if effective(r) == POS)
    y = math.fsum(sizes[r['repo']]/allocation[r['repo']] for r in a if effective(r) in (POS,NEG))
    saved = next(r for r in read(stats/'S7_A_층화_정밀도.csv') if r['scenario'] == 'main')
    same(x,number(saved['numerator']));same(y,number(saved['denominator']))
    same(x/y if y else None,number(saved['estimate']))
    result['A'] = dict(numerator=x,denominator=y,estimate=x/y if y else None,
        raw_TP=sum(effective(r)==POS for r in a),
        raw_read_denominator=sum(effective(r) in (POS,NEG) for r in a),
        selected=len(a),ci95_low=number(saved['ci95_low']),ci95_high=number(saved['ci95_high']))
    return result


def main():
    original_data = SUP/'data'
    original = read(original_data/'final_truth.csv')
    original_by_id = {r['unit_id']: r for r in original}
    assert len(original_by_id)==len(original)
    design = json.loads((HERE/'검증표집_고정.json').read_text(encoding='utf-8'))
    source_hashes = {p.name: sha(p) for p in original_data.iterdir() if p.is_file()}
    assert source_hashes['final_truth.csv']==design['frozen_truth_sha256']
    ledger = read(ROOT/'최종판정대장.csv')
    primary_ledger = [r for r in ledger if r['source']=='primary_validation']
    assert len(primary_ledger)==129 and len({r['unit_id'] for r in primary_ledger})==129
    all_by_id = {r['unit_id']:r for r in ledger}
    assert len(all_by_id)==len(ledger)
    for row in ledger:
        assert row['original_label']==original_by_id[row['unit_id']]['final']
        assert row['original_how']==original_by_id[row['unit_id']]['how']
    primary_truth = [dict(r) for r in original]
    primary_by_id = {r['unit_id']:r for r in primary_truth}
    for row in primary_ledger:
        target=primary_by_id[row['unit_id']]
        target['final'],target['how']=row['final_label'],row['final_how']
    (PRIMARY/'data').mkdir(parents=True,exist_ok=True)
    (PRIMARY/'통계').mkdir(parents=True,exist_ok=True)
    for path in original_data.iterdir():
        if path.is_file() and path.name!='final_truth.csv':
            shutil.copy2(path,PRIMARY/'data'/path.name)
    with (PRIMARY/'data/final_truth.csv').open('w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(original[0]));writer.writeheader();writer.writerows(primary_truth)
    command=[sys.executable,'-B',str(HERE/'recompute_revision.py'),'--data',str(PRIMARY/'data'),
             '--out',str(PRIMARY/'통계'),'--revised-data']
    execution=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',
                             env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    (PRIMARY/'계산실행.json').write_text(json.dumps(dict(command=command,exit_code=execution.returncode,
        stdout=execution.stdout,stderr=execution.stderr),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert execution.returncode==0,execution.stderr
    stages={
        'original':(original_data,HERE/'기준통계_재현'),
        'primary_only':(PRIMARY/'data',PRIMARY/'통계'),
        'combined':(ROOT/'data',ROOT/'통계'),
        'strict_exclude_validation_unresolved':(ROOT/'민감도_추가검증미확정제외/data',ROOT/'민감도_추가검증미확정제외/통계')}
    results={}
    checks={}
    for name,(data,stats) in stages.items():
        rows=read(data/'final_truth.csv');by_id={r['unit_id']:r for r in rows}
        assert set(by_id)==set(original_by_id) and len(rows)==len(original)
        assert all(list(r)==list(original[0]) for r in rows)
        assert all(r[k]==original_by_id[unit][k] for unit,r in by_id.items()
                   for k in r if k not in ('final','how'))
        assert all(sha(data/file)==digest for file,digest in source_hashes.items()
                   if file!='final_truth.csv')
        transitions=Counter((original_by_id[u]['final'],r['final']) for u,r in by_id.items()
                            if original_by_id[u]['final']!=r['final'])
        checks[name]=dict(all_non_final_how_columns_preserved=True,
            all_other_data_files_byte_identical=True,truth_sha256=sha(data/'final_truth.csv'),
            label_changes=sum(transitions.values()),
            label_transitions=[dict(original=a,final=b,count=n) for (a,b),n in transitions.items()])
        results[name]=independently_sum(data,stats)
    primary_ids={r['unit_id'] for r in primary_ledger}
    assert all(primary_by_id[u]==r for u,r in original_by_id.items() if u not in primary_ids)
    assert source_hashes=={p.name:sha(p) for p in original_data.iterdir() if p.is_file()}
    report=dict(independent_AI_code_check_not_expert_validation=True,
        original_source_hashes_unchanged=True,ledger_original_label_and_how_match_source=True,
        primary_only_nonprimary_rows_original=True,stage_checks=checks,stages=results,
        limitation='original→primary_only→combined의 지정된 적용 순서에 조건부인 단계 비교이며 C3의 순수 효과·인과 효과가 아님. 점추정·TP·분모만 독립 단순합 대조; 구간은 기존 계산 CSV를 읽어 보고함.')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'독립단순합_단계비교.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=['독립 단순합·단계 비교 검사',report['limitation'],'',
          '원 SUP truth 해시와 동결값 일치; 원본 파일 해시 유지. 모든 단계의 final/how 이외 모든 열 및 다른 입력 파일 불변.',
          '원장 original_label/original_how 일치. primary_only에서는 primary 129행의 final/how만 적용하고 나머지 원자료 유지.','']
    for name,stage in results.items():
        a=stage['A'];text.append(f"{name}: label changes={checks[name]['label_changes']}")
        text.append(f"A: raw TP/den={a['raw_TP']}/{a['raw_read_denominator']}; weighted={a['numerator']:.10g}/{a['denominator']:.10g}={a['estimate']:.6%}")
        for row in stage['B']:
            ci=f"[{row['ci95_low']}, {row['ci95_high']}]"
            text.append(f"B {row['tool']} {row['metric']}: raw TP/positive/read-detected={row['raw_TP']}/{row['raw_positive']}/{row['raw_read_detections']}; weighted={row['numerator']:.10g}/{row['denominator']:.10g}={row['estimate']:.6%}; existing CI={ci}")
        text.append('')
    strict=next(r for r in results['strict_exclude_validation_unresolved']['B'] if r['metric']=='recall_difference' and r['tool']=='ext_goperf')
    text.append(f"strict goperf 쌍체 재현율 차이: {strict['estimate']:.6%}, 기존 95% CI [{strict['ci95_low']:.10g}, {strict['ci95_high']:.10g}]. 0 포함={strict['ci95_low']<=0<=strict['ci95_high']}; 모든 민감도에서 유의한 우위가 유지된다고 주장할 수 없음.")
    (OUT/'독립단순합_단계비교.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(OUT),primary_only=str(PRIMARY),all_independent_point_checks_passed=True,
        stage_label_changes={name:c['label_changes'] for name,c in checks.items()},
        stage_A={name:s['A'] for name,s in results.items()},
        stage_analyzer={name:[r for r in s['B'] if r['tool']=='analyzer'] for name,s in results.items()},
        strict_goperf_difference=strict),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
