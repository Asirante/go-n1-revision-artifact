"""Produce manuscript-ready values from one explicit truth/statistics pair."""
from pathlib import Path
from collections import Counter
import csv,json,math,argparse,hashlib

POS='가능성 높음';NEG='아님';WRITE='반복 쓰기'
TOOLS=['analyzer','analyzer_s1','depth0','ext_goperf','ext_n1detect','ext_goone','ext_qcontroller']
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def number(value):return float(value) if value not in ('',None) else None
def compare(a,b,op):return None if a is None or b is None else op(a,b)
def wilson(k,n):
 if not n:return dict(n=0,k=k,estimate=None,ci95_low=None,ci95_high=None)
 z=1.959963984540054;p=k/n;a=1+z*z/n;m=(p+z*z/(2*n))/a;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/a
 return dict(n=n,k=k,estimate=p,ci95_low=m-h,ci95_high=m+h)
def summarize(data,stats):
 verification=json.loads((stats/'S7_통계검증.json').read_text(encoding='utf-8-sig'))
 for filename,digest in verification['source_hashes'].items():
  assert sha(data/filename)==digest,('Statistics input provenance mismatch',filename)
 for filename,digest in verification.get('output_hashes',{}).items():
  assert sha(stats/filename)==digest,('Statistics output hash mismatch',filename)
 truth=read(data/'final_truth.csv');A=read(stats/'S7_A_층화_정밀도.csv');B=read(stats/'S7_B_표집반영_지표.csv')
 def lab(r):return '' if r['how'].startswith(('동적 미확정','재심 미확정')) else r['final']
 ar=[r for r in truth if r['a_stratum']=='likely'];ex=[r for r in truth if r['a_stratum']=='excluded'];br=[r for r in truth if r['in_B']=='1']
 assert len(ar)==40 and len(ex)==20 and len(br)==1148
 ac=Counter(lab(r) for r in ar);ec=Counter(lab(r) for r in ex);bc=Counter(lab(r) for r in br)
 result=dict(truth_sha256=sha(data/'final_truth.csv'),A_statistics_sha256=sha(stats/'S7_A_층화_정밀도.csv'),B_statistics_sha256=sha(stats/'S7_B_표집반영_지표.csv'),
  A_label_counts=dict(ac),A_unweighted=wilson(ac[POS],ac[POS]+ac[NEG]),
  A_write_as_FP=wilson(ac[POS],ac[POS]+ac[NEG]+ac[WRITE]),
  A_weighted={r['scenario']:r for r in A},excluded_label_counts=dict(ec),
  false_exclusion=wilson(ec[POS],ec[POS]+ec[NEG]+ec[WRITE]),false_exclusion_selected=20,
  B_label_counts=dict(bc),B_tools={},B_domains={},B_scenarios={})
 for tool in TOOLS:
  rr={m:next(r for r in B if r['domain']=='all' and r['scenario']=='main' and r['tool']==tool and r['metric']==m) for m in ['recall','precision']}
  tp=[r for r in br if lab(r)==POS and r[tool]=='1']
  detected=[r for r in br if lab(r) in (POS,NEG) and r[tool]=='1']
  rr.update(raw_true_positives=len(tp),raw_read_detections=len(detected),raw_false_negatives=bc[POS]-len(tp))
  if tool.startswith('ext_'):rr['recall_difference']=next(r for r in B if r['domain']=='all' and r['scenario']=='main' and r['tool']==tool and r['metric']=='recall_difference')
  result['B_tools'][tool]=rr
 for domain in ['all','exclude_same_call','exclude_same_loop']:
  result['B_domains'][domain]={m:next(r for r in B if r['domain']==domain and r['scenario']=='main' and r['tool']=='analyzer' and r['metric']==m) for m in ['recall','precision']}
 for scenario in ['main','pending_negative','pending_positive','write_negative']:
  result['B_scenarios'][scenario]={m:next(r for r in B if r['domain']=='all' and r['scenario']==scenario and r['tool']=='analyzer' and r['metric']==m) for m in ['recall','precision']}
 value=lambda t,m:number(result['B_tools'][t][m]['estimate'])
 precision_comparisons=[compare(value('analyzer','precision'),value(t,'precision'),lambda a,b:a>b) for t in TOOLS if t.startswith('ext_')]
 result['interpretation_flags']={
  'filter_recall_equal':compare(value('analyzer','recall'),value('analyzer_s1','recall'),lambda a,b:math.isclose(a,b,abs_tol=1e-12)),
  'filter_precision_higher':compare(value('analyzer','precision'),value('analyzer_s1','precision'),lambda a,b:a>b),
  'depth3_recall_higher_than_depth0':compare(value('analyzer','recall'),value('depth0','recall'),lambda a,b:a>b),
  'precision_above_all_comparators':None if None in precision_comparisons else all(precision_comparisons),
  'paired_recall_difference_positive_interval':{t:compare(number(result['B_tools'][t]['recall_difference']['ci95_low']),0,lambda a,b:a>b) for t in TOOLS if t.startswith('ext_')}}
 result['statistics_input_provenance_verified']=True
 result['statistics_output_hashes_verified']=bool(verification.get('output_hashes'))
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--statistics',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline-check',action='store_true');a=p.parse_args()
 result=summarize(a.data,a.statistics)
 if a.baseline_check:
  assert (result['A_unweighted']['k'],result['A_unweighted']['n'])==(26,38)
  assert (result['A_write_as_FP']['k'],result['A_write_as_FP']['n'])==(26,39)
  assert (result['false_exclusion']['k'],result['false_exclusion']['n'])==(1,20)
  assert result['B_label_counts'][POS]==43
  assert [(result['B_tools'][t]['raw_true_positives'],result['B_tools'][t]['raw_read_detections']) for t in TOOLS]==[(32,41),(32,71),(6,11),(7,27),(4,6),(3,9),(1,2)]
  result['baseline_table_counts_verified']=True
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(output=str(a.out),baseline_check=a.baseline_check,interpretation_flags=result['interpretation_flags']),ensure_ascii=False))
