"""Read-only official source retrieval and pinned local comparison. No build/run."""
import pathlib,json,urllib.request,hashlib,subprocess,datetime
OUT=pathlib.Path(__file__).resolve().parent
H=OUT.parent.parent
PIN='6744295fa888e0621fc9f9a8ace04f1a4daf8554'
COPY=H/'독립검증/batch03/executor_b/copies/apache__answer'
def get(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Answer-documentary-review'}),timeout=30).read()
def sha(b):return hashlib.sha256(b).hexdigest()
head=json.loads(get('https://api.github.com/repos/apache/answer-plugins/commits/main'))
commit=head['sha'];tree=json.loads(get('https://api.github.com/repos/apache/answer-plugins/git/trees/'+commit+'?recursive=1'))
(OUT/'official_tree.json').write_text(json.dumps({'commit':commit,'commit_date':head['commit']['committer']['date'],'tree':tree},ensure_ascii=False,indent=2),encoding='utf-8')
remote=['README.md','LICENSE','vector-search-memory/README.md','vector-search-memory/go.mod','vector-search-memory/memory.go','vector-search-memory/sync.go','notification-slack/README.md','notification-slack/go.mod','notification-slack/slack.go','notification-slack/config.go','notification-slack/user_config.go','notification-dingtalk/user_config.go','notification-lark/user_config.go','notification-wecom/user_config.go','user-center-slack/user_config.go','user-center-wecom/user_config.go']
present={x['path'] for x in tree['tree']}
manifest=[]
for path in remote:
 if path not in present:
  manifest.append({'path':path,'status':'path_not_in_tree'});continue
 url=f'https://raw.githubusercontent.com/apache/answer-plugins/{commit}/{path}';raw=get(url);dst=OUT/'official_sources'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 manifest.append({'repository':'apache/answer-plugins','commit':commit,'commit_date':head['commit']['committer']['date'],'path':path,'url':f'https://github.com/apache/answer-plugins/blob/{commit}/{path}','raw_url':url,'sha256':sha(raw),'lines':len(raw.decode().splitlines()),'local_file':dst.relative_to(OUT).as_posix()})
local=['README.md','go.mod','Makefile','Dockerfile','script/plugin_list','plugin/plugin.go','plugin/user_config.go','plugin/vector_search.go','internal/service/plugin_common/plugin_common_service.go','internal/service/plugin/plugin_user_service.go','internal/schema/plugin_user_schema.go','internal/controller/mcp_controller.go','internal/service/embedding/embedding_service.go','internal/service/config/config_service.go','internal/repo/config/config_repo.go','internal/service/activity/activity.go','internal/repo/activity/activity_repo.go','internal/migrations/migrations.go','internal/migrations/init_data.go','cmd/upgrade.go']
base=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/apache__answer']
paths=subprocess.check_output(base+['ls-tree','-r','--name-only',PIN]).decode().splitlines()
for path in local:
 if path not in paths:
  manifest.append({'path':path,'status':'local_path_not_in_pinned_tree'});continue
 raw=subprocess.check_output(base+['show',PIN+':'+path]);dst=OUT/'pinned_sources'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 manifest.append({'repository':'apache/answer','commit':PIN,'path':path,'url':f'https://github.com/apache/answer/blob/{PIN}/{path}','sha256':sha(raw),'lines':len(raw.decode().splitlines()),'existing_copy_matches':(COPY/path).exists() and sha((COPY/path).read_bytes())==sha(raw),'local_file':dst.relative_to(OUT).as_posix()})
(OUT/'source_manifest.json').write_text(json.dumps({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'application_execution':False,'network_activity':'official GitHub documentation/source GET only','pinned_app_commit':PIN,'official_plugin_commit':commit,'entries':manifest},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'plugin_commit':commit,'plugin_date':head['commit']['committer']['date'],'files_saved':sum('sha256' in x for x in manifest),'unavailable':[x['path'] for x in manifest if 'sha256' not in x],'copy_mismatches':[x['path'] for x in manifest if x.get('existing_copy_matches') is False]}))
