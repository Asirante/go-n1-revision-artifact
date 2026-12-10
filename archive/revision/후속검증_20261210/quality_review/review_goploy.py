"""Independent saved-log/coverage recount; never runs application/test binaries."""
import hashlib,json,re
from pathlib import Path
O=Path(__file__).resolve().parent; F=O.parent; H=F.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
integrity=json.loads((O/'goploy_source_integrity.json').read_text(encoding='utf-8'))
assert not integrity['differences']
rows=[]; errors=[]
for n in [1,5,20]:
 for rep in [1,2]:
  stem=f'n{n}_r{rep}'; p=F/'goploy/TestRV041044'/(stem+'.log');t=p.read_text(encoding='utf-8'); covp=p.with_suffix('.cover');cov=covp.read_text(encoding='utf-8')
  events=[]
  matches=list(re.finditer(r'^\s+rv_followup_test.go:\d+: (SQL|WRITE) query=("(?:\\.|[^"\\])*") args=(\[[^\n]*\]) STACK=',t,re.M))
  for k,m in enumerate(matches):
   stack=t[m.end():matches[k+1].start() if k+1<len(matches) else len(t)]
   events.append({'op':m[1],'sql':json.loads(m[2]),'args':m[3],'stack':stack,'line':t[:m.start()].count('\n')+1})
  selected={}
  for packet,func,site,table in [('RV-041','ProjectServer.GetBindServerListByProjectID',122,'project_server'),('RV-044','Project.GetData',110,'project')]:
   es=[e for e in events if e['op']=='SQL' and func+'(' in e['stack'] and f'/deploy/deploy.go:{site} ' in e['stack']]
   vectors=[e['args'] for e in es]
   assert len(es)==n and set(vectors)=={f'[{i}]' for i in range(1,n+1)}
   assert all(f'FROM `{table}`' in e['sql'] for e in es)
   blocks=[l for l in cov.splitlines() if f'/deploy/deploy.go:{site}.' in l]
   assert len(blocks)==1 and int(blocks[0].split()[-1])==n
   selected[packet]={'q':len(es),'distinct_args':len(set(vectors)),'argument_vectors':vectors,'SQL_templates':sorted(set(e['sql'] for e in es)),'log_header_lines':[e['line'] for e in es],'coverage':blocks}
   r=json.loads((F/'goploy'/(packet+'.json')).read_text(encoding='utf-8'))
   supplied=next(x for x in r['runs'] if x['N']==n and x['repetition']==rep)
   assert supplied['q']==len(es) and supplied['d']==len(set(vectors)) and supplied['argument_vectors']==vectors and supplied['log_sha256']==sha(p)
  writes=[e for e in events if e['op']=='WRITE']
  pubs=[e for e in writes if e['sql'].startswith('UPDATE `project` ') and 'Project.Publish(' in e['stack'] and '/deploy/deploy.go:139 ' in e['stack']]
  publish_ids=[int(e['args'][:-1].split()[-1]) for e in pubs]
  assert sorted(publish_ids)==list(range(1,n+1))
  assert not any(re.match(r'(UPDATE|INSERT INTO|DELETE FROM) `(project_server|server)`',e['sql']) for e in writes)
  assert f'OBS N={n} queued={n} marked_run={n} worker_started=false' in t and '--- PASS: TestRV041044' in t and '\nPASS\n' in t
  rows.append({'N':n,'repetition':rep,'log':str(p.relative_to(F)),'log_sha256':sha(p),'coverage_sha256':sha(covp),'targets':selected,'publish_project_ids':publish_ids,'write_templates':sorted(set(e['sql'] for e in writes)),'all_event_count':len(events),'queued_and_marked_N':True,'log_PASS':True})
refs=[]
for path,spans in [('cmd/server/task/deploy/deploy.go',[[103,153],[155,189]]),('internal/model/project.go',[[221,233],[483,550]]),('internal/model/project_server.go',[[31,88]]),('internal/model/project_task.go',[[108,135]])]:
 r=next(x for x in integrity['records'] if x['path']==path);refs.append({**r,'lines':spans})
