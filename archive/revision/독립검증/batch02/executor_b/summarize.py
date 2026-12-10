import pathlib,json,re
out=pathlib.Path(__file__).resolve().parent
for i in range(13,31):
 d=out/f'RV-{i:03}';rows=[]
 for f in sorted(d.glob('n*_r*.log')):
  for s in f.read_text().splitlines():
   if s.startswith('{'):
    try:v=json.loads(s)
    except:continue
    if v.get('event')=='summary':rows.append({k:v.get(k) for k in ('N','platform','target_calls','raw_loop_iterations','target_read_queries','distinct_target_read_args','failed','failures') if k in v})
 print(d.name,rows[:1],rows[-1:] if len(rows)>1 else '', 'runs',len(rows))
