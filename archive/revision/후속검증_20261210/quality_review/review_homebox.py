"""Review existing saved evidence; no test/application execution."""
import hashlib,json,re
from pathlib import Path
O=Path(__file__).resolve().parent;F=O.parent;H=F.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
integrity=json.loads((O/'homebox_source_integrity.json').read_text(encoding='utf-8'))
assert not integrity['differences']
rows=[]
for key in ['RV-011','RV-046']:
 result=json.loads((F/'homebox'/key/'result.json').read_text(encoding='utf-8'))
 for n in [1,5,20]:
  for rep in [1,2]:
   p=F/'homebox'/key/'attempt1'/f'n{n}_r{rep}.log';txt=p.read_text(encoding='utf-8');cp=p.with_suffix('.cover');cov=cp.read_text(encoding='utf-8')
   data=[json.loads(l) for l in txt.splitlines() if l.startswith('{')];events=[e for e in data if e.get('event')=='sql'];summary=next(e for e in data if e.get('event')=='summary')
   target=[e for e in events if ('(*EntityRepository).CheckRef(' in e['stack'] and '/service_entities.go:294 ' in e['stack'])] if key=='RV-011' else [e for e in events if 'services.entityServiceTracer(' in e['stack']]
   assert all(e['error']=='<nil>' for e in target)
   assert len(target)==(n if key=='RV-011' else 0)
   assert summary['finished']==n and summary['persisted_entities']==n+1 and summary['N']==n
   assert summary['all_window_sql']==len(events) and summary['target_read_queries']==len(target)
   assert all(e['sql'].lstrip().upper().startswith('SELECT') for e in target)
   assert len({json.dumps(e['args'],sort_keys=True) for e in target})==len(target)
   site=294 if key=='RV-011' else 315
   block=[l for l in cov.splitlines() if f'/service_entities.go:{site}.' in l];loop=[l for l in cov.splitlines() if '/service_entities.go:279.' in l]
   assert len(block)==1 and int(block[0].split()[-1])==n and int(loop[0].split()[-1])==n
   assert f'--- PASS: TestFollowup{key.replace("-", "")}' in txt and '\nPASS\n' in txt
   argvalues=[[a.get('Value') for a in e['args']] for e in target]
   mapping=[]
   if key=='RV-011':
    assert {x[1] for x in argvalues}=={f'followup-ref-{i}' for i in range(n)}
    assert len({x[0] for x in argvalues})==1
    for e in events:
     if e['sql'].startswith('INSERT INTO `entities` ') and '`import_ref`' in e['sql']:
      columns=re.search(r'\((.*?)\) VALUES',e['sql']).group(1); names=re.findall(r'`([^`]+)`',columns);vals=[a['Value'] for a in e['args']]; obj=dict(zip(names,vals))
      if obj.get('import_ref','').startswith('followup-ref-'):
       gid,ref=next(v for v in argvalues if v[1]==obj['import_ref']);assert obj['group_entities']==gid
       upd=[x for x in events if x['sql'].startswith('UPDATE `entities` ') and [a['Value'] for a in x['args']][-2:]==[obj['id'],gid]]
       assert upd;mapping.append({'import_ref':ref,'group_id':gid,'created_id':obj['id'],'insert_sequence':e['sequence'],'update_sequences':[x['sequence'] for x in upd]})
    assert len(mapping)==n
   else: assert summary['tags']==n
   assert sha(F/'homebox'/key/'attempt1/executed_harness.go')==result['source_hashes']['harness_sha256']
   rows.append({'packet_id':key,'N':n,'repetition':rep,'target_q':len(target),'target_d':len(argvalues),'argument_values':argvalues,'templates':sorted({e['sql'] for e in target}),'same_key_create_update_links':mapping,'original_target_coverage':block,'loop_body_coverage':loop,'all_window_sql':len(events),'log_sha256':sha(p),'coverage_sha256':sha(cp),'errors':[e['error'] for e in events if e['error']!='<nil>'],'postconditions':summary,'PASS':True})
