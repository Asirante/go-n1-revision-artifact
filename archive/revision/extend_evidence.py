from prepare import *
import os
assert ROOT.is_dir()
dest=HERE/'원자료사본'
for folder in ['eval/dyn/dyninst','eval/compare/out/analyzer','eval/perf']:
 for p in (ROOT/folder).rglob('*'):
  if p.is_file() and p.suffix in ['.go','.mod','.sum','.md','.txt','.json','.csv','.py','.sh'] and p.stat().st_size<25_000_000:
   q=dest/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
rows=readcsv(R/'C3_기존구조음성_검토목록.csv');locks={r['name'].lower():r for r in readcsv(ROOT/'repos.lock','\t')};index=[]
symbols={'apache/answer':['RankAllPrivileges','DefaultPrivilegeOptions','VoteOperationInfo','Activities:','UserRegisterByEmail'],
 'gotify/server':['userAddedCallbacks','OnUserAdded'], 'go-admin-team/go-admin':['CheckStorageSysApi','health.Register','GetRouter'],
 'muety/wakapi':['WithMultiple','DeleteMulti','NewFiltersWith'], 'usememos/memos':['UserSetting_Key_name','user_setting ('],
 'AlistGo/alist':['UpgradePatches'], 'sysadminsmedia/homebox':['fkCols:'], 'ArtalkJS/Artalk':['.Scopes('],
 'cloudreve/Cloudreve':['CheckCapability('], 'flipped-aurora/gin-vue-admin':['RegisterInit('], 'zhenorzz/goploy':['.Middleware(']}
for repo in sorted({r['repo'] for r in rows}):
 lock=locks[repo.lower()];d=ROOT/'repos'/lock['name'].replace('/','__');commit=lock['commit'];tree=run(['git','ls-tree','-r','--name-only',commit],d)['stdout'].splitlines();wanted=set()
 for r in rows:
  if r['repo']!=repo:continue
  wanted.add(r['file'])
  for reference in re.findall(r'[A-Za-z0-9_./-]+\.(?:go|sql)',r['근거']):
   wanted.update(p for p in tree if p==reference or p.endswith('/'+reference))
 snippets=[]
 for sym in symbols.get(repo,[]):
  result=run(['git','grep','-n','-F','-e',sym,commit,'--','*.go','*.sql'],d)
  matches=[line for line in result['stdout'].splitlines() if not re.search(r'_test\.go:',line)]
  snippets += [f'QUERY {sym}']+matches
  for line in matches:
   parts=line.split(':',3)
   if len(parts)>=3:wanted.add(parts[1])
 folder=HERE/'C3_연결코드'/lock['name'].replace('/','__');folder.mkdir(parents=True,exist_ok=True)
 (folder/'검색근거.txt').write_text('\n'.join(snippets),encoding='utf-8')
 for file in sorted(wanted):
  res=run(['git','show',commit+':'+file],d)
  if res['exit']!=0:continue
  p=folder/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(res['stdout'],encoding='utf-8');index.append({'repo':repo,'commit':commit,'file':file,'sha256':sha(p)})
dump(HERE/'C3_연결코드_목록.json',index)
# Run the original regression script on COPIES, with all writable caches in workspace.
env=dict(os.environ,PATH='/home/researcher/.local/go/bin:'+os.environ.get('PATH',''),GOTOOLCHAIN='local',GOPROXY='off',GOCACHE=str(HERE/'go-build-cache'),PYTHONDONTWRITEBYTECODE='1')
test=dest/'scripts/test_dyn_analyze.py'
p=subprocess.run([sys.executable,str(test)],capture_output=True,text=True,env=env)
(HERE/'판정기_회귀검사.txt').write_text(p.stdout+'\nSTDERR\n'+p.stderr,encoding='utf-8')
v=json.loads((HERE/'버전_커밋_확인.json').read_text());v['go']=run(['/home/researcher/.local/go/bin/go','version'],ROOT);dump(HERE/'버전_커밋_확인.json',v)
summary={'time':stamp(),'C3_related_files':len(index),'dynamic_regression_exit':p.returncode,'passed_assertions':sum(l.startswith('ok ') for l in p.stdout.splitlines()),'regression_log':'판정기_회귀검사.txt','Go_version':v['go']['stdout'].strip()}
dump(HERE/'추가근거_확보결과.json',summary);log('C3 연결 코드 확보·기존 판정기 회귀 실행',summary);print(json.dumps(summary,ensure_ascii=False))
