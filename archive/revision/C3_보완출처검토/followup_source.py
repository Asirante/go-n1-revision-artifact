import pathlib,sys,json,subprocess,hashlib
sys.stdout.reconfigure(encoding='utf-8')
H=pathlib.Path(__file__).resolve().parent
B=H/'최종통합'/'후속_소스'; B.mkdir(parents=True,exist_ok=True)
mode,n=sys.argv[1:3]; p=json.loads((H/'packets'/f'C3-{int(n):03}.json').read_text(encoding='utf-8-sig'))
base=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')]
if mode=='external':
 path,label=sys.argv[3:5];assert path.startswith(('/home/researcher/go/pkg/mod/','/home/researcher/.local/go/'))
 cmd=['wsl','-e','cat',path];raw=subprocess.check_output(cmd);d=B/'dependencies'/label;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(raw)
 with (B/'external_sources.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(packet_id=p['packet_id'],path=path,local_copy=str(d.relative_to(B)),sha256=hashlib.sha256(raw).hexdigest(),command=cmd),ensure_ascii=False)+'\n')
 lines=raw.decode('utf-8').splitlines();a=int(sys.argv[5]);z=int(sys.argv[6]);print(path);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(z,len(lines)))))
elif mode=='external_search':
 path=sys.argv[4];assert path.startswith(('/home/researcher/go/pkg/mod/','/home/researcher/.local/go/'))
 cmd=['wsl','-e','grep','-rnE','--include=*.go','--exclude=*_test.go','--exclude=*mock*',sys.argv[3],path];r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 with (B/'searches.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(command=cmd,exit_code=r.returncode,output=r.stdout.decode('utf-8'),stderr=r.stderr.decode('utf-8')),ensure_ascii=False)+'\n')
 print(r.stdout.decode('utf-8'))
elif mode=='search':
 cmd=base+['grep','-n','-E',sys.argv[3],p['commit'],'--']+(sys.argv[4:] or ['*.go'])+[':!*_test.go',':!*mock*',':!tests/*',':!vendor/*']
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 with (B/'searches.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(command=cmd,exit_code=r.returncode,output=r.stdout.decode('utf-8'),stderr=r.stderr.decode('utf-8')),ensure_ascii=False)+'\n')
 print(r.stdout.decode('utf-8'))
elif mode=='get':
 f=sys.argv[3];cmd=base+['show',p['commit']+':'+f];raw=subprocess.check_output(cmd)
 d=B/p['repository'].replace('/','__')/f;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(raw)
 with (B/'sources.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(repository=p['repository'],commit=p['commit'],path=f,sha256=hashlib.sha256(raw).hexdigest(),command=cmd),ensure_ascii=False)+'\n')
 if f==p['file']:assert hashlib.sha256(raw).hexdigest()==p['source_sha256']
 lines=raw.decode('utf-8').splitlines();a=int(sys.argv[4]) if len(sys.argv)>4 else 1;z=int(sys.argv[5]) if len(sys.argv)>5 else len(lines)
 print(f);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(z,len(lines)))))
