import pathlib,json,re,hashlib,subprocess,tarfile,io,datetime
b=pathlib.Path(__file__).resolve().parent
meta={
31:('execution_complete','양성','GetAttachment real MySQL SELECT by distinct UID','request attachment list, no fixed B<20 in normalizer','Normalizer reads/validates all attachments before outer mutation; no per-item writes in target loop. Authorization and concurrent-state semantics still require preservation.'),
32:('execution_complete','양성','getEventObjectName EventTask branch -> GetTask SELECT by project/task','variable event list; EventTask enum is not a bound on event rows','Read-only event enrichment. Fixture uses distinct task IDs; other event types not inferred.'),
33:('execution_complete','양성','recursive buildCondition memberOf -> persisted Casbin LoadPolicy SELECT plus user SELECT','variable LDAP AND children, no fixed source list','Each term reloads current persisted policy, then reads group users; no writes in filter builder. Other equality branches can be pure. Concurrent policy changes and error swallowing not claimed batch-safe.'),
34:('execution_complete','미확정','getGroupMember -> GetUserByUserIdOnly SELECT by SCIM ID','variable deduplicated newSet user IDs','Read-modify-write caller: each member lookup precedes actual UpdateUser/group-policy writes. Target itself read-only; classify as RMW context, not pure repeated write. Safe prefetch semantics not established for all workloads.'),
35:('structure_only','음성','Pinned fs.URI.String only invokes net/url.URL.String; no DB','variable URL arguments; error branch conditional','Original GetDirectLink117 error branch not executed. Direct helper supplement cannot establish original callsite reach.'),
36:('execution_complete','양성','mysqlSpaceMemberActive SELECT role by space/user','variable distinct attached memo IDs and spaces','All snapshot/member validation occurs before subsequent DELETE loop, within actual transaction. No write between these read iterations; transaction/authorization semantics must remain.'),
37:('execution_complete','반복쓰기','findCreatePage actual GORM FirstOrCreate SELECT then INSERT','variable imported records/pages','Target is read-or-create; earlier inserted rows affect repeated page keys. Actual INSERTN kept separate from SELECTN; not a pure read-only optimization claim.'),
38:('execution_complete','양성','GetCollectionLastPostTime SELECT posts created ordered LIMIT1 per collection','variable owned collection rows; MaxBlogs0 unlimited in valid admin fixture','LIMIT1 is per-collection latest post selection, not pagination/stream of loop. Read-only listing; aggregation must preserve empty-collection handling.'),
39:('execution_complete','반복쓰기','findCreateUser actual GORM FirstOrCreate SELECT then INSERT','variable imported records/users','Target is read-or-create; earlier inserted users affect duplicate identities. Actual INSERTN separate; no pure read batching claim.'),
40:('execution_complete','양성','compressFileToArchive -> GetEntitySource reads entity each iteration plus cached storage policy/node lookup','variable URI/file list, no forced small bound with default MaxArchiveSize0','Local file stream copied into ZIP, but all fs.File values are preloaded and entity IDs are already known. DB read target is per-entity lookup; policy cache retained, concurrent file modifications and resource lifetime not claimed batch-safe.'),
41:('unresolved','미확정','No observed target: fixture failed before cronTask','due DB task rows variable by source only','Source shows SetRun before target and Publish afterward. Original callsite not reached; no runtime query inference.'),
42:('execution_complete','양성','getSecretSyncPaths SELECT by sync_id','variable DB enabled sync rows; no fixed small row bound','Read-only enabled sync loading; real storage/credential relationships preserved. No remote Vault calls.'),
43:('execution_complete','양성','tx.QueryRowContext actual memo snapshot SELECT by memoID','variable distinct attached memo IDs','Reads occur in same transaction before DELETE loop; expected content validation/state must be preserved. No intervening per-memo write in read loop.'),
44:('unresolved','미확정','No observed target: fixture failed before cronTask','due DB task rows variable by source only','Source shows task/project writes within caller; no runtime target evidence.'),
45:('execution_complete','양성','mysqlSpaceExists SELECT EXISTS by spaceID','variable distinct attached memo spaces','Same-transaction snapshot authorization before subsequent DELETE loop. No write between selected reads; security checks cannot be omitted.'),
46:('unresolved','미확정','Pure entityServiceTracer -> otel.Tracer by pinned source; repaired run reached315 once but caller failed','variable parsed CSV rows with nonempty TagStr','Failed downstream createCSVLocation with missing HB.location. Partial reached branch only; not counted complete or negative.'),
47:('execution_complete','음성','TotalTimeBy traverses SummaryItems in memory; no DB','variable Summary.Entities collection','Actual newDataFrom goroutines/WaitGroup retained. Designated233 block used, not total callee count across other categories.'),
48:('execution_complete','양성','GetTemplateVaults SELECT project/template vault rows','variable template rows, loadVaults=true','Read-only template enrichment. Empty vault fixtures reach initial read but not nested FillTemplateVault; do not infer nested cost.')}
groups={31:'memos',32:'semaphore',33:'casdoor33',34:'casdoor34',35:'cloudreve35',36:'memos',37:'artalk',38:None,39:'artalk',40:'cloudreve40',41:'goploy',42:'semaphore',43:'memos',44:'goploy',45:'memos',46:'homebox',47:'wakapi',48:'semaphore'}

def cover(o,n,rep,side,packet):
 p=o/f'n{n}_r{rep}.cover';out=[]
 if not p.exists():return out
 for l in p.read_text().splitlines():
  m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',l)
  if m and m[1].endswith(packet['file']) and int(m[2])<=side['call_line']<=int(m[4]):out.append({'start':int(m[2]),'end':int(m[4]),'count':int(m[7]),'raw':l})
 return out

