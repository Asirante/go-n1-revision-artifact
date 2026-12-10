import pathlib, json, subprocess, hashlib, sys, datetime
sys.stdout.reconfigure(encoding='utf-8')
B=pathlib.Path(__file__).resolve().parent
I=json.loads((B/'source_index.json').read_text(encoding='utf-8'))
def packet(n): return next(p for p in I if p['packet_id']==f'C3-{int(n):03}')
def run(p, args):
    cmd=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')]+args
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if r.returncode not in (0,1): raise RuntimeError(r.stderr.decode('utf-8',errors='replace'))
    return cmd,r
mode=sys.argv[1]
if mode=='get':
    p=packet(sys.argv[2]); f=sys.argv[3]
    cmd,r=run(p,['show',p['commit']+':'+f]); assert r.returncode==0
    d=B/'sources'/p['repository'].replace('/','__')/f;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(r.stdout)
    with (B/'supplemental_sources.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(repository=p['repository'],commit=p['commit'],file=f,sha256=hashlib.sha256(r.stdout).hexdigest(),command=cmd),ensure_ascii=False)+'\n')
    lines=r.stdout.decode('utf-8').splitlines(); a=int(sys.argv[4]) if len(sys.argv)>4 else 1; z=int(sys.argv[5]) if len(sys.argv)>5 else len(lines)
    print(f);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(z,len(lines)))))
elif mode=='search':
    p=packet(sys.argv[2]); cmd,r=run(p,['grep','-n','-E',sys.argv[3],p['commit'],'--']+(sys.argv[4:] or ['*.go'])+[':!*_test.go',':!tests/*',':!*mock*',':!vendor/*'])
    with (B/'continuation_searches.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(dict(command=cmd,exit_code=r.returncode,output=r.stdout.decode('utf-8'),stderr=r.stderr.decode('utf-8')),ensure_ascii=False)+'\n')
    print(r.stdout.decode('utf-8'))
elif mode=='read':
    p=packet(sys.argv[2]); f=sys.argv[3]; lines=(B/'sources'/p['repository'].replace('/','__')/f).read_text(encoding='utf-8').splitlines();a=int(sys.argv[4]);z=int(sys.argv[5]); print(f);print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(z,len(lines)))))
elif mode=='session':
    for p in I:
        raw=(B/'sources'/p['repository'].replace('/','__')/p['file']).read_bytes()
        q=json.loads((B.parent/'packets'/f"{p['packet_id']}.json").read_text(encoding='utf-8-sig'))
        assert hashlib.sha256(raw).hexdigest()==p['sha256']==q['source_sha256']
    (B/'continuation_session.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),model_identity='unknown',reviewer='AI-assisted source review; no human expert claim',mode='source_only',assigned_packets=25,initial_result_count=len(list((B/'results').glob('C3-*.json'))),source_hashes_verified=True,prior_exposure_log_preserved='exposure_log.json',new_exposures=[dict(scope='Filename-only search rg --files -g AGENTS.md -g 검증자지침.txt returned paths beneath old batch copy directories; no file bodies, labels, judgments or test results opened',response='Restricted subsequent reads to assigned execution_b and pinned production sources')],runtime_execution=False),ensure_ascii=False,indent=2),encoding='utf-8')
    print('25 assigned hashes verified; continuation recorded')