out={'review_type':'post_result_independent_quality_review','blinded':False,'human_expert_review':False,'model_identity':'unknown','new_application_runs':0,'source_integrity':{'files_compared':len(integrity['records']),'differences':[],'sha256':sha(O/'homebox_source_integrity.json')},'runs':rows,
 'decisions':[
 {'packet_id':'RV-011','accepted':True,'proposed_label':'반복 쓰기','reason':'CheckRef의 SELECT는 원294와 구체 repository stack에 함께 귀속되고 실제 groupUUID/import_ref 값이 N개 구별된다. 두 반복 q=d=1,5,20. 동일 group/ref를 가진 entity INSERT 및 그 id의 UPDATE를 로그에서 대응 확인했다. 소스도 CheckRef 후 createRequired 분기와 같은 ref Create/GetByRef 및 UpdateByGroup을 연결한다. 동일 키 존재 확인 후 생성하는 조회를 반복 쓰기로 보는 공통 운영 기준에 부합한다.','C4':'중복 ref가 후속 row의 존재 여부/생성 분기를 바꿀 수 있는 구조. 이번 서로 다른 ref fixture는 그 중복 시나리오를 직접 시험하지 않았으며 batching equivalence도 입증하지 않는다.'},
 {'packet_id':'RV-046','accepted':True,'proposed_label':'음성','reason':'정확한 지정 entityServiceTracer()는 tags branch315에서 N회 도달했고 전체 import는 완료했다. 모든 기록 SQL에서 해당 accessor stack은 없고 주변 태그·entity SQL은 분리했다. 고정 본문은 otel.Tracer(service)에 위임하며 의존성 기본 provider의 캐시/생성 경로를 확인했다.','C1_scope':'기본 global provider를 쓰는 실제 fixture와 고정 정상 앱 accessor에 한정한다. 사용자 정의 TracerProvider 또는 로거의 임의 부작용까지 배제하는 일반 정리는 아니다.'}],
 'source_evidence':[
 {'path':'backend/internal/core/services/service_entities.go','sha256':next(x['pinned_sha256'] for x in integrity['records'] if x['path'].endswith('/service_entities.go')),'lines':[[20,22],[278,307],[314,341],[369,398],[425,466]]},
 {'path':'backend/internal/data/repo/repo_entities.go','sha256':next(x['pinned_sha256'] for x in integrity['records'] if x['path'].endswith('/repo_entities.go')),'lines':[[545,573],[1257,1265],[1710,1770]]},
 {'path':'backend/internal/sys/otel/otel.go','sha256':next(x['pinned_sha256'] for x in integrity['records'] if x['path'].endswith('/sys/otel/otel.go')),'lines':[[151,167]]}],
 'dependency_evidence':{'manifest':'dependencies/manifest.json','version':'otel and sdk v1.45.0 matches pinned backend/go.mod','accessor':'otel-trace.go:15-17,29-31 -> otel-global-trace.go:77-105; no options passed','normal_app_provider':'SDK registered at app otel.go:160-167; SDK provider Tracer147-190 inspected','limitations':'SDK tracer creation may initialize/cache instruments and invoke diagnostics; pure tracer constructor is overly broad wording. No new DB read is observed in the actual fixture; arbitrary custom providers excluded.'},
 'nonblocking_findings':['결과의 pure tracer 표현은 부정확할 수 있다. cache/lock/allocation이 가능한 tracer accessor이며 C1 음성과 순수 함수는 다르다.','하네스의 SQL read flag는 SELECT prefix만 보므로 WITH recursive 조회를 nonread로 표시한다. 지정 CheckRef SELECT 재집계와 tracer0 판단에는 영향 없음; 전체 write 통계로 재사용하면 안 된다.'],
 'limitations':['원 인증/전송 계층과 첨부파일·외부 서비스 경로는 시험하지 않은 범위.','소스/하네스 불변 해시는 검토 시점 확인이며 별도 실행시점 attestation 아님.','추가 실행 없이 기존 12개 로그를 검토했다. 기존 source-only6건의 감사미확정 상태와 통계는 변경하지 않는다.'],
 'result_inputs':[{'packet_id':k,'file':f'homebox/{k}/result.json','sha256':sha(F/'homebox'/k/'result.json')} for k in ['RV-011','RV-046']]}
(O/'homebox.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'quality':'homebox','runs_recounted':len(rows),'accepted':['RV-011','RV-046']}))
