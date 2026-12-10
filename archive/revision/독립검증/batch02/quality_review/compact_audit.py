import json,pathlib,re
b=pathlib.Path(__file__).resolve().parent.parent
rows=[]
for i in range(13,49):
 p=b/('executor_b' if i<=30 else 'executor_a')/f'RV-{i:03}'
 f=p/'result.json'
 if f.exists():
  v=json.loads(f.read_text());rows.append({'packet_id':p.name,**{k:v[k] for k in ['status','C1','C2','C3','C4','limitations'] if k in v}})
for i in (33,34,40,46,47):
 p=b/'executor_a'/f'RV-{i:03}'
 for f in sorted(p.glob('n*_r*.log')):
  s=f.read_text();segs=re.split(r'(?=    [^\n]+: (?:XORM|SQL) )',s);hits=[]
  for seg in segs:
   if not seg.startswith('    '):continue
   header=seg.splitlines()[0]
   if 'SELECT' not in header.upper():continue
   if i==33 and ('buildCondition' not in seg or '/ldap/util.go:334' not in seg):continue
   if i==34 and 'getGroupMember' not in seg:continue
   if i==40 and 'compressFileToArchive' not in seg:continue
   hits.append(header)
  args=[]
  for h in hits:
   m=re.search(r'args=(\[[^\]]*\])',h) or re.search(r'(\[[^\]]*\]) - ',h)
   if m:args.append(m[1])
  row={'packet_id':p.name,'log':f.name,'pass':bool(re.search(chr(10)+'PASS'+chr(10),s)),'target_read_events':len(hits),'distinct_argument_vectors':len(set(args)),'headers':hits}
  rows.append(row)
  print(p.name,f.name,row['pass'],'Q',len(hits),'D',len(set(args)))
(b/'quality_review'/'additional_audit.json').write_text(json.dumps(rows,indent=2))
