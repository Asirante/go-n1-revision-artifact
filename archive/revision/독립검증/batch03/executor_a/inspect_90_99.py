import pathlib,json
b=pathlib.Path(__file__).resolve().parent
for n in range(90,100):
 o=b/f'RV-{n:03d}';p=json.loads((o/'packet.json').read_text());f=o/'target_source.go.txt'
 if f.exists():
  ls=f.read_text().splitlines();start=max(0,p['loop_line']-24);end=min(len(ls),p['call_line']+22);print('\n'+o.name+' '+p['repository']);print('\n'.join(f'{i+1}: {ls[i]}' for i in range(start,end)))
