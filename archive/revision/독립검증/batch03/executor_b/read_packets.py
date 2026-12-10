import pathlib,json,datetime
base=pathlib.Path(__file__).resolve().parents[3];out=pathlib.Path(__file__).resolve().parent
for i in range(49,90):
 id=f'RV-{i:03}';p=json.loads((base/'가림패킷'/f'{id}.json').read_text(encoding='utf-8-sig'));s=json.loads((base/'가림패킷'/f'{id}_callsite.json').read_text(encoding='utf-8-sig'));d=out/id;d.mkdir(exist_ok=True);(d/'packet.json').write_text(json.dumps(p,ensure_ascii=False,indent=2));(d/'callsite.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));print(id,p['repository'],p['file'],p['loop_line'],p['call_line'],s['expression'])
(out/'blinding_log.json').write_text(json.dumps({'model_identity':'unknown','assignment':'RV049..089 contiguous frozen block','allowed':'packets+sidecars, specified commits, own new prior harness setup; no original labels/results or other executor artifacts','prior_incidental_disclosure':'batch02 exposure_log.json new fixture type only; no prior study outcomes; no batch03 fixture selected yet','start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2))

