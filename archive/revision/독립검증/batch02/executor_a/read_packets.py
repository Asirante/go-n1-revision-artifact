import pathlib,json
b=pathlib.Path(__file__).resolve().parent;packets=b.parents[2]/'가림패킷'
for i in range(31,49):
 p=json.loads((packets/f'RV-{i:03}.json').read_text());s=json.loads((packets/f'RV-{i:03}_callsite.json').read_text());o=b/p['packet_id'];o.mkdir(exist_ok=True);(o/'packet.json').write_text(json.dumps(p,ensure_ascii=False,indent=2));(o/'callsite.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));print(p['packet_id'],p['repository'],p['commit'],p['file'],p['loop_line'],p['call_line'],s['expression']);print(p['code_excerpt'])
