import pathlib,json,re,datetime
b=pathlib.Path(__file__).resolve().parent
meta={
90:('양성','Real per-user aggregate heartbeat read, alias read, and causally spawned unique-project read. q=3N,d=2N.','Variable eligible DB users; actual100000heartbeats peruser threshold preserved.','Worker dispatch and spawned cache goroutine awaited; cache writes retained. Source project.go139 links spawned read to target; outer active-user/count reads excluded.','wakapi'),
92:('음성','GetMD5EncodeStr is local digest/string computation; q=0.','Expert deployment configuration split into algorithm salts; default list not asserted as immutable bound.','Digest chaining depends on prior digest; no DB target.','alist92'),
95:('음성','parseDate(nonempty UpdatedAt) parses time locally; q=0.','Variable imported records.','Import caller writes preserved; exact196 excludes alternate198 date call.','artalk'),
96:('음성','Local add closure deduplicates endpointIDs in map/slice; q=0.','Variable nonnil relations.','Original endpoint function called; leading MemoID add outside92 excluded.','memos_pg'),
97:('양성','SELECT required attachment binding FOR UPDATE per distinct attachment; q=d=N.','Variable RequiredAttachmentIDs.','Original binding writes89–108 and deletions109–119 precede selected read loop121–129; later memo/relation writes131+ follow it. No intervening writes within selected loop. A grouped read directly before121 would retain phase order; serializable/per-row locking semantics still must be preserved.','memos_mysql'),
99:('반복쓰기','Recursive selected169 child call reads absent child then INSERT; q=N,writes=N.','Variable menu tree; fixture Nparents eachonechild.','Actual transaction and parent-before-child insertion; enclosing parent queries excluded by stack169.','gva99'),
100:('음성','DTO Generate assigns ConfigValue field only; q=0.','Variable request config entries.','Outer read/save preserved; target is assignment only.','goadmin'),
102:('음성','Original registered InitializerName methods return literal strings; q=0.','Closed current source registration list12; ensureTables skips success83, giving11 target calls.','Natural initialization order and DB state retained; no artificial expansion to20. Initial incomplete11registry runs preserved attempt1; sole repair adds ensureTables.','gva102'),
104:('양성','Actual PostgreSQL memo snapshot SELECT per distinct memo; q=d=N.','Variable attached memo IDs.','Same transaction validates snapshots before separate DELETE loop; expectedcontent and ownership preserved.','memos_pg'),
106:('양성','Cold real role cache invokes GetRole DB SELECT per ordinary role; q=d=N.','Variable persisted user-role list; builtinrole enum not bound oncustomroles.','Original JWT Authn middleware, role hydration complete; warmcache cases not inferred.','alist106'),
111:('음성','setReflectAttr JSON-decodes MFA slice and reflects field in memory; q=0.','Variable tabular user rows; two input columns perrow, selected branchonceperrow.','Original generic decoder User instantiation; no fake type with expanded fields.','casdoor'),
114:('음성','Exact sidecar is gorm.DB.Where query builder; noSQL executed inside Where. Enclosing subsequent FirstOrCreate SQL excluded.','Variable API varargs/configuration list.','Whole RegisterApis transaction executes SELECT/INSERT, but these are subsequent chained method calls outside selected Where subtree.','gva114'),
115:('음성','fs.URI.String formats URL locally; q=0.','Variable requested URIs on shared_with_me navigator.','Genuine unsupported-delete capability branch reaches351 before filelookup; evidence scoped to error handling. No successful deletion claimed.','cloudreve'),
116:('반복쓰기','prepareSite reads namedsite then creates absent site; q=N,writes=N.','Variable importedsite names; Ndistinctsites.','Earlier createdsites affect repeated keys; read-or-create statefulness retained.','artalk'),
118:('음성','models.Time.T type conversion used by historical log is pure; q=0.','Variable subscriber heartbeatmessages.','Original historicalbranch66, later summaries deletion, cache and hub completion retained. Other T calls62/65/73 excluded.','wakapi'),
125:('음성','Concrete SQLite readonly error Error formats stored message; q=0.','InputN varies, selected error branch terminates caller at firstfailure: I=C=1.','Deliberate real query_only DBfault; no scalable successful registration or normal intact DB claim.','goadmin'),
126:('음성','Local isTrue closure string checks for IsPending, q=0.','Variable importedcomments.','Exact182 is single IsPending field; calls181/183 excluded despite shared coverageblock.','artalk'),
129:('음성','asIDValue integer parsing/conversion only; q=0.','Actual HTTP pagination, onefile perpage.','Original loop/offset/has_more stop retained; surrounding HTTP is outside SQL. Constant fatherID42 retained.','alist129')}