out={'review_type':'post_result_independent_quality_review','blinded':False,'human_expert_review':False,'model_identity':'unknown','new_application_runs':0,'source_integrity':{'files_compared_to_pinned_commit':len(integrity['records']),'differences':[],'report_sha256':sha(O/'goploy_source_integrity.json')},'runs':rows,'evidence':refs,
 'decisions':[
 {'packet_id':'RV-041','accepted':True,'proposed_label':'양성','C1':'실제 SELECT가 ProjectServer.GetBindServerListByProjectID 및 원122줄에 함께 귀속','C2':'실제 int project_id 1..N; 두 반복 모두 q=d=1,5,20','C3':'DB project_task materialized list; 조회에 Limit 없음; N20은 상한으로 취급하지 않음','C4':'서버 연결 SELECT는 project_server와 server를 읽는다. 같은 반복의 writes는 project_task, project, publish_trace이며 읽은 연결/서버 행을 갱신하지 않는다. 루프는 채널 소비·pagination이 아닌 materialized task 목록이다. 해당 읽기에 강제되는 최신상태 재조회 또는 이전 결과 의존 근거가 없어 일반 읽기로 수용. 전체 배포의 batch 의미보존 보장은 아님.'},
 {'packet_id':'RV-044','accepted':True,'proposed_label':'반복 쓰기','C1':'원110줄 Project.GetData SELECT 확인','C2':'실제 project.id 1..N, 두 반복 q=d=1,5,20','C3':'041과 동일 목록 출처','C4':'소스가 조회한 project에 PublisherID/Name, DeployState, LastPublishToken을 설정 후 같은 project.ID로 Publish UPDATE한다. 로그의 SELECT 인자 ID와 UPDATE 마지막 id를 전부 대응 확인. 같은 행 읽기-수정-쓰기 운영 기준에 부합하며 binding행을 읽는041과 구분한다. DB와 반환값을 소비하는 정상 경로의 재분류이지 원 AI 오류의 자동 확정이 아니다.'}],
 'fixture_review':{'real_driver':'go-sql-driver/mysql wrapped at prepared Query/Exec','original_cronTask_called':True,'seeded_admin_asserted':True,'schema_matches_pinned':True,'queries_logged_before_driver_return':True,'successful_postconditions':'queued=N and marked_run=N after actual cronTask; FAIL/skip path could not satisfy these for all seeded rows','worker_started':False,'external_deployment_performed':False,'harness_sha256':sha(F/'goploy/copy/cmd/server/task/deploy/rv_followup_test.go'),'binary_sha256_at_review':sha(F/'goploy/test.bin')},
 'limitations':['비가림 AI 후속 검토이며 사람 전문가 검증 아님.','격리 로컬 DB·정상 synthetic fixture의 실제 cronTask+enqueue 범위; SSH/git 배포 worker는 실행하지 않았음.','SQL 기록이 driver 반환 이전이지만 target 오류시 continue 및 queue/marked N 검사와 PASS를 함께 확인하여 정상완료를 판정했다. 일반 운영에서 모든 경로의 성공 또는 batch equivalence를 주장하지 않는다.','검토 시점 소스/바이너리 해시는 실행 순간의 독립 attestation을 대체하지 않는다.','RV-063 및 semaphore RV-020은 승인 범위에 포함하지 않으며 미확정 유지. 기존 source-only6건은 실행성공·감사미확정 제외로 승격하지 않음.'],
 'result_inputs':[{'packet_id':k,'file':f'goploy/{k}.json','sha256':sha(F/'goploy'/(k+'.json'))} for k in ['RV-041','RV-044']]}
(O/'goploy.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'quality':'goploy','six_runs_recounted':len(rows),'accepted':['RV-041','RV-044']}))
