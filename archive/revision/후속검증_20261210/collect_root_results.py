from pathlib import Path
import json,re,hashlib
F=Path(__file__).resolve().parent;H=F.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
for packet,marker,line,label,basis in [('RV-041','model.ProjectServer.GetBindServerListByProjectID',122,'양성','ProjectServer/server binding SELECT: per-project arguments, no write to these binding rows; Project.Publish updates different table.'),('RV-044','model.Project.GetData',110,'반복쓰기','Project.GetData loads project row; Project.Publish updates same project.id after SetRun. Same-row read/modify/write operational definition applies.')]:
 o=F/'goploy';runs=[]
 for r in json.loads((o/'TestRV041044/runs.json').read_text()):
  p=o/'TestRV041044'/r['log'];text=p.read_text(encoding='utf-8')
  chunks=re.split(r'(?=SQL query=|WRITE query=)',text)
  hits=[c for c in chunks if c.startswith('SQL query=') and marker in c.split('created by')[0]]
  args=[re.search(r'args=(.*?) STACK=',c).group(1) for c in hits]
  cover=(p.with_suffix('.cover')).read_text();blocks=[l for l in cover.splitlines() if f'/deploy.go:{line}.' in l]
  assert len(hits)==r['N'] and len(set(args))==r['N'] and r['exit']==0
  assert blocks and int(blocks[0].split()[-1])==r['N']
  runs.append({**r,'q':len(hits),'d':len(set(args)),'target_blocks':blocks,'log_sha256':sha(p),'argument_vectors':args})
 assert len(runs)==6
 dump(o/(packet+'.json'),{'packet_id':packet,'status':'execution_complete','blinded':False,'human_expert_review':False,'proposed_label':label,'criterion_basis':basis,'runs':runs,'production_go_unchanged':True,'source_integrity':'source_integrity.json','followup_plan':'plan.json','C3':'DB project_task list; no enforced B<20','limitations':['Queued deployment tasks never executed; observation covers actual cronTask database and enqueue path.','RMW reclassification is operational interpretation, not automatically original AI inference error.'],'final_reference_label':None})
o=F/'semaphore'
dump(o/'RV-020.json',{'packet_id':'RV-020','status':'unresolved','blinded':False,'human_expert_review':False,'proposed_label':'미확정','environment_repaired':True,'initial_process_successes':6,'reason':'Linux native SQLite temporary storage fixed migration I/O. All six app runs reached target with q=N. However gorp trace logged pointer addresses rather than bound SQL values (N20 distinct addresses18 in first repetition); these cannot establish d. The sole instrumentation repair failed compilation at wrong database field depth.','retry_limit_reached':True,'evidence':['attempt0/runs.json','attempt0/rv_followup_test.go','repair.json','build.log'],'final_reference_label':None})
o=F/'goploy'
dump(o/'RV-063.json',{'packet_id':'RV-063','status':'unresolved','blinded':False,'human_expert_review':False,'proposed_label':'미확정','attempts':2,'reason':'After one fixture repair the real read-only MySQL error and target branch occur, but the counter misses errors raised during statement preparation; harness assertion fails. Retry limit reached.','observed_error':'MySQL1792 read-only transaction','limitations':['Not an execution success; no six-run accepted sequence.','Error message absence from SQL wrapper counter is an instrumentation limitation, not target absence.'],'evidence':['attempt0_RV063/n1_r1.log','TestBlindRV063/n1_r1.log','TestBlindRV063/n1_r1.cover','repair.json'],'final_reference_label':None})
print('2 completed execution candidates, 2 unresolved; valid root SQL/coverage checks passed')
