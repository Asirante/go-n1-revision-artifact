from prepare import *
from collections import Counter
sys.dont_write_bytecode=True
source=HERE/'원자료사본'
spec=importlib.util.spec_from_file_location('compare_original',source/'eval/compare/run_compare.py');rc=importlib.util.module_from_spec(spec);spec.loader.exec_module(rc)
status=readcsv(source/'eval/compare/out/status.tsv','\t');truth=readcsv(SUP/'data/final_truth.csv');br=[r for r in truth if r['in_B']=='1']
checks=[];metrics=[]
for r in status:
 p=source/'eval/compare/out'/r['tool']/(r['repo'].replace('/','__')+'.'+rc.ext(r['tool']))
 if not p.exists():checks.append({**r,'file_present':False,'normalized_hash_matches':False});continue
 parsed,n,h=rc.parse_output(r['tool'],p.read_text(encoding='utf-8'))
 checks.append({**r,'file_present':True,'normalized_hash_matches':h==r['out_sha256'],'reports_match':str(n)==r['reports'],'parse_flag_matches':str(int(parsed))==r['parsed'],'outcome':rc.classify(r),'raw_sha256':sha(p)})
for tool in ['n1detect','goone','goperf','qcontroller']:
 rr=[r for r in status if r['tool']==tool];success={r['repo'] for r in rr if rc.classify(r)=='성공'}
 for scope in ['all','successful_repositories']:
  bb=[r for r in br if scope=='all' or r['repo'] in success]
  for detector in ['analyzer','ext_'+tool]:
   pos=[r for r in bb if r['final']=='가능성 높음'];known=[r for r in bb if r['final'] in ['가능성 높음','아님']];det=[r for r in known if r[detector]=='1'];tp=[r for r in det if r['final']=='가능성 높음']
   w=lambda rs:sum(float(r['weight']) for r in rs)
   metrics.append({'comparator':tool,'scope':scope,'successful_repositories':len(success),'detector':detector,'positive_units':len(pos),'detected_known_units':len(det),'tp_units':len(tp),'weighted_tp':w(tp),'weighted_positive':w(pos),'weighted_detected_known':w(det),'weighted_recall':w(tp)/w(pos) if w(pos) else None,'weighted_precision':w(tp)/w(det) if w(det) else None,'label_version':'original frozen reference labels','inference':'point estimates only; success is a post hoc domain, not random repository selection'})
writecsv(HERE/'비교출력_재검증.csv',checks);writecsv(R/'비교도구_성공범위_가중점추정.csv',metrics)
summary={'time':stamp(),'recorded_runs':len(checks),'output_files_found':sum(c['file_present'] for c in checks),'normalized_hash_matches':sum(c['normalized_hash_matches'] for c in checks),'failures':{t:dict(Counter(rc.classify(r) for r in status if r['tool']==t)) for t in ['n1detect','goone','goperf','qcontroller']},'not_new_tool_execution':True,'raw_vs_normalized_hash_distinguished':True}
dump(HERE/'비교조건_대조결과.json',summary);log('비교 출력·조건 검증 및 실행 성공 범위 가중 점추정',summary);print(json.dumps(summary,ensure_ascii=False))
