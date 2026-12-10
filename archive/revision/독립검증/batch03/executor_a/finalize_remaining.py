import pathlib,json,re,datetime
b=pathlib.Path(__file__).resolve().parent
meta={
91:('음성','seoSitemapLastMod formats timestamp locally; no SQL.','Persisted category collection is variable.','Original static sitemap builder and XML assertions; category query before loop excluded.','bbs091_repaired'),
93:('양성','Actual prepared tag SELECT per bookmark; q=N.','Variable persisted bookmark results.','Original complete GetBookmarks hydration, real PostgreSQL; outer bookmark query excluded.','shiori093'),
94:('양성','Actual attachment SELECT per UUID; q=N.','Variable request attachment UUID list.','Real transaction ownership/existence checks; only validation exercised, no mutation in this caller.','bbsservices'),
101:('음성','Concrete dbfs File.Size returns in-memory size; no SQL.','Outer source file list is request-variable; this fixture onefolder expands to Ndescendants.','Exact AST nearest loop176 has I=1, selected callback203 executes Ntimes within original Walk. Child iteration scaling is not outer-loop scaling. Initial walked-file limit failure and sole validgroupconfig repair retained.','cloudreve101'),
105:('양성','GetAccessKey reads one credential per host config; q=N.','Persisted host config rows variable.','Actual valid HTTPS credential URL rewriting; no network connection or SSH agent required. Secret deserialize retained.','semaphore105108'),
107:('음성','Selected email helper reads real suspended user; q=1 in normal singleton channel fixture.','Original UpdateUserNotificationConfig producer writes one Inbox channel; natural source configuration tested, not duplicated artificially.','Suspended-user branch returns before delivery; active email delivery not covered. Natural cardinality1 only.','answer107'),
108:('양성','Actual GetIntegrationExtractValues SELECT per integration; q=N.','Persisted integration list variable.','Full BackupDB.load, valid template/repository keys, empty extract result per integration. Other backup reads excluded. OSS workflow no-op downstream does not implement target.','semaphore105108'),
110:('음성','One real enabled-sync SELECT on every actual scheduler tick; q=N with repeated same args.','Unbounded temporal ticker loop, not a variable collection of rows.','Original60second timer and Start/run/Stop; I=N+1 includes stop iteration, C=N. Empty enabled-sync rows and no synchronization writes. Temporal polling/stream semantics retained.','scheduler110'),
112:('양성','getPermissionEnforcer performs real adapter metadata reads and filtered permission policy SELECT; cold cache measured.','Variable enabled Approved Application permission rows.','Real persisted policy adapter and source cache retained. Metadata reads distinguished from business policy reads; permission loop original success accumulation retained.','casdoor'),
121:('양성','VoteService.Get reads one vote per topic; q=N.','Persisted paginated topic list variable.','Valid owner-role context supplied to original admin handler; upstream authentication transport excluded. BuildVote option/user reads are siblings and excluded.','bbsadmin'),
122:('음성','Concrete readonly SQLite error Error string is local; no target SQL.','Original fixed migration registry; actual first-noop then failure gives I=C=1.','Real readonly DB fault after original noop migration; original version UPDATE outside pure Error target. Only fault handling validated.','answer122'),
123:('양성','BuildSimpleTopic reads cold user, category and topic-tag links plus initial levelconfig read; q=3N+1 in fixture.','Persisted paginated topic list variable.','Original render with distinct authors/categories; empty topic-tag lists and cold real user cache. Other data/cache states not inferred. Sibling vote rendering excluded.','bbsadmin'),
124:('음성','Actual sql.ErrNoRows Error is local string return; no target SQL.','Variable due task list, exact fault branch Ntimes.','Real DB fault fixture deliberately removes preseeded admin1; SetRun write precedes user-read failure. OriginalcronTask continues, no deploymentworker starts. Not intact normal-account evidence.','goploy124'),
127:('반복쓰기','importMemo new-record branch performs actual user authorization read, memo INSERT and post-create memo/lock reads.','Validated archive records are variable external input.','Original archive reader/writer and ImportMemoExport. Read/write transaction semantics preserved; fresh private NORMAL records without attachments/relations/spaces. Earlier bulk existing lookup outside target.','memos127')}
def covers(o,n,rep,p):
 out=[];f=o/f'n{n}_r{rep}.cover'
 if f.exists():
  for line in f.read_text().splitlines():
   m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',line)
   if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):out.append({'start':int(m[2]),'end':int(m[4]),'count':int(m[7]),'raw':line})
 return out
