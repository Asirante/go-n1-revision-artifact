import sys, pathlib, json, subprocess, hashlib, datetime
sys.stdout.reconfigure(encoding='utf-8')
B=pathlib.Path(__file__).resolve().parent
index=json.loads((B/'source_index.json').read_text(encoding='utf-8'))
def packet(n): return next(x for x in index if x['packet_id']==f'C3-{int(n):03}')
def export(p,f):
 cmd=['git','-C','/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__'),'show',p['commit']+':'+f]
 raw=subprocess.check_output(cmd); dest=B/'sources'/p['repository'].replace('/','__')/f;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
 record={'repository':p['repository'],'commit':p['commit'],'file':f,'sha256':hashlib.sha256(raw).hexdigest(),'command':cmd}
 with (B/'supplemental_sources.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(record,ensure_ascii=False)+'\n')
 return dest
mode=sys.argv[1]
if mode=='windows':
 for n in sys.argv[2:]:
  p=packet(n);lines=(B/'sources'/p['repository'].replace('/','__')/p['file']).read_text(encoding='utf-8').splitlines();a=max(1,p['loop_line']-22);z=min(len(lines),p['call_line']+24)
  print('\n###',p['packet_id'],p['file'],p['callee']);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,z)))
elif mode=='get':
 p=packet(sys.argv[2]);f=sys.argv[3];dest=export(p,f);lines=dest.read_text(encoding='utf-8').splitlines();a=int(sys.argv[4]) if len(sys.argv)>4 else 1;z=int(sys.argv[5]) if len(sys.argv)>5 else len(lines)
 print(p['repository'],f);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(z,len(lines)))))
elif mode=='search':
 p=packet(sys.argv[2]);pattern=sys.argv[3];paths=(sys.argv[4:] or ['*.go'])+[':!*_test.go',':!tests/*',':!*mock*',':!vendor/*']
 cmd=['git','-C','/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__'),'grep','-n','-E',pattern,p['commit'],'--']+paths
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);out=r.stdout.decode('utf-8');print(out)
 with (B/'searches.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps({'command':cmd,'exit_code':r.returncode,'output':out,'stderr':r.stderr.decode('utf-8')},ensure_ascii=False)+'\n')
