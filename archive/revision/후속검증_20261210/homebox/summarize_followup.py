from pathlib import Path
import json,hashlib,re,datetime
B=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
original=json.loads((B/'source_copy_manifest.json').read_text())
integrity=[]
for record in original:
 root=B/'copies'/record['repository'].replace('/','__');changes=[]
 for entry in record['files']:
  q=root/entry['path'];actual=sha(q) if q.is_file() else None
  if actual!=entry['sha256']:changes.append({'path':entry['path'],'expected':entry['sha256'],'actual':actual})
 integrity.append({'repository':record['repository'],'commit':record['commit'],'files_checked':len(record['files']),'changes':changes})
dump(B/'source_integrity_final.json',{'records':integrity,'original_sources_unchanged':all(not r['changes'] for r in integrity)})
assert all(not r['changes'] for r in integrity)
for num,line in [(11,294),(46,315)]:
 d=B/f'RV-{num:03}';attempt='attempt2' if (d/'attempt2').exists() else 'attempt1';a=d/attempt
 rows=[];templates={}
 for n in [1,5,20]:
  for rep in [1,2]:
   log=a/f'n{n}_r{rep}.log';command=a/f'n{n}_r{rep}.command.json';cover=a/f'n{n}_r{rep}.cover'
   if not log.exists():continue
   events=[]
   for text in log.read_text(errors='replace').splitlines():
    if text.startswith('{'):
     try:events.append(json.loads(text))
     except ValueError:pass
   summary=next((e for e in events if e.get('event')=='summary'),None)
   blocks=[]
   if cover.exists():
    for text in cover.read_text().splitlines()[1:]:
     m=re.match(r'(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$',text)
     if m and m[1].endswith('/service_entities.go') and any(int(m[2])<=target<=int(m[4]) for target in [line,279,21]):
      blocks.append({'start':int(m[2]),'end':int(m[4]),'count':int(m[7]),'raw':text})
   sql=[e for e in events if e.get('event')=='sql'];target=[e for e in sql if e['target'] and e['read']]
   for e in target:templates[e['sql']]=templates.get(e['sql'],0)+1
   rows.append({'N':n,'repetition':rep,'exit':json.loads(command.read_text())['exit'],'summary':summary,
                'original_source_blocks':blocks,'target_query_count_recount':len(target),
                'target_distinct_arguments_recount':len({json.dumps(e['args'],sort_keys=True) for e in target}),
                'all_observed_window_queries':len(sql),'read_errors':[e['error'] for e in sql if e['error']!='<nil>'],
                'evidence':[log.relative_to(d).as_posix(),cover.relative_to(d).as_posix(),command.relative_to(d).as_posix()]})
 complete=len(rows)==6 and all(r['exit']==0 and r['summary'] and r['summary']['finished']==r['N'] and any(b['start']<=line<=b['end'] and b['count']==r['N'] for b in r['original_source_blocks']) for r in rows)
 dump(d/'observations.json',{'runs':rows,'six_processes_complete':complete,'target_line':line})
 dump(d/'sql_templates.json',{'templates':[{'sql':q,'total_count':count} for q,count in templates.items()],'scope':'Only active-window successful SQL with designated callee stack; per-run counts retained separately.'})
 p=json.loads((d/'packet.json').read_text());plan=json.loads((d/'plan.json').read_text())
 if num==11:
  c1={'value':True if complete else None,'basis':'Actual EntityRepository.CheckRef stack and original CsvImport:294 coverage; real modernc SQLite under concrete Ent driver.'}
  c2={'value':True if complete and all(r['target_distinct_arguments_recount']==r['N'] for r in rows) else None,'basis':'Per-run exact logged SQL bound arguments, distinct import_ref for each CSV row.'}
  c4={'value':'read_modify_write_import','basis':'service_entities.go:294 CheckRef selects create/existing branch; original same-row Create/GetByRef and UpdateByGroup then affect DB state visible to later rows. Repeated refs can change later branch; batching equivalence not established.'}
  label='반복쓰기' if complete else '미확정'
 else:
  c1={'value':False if complete else None,'basis':'Exact designated entityServiceTracer() at315 reached N times. Pinned body at20-22 only returns otel.Tracer("service"); no DB action. Real surrounding SQL is recorded separately and no query stack includes entityServiceTracer. Source closure, not log absence alone.'}
  c2={'value':'not_applicable' if complete else None,'basis':'No target DB SQL/arguments; surrounding tag/entity reads/writes are not assigned to this pure tracer-constructor call.'}
  c4={'value':'target_pure_tracer_access','basis':'CsvImport performs writes after this call; those writes do not belong to the designated tracer accessor. No claim that full import is read-only or batch-safe.'}
  label='음성' if complete else '미확정'
 result={'packet_id':d.name,'status':'execution_complete' if complete else 'unresolved','followup_not_blind':True,'human_expert_review':False,'model_identity':'unknown','not_final_study_label':True,'proposed_label':label,
 'C1':c1,'C2':c2,'C3':{'value':True,'basis':'Original IOSheet.Read parses variable CSV input rows; full original row loop traverses all supplied rows. No enforced B<20 proved by source; tested N is not a bound.'},'C4':c4,
 'observations':rows,'source_hashes':{'commit':p['commit'],'target_sha256':sha(d/'target_source.go'),'expected':p['full_source_sha256'],'matches':sha(d/'target_source.go')==p['full_source_sha256'],'harness_sha256':sha(a/'executed_harness.go'),'runtime_binary_sha256':sha(B/'homebox_build/harness.test'),'integrity_report':'../source_integrity_final.json'},
 'attempts_this_followup':1 if attempt=='attempt1' else 2,'repair_attempts_this_followup':0 if attempt=='attempt1' else 1,
 'prior_result':plan['prior_result'],'prior_result_sha256':plan['prior_result_sha256'],'command_log':{'build':'../homebox_build/build.command.json','attempt':attempt,'runs':[r['evidence'][2] for r in rows]},
 'evidence_files':[q.relative_to(d).as_posix() for q in sorted(d.rglob('*')) if q.is_file() and q.suffix in {'.json','.go','.log','.cover'}],
 'limitations':['AI-assisted followup after previous results/harnesses were viewed; not blinded or human expert validation.','Only stated valid local synthetic fixture; transport/auth, file attachments and external service paths not exercised.','Original source and modules unchanged; prior evidence and study labels/statistics not modified.','No general semantic equivalence or batching-safety claim.'],'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 dump(d/'result.json',result);print(d.name,result['status'],[(r['N'],r['repetition'],r['exit'],r['target_query_count_recount']) for r in rows])
