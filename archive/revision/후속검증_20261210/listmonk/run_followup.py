"""Run only on WSL. All writes remain in this fresh listmonk directory."""
from pathlib import Path
import datetime, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time
BASE=Path(__file__).resolve().parent
H=BASE.parent.parent
REPO=BASE/'copies/knadh__listmonk'
COMMIT='c13bba4e2f840b3d2628eb636202a878fd91e984'
GO='/home/researcher/.local/go/bin/go'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def run(label,cmd,cwd,env,timeout=600):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (BASE/(label+'.log')).open('w',encoding='utf-8') as output:
        try:
            result=subprocess.run(cmd,cwd=cwd,env=env,stdout=output,stderr=subprocess.STDOUT,timeout=timeout)
            code=result.returncode
        except subprocess.TimeoutExpired:
            code=124
    dump(BASE/(label+'.command.json'),dict(command=cmd,cwd=str(cwd),start_utc=start,exit_code=code,
        environment={k:env[k] for k in ('GOTOOLCHAIN','GOPROXY','GOSUMDB','GOMODCACHE','GOCACHE','GOTMPDIR')},
        local_credentials='read from prior local fixture; omitted from command record'))
    print(label,code,flush=True)
    return code
def main():
    assert sys.platform.startswith('linux')
    assert (BASE/'plan.json').is_file()
    for name in ('gocache','gotmp','tmp','copies','RV-066','RV-109'):(BASE/name).mkdir(exist_ok=True)
    assert not REPO.exists(),'Do not replace an existing followup source copy.'
    raw=subprocess.run(['git','-C','/home/researcher/projects/go-n1/repos/knadh__listmonk','archive',COMMIT],capture_output=True,check=True).stdout
    archive=BASE/'pinned_source.tar';archive.write_bytes(raw)
    REPO.mkdir()
    with tarfile.open(archive) as tf:tf.extractall(REPO,filter='data')
    source_manifest={str(p.relative_to(REPO)):sha(p) for p in REPO.rglob('*') if p.is_file()}
    dump(BASE/'pristine_source_hashes.json',source_manifest)
    for packet in ('RV-066','RV-109'):
        p=H/'가림패킷'/f'{packet}.json';payload=json.loads(p.read_text(encoding='utf-8'))
        assert sha(REPO/payload['file'])==payload['full_source_sha256']
        shutil.copy2(p,BASE/packet/'packet.json')
        shutil.copy2(H/'가림패킷'/f'{packet}_callsite.json',BASE/packet/'callsite.json')
    shutil.copy2(BASE/'followup_test.go.txt',REPO/'cmd/followup_validation_test.go')
    (REPO/'followup_bootstrap').mkdir()
    shutil.copy2(BASE/'bootstrap.go.txt',REPO/'followup_bootstrap/main.go')
    (REPO/'frontend/dist').mkdir(parents=True,exist_ok=True)
    (REPO/'frontend/dist/index.html').write_text('<!doctype html><title>Unused local validation asset</title>\n')
    # Reuse only the local isolated fixture configuration; never print credentials.
    old=H/'독립검증/batch03/executor_b/RV-066/executed_harness.go'
    original=old.read_text(encoding='utf-8')
    dsn=re.search(r'base:="([^"]+)dbname="',original).group(1).strip()
    assert 'host=127.0.0.1' in dsn and 'port=58432' in dsn
    fields=dict(part.split('=',1) for part in dsn.split())
    env=dict(os.environ,GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',
        GOCACHE=str(BASE/'gocache'),GOTMPDIR=str(BASE/'gotmp'),TMPDIR=str(BASE/'tmp'),GOMAXPROCS='4',FU_DBBASE=dsn)
    bootname='fu_lm_boot_'+str(os.getpid())+'_'+str(int(time.time()))
    (REPO/'config.toml').write_text('[app]\naddress="127.0.0.1:0"\n[db]\n'+
        '\n'.join(f'{key}="{fields[source]}"' for key,source in [('host','host'),('user','user'),('password','password')])+
        f'\nport=58432\ndatabase="{bootname}"\nssl_mode="disable"\nmax_open=5\nmax_idle=2\nmax_lifetime="300s"\n')
    dump(BASE/'execution_freeze.json',dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(BASE/'plan.json'),harness_sha256=sha(REPO/'cmd/followup_validation_test.go'),
        archive_sha256=sha(archive),commit=COMMIT,bootstrap_database=bootname,repair_used=0,
        prior_result_exposure=True,blinded=False,human_expert_review=False))
    if run('build_bootstrap',[GO,'build','-p=2','-o',str(BASE/'bootstrap.bin'),'./followup_bootstrap'],REPO,env):return 2
    if run('build_tests',[GO,'test','-c','-p=2','-vet=off','-covermode=count',
        '-coverpkg=github.com/knadh/listmonk/cmd,github.com/knadh/listmonk/internal/core',
        '-o',str(BASE/'harness.test'),'./cmd'],REPO,env):return 2
    if run('bootstrap_create',[str(BASE/'bootstrap.bin'),'create',bootname],REPO,env):return 2
    try:
        if run('bootstrap_install',[str(BASE/'harness.test'),'--install','--yes'],REPO,env,120):return 2
        failures=[]
        for packet in ('RV-066','RV-109'):
            for n in (1,5,20):
                for repetition in (1,2):
                    stem=f'{packet}/n{n}_r{repetition}'
                    env['FU_N']=str(n)
                    code=run(stem,[str(BASE/'harness.test'),'-test.v',f'-test.run=^TestFollowup{packet.replace("-", "")}$',
                        '-test.count=1','-test.timeout=60s','-test.coverprofile='+str(BASE/(stem+'.cover'))],REPO,env,90)
                    if code:failures.append(dict(packet_id=packet,N=n,repetition=repetition));break
                if failures and failures[-1]['packet_id']==packet:break
        dump(BASE/'attempt1_status.json',dict(failures=failures,repair_used=0))
    finally:
        run('bootstrap_drop',[str(BASE/'bootstrap.bin'),'drop',bootname],REPO,env,90)
        changed=[name for name,digest in source_manifest.items() if not (REPO/name).is_file() or sha(REPO/name)!=digest]
        dump(BASE/'source_preservation.json',dict(all_original_files_unchanged=not changed,changed=changed,
            added=[str(p.relative_to(REPO)) for p in REPO.rglob('*') if p.is_file() and str(p.relative_to(REPO)) not in source_manifest]))
        assert not changed
    return 0
if __name__=='__main__':sys.exit(main())
