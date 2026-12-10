import json,pathlib,subprocess,hashlib
out=pathlib.Path(__file__).resolve().parent
base=out.parent;repos=pathlib.Path('/home/researcher/projects/go-n1/repos')
rows=[]
for i in range(3,76,3):
 pid=f'C3-{i:03}';p=json.loads((base/'packets'/f'{pid}.json').read_text())
 repo=repos/p['repository'].replace('/','__')
 raw=subprocess.check_output(['git','-C',str(repo),'show',f'{p["commit"]}:{p["file"]}'])
 lines=raw.decode().splitlines();call=p['call_line'];start=max([j for j in range(call) if lines[j].startswith('func ')] or [0]);end=next((j for j in range(call,len(lines)) if lines[j].startswith('func ')),len(lines))
 rows.append({'packet_id':pid,'repository':p['repository'],'commit':p['commit'],'file':p['file'],'loop_line':p['loop_line'],'call_line':call,'sha256':hashlib.sha256(raw).hexdigest(),'hash_match':hashlib.sha256(raw).hexdigest()==p['source_sha256'],'function':'\n'.join(f'{j+1}: {lines[j]}' for j in range(start,end))})
(out/'source_extracts.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
print('assigned sources',len(rows),'hashes_match',all(r['hash_match'] for r in rows))
