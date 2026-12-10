import pathlib,json,re,sys
B=pathlib.Path(__file__).resolve().parent
for num in map(int,sys.argv[1:]):
 d=B/f'RV-{num:03}';runs=[];templates={}
 for f in sorted(d.glob('n*_r*.log')):
  match=re.fullmatch(r'n(\d+)_r(\d+)\.log',f.name);n,rep=map(int,match.groups());groups={}
  for line in f.read_text(encoding='utf-8',errors='replace').splitlines():
   if not line.startswith('{'):continue
   try:v=json.loads(line)
   except ValueError:continue
   sql=v.get('sql','');read=v.get('read',v.get('kind')=='read' or sql.lstrip().upper().startswith('SELECT'))
   if v.get('event')!='sql' or not v.get('target') or not read:continue
   key=re.sub(r'\s+',' ',sql).strip();g=groups.setdefault(key,{'q':0,'arguments':set()});g['q']+=1;g['arguments'].add(json.dumps(v.get('args'),sort_keys=True,ensure_ascii=False,separators=(',',':')))
  items=[]
  for key,g in sorted(groups.items()):
   row={'sql_template':key,'q':g['q'],'d':len(g['arguments']),'argument_vectors':sorted(g['arguments'])};items.append(row);templates.setdefault(key,{})[(n,rep)]=row
  runs.append({'N':n,'rep':rep,'file':f.name,'templates':items})
 checks=[]
 for key,vals in sorted(templates.items()):
  for rep in (1,2):
   q={n:vals.get((n,rep),{}).get('q',0) for n in (1,5,20)};a={n:vals.get((n,rep),{}).get('d',0) for n in (1,5,20)}
   checks.append({'sql_template':key,'rep':rep,'q':q,'d':a,'read_growth_predicate':q[20]>=20 and q[20]-q[1]>=19 and q[5]-q[1]>=4,'distinct_growth_predicate':a[20]>=20 and a[20]-a[1]>=19})
 out={'packet_id':d.name,'method':'Group actual target READ events by whitespace-normalized emitted SQL, preserving placeholders and SQL literal offsets. Distinctness uses actual serialized argument vectors separately within each template/run. No reruns or synthetic queries.','runs':runs,'per_template_growth':checks}
 (d/'sql_templates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print(d.name,len(templates),'read templates')
