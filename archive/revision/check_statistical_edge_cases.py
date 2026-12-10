"""Synthetic-only checks: empty ratio denominators, extreme logits and provenance."""
from prepare import *
from recompute_revision import logit_interval
from summarize_revised_statistics import summarize

out=HERE/'통계_자가검사/SYNTHETIC_ZERO_DENOMINATOR';data=out/'data';data.mkdir(parents=True,exist_ok=True)
for p in (HERE/'기준통계_재현/data').iterdir():
 if p.is_file():shutil.copy2(p,data/p.name)
rows=readcsv(data/'final_truth.csv')
for r in rows:
 if r['final'] in ('가능성 높음','아님'):r['final']='반복 쓰기';r['how']='SYNTHETIC_NOT_STUDY_DATA'
writecsv(data/'final_truth.csv',rows)
command=run([sys.executable,str(HERE/'recompute_revision.py'),'--data',str(data),'--out',str(out/'stats'),'--revised-data'])
assert command['exit']==0,command['stderr']
summary=summarize(data,out/'stats')
assert summary['A_weighted']['main']['estimate']==''
assert all(r['recall']['estimate']=='' and r['precision']['estimate']=='' for r in summary['B_tools'].values())
assert summary['interpretation_flags']['precision_above_all_comparators'] is None
assert summary['statistics_input_provenance_verified'] and summary['statistics_output_hashes_verified']
try:summarize(HERE/'기준통계_재현/data',out/'stats')
except AssertionError:pass
else:raise AssertionError('Mismatched truth/statistics pair must fail.')
assert logit_interval(1e-10,10)==[0.0,1.0]
(out/'DO_NOT_USE_AS_RESEARCH_RESULT.txt').write_text('Synthetic denominator-zero test only. Not study data.\n',encoding='utf-8')
report=dict(time=stamp(),A_B_zero_denominator_explicitly_undefined=True,summary_does_not_assert_performance_dominance_for_undefined_values=True,
 mismatched_truth_statistics_rejected=True,extreme_logit_no_overflow=True,
 original_truth_unchanged=sha(SUP/'data/final_truth.csv')==sha(HERE/'기준통계_재현/data/final_truth.csv'),real_study_labels_modified=False)
dump(HERE/'통계_자가검사/분모0_출처연결_검사.json',report);log('분모0·자료 연결·극단 로짓 합성 검사',report)
print(json.dumps(report,ensure_ascii=False))
