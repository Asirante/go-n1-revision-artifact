import pathlib,json
b=pathlib.Path(__file__).resolve().parent
for i in [100,101,102,103,105,106,107,108,109,110]:
 o=b/f'RV-{i:03d}';p=json.loads((o/'packet.json').read_text());ls=(o/'target_source.go.txt').read_text().splitlines();start=max(0,p['call_line']-26);end=min(len(ls),p['call_line']+16);print('\n'+o.name+' '+p['repository']);print('\n'.join(f'{j+1}: {ls[j]}' for j in range(start,end)))
