"""Supplementary documentation/source GET and read-only pinned Git export."""
import pathlib,json,urllib.request,subprocess,hashlib
O=pathlib.Path(__file__).resolve().parent;H=O.parent.parent;C=H/'독립검증/batch03/executor_b/copies/apache__answer';P='6744295fa888e0621fc9f9a8ace04f1a4daf8554';R='27f129f9ef49d2e49b0fae20292ab36963cd016a'
def get(u):return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Answer-documentary-review'}),timeout=30).read()
def sha(b):return hashlib.sha256(b).hexdigest()
mf=json.loads((O/'source_manifest.json').read_text(encoding='utf-8'))
local=['cmd/command.go','internal/migrations/init.go','internal/migrations/v27.go','internal/base/constant/site_type.go','internal/base/constant/cache_key.go','internal/base/data/cache.go','internal/base/translator/translator.go','internal/controller/user_plugin_controller.go','internal/repo/vector_search_sync/syncer.go','internal/service/activity_common/activity_common.go']
base=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/apache__answer'];tree=subprocess.check_output(base+['ls-tree','-r','--name-only',P]).decode().splitlines()
for path in local:
 if path not in tree:continue
 raw=subprocess.check_output(base+['show',P+':'+path]);dst=O/'pinned_sources'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);mf['entries'].append({'repository':'apache/answer','commit':P,'path':path,'url':f'https://github.com/apache/answer/blob/{P}/{path}','sha256':sha(raw),'lines':len(raw.decode().splitlines()),'existing_copy_matches':sha((C/path).read_bytes())==sha(raw),'local_file':dst.relative_to(O).as_posix()})
remote=['vector-search-memory/README.md','vector-search-memory/memory.go','vector-search-memory/sync.go','vector-search-memory/go.mod','notification-slack/user_config.go','notification-slack/slack_notification.go','notification-slack/config.go','notification-slack/go.mod','notification-slack/i18n/translation.go']
for path in remote:
 u=f'https://raw.githubusercontent.com/apache/answer-plugins/{R}/{path}';raw=get(u);dst=O/'official_sources_at_app_date'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);mf['entries'].append({'repository':'apache/answer-plugins','commit':R,'commit_date':'2026-07-23T02:27:23Z','path':path,'url':f'https://github.com/apache/answer-plugins/blob/{R}/{path}','raw_url':u,'sha256':sha(raw),'lines':len(raw.decode().splitlines()),'local_file':dst.relative_to(O).as_posix(),'version_scope':'latest main commit returned by official API until pinned app timestamp 2026-09-22T07:53:14Z; compatibility not executed'})
mf['app_commit_date']='2026-09-22T15:53:14+08:00';mf['plugin_at_app_date']=R
(O/'source_manifest.json').write_text(json.dumps(mf,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('sources',sum('sha256' in x for x in mf['entries']))
