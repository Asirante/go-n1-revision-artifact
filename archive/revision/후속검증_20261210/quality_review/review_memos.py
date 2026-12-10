"""Audit saved logs and source only; no application execution."""
import pathlib,json,re,hashlib
Q=pathlib.Path(__file__).resolve().parent;F=Q.parent;P=F/'memos'
def read(p):return p.read_text(encoding='utf-8-sig')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'file':p.relative_to(F).as_posix(),'sha256':sha(p)}
result=json.loads(read(P/'RV-127.json')); integrity=json.loads(read(Q/'memos_source_integrity.json'))
assert len(integrity['records'])==318 and not integrity['differences']
repair=json.loads(read(P/'repair.json')); harness=P/'copy/server/api/v1/rv_followup_test.go';assert sha(harness)==repair['new_harness']
observed=[]
for run in result['runs']:
 n=run['N'];r=run['repetition'];stem=f'n{n}_r{r}';log=P/f'{stem}.log';cov=P/f'{stem}.cover';cmd=P/f'{stem}.command.json';t=read(log)
 assert sha(log)==run['log_sha256'] and '--- PASS: TestRV127' in t and run['exit']==0
 assert f'OBS N={n} created={n} failed=0 valid_archive=true' in t
 c=json.loads(read(cmd));assert c['N']==n and '-test.run=^TestRV127$' in c['args']
 heads=list(re.finditer(r'^\s+rv_followup_test.go:\d+: (SQL|WRITE) query=(".*?") args=(.*?) STACK=',t,re.M))
 events=[]
 for i,m in enumerate(heads):
  body=t[m.end():heads[i+1].start() if i+1<len(heads) else len(t)]
  events.append({'kind':m[1],'sql':json.loads(m[2]),'args':m[3],'target':'.(*memoImporter).importMemo(' in body,'parent':'.(*memoImporter).resolveMemo(' in body,'exact168':'user_service_memo_import.go:168 ' in body})
 parents=[e for e in events if e['kind']=='SQL' and e['parent']]
 expected=[f'[rvparent{i:04d} 1 1 1 1]' for i in range(n)]
 assert len(parents)==n and [e['args'] for e in parents]==expected and all(e['target'] and e['exact168'] for e in parents)
 assert all('`memo`.`uid` = ?' in e['sql'] and e['sql'].startswith('SELECT ') for e in parents)
 reads=[e for e in events if e['kind']=='SQL' and e['target']];assert len(reads)==8*n
 writes=[e for e in events if e['kind']=='WRITE'];assert len(writes)==2*n and all(e['target'] for e in writes)
 memo=[e for e in writes if e['sql'].startswith('INSERT INTO `memo` ')];relations=[e for e in writes if e['sql'].startswith('INSERT INTO memo_relation ')]
 assert len(memo)==len(relations)==n
 assert [re.match(r'\[(rvmemo\d+) ',e['args'])[1] for e in memo]==[f'rvmemo{i:04d}' for i in range(n)]
 assert [e['args'] for e in relations]==[f'[{n+i+1} {i+1} COMMENT]' for i in range(n)]
 blocks=[x for x in read(cov).splitlines() if 'user_service_memo_import.go:168.3,168.53 1 ' in x]
 assert len(blocks)==1 and int(blocks[0].split()[-1])==n
 observed.append({'N':n,'repetition':r,'target_call_coverage':blocks[0],'parent_q':len(parents),'parent_d':len(set(e['args'] for e in parents)),'parent_args':expected,'all_importMemo_read_count':len(reads),'all_write_count':len(writes),'memo_insert_uids':[f'rvmemo{i:04d}' for i in range(n)],'relation_args':[e['args'] for e in relations],'existing_parent_UPDATE_or_DELETE_count':0,'evidence':[ref(x) for x in [log,cov,cmd]]})
sources=[]
for path,ranges in [('server/api/v1/user_service_memo_import.go',[[139,188],[203,265],[417,427]]),('store/db/mysql/memo_attachment.go',[[15,90]]),('store/db/mysql/memo.go',[[100,255]])]:
 p=Q/'sources/memos'/path; rec=next(x for x in integrity['records'] if x['path']==path);assert sha(p)==rec['pinned_sha256']; sources.append({'repository':integrity['repository'],'commit':integrity['commit'],'path':path,'sha256':sha(p),'line_ranges':ranges})
out={'packet_id':'RV-127','decision':'accepted_evidence','recommended_label':'양성','blinded':False,'human_expert_review':False,'model_identity':'unknown','review_application_executions':0,'result_file':'memos/RV-127.json','result_sha256':sha(P/'RV-127.json'),'source_integrity':ref(Q/'memos_source_integrity.json'),'runs':observed,'source_evidence':sources,'evidence':[ref(x) for x in [P/'plan.json',P/'repair.json',harness,P/'copy/store/db/mysql/rv_blind_instrumentation.go',P/'build_command.json',P/'test.bin',P/'copy/AGENTS.md']],
 'C1_C2':'원 importMemo168 -> createMemo227 -> resolveMemo423 -> Store.GetMemo -> MySQL ListMemos. 실제 UID 인자 rvparent0000..N-1과 정확 stack을 확인. q=d=N 두 반복. 전체 8N 읽기 중 부모 조회 N만 별도 귀속했다.',
 'C3':'원 반복은 archive.Memos의 입력 길이이며 고정 B<20 제한이 없다. 정상 writer/read archive에서 N=1,5,20이 모두 원 호출 N회 도달했다.',
 'C4':'사전 존재하고 archive에 포함되지 않은 서로 다른 부모의 조회 경로에 한정한다. 부모 조회는 자식 생성 전에 이루어지며, 모든 기록 write는 다른 UID의 새 memo INSERT와 새 child->existing parent COMMENT 관계 INSERT뿐이다. 부모 memo 행에 UPDATE/DELETE가 없다. 조회한 부모의 식별자를 새 관계에 쓰는 동작은 동일 부모 행의 읽기-수정-쓰기가 아니다. materialized archive 반복으로 stream/pagination이 아니며 해당 경로의 부모 상태는 앞선 자식 생성 결과에 의존하지 않는다. 따라서 혼합 쓰기 안의 별개 행 읽기에 대한 일반 C4 읽기 기준을 수용한다.',
 'limitations':['다른 archive 내 부모 참조 또는 REPLACE 등 모든 분기에 일반화하지 않는다.','전체 import batching 변환의 의미 동등성은 검증하지 않았다.','첫 시도는 사후 assertion의 parent_id 열 오류로 실패했다. 보존된 repair1에서 실제 memo_relation schema를 확인하는 assertion으로 한 번 수정했으며 여섯 성공은 수정 후 자료이다.','SQL read 로그는 Query 호출 시 기록된다. 함수 완료·실제 자식/관계 검증과 함께 수용하며 개별 SQL 반환 행 수는 직접 계측하지 않았다.'],'final_reference_label':None}
(Q/'memos.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('RV-127 accepted: 6 logs, 318 pinned source files, parent args and all writes checked')
