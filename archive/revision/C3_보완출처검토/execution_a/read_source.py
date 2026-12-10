import pathlib,json,subprocess,hashlib,sys
b=pathlib.Path(__file__).resolve().parent;rows=json.loads((b/'assigned_summary.json').read_text());index={r['packet_id']:r for r in rows};logpath=b/'source_commands.json';logs=json.loads(logpath.read_text()) if logpath.exists() else []
if len(sys.argv)==1:jobs=[(r['packet_id'],r['file']) for r in rows]
else:jobs=[(sys.argv[1],p) for p in sys.argv[2:]]
for id,f in jobs:
 r=index[id];repo='/home/researcher/projects/go-n1/repos/'+r['repository'].replace('/','__');cmd=['git','-C',repo,'show',r['commit']+':'+f];rr=subprocess.run(cmd,capture_output=True);logs.append({'packet_id':id,'args':cmd,'exit':rr.returncode})
 if rr.returncode:print('MISSING',id,f);continue
 p=b/'sources'/id/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(rr.stdout);h=hashlib.sha256(rr.stdout).hexdigest();logs[-1].update({'sha256':h,'saved':str(p.relative_to(b))})
 if f==r['file']:
  packet=json.loads((b/id/'packet.json').read_text());assert h==packet['source_sha256']
 print(id,f,h)
logpath.write_text(json.dumps(logs,ensure_ascii=False,indent=2))
