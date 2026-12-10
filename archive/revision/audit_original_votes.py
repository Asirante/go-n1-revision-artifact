from prepare import *
import collections
truth=readcsv(SUP/'data/final_truth.csv');byid={r['unit_id']:r for r in truth};source=HERE/'원자료사본/feasibility/verify/verdicts_test'
votes=collections.defaultdict(dict);models=['gem3-8flash','gpt5-6luna','opus5-5medium'];mismatches=[];counts={}
for model in models:
 count=0
 for p in sorted(source.glob('test_*/'+model+'.csv')):
  for r in readcsv(p):
   uid=r.get('case_id','')
   if uid not in byid:continue
   if model in votes[uid]:raise ValueError('Duplicate original vote '+uid+' '+model)
   votes[uid][model]={'C3':r['기준3_반복증가'],'label':r['판정'],'note':r['메모'],'origin':r['출처'],'source':str(p.relative_to(HERE))};count+=1
   if byid[uid]['ai_'+model]!=r['판정']:mismatches.append({'unit_id':uid,'model':model,'source_label':r['판정'],'frozen_truth_ai_column':byid[uid]['ai_'+model]})
 counts[model]=count
screen=readcsv(HERE/'C3_전체단위_선별대장.csv');index={r['unit_id']:r for r in screen};existing={r['unit_id'] for r in readcsv(R/'C3_기존구조음성_검토목록.csv')};validation={r['unit_id'] for r in readcsv(HERE/'검증표본_관리자대조표.csv')}
items=[]
for uid,vs in votes.items():
 r=byid[uid];x=[m for m,v in vs.items() if v['C3']=='X'];disagree=len({v['C3'] for v in vs.values() if v['C3'] not in ['','-']})>1
 if x or uid in existing:
  items.append({'unit_id':uid,'repo':r['repo'],'file':r['file'],'loop_line':r['loop_line'],'call_line':r['call_line'],'old_final':r['final'],'old_source':r['how'],'existing_structural_C3_negative':uid in existing,'in_validation_sample':uid in validation,'original_C3_X_count':len(x),'original_C3_disagreement':disagree,'original_C3_values':'; '.join(m+':'+v['C3'] for m,v in vs.items()),'old_reason_candidates':' | '.join(m+': '+v['note'] for m,v in vs.items() if v['C3']=='X'),'new_review_status':'기존 AI 근거는 검토 단서이며 새 코드 검증 아님','new_label':'변경하지 않음'})
writecsv(HERE/'C3_원판정_우선검토대상.csv',items)
summary={'time':stamp(),'source_votes_per_model':counts,'distinct_nonauto_units':len(votes),'AI_column_mismatches':mismatches,'C3_any_X_or_structural_candidates':len(items),'candidate_loops':len({(r['repo'],r['file'],r['loop_line']) for r in items}),'candidate_original_labels':dict(collections.Counter(r['old_final'] for r in items)),'overlap_with_validation':sum(r['in_validation_sample'] for r in items),'C3_disagreement_candidates':sum(r['original_C3_disagreement'] for r in items),'interpretation':'All old vote rows reconciled with frozen truth columns. Prior C3-X claims prioritize source review; do not prove bounds or exhaust all possible changes.'}
dump(HERE/'원판정_대조결과.json',summary);log('원 AI 응답 열 대조·C3 우선 검토 대상 연결',summary);print(json.dumps(summary,ensure_ascii=False))
