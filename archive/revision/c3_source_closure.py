"""Extract fixed-commit matches for C3 call/source tracing; not a bound proof."""
from prepare import *
jobs={
 'apache/answer':r'\.Activities|func .*getActivities|func .*UserRegisterByEmail|SetConfigFields|func ExpectedVersion|migrations =|migrations\[',
 'cloudreve/Cloudreve':r'\.ObtainToken\(|\.CreateUploadSession\(|\.CheckCapability\(|queue\.New\(|\.Delete\(ctx,.*URI|func .*Option|func With',
 'knadh/listmonk':r'migList|func getPendingMigrations',
 'AlistGo/alist':r'func getAndParseBuckets|pathMap\[|pathMap =|UpgradePatches|Algorithms:',
 'mlogclub/bbs-go':r'func .*GetFollows|strategies =|func seedFor|Categories:',
 'gotify/server':r'OnUserAdded\(|OnUserDeleted\(|handleClient\(',
 'zhenorzz/goploy':r'middlewares =|func .*Middleware|func .*Use\(',
 'sysadminsmedia/homebox':r'fkCols|tableSpec\{|func .*remap|func .*rewriteRow',
 'flipped-aurora/gin-vue-admin':r'RegisterInit\(|func .*initOrder|func .*InitDB|\.InitData\(|RegisterApis\(',
 'go-admin-team/go-admin':r'health\.Register|func Register|CheckStorageSysApi\(',
 'muety/wakapi':r'WithMultiple\(|ExpandAliases\(|ResolveAliases\(|DeleteMulti\(|\.Editor =',
}
locks={x['name'].lower():x for x in readcsv(ROOT/'repos.lock','\t')};manifest=[]
out=HERE/'C3_호출출처_추적'
for repo,pattern in jobs.items():
 lock=locks[repo.lower()];rd=ROOT/'repos'/lock['name'].replace('/','__')
 r=run(['git','grep','-n','-E',pattern,lock['commit'],'--','*.go'],rd)
 assert r['exit'] in (0,1),r
 folder=out/repo.replace('/','__');folder.mkdir(parents=True,exist_ok=True)
 dump(folder/'search.json',r)
 paths=set()
 for line in r['stdout'].splitlines():
  parts=line.split(':',3)
  if len(parts)==4:paths.add(parts[1])
 for file in sorted(paths):
  res=run(['git','show',lock['commit']+':'+file],rd);assert res['exit']==0
  p=folder/'source'/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(res['stdout'],encoding='utf-8')
  manifest.append(dict(repo=repo,file=file,commit=lock['commit'],sha256=sha(p)))
dump(out/'manifest.json',manifest)
log('C3 고정 커밋 호출·등록·출처 추적 자료 확보',{'files':len(manifest),'repositories':len(jobs),'interpretation':'Search matches are supporting evidence, not complete callgraph or proof.'})
print(json.dumps({'files':len(manifest),'repositories':len(jobs)}))
