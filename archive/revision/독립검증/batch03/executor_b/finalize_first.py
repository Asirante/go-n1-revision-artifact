import pathlib,json,re,hashlib,shutil
B=pathlib.Path(__file__).resolve().parent
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bases={49:'Actual GORM First performs one SELECT for each distinct existing config key.',50:'Actual supplied-entity/supplied-policy slave archive branch obtains local entity sources without a DB lookup; original archive completes with N entries.',51:'Entity.ID is a field getter; original FindDesiredEntity visits N persisted-shape entity objects and selects the final ID.',52:'Actual CommentService.GetCommentWithPage performs question lookup, comment count and page read per visible question; 3N reads and 2N distinct argument vectors.',53:'Actual database/sql.Rows.Scan converts already-fetched row values; the one preceding SELECT is outside the designated call.'}
semantics={49:'Read-modify-write config update: target First precedes Save. No batching equivalence claimed.',50:'Slave archive consumes actual local file streams and writes ZIP; supplied policy/entity branch only. Ordinary DB-backed entity resolution is not covered.',51:'Early-return linear entity selection; fixture selects last entry. Additional assertion ID getter calls excluded from original line731 coverage.',52:'Original empty-comment page size3 retained; questions have persisted visible owner. No writes in observed target.',53:'Original row streaming retains one preceding SELECT and N Scan calls. No Scan SQL attributed from its surrounding query.'}
for i in range(49,55):
 id=f'RV-{i:03}';d=B/id;p=json.loads((d/'packet.json').read_text(encoding='utf-8')); h=list((B/'copies').rglob(f'blind_rv{i:03}_test.go'))
 obs={'summaries':[],'coverage':[],'growth_checks':[]}
 for f in sorted(d.glob('n*_r*.log')):
  for line in f.read_text(errors='replace').splitlines():
   if line.startswith('{'):
    try:v=json.loads(line)
    except ValueError:continue
    if v.get('event')=='summary':obs['summaries'].append({'file':f.name,**v})
 for f in sorted(d.glob('n*_r*.cover')):
  blocks=[]
  for line in f.read_text().splitlines():
   m=re.match(r'(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$',line)
   if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):blocks.append(line)
  obs['coverage'].append({'file':f.name,'designated_call_containing_blocks':blocks})
 if i!=54:
  assert len(obs['summaries'])==6 and all(json.loads(f.read_text())['exit']==0 for f in d.glob('n*_r*.command.json'))
  for rep in (1,2):
   rows={s['N']:s for s in obs['summaries'] if s['file'].endswith(f'r{rep}.log')};q={n:rows[n]['target_read_queries'] for n in (1,5,20)};a={n:rows[n]['distinct_target_read_args'] for n in (1,5,20)}
   obs['growth_checks'].append({'rep':rep,'q':q,'d':a,'read_growth_predicate':q[20]>=20 and q[20]-q[1]>=19 and q[5]-q[1]>=4,'distinct_growth_predicate':a[20]>=20 and a[20]-a[1]>=19})
  obs['loop_accounting']='Original loop body and designated call count N; selected coverage blocks plus unchanged source establish attribution. Loop header entry count is not substituted for body iterations.'
  assert len(h)==1;shutil.copyfile(h[0],d/'executed_harness.go')
 save(d/'observations.json',obs)
 interruption='Automatic-control interruption before harness preparation/runtime. No RV-054 harness written or executed; original-package compile preflight is not a runtime observation. Parent prohibits retry or transfer. Plan and frozen denominator retained.'
 result={'packet_id':id,'status':'unresolved' if i==54 else 'execution_complete','C1':{'value':None if i==54 else i in (49,52),'basis':interruption if i==54 else bases[i]},'C2':{'value':None if i==54 else (True if i in (49,52) else 'not_applicable'),'basis':'Distinct actual bound argument vectors in SQL traces.' if i in (49,52) else 'No accepted target read sequence.'},'C3':{'value':None if i==54 else True,'basis':'No enforced normal B<20 established; tested size is not a bound proof.'},'C4':{'basis':interruption if i==54 else semantics[i],'prefetch_equivalence_proven':False},'observations':obs,'proposed_label':'미확정' if i==54 else ('반복쓰기' if i==49 else '양성' if i==52 else '음성'),'not_final_study_label':True,'repair_count':1 if i==52 else 0,'limitations':[interruption] if i==54 else ([semantics[i]]+(['Initial passing traces had no persisted owner and are auxiliary only. Sole repair adds actual owner/schema; attempt1 retained.'] if i==52 else [])),'source_hashes':{'target_sha256':sha(d/'target_source.go'),'expected':p['full_source_sha256'],'matches':sha(d/'target_source.go')==p['full_source_sha256']},'model_identity':'unknown','human_expert_review':False,'denominator_retained':True,'prohibited_exposure':'No old labels/results read; prior batch02 incidental NEW fixture-type exposure documented in its exposure_log.json.'}
 if h:result['source_hashes']['harness_sha256']=sha(d/'executed_harness.go')
 result['evidence_files']=[str(f.relative_to(B)).replace('\\','/') for f in sorted(d.rglob('*')) if f.is_file() and f.suffix!='.test' and f.name!='result.json']
 result['command_log']={'preflight':id+'/preflight_command.json','build':id+'/build_command.json' if i!=54 else None,'runs':[id+'/'+f.name for f in sorted(d.glob('n*_r*.command.json'))]}
 save(d/'result.json',result)
save(B/'blinding_log.json',{'old_labels_or_results_read':False,'prior_exposure':'Batch02 exposure_log.json records incidental NEW other executor fixture type; no old labels/results. Potential input influence was recorded there as indeterminate. No other executor artifacts read.','model_identity':'unknown'})
print('Finalized RV049-054; RV054 unverified due automatic control, no runtime failure inferred.')
