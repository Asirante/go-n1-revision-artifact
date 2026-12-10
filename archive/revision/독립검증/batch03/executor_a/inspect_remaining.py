import pathlib,json,re,sys
b=pathlib.Path(__file__).resolve().parent
for i in map(int,sys.argv[1:]):
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());print('\n',o.name,json.loads((o/'callsite.json').read_text())['callee'])
 for n in [1,5,20]:
  f=o/f'n{n}_r1.cover'
  if f.exists():
   blocks=[]
   for line in f.read_text().splitlines():
    m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',line)
    if m and m[1].endswith(p['file']) and int(m[2])<=p['call_line']<=int(m[4]):blocks.append(line)
   print(n,'coverage',blocks)
 f=o/'n1_r1.log'
 if f.exists():
  text=f.read_text();chunks=re.split(r'(?=    rv[^\s]*\.go:\d+: (?:SQL |XORM |WRITE |SQLTRACE ))',text)[1:]
  for c in chunks:
   head=c.splitlines()[0];print(head[:250],head[-150:] if len(head)>250 else '')
   stack=[x.strip() for x in c.splitlines()[1:] if ('/pkg/mod/' not in x and ('(*' in x or '/services.' in x or '/repo.' in x or '/render.' in x or '/object.' in x))];print(' | '.join(stack[-7:]))
  print('\n'.join(x for x in text.splitlines() if 'OBS' in x or 'BLOCKER' in x or '--- PASS' in x))
