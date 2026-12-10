import pathlib,json,subprocess,hashlib
OUT=pathlib.Path(__file__).resolve().parent
ROOT=OUT.parents[2]
REPOS=pathlib.Path('/home/researcher/projects/go-n1/repos')
rows=[]
for i in range(49,130):
 pid=f'RV-{i:03}'
 p=json.loads((ROOT/'가림패킷'/f'{pid}.json').read_text())
 identity=json.loads((ROOT/'가림패킷'/f'{pid}_callsite.json').read_text())
 repo=REPOS/p['repository'].replace('/','__')
 data=subprocess.check_output(['git','-C',str(repo),'show',f'{p["commit"]}:{p["file"]}'])
 lines=data.decode().splitlines();call=p['call_line']
 start=max([j for j in range(call) if lines[j].startswith('func ')] or [0])
 end=next((j for j in range(call,len(lines)) if lines[j].startswith('func ')),len(lines))
 rows.append({'packet_id':pid,'repository':p['repository'],'revision':p['commit'],'file':p['file'],'identity':identity,'pinned_sha256':hashlib.sha256(data).hexdigest(),'packet_hash_match':hashlib.sha256(data).hexdigest()==p['full_source_sha256'],'original_worktree_unchanged':data==(repo/p['file']).read_bytes(),'enclosing_function':'\n'.join(f'{j+1}: {lines[j]}' for j in range(start,end))})
(OUT/'independent_source_identity.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
print(json.dumps({'packets':len(rows),'packet_hashes_match':all(r['packet_hash_match'] for r in rows),'original_targets_unchanged':all(r['original_worktree_unchanged'] for r in rows)}))
