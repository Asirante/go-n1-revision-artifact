import pathlib,json,re,datetime
b=pathlib.Path(__file__).resolve().parent;changes=[]
for f in sorted(b.glob('RV-*/sql_attribution.json')):
 rows=json.loads(f.read_text());changed=False
 for run in rows:
  for item in run['selected_SQL']+run.get('selected_writes',[]):
   if item.get('arguments')!='running':continue
   prefix=item['sql_log'].split('STACK',1)[0];m=re.search(r'args=\[(.*?)\]',prefix);arr=re.findall(r'\[([^\[\]]*)\]',prefix);new=m[1] if m else arr[-1] if arr else None
   changes.append({'packet':f.parent.name,'N':run['N'],'repetition':run['repetition'],'old':'running','new':new,'sql_log':item['sql_log']});item['arguments']=new;changed=True
 if changed:
  f.write_text(json.dumps(rows,ensure_ascii=False,indent=2));p=f.parent/'result.json';j=json.loads(p.read_text());j['observations'].append('Argument parser corrected to stop before STACK text; prior goroutine state token was not SQL argument. Rawlogs andq unchanged; d recomputed.')
  for run,r in zip(rows,j['runs']):r['d_argument_vectors']=len({q['arguments'] for q in run['selected_SQL']})
  p.write_text(json.dumps(j,ensure_ascii=False,indent=2))
(b/'argument_metadata_correction.json').write_text(json.dumps({'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'All finalized own batch03 sql_attribution files inspected; no execution repeated.','changes':changes},ensure_ascii=False,indent=2));print('corrected',len(changes),'entries in',sorted({c['packet'] for c in changes}))
