import pathlib,json,re
OUT=pathlib.Path(__file__).resolve().parent
BASE=OUT.parent
PACKETS=OUT.parents[2]/'가림패킷'
results=[]
trace_markers={'RV-031':'(*Store).GetAttachment','RV-032':'getEventObjectName','RV-036':'mysqlSpaceMemberActive','RV-037':'findCreatePage','RV-038':'(*datastore).GetCollectionLastPostTime','RV-039':'findCreateUser','RV-042':'getSecretSyncPaths','RV-043':'authorizeMySQLAttachmentMutation','RV-045':'mysqlSpaceExists','RV-048':'GetTemplateVaults'}
for i in range(13,49):
 pid=f'RV-{i:03}'
 group='executor_b' if i<=30 else 'executor_a'
 p=json.loads((PACKETS/f'{pid}.json').read_text())
 directory=BASE/group/pid
 if not directory.exists():continue
 for log in sorted(directory.glob('n*.log')):
  raw=log.read_text()
  events=[]
  for line in raw.splitlines():
   if line.startswith('{'):
    try:events.append(json.loads(line))
    except json.JSONDecodeError:pass
  target_reads=[e for e in events if e.get('event')=='sql' and e.get('target') and e.get('sql','').lstrip().upper().startswith('SELECT')]
  cover=log.with_suffix('.cover')
  blocks=[]
  if cover.exists():
   for line in cover.read_text().splitlines():
    m=re.match(r'(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$',line)
    if m and m[1].endswith(p['file'].removeprefix('backend/').removeprefix('server/')) and int(m[2])<=p['call_line']<=int(m[4]):blocks.append(line)
  segments=[]
  if pid in trace_markers:
   for s in re.split(r'(?=    [^\n]+: (?:SQL|WRITE) )',raw):
    header=s.splitlines()[0] if s else ''
    if not s.startswith('    ') or trace_markers[pid] not in s:continue
    if not re.search(r'(?:SQL select|query="SELECT)',header,re.I):continue
    if pid=='RV-043' and 'SELECT creator_id, row_status, space_id, visibility, content' not in header:continue
    segments.append(s)
  args=[]
  for s in segments:
   head=s.splitlines()[0]
   m=re.search(r'args=(\[[^\]]*\])',head) or re.search(r'(\[[^\]]*\])',head)
   if m:args.append(m[1])
  row={'packet_id':pid,'log':str(log.relative_to(BASE)),'pass':bool(re.search(r'^PASS$',raw,re.M)),'target_callsite_blocks':blocks,'json_target_reads_independent_count':len(target_reads) if events else None,'json_target_distinct_argument_vectors':len({json.dumps(e.get('args'),sort_keys=True) for e in target_reads}) if events else None,'json_summary':[e for e in events if e.get('event')=='summary'],'trace_target_query_count':len(segments) if pid in trace_markers else None,'trace_target_distinct_args':len(set(args)) if pid in trace_markers else None,'panic':'panic:' in raw,'failed':'--- FAIL:' in raw}
  results.append(row)
(OUT/'independent_observations.json').write_text(json.dumps(results,indent=2))
for pid in sorted({r['packet_id'] for r in results}):
 rows=[r for r in results if r['packet_id']==pid]
 print(pid,'logs',len(rows),'pass',sum(r['pass'] for r in rows),'jsonQ',[r['json_target_reads_independent_count'] for r in rows],'traceQ',[r['trace_target_query_count'] for r in rows],'traceD',[r['trace_target_distinct_args'] for r in rows])
