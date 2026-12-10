import pathlib,json,re
out=pathlib.Path(__file__).resolve().parent
ns={'__file__':str(out/'check_read_templates.py')}
exec((out/'check_read_templates.py').read_text().split('outputs={}')[0],ns)
rows=[]
for i in [93,94,105,107,108,110,112,119,121,123,127]:
 d=out.parent/'executor_a'/f'RV-{i:03}'
 for f in sorted(d.glob('n*_r*.log')):
  raw=f.read_text(); entries=ns['parse'](i,raw)
  rows.append({'packet_id':d.name,'log':str(f.relative_to(out.parent)),'q':len(entries),'d':len(set(a for _,a,_ in entries)),'read_templates':len(set(s for s,_,_ in entries)),'pass':bool(re.search(r'^PASS$',raw,re.M))})
(out/'new_a_read_recount.json').write_text(json.dumps(rows,indent=2))
for i in sorted({r['packet_id'] for r in rows}):print(i,[(r['q'],r['d'],r['pass']) for r in rows if r['packet_id']==i])
