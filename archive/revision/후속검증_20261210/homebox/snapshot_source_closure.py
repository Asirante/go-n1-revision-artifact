from pathlib import Path
import json,hashlib
B=Path(__file__).resolve().parent;repo=B/'copies/sysadminsmedia__homebox'
snapshot=B/'source_closure';snapshot.mkdir(exist_ok=True);rows=[]
rels=['backend/internal/data/repo/repo_item_attachments.go','backend/internal/data/repo/repo_entities.go','backend/app/api/recurring.go','backend/internal/data/ent/attachment_create.go','backend/internal/data/ent/attachment_update.go','backend/internal/data/ent/attachment_delete.go','backend/internal/data/ent/attachment_query.go','backend/internal/data/ent/attachment.go','backend/internal/data/ent/group_query.go','backend/internal/data/ent/client.go','backend/internal/data/ent/runtime/runtime.go','backend/internal/data/ent/runtime.go','backend/internal/data/ent/schema/attachment.go','backend/go.mod','backend/go.sum']
for rel in rels:
 p=repo/rel
 if not p.is_file():continue
 out=snapshot/'homebox'/rel;out.parent.mkdir(parents=True,exist_ok=True);data=p.read_bytes();out.write_bytes(data);rows.append({'source':'pinned_homebox/'+rel,'snapshot':out.relative_to(B).as_posix(),'sha256':hashlib.sha256(data).hexdigest()})
root=Path('/home/researcher/go/pkg/mod/entgo.io/ent@v0.14.6')
for rel in ['dialect/sql/sqlgraph/graph.go','dialect/sql/driver.go','ent.go','LICENSE']:
 p=root/rel;data=p.read_bytes();out=snapshot/'ent_v0.14.6'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data);rows.append({'source':'entgo.io/ent@v0.14.6/'+rel,'snapshot':out.relative_to(B).as_posix(),'sha256':hashlib.sha256(data).hexdigest()})
(snapshot/'manifest.json').write_text(json.dumps({'network_used':False,'records':rows},ensure_ascii=False,indent=2)+'\n')
print('source snapshots',len(rows))