def cover(o,n,rep,p):
 out=[];f=o/f'n{n}_r{rep}.cover'
 if f.exists():
  for line in f.read_text().splitlines():
   m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',line)
   if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):out.append({'start':int(m[2]),'end':int(m[4]),'count':int(m[7]),'raw':line})
 return out
def target(i,head,chunk):
 if i==90:return '.WarmUserProjectStatsCache(' in chunk or ('.populateUniqueUserProjects(' in chunk and 'created by github.com/muety/wakapi/services.(*ProjectService).GetUserProjectStats' in chunk)
 if i==97:return 'SELECT 1 FROM `attachment`' in head
 if i==99:return 'sys_version.go:169 ' in chunk
 if i==104:return 'SELECT creator_id, row_status, space_id, visibility, content' in head
 if i==106:return 'FROM `roles`' in head and '.GetRole(' in chunk
 if i==116:return 'kind=sites' in head and '.prepareSite(' in chunk
 return False
for i,(label,c1,c3,c4,group) in meta.items():
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());runs=[];attribution=[]
 for n in ([1] if i==102 else [1,5,20]):
  for rep in [1,2]:
   f=o/f'n{n}_r{rep}.log';txt=f.read_text();chunks=re.split(r'(?=    rv[^\s]*\.go:\d+: (?:SQL |XORM |WRITE ))',txt)[1:];queries=[];writes=[]
   for ch in chunks:
    head=ch.splitlines()[0]
    if not target(i,head,ch):continue
    m=re.search(r'args=\[([^\[\]]*)\]',head);a=m[1] if m else None
    entry={'sql_log':head.strip(),'arguments':a,'attribution':'original target stack or source-linked descendant goroutine'}
    if 'query="INSERT' in head or 'query="UPDATE' in head or 'WRITE query=' in head:writes.append(entry)
    elif 'query="SELECT' in head or 'query="with ' in head:queries.append(entry)
   blocks=cover(o,n,rep,p);assert '--- PASS:' in txt,(i,n,rep);assert blocks and max(z['count'] for z in blocks)>0,(i,n,rep)
   q=len(queries);d=len({z['arguments'] for z in queries});c=max(z['count'] for z in blocks);rawi=12 if i==102 else (2*n if i in [99,111] else (1 if i==125 else n))
   runs.append({'N':12 if i==102 else n,'repetition':rep,'pass':True,'target_calls':c,'loop_iterations':rawi,'q_target':q,'d_argument_vectors':d,'writes_in_target':len(writes),'target_callsite_coverage_blocks':blocks,'observed_assertions':[x.strip() for x in txt.splitlines() if 'OBS ' in x],'evidence':[f.name,f'n{n}_r{rep}.cover']});attribution.append({'N':n,'repetition':rep,'selected_SQL':queries,'selected_writes':writes})
 (o/'sql_attribution.json').write_text(json.dumps(attribution,ensure_ascii=False,indent=2))
 result={'packet_id':o.name,'status':'execution_complete','C1':c1,'C2':'Actual SQL argument vectors counted perrun; puretargets SQLd=0.','C3':c3,'C4':c4,'observations':['Actual original caller reached; complete planned runs retained.','Exact syntax sidecar governs target-subtree attribution; surrounding operations excluded.'],'runs':runs,'proposed_label':label,'limitations':['AI-assisted evidence, not human expert review or final study label.','Fixture-specific scope; no universal batching claim.']+[c4],'execution_type':'actual_original_caller','evidence_files':sorted(x.name for x in o.iterdir() if x.is_file() and x.name!='result.json'),'source_hashes':json.loads((o/'source_hash.json').read_text()),'command_log':['runs.json','../'+group+'/build_command.json'],'model_identity':'unknown','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};(o/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(o.name,[(r['N'],r['q_target'],r['d_argument_vectors'],r['target_calls']) for r in runs])
