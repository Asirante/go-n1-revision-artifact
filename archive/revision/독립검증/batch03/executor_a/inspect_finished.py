import pathlib,json,re
b=pathlib.Path(__file__).resolve().parent
for i in [90,92,95,96,97,99,102,104,106,111,114,115,116,118,126,129]:
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());print('\n'+o.name)
 for n in [1,5,20]:
  f=o/f'n{n}_r1.log'
  if not f.exists():continue
  text=f.read_text();heads=[s for s in text.splitlines() if re.search(r': (SQL |WRITE |XORM)',s)];print('N',n,'sqlheads',len(heads),'obs',[s.strip() for s in text.splitlines() if 'OBS ' in s]);
  if n==1:print('\n'.join(heads[:12]))
  cp=o/f'n{n}_r1.cover'
  if cp.exists():
   for s in cp.read_text().splitlines():
    m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',s)
    if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):print(s)