def target(i,h,ch):
 if i==93:return 'FROM bookmark_tag bt' in h and 'pg.go:413' in ch
 if i==94:return '(*attachmentRepository).Get(' in ch
 if i==105:return '.GetAccessKey(' in ch
 if i==107:return '.sendInviteAnswerNotificationEmail(' in ch
 if i==108:return '.GetIntegrationExtractValues(' in ch
 if i==110:return '.tick(' in ch
 if i==112:return '/object.getPermissionEnforcer(' in ch
 if i==121:return '(*voteService).Get(' in ch
 if i==123:return '/render.BuildSimpleTopic(' in ch
 if i==127:return '(*memoImporter).importMemo(' in ch
 return False
def arguments(h):
 h=h.split('STACK',1)[0]
 m=re.search(r'args=\[(.*?)\]',h)
 if m:return m[1]
 arr=re.findall(r'\[([^\[\]]*)\]',h)
 return arr[-1] if arr else None
for i,(label,c1,c3,c4,group) in meta.items():
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());runs=[];attr=[]
 for n in ([1] if i in [107,122] else [1,5,20]):
  for rep in [1,2]:
   f=o/f'n{n}_r{rep}.log';txt=f.read_text();assert '--- PASS:' in txt,(i,n,rep)
   chunks=re.split(r'(?=    rv[^\s]*\.go:\d+: (?:SQL |XORM |WRITE |SQLTRACE ))',txt)[1:];qs=[];ws=[]
   for ch in chunks:
    h=ch.splitlines()[0]
    if not target(i,h,ch):continue
    entry={'sql_log':h.strip(),'arguments':arguments(h),'attribution':'selected original target subtree by runtime stack and SQL shape'}
    if re.search(r'(?:query="|SQL |\[SQL\] )(?:SELECT|select|WITH|with)\b',h):qs.append(entry)
    elif 'WRITE query=' in h or re.search(r'\b(INSERT|UPDATE|DELETE|CREATE)\b',h):ws.append(entry)
   blocks=covers(o,n,rep,p);assert blocks and max(x['count'] for x in blocks)>0,(i,n,rep)
   c=max(x['count'] for x in blocks);rawi=1 if i==101 else n+1 if i==110 else n
   runs.append({'N':n,'repetition':rep,'pass':True,'target_calls':c,'loop_iterations':rawi,'q_target':len(qs),'d_argument_vectors':len({q['arguments'] for q in qs}),'writes_in_target':len(ws),'target_callsite_coverage_blocks':blocks,'observed_assertions':[x.strip() for x in txt.splitlines() if 'OBS ' in x],'evidence':[f.name,f'n{n}_r{rep}.cover']})
   attr.append({'N':n,'repetition':rep,'selected_SQL':qs,'selected_writes':ws})
 (o/'sql_attribution.json').write_text(json.dumps(attr,ensure_ascii=False,indent=2))
 j={'packet_id':o.name,'status':'execution_complete','C1':c1,'C2':'Actual read-query parameter vectors counted; same vector across query shapes counts once. See sql_attribution.json.','C3':c3,'C4':c4,'observations':['Actual original callsite reached, exact sidecar used.','Runtime scope is fixture-specific; surrounding operations excluded.'],'runs':runs,'proposed_label':label,'execution_type':'actual_original_caller','limitations':['AI-assisted evidence, not human expert review or final study label.',c4],'source_hashes':json.loads((o/'source_hash.json').read_text()),'command_log':['runs.json','../'+group+'/build_command.json'],'model_identity':'unknown','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 j['evidence_files']=sorted(x.name for x in o.iterdir() if x.is_file() and x.name!='result.json');(o/'result.json').write_text(json.dumps(j,ensure_ascii=False,indent=2));print(o.name,[(x['N'],x['target_calls'],x['loop_iterations'],x['q_target'],x['d_argument_vectors'],x['writes_in_target']) for x in runs])
blocked={98:('unresolved','Pinned OSS workflow store normal CreateWorkflowTemplate/CreateWorkflowRun return zero-value no-op results. Actual dependency probes confirm no supported persisted WorkflowRunID producer; original TaskPool site972 unreached.','workflowblocker'),103:('structure_only','Original pipe.Stop(false) directly executed on real pipe instances, but original queue-full scanCampaigns481 never reached. Controlled valid saturation/lifecycle fixture not established; helper is supplementary only.','listmonk103'),109:('unresolved','First runtime exits cmd init for missingconfig. Sole environment repair provides original full bootstrap schema/config/assets; second runtime reaches harness but multi-command schema is rejected by prepared driver instrumentation before target. No further retry; original exp201 not validated.','listmonk109'),113:('unresolved','Parent control hold: overlap with automatically interrupted workflow remains unverified. Existing build/run artifacts auxiliary only; no further execution or target attribution authorized. Denominator retained.','cloudreve'),117:('unresolved','Parent control hold: overlap with automatically interrupted workflow remains unverified. Existing build/run artifacts auxiliary only; no further execution or target attribution authorized. Denominator retained.','cloudreve'),120:('unresolved','Unmodified registered plugin baseline exposes no active vector-search producer. Actual EmbeddingService.SearchSimilar diagnostic returns no-vector-plugin error; original result loop447 not reached. No synthetic plugin results.','answer120'),128:('unresolved','Pinned OSS workflow store disabled no-op normal producer cannot establish supported persisted WorkflowRunID. Actual dependency probes confirm; original TaskPool983 unreached.','workflowblocker')}
for i,(status,why,group) in blocked.items():
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());obs=[]
 if i not in [113,117]:
  for f in sorted(o.glob('n*_r*.log')):
   n,rep=map(int,re.findall(r'\d+',f.stem));txt=f.read_text();obs.append({'N':n,'repetition':rep,'supplementary_pass':'--- PASS:' in txt,'original_site_validated':False,'target_callsite_coverage_blocks':covers(o,n,rep,p),'observed_assertions':[x.strip() for x in txt.splitlines() if 'OBS ' in x or 'BLOCKER' in x],'evidence':f.name})
 j={'packet_id':o.name,'status':status,'C1':'Original-site execution unresolved. '+('Stop implementation is atomic flag access only; supplementary helper q=0, not scanner evidence.' if i==103 else ''),'C2':'Unresolved at original callsite.','C3':'No final C3 adjudication from missing original-site evidence; consult pinned source separately.','C4':why,'observations':[why],'runs':obs,'proposed_label':'미확정','execution_type':'supplementary_helper_only' if i==103 else 'held_auxiliary_only' if i in [113,117] else 'dependency_or_environment_blocker','limitations':['AI-assisted evidence, not human expert review or final study label.',why],'source_hashes':json.loads((o/'source_hash.json').read_text()),'command_log':['runs.json','../'+group+'/build_command.json'],'model_identity':'unknown','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};j['evidence_files']=sorted(x.name for x in o.iterdir() if x.is_file() and x.name!='result.json');(o/'result.json').write_text(json.dumps(j,ensure_ascii=False,indent=2));print(o.name,status)
