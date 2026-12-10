import pathlib,json,re,hashlib,shutil,sys
B=pathlib.Path(__file__).resolve().parent
META={
55:(True,'양성','One real order SELECT per distinct payment owner group; GetPayments empty-owner list is the selected all-organizations route.','Already batches all order names within each owner. Tested N is distinct owners, not number of payments; no owner-count upper bound established.'),
56:(True,'양성','Cold-cache GetRolesByUserID calls real db.GetRole once per distinct normal role.','Warm cache and repeated role IDs change counts; fixture deliberately records cold distinct roles.'),
57:(True,'양성','Actual GetTemplates calls GetTemplateEnvironments per template.','Empty environment results tested, preserving normal repository/project setup and other template reads.'),
58:(True,'반복쓰기','Original CSV existing-import-ref update branch calls GetByRef per item.','CSV read-modify-write interactions remain real; no equivalent prefetch claimed.'),
59:(False,'음성','buildCasbinRule builds the new rule object without DB access.','Exact newLine line91 excludes oldLine90 and subsequent UPDATE. Real transaction/update retained.'),
60:(True,'반복쓰기','Original Forbidden async topic deletion invokes actual TopicService.Delete and registered event handlers.','Topic status changes, counters, index and event-handler writes preserved. Completion observed before ending window.'),
61:(True,'양성','Original MatchAllTags expandTags closure runs descendant SELECT per distinct leaf tag.','Leaf-tag fixture only. Descendant expansion, overlap and recursion can alter read and duplicate counts.'),
65:(True,'양성','Original findChildrenAuthority reads children once per leaf root authority.','Normal UseStrictAuth=false configuration; actual existing authority parameter. No claims about strict branch or nonleaf recursion.'),
68:(False,'음성','NewImport returns a local Import structure.','Original Rollback on parsed source-shaped AST, not a claim of compiled fixture program semantics. Subsequent Rollback receiver effects excluded.'),
74:(True,'반복쓰기','Original FirstOrCreate runs real SELECT and INSERT per new API registration.','Read/create transaction preserved; designated terminal call differs from neighboring pure Model builder.'),
75:(True,'양성','Original full backup load queries integration matchers per integration.','Empty matcher lists tested. Other backup reads excluded; no equivalence of batching assumed.'),
77:(False,'음성','rssEnclosure.Size trims/parses a length string, with no DB operation.','Valid distinct absolute URL strings parsed only; no network fetch. Exact Size call separated from other enclosure work.'),
78:(False,'음성','formatTime converts time through Unix milliseconds without DB access.','Exact UpdatedAt call excludes CreatedAt conversion; actual legacy-to-Ent migration reads/writes retained.'),
81:(True,'반복쓰기','Actual readPostgresMemoSpaceState executes a PostgreSQL EXISTS query per distinct space.','Original attachment-authorization helper only, with valid author/active memberships and expected content checks. Full public deletion not executed; write-policy dependence retained.'),
83:(True,'반복쓰기','Original DeleteRole invokes UpdatePermission read/update/policy refresh per referencing permission.','Original Casbin model/adapter and local SQL remain real; parent role deletion excluded from target attribution.'),
84:(False,'음성','Original MakeTranslator closure follows normal missing-translation fallback without DB access.','Only production MakeTranslator fallback covered; arbitrary externally supplied Translator callbacks not generalized.'),
85:(True,'양성','Cold-cache original HasChildPermission calls op.GetRole for each distinct normal role.','Nonmatching scopes avoid early true return. Warm cache, duplicate roles and early-match branches differ.'),
89:(False,'음성','isResourceHit loops over in-memory resource strings.','Original CheckLoginPermission loads a valid non-admin user and approved permissions first. Surrounding reads excluded; resources intentionally do not match.'),
}
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for num in map(int,sys.argv[1:]):
 d=B/f'RV-{num:03}';p=json.loads((d/'packet.json').read_text(encoding='utf-8'));c1,label,basis,lim=META[num];obs={'summaries':[],'coverage':[],'growth_checks':[]}
 for f in sorted(d.glob('n*_r*.log')):
  for line in f.read_text(errors='replace',encoding='utf-8').splitlines():
   if not line.startswith('{'):continue
   try:v=json.loads(line)
   except ValueError:continue
   if v.get('event')=='summary':obs['summaries'].append({'file':f.name,**v})
 assert len(obs['summaries'])==6,(num,len(obs['summaries']))
 assert all(json.loads(f.read_text())['exit']==0 for f in d.glob('n*_r*.command.json'))
 for f in sorted(d.glob('n*_r*.cover')):
  blocks=[]
  for line in f.read_text().splitlines():
   m=re.match(r'(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$',line)
   if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):blocks.append(line)
  obs['coverage'].append({'file':f.name,'designated_call_containing_blocks':blocks})
 for rep in (1,2):
  rows={x['N']:x for x in obs['summaries'] if x['file'].endswith(f'r{rep}.log')};q={n:rows[n]['target_read_queries'] for n in (1,5,20)};a={n:rows[n]['distinct_target_read_args'] for n in (1,5,20)}
  obs['growth_checks'].append({'rep':rep,'q':q,'d':a,'read_growth_predicate':q[20]>=20 and q[20]-q[1]>=19 and q[5]-q[1]>=4,'distinct_growth_predicate':a[20]>=20 and a[20]-a[1]>=19})
 if c1:assert all(x['read_growth_predicate'] and x['distinct_growth_predicate'] for x in obs['growth_checks']),(num,obs['growth_checks'])
 assert all(x['designated_call_containing_blocks'] and any(int(y.split()[-1])>0 for y in x['designated_call_containing_blocks']) for x in obs['coverage']),(num,'target coverage absent')
 obs['loop_accounting']='For the selected nonrecursive/leaf/distinct-item fixture, raw designated loop body iterations I=N and designated calls C=N; original source blocks retained above. Loop header entry count is not substituted for body iterations. Async completion/other nested loops noted separately when applicable.'
 repo=B/'copies'/p['repository'].replace('/','__');h=repo/pathlib.Path(p['file']).parent/(f'blind_rv{num:03}_test.go' if num not in (55,59,83,89) else 'blind_casdoor_test.go');assert h.exists(),h;shutil.copyfile(h,d/'executed_harness.go')
 save(d/'observations.json',obs)
 result={'packet_id':d.name,'status':'execution_complete','C1':{'value':c1,'basis':basis},'C2':{'value':True if c1 else 'not_applicable','basis':'Measured target bound argument vectors retained separately from surrounding SQL.' if c1 else 'No target DB reads.'},'C3':{'value':True,'basis':'Variable input list/group source; no enforced normal B<20 established. N20 test is not a bound proof.'},'C4':{'basis':lim,'prefetch_equivalence_proven':False},'observations':obs,'proposed_label':label,'not_final_study_label':True,'repair_count':1 if (d/'repair.json').exists() else 0,'limitations':[lim],'source_hashes':{'target_sha256':sha(d/'target_source.go'),'expected':p['full_source_sha256'],'matches':sha(d/'target_source.go')==p['full_source_sha256'],'harness_sha256':sha(h)},'evidence_files':[str(f.relative_to(B)).replace('\\','/') for f in sorted(d.iterdir()) if f.is_file() and f.suffix!='.test' and f.name!='result.json'],'command_log':{'build':d.name+'/build_command.json','runs':[d.name+'/'+f.name for f in sorted(d.glob('n*_r*.command.json'))]},'model_identity':'unknown','human_expert_review':False,'denominator_retained':True,'blinding_log':'blinding_log.json','review_status':'pending independent evidence audit'}
 save(d/'result.json',result);print('finalized',d.name)
