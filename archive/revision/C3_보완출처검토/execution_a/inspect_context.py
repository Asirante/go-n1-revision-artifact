import pathlib,json,sys
b=pathlib.Path(__file__).resolve().parent
for i in map(int,sys.argv[1:]):
 id=f'C3-{i:03d}';latest=sorted((b/id).glob('search_*.json'))[-1];j=json.loads(latest.read_text());lines=j['output'].splitlines()
 filters={4:['internal/server','cmd/server/api/agent','cmd/server/api/deploy','cmd/server/server'],37:['answer_common/answer.go','repo/answer/answer_repo.go','SearchUserTopList'],40:['server/handles/user.go','internal/op/user.go','internal/model/user.go'],46:['cmd/settings.go','cmd/main.go','cmd/init.go'],52:['internal/pkg/params/','article_handlers.go'],64:['object/ldap_conn.go'],67:['object/site.go','service/proxy.go']}
 if i in filters:lines=[l for l in lines if any(f in l for f in filters[i])]
 print('\n'+id+'\n'+'\n'.join(lines))
