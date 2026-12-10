import pathlib,json,re
out=pathlib.Path(__file__).resolve().parent
for i in range(49,90):
 d=out/f'RV-{i:03}';p=json.loads((d/'packet.json').read_text());s=(d/'target_source.go').read_text().splitlines();f=[(j+1,x) for j,x in enumerate(s[:p['loop_line']]) if x.startswith('func ')];print(d.name,f[-1] if f else 'unknown')