def selected(i,head,chunk):
 if i==31:return 'SQL query=' in head and 'FROM `attachment`' in head
 if i==32:return 'SQL SELECT task.*' in head and 'getEventObjectName' in chunk
 if i==33:return '[SQL] SELECT' in head and '.buildCondition(' in chunk
 if i==34:return '[SQL] SELECT' in head and '/scim.getGroupMember(' in chunk
 if i==36:return 'SQL query="SELECT role FROM space_member' in head
 if i==37:return 'SQL kind=pages query="SELECT' in head and '.findCreatePage(' in chunk
 if i==38:return 'SQL query="SELECT created FROM posts WHERE collection_id' in head
 if i==39:return 'SQL kind=users query="SELECT' in head and '.findCreateUser(' in chunk
 if i==40:return 'driver.Query: query=SELECT' in head and ').compressFileToArchive(' in chunk
 if i==42:return 'SQL select id, sync_id, path' in head and '.getSecretSyncPaths(' in chunk
 if i==43:return 'SQL query="SELECT creator_id, row_status, space_id' in head
 if i==45:return 'SQL query="SELECT EXISTS(SELECT 1 FROM space' in head
 if i==48:return 'SQL select * from project__template_vault' in head and '.GetTemplateVaults(' in chunk
 return False

def args(head):
 m=re.search(r'args=\[([^\[\]]*)\]',head)
 if m:return m[1]
 m=re.search(r'\[([^\[\]]*)\] - [^\[]*$',head)
 if m:return m[1]
 m=re.search(r'\[(\d+:.*?)\] \(',head)
 if m:return m[1]
 raise Exception('missing args '+head[:100])

for i in range(31,49):
 o=b/f'RV-{i:03d}';packet=json.loads((o/'packet.json').read_text());side=json.loads((o/'callsite.json').read_text());status,label,c1,c3,c4=meta[i];runs=[];attribution=[]
 for n in [1,5,20]:
  for rep in [1,2]:
   f=o/f'n{n}_r{rep}.log'
   if not f.exists():continue
   txt=f.read_text();chunks=re.split(r'(?=    rv_blind_test.go:\d+: (?:XORM|SQL |WRITE ))',txt)[1:];sql=[];writes=[]
   for chunk in chunks:
    head=chunk.splitlines()[0]
    if selected(i,head,chunk):sql.append({'sql_log':head.strip(),'arguments':args(head),'stack_target_confirmed':True})
    if i in [37,39] and ('SQL kind='+('pages' if i==37 else 'users')+' query="INSERT') in head:writes.append(head.strip())
   blocks=cover(o,n,rep,side,packet);passed='--- PASS:' in txt
   q=len(sql) if status=='execution_complete' else None;d=len({s['arguments'] for s in sql}) if status=='execution_complete' else None
   run={'N':n,'repetition':rep,'pass':passed,'target_callsite_coverage_blocks':blocks,'q_target':q,'d_argument_vectors':d,'writes_in_target':len(writes) if i in [37,39] else None,'evidence':[f.name,f'n{n}_r{rep}.cover']};runs.append(run);attribution.append({'N':n,'repetition':rep,'selected_SQL':sql,'selected_writes':writes})
 (o/'sql_attribution.json').write_text(json.dumps(attribution,ensure_ascii=False,indent=2))
 lim=['AI-assisted execution/source evidence; not human expert judgment or final study label.','Fixture-specific evidence; no universal batching semantics claim.']
 if i==35:lim+=['Direct helper runs only; original caller failure branch not reached. Structure-only cannot be counted as execution complete.']
 if i in [41,44]:lim+=['Initial missing web/dist build repair consumed the single retry. Then pinned schema already seeded admin user1; duplicate user fixture insert failed before target. Requires corrected seed handling in a separately authorized protocol round.']
 if i==46:lim+=['First attempt Ent.Debug incompatible with concrete driver assertion. Sole repair removed it; new run reached315 once but failed createCSVLocation because no location given. No six completed runs. SQL logging disabled after repair; source purity is not a log-absence claim.']
 if i==34:lim+=['Target SELECT growth established; final pure-read versus RMW treatment intentionally unresolved.']
 allpass=len(runs)==6 and all(x['pass'] for x in runs)
 if status=='execution_complete':assert allpass,(i,runs)
 result={'packet_id':o.name,'status':status,'C1':c1,'C2':'Distinct actual SQL argument vectors recorded per run.' if status=='execution_complete' and i!=47 else ('not applicable to pure in-memory target' if i in [35,47] else 'unresolved beyond available partial/source evidence'),'C3':c3,'C4':c4,'observations':[json.loads((o/'plan.json').read_text()).get('fixture','See plan fixture'),f'All six independent runs completed successfully: {allpass}.','SQL selection and exact callsite block counts retained in sql_attribution.json and runs below.'],'runs':runs,'proposed_label':label,'evidence_files':sorted(p.name for p in o.iterdir() if p.is_file() and p.name!='result.json'),'source_hashes':json.loads((o/'source_hash.json').read_text()),'command_log':['../'+groups[i]+'/build_command.json','runs.json'] if groups[i] else ['binary_provenance.json','runs.json','../run_038.py'],'limitations':lim,'execution_type':'structure_only_direct_helper' if i==35 else 'actual_original_caller','model_identity':'unknown','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 (o/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(o.name,status,label,[(x['N'],x['repetition'],x['q_target'],x['d_argument_vectors'],[z['count'] for z in x['target_callsite_coverage_blocks']]) for x in runs])
