import pathlib,json,hashlib,datetime
B=pathlib.Path(__file__).resolve().parent;rows=[];issues=[]
for i in range(49,90):
 d=B/f'RV-{i:03}';p=d/'result.json';r=json.loads(p.read_text(encoding='utf-8'));s=r['source_hashes'];actual=hashlib.sha256((d/'target_source.go').read_bytes()).hexdigest()
 if s['target_sha256']!=actual or s.get('expected')!=actual:issues.append([d.name,'source hash mismatch'])
 if r['status']=='execution_complete':
  runs=list(d.glob('n*_r*.command.json'))
  if len(runs)!=6 or any(json.loads(x.read_text())['exit']!=0 for x in runs):issues.append([d.name,'six completed processes not proven'])
  tp=json.loads((d/'sql_templates.json').read_text(encoding='utf-8'));summ={x['file']:x for x in r['observations']['summaries']}
  for run in tp['runs']:
   q=sum(x['q'] for x in run['templates']);expected=summ[run['file']]['target_read_queries']
   if q!=expected:issues.append([d.name,run['file'],'per-template aggregate mismatch',q,expected])
 rows.append({'packet_id':d.name,'status':r['status'],'proposed_label':r['proposed_label'],'result_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'repair_count':r.get('repair_count',0)})
out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'executor_b RV049..089 only; artifact consistency, not study metrics','rows':rows,'issues':issues}
(B/'result_consistency_check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps({'packets':len(rows),'issues':issues},ensure_ascii=False))
