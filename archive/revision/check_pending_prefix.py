"""Synthetic-only regression for newly unresolved labels in both estimators."""
from prepare import *

base=HERE/'기준통계_재현/data';out=HERE/'통계_자가검사/SYNTHETIC_PENDING_PREFIX';out.mkdir(exist_ok=True)
for name,prefix in [('old','동적 미확정'),('new','재심 미확정')]:
 data=out/name/'data';data.mkdir(parents=True,exist_ok=True)
 for p in base.iterdir():
  if p.is_file():shutil.copy2(p,data/p.name)
 rows=readcsv(data/'final_truth.csv')
 # One A warning and one B positive exercise both denominator paths.
 chosen=[next(r for r in rows if r['a_stratum']=='likely' and r['final']=='가능성 높음'),
         next(r for r in rows if r['in_B']=='1' and r['final']=='가능성 높음' and not r['a_stratum'])]
 for r in chosen:r['how']=prefix+'(SYNTHETIC_NOT_STUDY_DATA)'
 writecsv(data/'final_truth.csv',rows)
 result=run([sys.executable,str(HERE/'recompute_revision.py'),'--data',str(data),'--out',str(out/name/'stats'),'--revised-data'])
 assert result['exit']==0,result['stderr']
for filename in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']:
 assert (out/'old/stats'/filename).read_bytes()==(out/'new/stats'/filename).read_bytes()
(out/'DO_NOT_USE_AS_RESEARCH_RESULT.txt').write_text('Synthetic pending-prefix equivalence only. Never use as study results.\n',encoding='utf-8')
report=dict(time=stamp(),A_B_all_scenarios_byte_identical_between_pending_prefixes=True,
 original_truth_unchanged=sha(base/'final_truth.csv')==sha(SUP/'data/final_truth.csv'),real_labels_modified=False)
dump(HERE/'통계_자가검사/미확정_접두사_일관성검사.json',report);log('기존·재심 미확정 집계 경로 합성 대조',report)
print(json.dumps(report,ensure_ascii=False))
