"""Parameterize the preserved estimator; verify unchanged and synthetic inputs.

Synthetic labels exist only in this script's checks directory. This does not
adjudicate any real unit or produce revised study results.
"""
from prepare import *
import difflib,math

src=HERE/'기준통계_재현/analysis/recompute_statistics.py'
text=src.read_text(encoding='utf-8')
replacements=[
 ('def main():','def main(validate_original=True):'),
 ('def logit_interval(p,se):\n    if not 0<p<1:return [p,p] if se==0 else [None,None]',
  'def logit_interval(p,se,allow_boundary_point=False):\n    if not 0<p<1:return [p,p] if allow_boundary_point and se==0 else [None,None]'),
 ("else logit_interval(ratio,se)","else logit_interval(ratio,se,allow_boundary_point=validate_original)"),
 ("se=math.sqrt(var)/Y;ci=logit_interval(ratio,se)","se=math.sqrt(var)/Y;ci=logit_interval(ratio,se,allow_boundary_point=validate_original)"),
 ("if domain=='all' and scenario=='main' and metric in ('recall','precision'):","if validate_original and domain=='all' and scenario=='main' and metric in ('recall','precision'):"),
 ("if scenario=='main':assert round(ratio,4)==scores['precision']['weighted']","if validate_original and scenario=='main':assert round(ratio,4)==scores['precision']['weighted']"),
 ("'original_weighted_points_reproduced':True","'original_weighted_points_reproduced':validate_original"),
 ("if __name__=='__main__':main()",'''if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Same preserved two-phase estimator, explicit input/output directories.')
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--revised-data',action='store_true',help='Do not assert equality to original paper point estimates; all design/matrix checks remain.')
    args=parser.parse_args();DATA=args.data.resolve();OUT=args.out.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    main(validate_original=not args.revised_data)''')]
new=text
for before,after in replacements:
    assert new.count(before)==1,before
    new=new.replace(before,after)
assert new.count("r['how'].startswith('동적 미확정')")==2
new=new.replace("r['how'].startswith('동적 미확정')","r['how'].startswith(('동적 미확정','재심 미확정'))")
new=new.replace('inv=lambda x:1/(1+math.exp(-x))','inv=lambda x:1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))\n    if allow_boundary_point:inv=lambda x:1/(1+math.exp(-x))')
new=new.replace('         if not Y:continue', """         if not Y:
          results.append({'domain':domain,'scenario':scenario,'metric':metric,'tool':tool,'numerator_B_scale':X,'denominator_B_scale':Y,'estimate':None,'se':None,'ci95_low':None,'ci95_high':None,'variance_phase1':None,'variance_phase2':None,'interval':'undefined_zero_denominator'})
          continue""")
new=new.replace("for r in ar);ratio=X/Y", """for r in ar)
      if not Y:
       aresults.append({'scenario':scenario,'estimate':None,'se':None,'ci95_low':None,'ci95_high':None,'numerator':X,'denominator':Y,'strata':[]})
       continue
      ratio=X/Y""")
new=new.replace("    (OUT/'S7_통계검증.json').write_text", "    checks['output_hashes']={name:hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']}\n    (OUT/'S7_통계검증.json').write_text")
dest=HERE/'recompute_revision.py';dest.write_text(new,encoding='utf-8')
(HERE/'통계계산_매개변수화.diff').write_text(''.join(difflib.unified_diff(text.splitlines(True),new.splitlines(True),fromfile='preserved_recompute_statistics.py',tofile='recompute_revision.py')),encoding='utf-8')
checks=HERE/'통계_자가검사';checks.mkdir(exist_ok=True)
data=HERE/'기준통계_재현/data'
def execute(dp,out,revised=False):
    cmd=[sys.executable,str(dest),'--data',str(dp),'--out',str(out)]
    if revised:cmd.append('--revised-data')
    r=run(cmd);dump(checks/(out.name+'_command.json'),r)
    assert r['exit']==0,r['stderr']
execute(data,checks/'baseline')
baseline_equal={name:sha(checks/'baseline'/name)==sha(HERE/'기준통계_재현'/name) for name in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']}
assert all(baseline_equal.values())
synthetic=checks/'SYNTHETIC_NOT_STUDY_DATA';synthetic.mkdir(exist_ok=True)
for p in data.iterdir():
    if p.is_file():shutil.copy2(p,synthetic/p.name)
truth=readcsv(synthetic/'final_truth.csv')
chosen=next(r for r in truth if r['in_B']=='1' and r['final']=='가능성 높음' and r['analyzer']=='1' and float(r['weight'])==1 and r['how']=='AI 3개 일치')
original=dict(chosen);chosen['final']='아님';chosen['how']='SYNTHETIC SELF-TEST; NOT AN ADJUDICATION'
writecsv(synthetic/'final_truth.csv',truth)
(synthetic/'DO_NOT_USE_AS_RESEARCH_RESULT.txt').write_text('Synthetic single-unit perturbation only; never merge these labels into study data.\n',encoding='utf-8')
execute(synthetic,checks/'synthetic_result',True)
base=readcsv(checks/'baseline/S7_B_표집반영_지표.csv');changed=readcsv(checks/'synthetic_result/S7_B_표집반영_지표.csv')
def pick(rs,metric):return next(r for r in rs if r['domain']=='all' and r['scenario']=='main' and r['metric']==metric and r['tool']=='analyzer')
for metric in ['precision','recall']:
    b=pick(base,metric);c=pick(changed,metric)
    assert math.isclose(float(c['numerator_B_scale']),float(b['numerator_B_scale'])-1,abs_tol=1e-9)
    delta=0 if metric=='precision' else 1
    assert math.isclose(float(c['denominator_B_scale']),float(b['denominator_B_scale'])-delta,abs_tol=1e-9)
    assert math.isclose(float(c['estimate']),(float(b['numerator_B_scale'])-1)/(float(b['denominator_B_scale'])-delta),abs_tol=1e-12)
# Selection columns and every original source input remain exactly unchanged.
assert all(r[k]==original[k] for r in truth if r['unit_id']==original['unit_id'] for k in original if k not in ('final','how'))
source_unchanged=sha(data/'final_truth.csv')==sha(SUP/'data/final_truth.csv');assert source_unchanged
result={'time':stamp(),'source_sha256':sha(src),'parameterized_sha256':sha(dest),'baseline_csv_byte_identity':baseline_equal,
    'synthetic_single_change_expected_numerator_and_denominator':True,'source_truth_unchanged':source_unchanged,
    'study_labels_changed':False,'limitations':'This validates estimator plumbing. Actual revised labels, adjudication and error-rate estimation remain pending.'}
dump(HERE/'수정라벨_계산준비_검증.json',result)
log('수정 라벨 계산 입력 분리·기준 재현·인공 변경 검사',result)
print(json.dumps(result,ensure_ascii=False,indent=2))
