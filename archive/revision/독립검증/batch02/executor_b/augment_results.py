import pathlib,json,re
out=pathlib.Path(__file__).resolve().parent
for i in range(13,31):
 d=out/f'RV-{i:03}';p=json.loads((d/'packet.json').read_text(encoding='utf-8-sig'));r=json.loads((d/'result.json').read_text());target=p['file'];mod=p.get('module_dir','.')
 if mod!='.' and target.startswith(mod+'/'):target=target[len(mod)+1:]
 for c in r['observations']['coverage']:
  blocks=[]
  for line in (d/c['file']).read_text().splitlines()[1:]:
   if not line.split(':')[0].endswith('/'+target):continue
   m=re.search(r':(\d+)\.\d+,(\d+)\.\d+ (\d+) (\d+)$',line)
   if m and p['loop_line']<int(m[1])<=p['call_line']:blocks.append((int(m[1]),line))
  if blocks:c['first_loop_body_block']=min(blocks)[1]
 metrics=[]
 for rep in (1,2):
  rows={v.get('N'):v for v in r['observations']['summaries'] if v['file'].endswith(f'_r{rep}.log')}
  if all(n in rows for n in (1,5,20)):
   q={n:rows[n]['target_read_queries'] for n in (1,5,20)};dist={n:rows[n]['distinct_target_read_args'] for n in (1,5,20)}
   metrics.append({'rep':rep,'q':q,'d':dist,'read_growth_predicate':q[20]>=20 and q[20]-q[1]>=19 and q[5]-q[1]>=4,'distinct_growth_predicate':dist[20]>=20 and dist[20]-dist[1]>=19})
 r['observations']['growth_checks']=metrics
 (d/'observations.json').write_text(json.dumps(r['observations'],ensure_ascii=False,indent=2));(d/'result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
# Copy exact cached Model implementation as source evidence, keeping module pin.
p=out/'copies/flipped-aurora__gin-vue-admin/server/go.mod';ver=re.search(r'gorm.io/gorm\s+(\S+)',p.read_text())[1];src=pathlib.Path('/home/researcher/go/pkg/mod/gorm.io/gorm@'+ver)/'chainable_api.go';s=src.read_text();m=re.search(r'func \(db \*DB\) Model.*?\n}',s,re.S)
(out/'RV-023/callee_source.txt').write_text(str(src)+'\n'+m[0]+'\n')
print('Body coverage blocks and measured SQL growth checks added.')
