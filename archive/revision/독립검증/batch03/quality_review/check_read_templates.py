import json,pathlib,re,hashlib
OUT=pathlib.Path(__file__).resolve().parent
ROOT=OUT.parents[1]
selected={2,5,6,8,10,14,15,16,28,29,30,31,32,33,34,36,37,38,39,40,42,43,45,48,49,52,55,56,57,58,61,74,83,85,90,93,94,97,99,104,105,106,107,108,110,112,116,121,123,127}
markers={2:'activity.go:133',5:'getEventUsername',6:'GetAPFollowers',31:'(*Store).GetAttachment',32:'getEventObjectName',33:'ldap.go:334',34:'getGroupMember',36:'mysqlSpaceMemberActive',37:'findCreatePage',38:'GetCollectionLastPostTime',39:'findCreateUser',40:'archive.go:183',42:'getSecretSyncPaths',43:'authorizeMySQLAttachmentMutation',45:'mysqlSpaceExists',48:'GetTemplateVaults',90:'WarmUserProjectStatsCache',97:'memo_attachment.go:123',99:'sys_version.go:169',104:'attachment_delete.go:84',106:'.Authn',116:'prepareSite'}
rmw={8,14,15,16,29,30,34,37,39,49,58,74,83,99,116}
markers[33]='ldap/util.go:334'
markers[40]='archive.go:178'
markers.update({93:'pg.go:413',94:'attachment_service.go:274',105:'HostConfigLoader.go:37',107:'invite_answer_notification.go:49',108:'backup.go:266',110:'secret_storage_sync_scheduler.go:64',112:'check.go:752',121:'topic_handlers.go:91',123:'topic_handlers.go:86',127:'user_service_memo_import.go:168'})
selected.update({60,65,75,81,119})
selected.update({64,70,72,73,79,82,87})
rmw.update({60,119,127})
rmw.update({64,70,73,82})
markers[119]='recurring.go:160'
def attributable(i,chunk,head):
 if i==90:return markers[i] in chunk or ('populateUniqueUserProjects(' in chunk and 'created by github.com/muety/wakapi/services.(*ProjectService).GetUserProjectStats' in chunk)
 if i==106:return '.GetRole(' in chunk and 'FROM `roles`' in head and '.Authn' in chunk
 if i==43:return markers[i] in chunk and 'SELECT creator_id, row_status, space_id, visibility, content' in head
 return markers.get(i,'UNMATCHABLE') in chunk
def parse(i,raw):
 entries=[]
 for line in raw.splitlines():
  if not line.startswith('{'):continue
  try:e=json.loads(line)
  except ValueError:continue
  if e.get('event')=='sql' and e.get('target') and re.match(r'\s*(SELECT|WITH)\b',e.get('sql',''),re.I):entries.append((e['sql'],json.dumps(e.get('args'),sort_keys=True,ensure_ascii=False),'json_target_stack_flag'))
 if entries:return entries
 for chunk in re.split(r'(?=    [^\n]+: (?:SQLTRACE|XORM|SQL|WRITE) )',raw):
  if not chunk.startswith('    '):continue
  head=chunk.splitlines()[0]
  if not attributable(i,chunk,head):continue
  sql=None;args=None
  m=re.search(r'query=("(?:[^"\\]|\\.)*")\s+args=(\[[^\]]*\])',head)
  if m:
   try:sql=json.loads(m[1])
   except ValueError:sql=m[1][1:-1]
   args=m[2]
  if sql is None:
   m=re.search(r'query=(.*?) args=(\[[^\]]*\])',head)
   if m:sql,args=m.groups()
  if sql is None:
   m=re.search(r'\[SQL\]\s+(.*?)\s+(\[[^\]]*\])\s+-',head)
   if m:sql,args=m.groups()
  if sql is None:
   m=re.search(r': SQL\s+(.*?)\s+(\[[^\]]*\])\s+\(',head)
   if m:sql,args=m.groups()
  if sql is not None and re.match(r'\s*(SELECT|WITH)\b',sql,re.I):entries.append((sql,args,'independent_original_stack_filter'))
 return entries
outputs={}
for i in sorted(selected):
 batch='batch01' if i<=12 else 'batch02' if i<=48 else 'batch03'
 group='executor_a' if i<=6 or 31<=i<=48 or i>=90 else 'executor_b'
 base=ROOT/batch;folder=base/group/f'RV-{i:03}'
 review=json.loads((base/'quality_review'/'packet_reviews.json').read_text(encoding='utf-8-sig'))
 if not any(x['packet_id']==folder.name and x['decision']=='accepted_evidence' for x in review['packets']):continue
 templates={};logs=[];unparsed=[]
 for f in sorted(folder.glob('n*_r*.log')):
  m=re.fullmatch(r'n(\d+)_r(\d+)\.log',f.name)
  if not m:continue
  n,rep=map(int,m.groups());raw=f.read_text();entries=parse(i,raw)
  logs.append({'file':str(f.relative_to(base)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'N':n,'rep':rep,'attributed_reads':len(entries)})
  if not entries:unparsed.append(f.name)
  for sql,args,method in entries:
   normalized=' '.join(sql.split())
   key=hashlib.sha256(normalized.encode()).hexdigest()[:16]
   item=templates.setdefault(key,{'template_id':key,'sql_template':normalized,'method':method,'observed':{}})
   run=item['observed'].setdefault((n,rep),[]);run.append(args)
 rows=[]
 for item in templates.values():
  obs=item.pop('observed');item['runs']=[{'N':n,'rep':rep,'q':len(v),'d':len(set(v))} for (n,rep),v in sorted(obs.items())]
  checks=[]
  for rep in (1,2):
   counts={n:(len(obs.get((n,rep),[])),len(set(obs.get((n,rep),[])))) for n in (1,5,20)}
   q1,d1=counts[1];q5,d5=counts[5];q20,d20=counts[20]
   checks.append({'rep':rep,'q1':q1,'q5':q5,'q20':q20,'d1':d1,'d5':d5,'d20':d20,'read_growth':q20>=20 and q20-q1>=19 and q5-q1>=4,'distinct_growth':d20>=20 and d20-d1>=19})
  item['per_template_checks']=checks;item['qualifies_both_repetitions']=all(c['read_growth'] and c['distinct_growth'] for c in checks);rows.append(item)
 qualified=[x['template_id'] for x in rows if x['qualifies_both_repetitions']]
 outputs.setdefault(batch,[]).append({'packet_id':folder.name,'same_read_template_qualifies':bool(qualified),'qualified_template_ids':qualified,'status':'per_template_verified' if qualified else 'threshold_not_established','templates':rows,'logs':logs,'no_parsed_reads_logs':unparsed,'same_row_write_review_needed':i in rmw,'limits':['Qualification is q/d evidence only, not final label or C3/C4 adjudication.','Same-row writes and cross-iteration independence are separate source facts.','SQL whitespace normalized only; interpolated SQL literals are not silently converted into bound argument vectors.','Attribution uses already reviewed JSON target stack flag or independent original-stack filtering; no reruns.']})
for batch,records in outputs.items():
 dest=ROOT/batch/'quality_review'/'per_template_read_checks.json'
 dest.write_text(json.dumps({'review_type':'retained_log_per_template_checks','model_snapshot':'unknown','thresholds':'q20>=20; q20-q1>=19; q5-q1>=4; d20>=20; d20-d1>=19, for one identical READ template in both repetitions','packets':records},ensure_ascii=False,indent=2))
 print(batch,[(r['packet_id'],r['same_read_template_qualifies'],len(r['templates']),len(r['no_parsed_reads_logs'])) for r in records])
