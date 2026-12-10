"""Read selected pinned Git blobs only. No application execution or network."""
from pathlib import Path
import subprocess,json,hashlib,sys
OUT=Path(__file__).resolve().parent
REPOS={'homebox':('sysadminsmedia__homebox','3d84c421a225e78eb9d71a533c5601a0b76aceb9'),
       'cloudreve':('cloudreve__Cloudreve','9f1e0b8333f5c7304a09e1dcb3f9c170dddd63f3')}
def git(repo,*args):return subprocess.check_output(['git','-C','/home/researcher/projects/go-n1/repos/'+repo,*args])
if len(sys.argv)==1:
 for key,(repo,commit) in REPOS.items():
  paths=git(repo,'ls-tree','-r','--name-only',commit).decode().splitlines()
  print(key+'\n'+'\n'.join(p for p in paths if p.endswith('_test.go') or ('test' in p and p.endswith(('.ts','.yml','.yaml'))) or 'bootstrap' in p or 'hashid' in p.lower()))
else:
 request=json.loads((OUT/'requested_sources.json').read_text())
 manifest=[]
 for key,paths in request.items():
  repo,commit=REPOS[key]
  for path in paths:
   blob=git(repo,'show',commit+':'+path)
   target=OUT/'pinned_sources'/key/path;target.parent.mkdir(parents=True,exist_ok=True)
   if target.exists():assert target.read_bytes()==blob
   else:target.write_bytes(blob)
   manifest.append(dict(repository=repo,commit=commit,path=path,sha256=hashlib.sha256(blob).hexdigest(),bytes=len(blob),lines=len(blob.splitlines()),local_path=str(target.relative_to(OUT))))
 (OUT/'고정출처_목록.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 searches=[]
 for key,(repo,commit) in REPOS.items():
  pattern='CreateThumbnail|Thumbnail|attachments\\.add|Attachments\\.Delete' if key=='homebox' else 'GetDirectLink|GetEntitySource|NewHashID|hashid.New'
  result=subprocess.run(['git','-C','/home/researcher/projects/go-n1/repos/'+repo,'grep','-n','-E',pattern,commit,'--','*_test.go','*.test.ts','*.spec.ts'],capture_output=True,text=True)
  assert result.returncode in (0,1)
  searches.append(dict(repository=repo,commit=commit,pattern=pattern,exit_code=result.returncode,matches=result.stdout.splitlines()))
 (OUT/'공식테스트_검색기록.json').write_text(json.dumps(searches,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('Read pinned source files:',len(manifest))
