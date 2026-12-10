import pathlib,re,json
b=pathlib.Path(__file__).resolve().parent
for i in range(31,49):
 o=b/f'RV-{i:03d}';p=o/'n1_r1.log'
 if not p.exists():continue
 text=p.read_text();print('\nPACKET',i)
 for line in text.splitlines():
  if 'SQL' in line and ('query=' in line or '[SQL]' in line or ': SQL' in line):print(line[:450])
 packet=json.loads((o/'packet.json').read_text());side=json.loads((o/'callsite.json').read_text());cov=o/'n1_r1.cover'
 if cov.exists():
  for line in cov.read_text().splitlines():
   m=re.match(r'(.*):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)',line)
   if m and m[1].endswith(packet['file']) and int(m[2])<=side['call_line']<=int(m[4]):print('TARGETCOV',line)
