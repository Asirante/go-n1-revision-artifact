"""Read-only Git blob comparison; writes only quality review metadata/snapshots."""
import hashlib,json,subprocess,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
F=OUT.parent
CONFIG={
 'memos':('usememos__memos','a80576a6def3c241c7c73e07448c8d2d8cd582bd',F/'memos/copy',['server/api/v1/user_service_memo_import.go','store/db/mysql/memo_attachment.go','store/db/mysql/memo.go','store/db/mysql/memo_relation_policy.go','store/migration/mysql/LATEST.sql']),
 'listmonk':('knadh__listmonk','c13bba4e2f840b3d2628eb636202a878fd91e984',F/'listmonk/copies/knadh__listmonk',['cmd/campaigns.go','cmd/subscribers.go','internal/core/campaigns.go','internal/core/subscribers.go','queries/campaigns.sql','queries/subscribers.sql','schema.sql','frontend/src/views/settings/performance.vue']),
 'goploy':('zhenorzz__goploy','436d5e3f34718eb53e123e58d46e35857709a9dd',F/'goploy/copy',['cmd/server/task/deploy/deploy.go','internal/model/project.go','internal/model/project_server.go','internal/model/project_task.go','AGENTS.md','database/goploy.sql']),
 'homebox':('sysadminsmedia__homebox','3d84c421a225e78eb9d71a533c5601a0b76aceb9',F/'homebox/copies/sysadminsmedia__homebox',['backend/internal/core/services/service_entities.go','backend/internal/data/repo/repo_entities.go']),
}
key=sys.argv[1]; repo,commit,copy,save=CONFIG[key]
base=['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/'+repo]
tree=subprocess.check_output(base+['ls-tree','-r','--name-only',commit]).decode().splitlines()
paths=[x for x in tree if (x.endswith('.go') and not x.endswith('_test.go')) or x.endswith('/go.mod') or x.endswith('/go.sum') or x in ('go.mod','go.sum') or x in save or (key=='listmonk' and x.startswith('queries/') and x.endswith('.sql'))]
raw=subprocess.check_output(base+['cat-file','--batch'],input=('\n'.join(commit+':'+p for p in paths)+'\n').encode())
offset=0; records=[]
for path in paths:
 end=raw.index(b'\n',offset); header=raw[offset:end].decode(); size=int(header.split()[-1]); content=raw[end+1:end+1+size]; offset=end+size+2
 original=hashlib.sha256(content).hexdigest(); actual=hashlib.sha256((copy/path).read_bytes()).hexdigest() if (copy/path).is_file() else None
 records.append({'path':path,'pinned_sha256':original,'copy_sha256':actual,'matches':actual==original,'lines':len(content.decode().splitlines())})
 if path in save:
  dst=OUT/'sources'/key/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(content)
out={'repository':repo,'commit':commit,'copy':str(copy),'records':records,'differences':[r for r in records if not r['matches']], 'AGENTS_paths':[p for p in tree if p.split('/')[-1]=='AGENTS.md']}
(OUT/(key+'_source_integrity.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'repository':repo,'files':len(records),'differences':out['differences'],'AGENTS':out['AGENTS_paths']}))
