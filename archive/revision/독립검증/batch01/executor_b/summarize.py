import pathlib,json
out=pathlib.Path(__file__).resolve().parent
for p in ['RV-008','RV-010','RV-011','RV-012']:
 d=out/p;records=[]
 for path in sorted(d.glob('n*_r*.log')):
  for line in path.read_text().splitlines():
   if line.startswith('{'):
    row=json.loads(line)
    if row.get('event')=='summary':records.append({'file':path.name,**row})
 print(p,json.dumps(records))
 (d/'observations.json').write_text(json.dumps(records,indent=2))
