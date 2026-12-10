"""Saved evidence audit only; application execution is prohibited here."""
import hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;F=O.parent;H=F.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
integrity=json.loads((O/'listmonk_source_integrity.json').read_text(encoding='utf-8'));assert not integrity['differences']
rows=[];pids=[]
for key in ['RV-066','RV-109']:
 r=json.loads((F/'listmonk'/key/'result.json').read_text(encoding='utf-8'))
 assert sha(F/'listmonk/plan.json')==r['plan_sha256']
 assert sha(F/'listmonk/followup_test.go.txt')==r['source_hashes']['harness']
 assert sha(F/'listmonk/harness.test')==r['source_hashes']['test_binary']
 for n in [1,5,20]:
  for rep in [1,2]:
   p=F/'listmonk'/key/f'n{n}_r{rep}.log';txt=p.read_text(encoding='utf-8');cp=p.with_suffix('.cover');cov=cp.read_text(encoding='utf-8');ds=[json.loads(l) for l in txt.splitlines() if l.startswith('{')]
   events=[x for x in ds if x.get('event')=='sql'];summary=next(x for x in ds if x.get('event')=='summary');fixture=next(x for x in ds if x.get('event')=='fixture');pids.append(summary['pid'])
   if key=='RV-066':
    selected=[e for e in events if '(*App).GetCampaignViewAnalytics(' in e['stack'] and '(*App).checkCampaignPerm(' in e['stack'] and '/cmd/campaigns.go:623 ' in e['stack']]
    site='/cmd/campaigns.go:623.'; expected=n
    assert fixture['all_lists'] is False and fixture['campaign_get_all'] is False and fixture['permitted_list_ids']==[1] and fixture['persisted_user_loaded'] is True
   else:
    selected=[e for e in events if '(*App).ExportSubscribers(' in e['stack'] and 'ExportSubscribers.func' in e['stack'] and '/cmd/subscribers.go:201 ' in e['stack']]
    site='/cmd/subscribers.go:201.';expected=n+1
    assert fixture['batch_size']==1 and summary['csv_data_rows']==n and fixture['subscriber_get_all'] is True
   assert len(selected)==expected and all(x['success'] and x['sql'].lstrip().upper().startswith('SELECT') for x in selected)
   values=[[a['Value'] for a in x['args']] for x in selected]
   assert len({json.dumps(v) for v in values})==expected
   assert summary['target_read_queries']==summary['distinct_target_read_args']==expected and summary['http_status']==200
   block=[l for l in cov.splitlines() if site in l];assert len(block)==1 and int(block[0].split()[-1])==expected
   if key=='RV-066':assert values==[[i,'{1}'] for i in range(1,n+1)]
   else:
    assert [v[1] for v in values]==list(range(0,n+1)) and all(v[-1]==1 for v in values)
    terminal=[l for l in cov.splitlines() if '/cmd/subscribers.go:206.' in l];data=[l for l in cov.splitlines() if '/cmd/subscribers.go:209.' in l]
    assert int(terminal[0].split()[-1])==1 and int(data[0].split()[-1])==n
   supplied=next(x for x in r['runs'] if x['N']==n and x['repetition']==rep)
   assert sha(p)==supplied['log_sha256'] and supplied['q']==supplied['d']==expected
   assert f'--- PASS: TestFollowup{key.replace("-", "")}' in txt and '\nPASS\n' in txt
   assert all(x['success'] for x in ds if x.get('event')=='cleanup')
   rows.append({'packet_id':key,'N':n,'repetition':rep,'q':expected,'d':expected,'actual_argument_values':values,'target_coverage':block,'data_batches':n if key=='RV-109' else None,'terminal_empty_fetches':1 if key=='RV-109' else None,'sql_templates':sorted({x['sql'] for x in selected}),'non_target_events':len(events)-len(selected),'log_sha256':sha(p),'coverage_sha256':sha(cp),'pid':summary['pid'],'http_status':summary['http_status'],'PASS':True})
assert len(set(pids))==12
refs=[]
for path,spans in [('cmd/campaigns.go',[[609,626],[810,842]]),('internal/core/campaigns.go',[[354,363]]),('cmd/subscribers.go',[[180,219]]),('internal/core/subscribers.go',[[235,288]])]:
 e=next(x for x in integrity['records'] if x['path']==path);refs.append({**e,'line_ranges':spans})
out={'review_type':'post_result_independent_quality_review','blinded':False,'human_expert_review':False,'model_identity':'unknown','new_application_runs':0,'source_integrity':{'files_compared':len(integrity['records']),'differences':[],'report_sha256':sha(O/'listmonk_source_integrity.json')},'runs':rows,'source_evidence':refs,
 'decisions':[
 {'packet_id':'RV-066','accepted':True,'proposed_label':'양성','strict_protocol_success':True,'reason':'실제 저장 사용자와 제한된 list 권한 경로에서 원623 checkCampaignPerm과 core.CampaignHasLists SQL이 함께 귀속된다. 실제 인자 campaign ID1..N 및 고정 허용list {1}, I=q=d=N을 두 번씩 확인. 지정 permission path에 쓰기·cursor·페이지·최신상태 재조회 의존은 없다. 별도 analytics CTE는648줄이어서 목표에서 제외했다.','limits':'인증 미들웨어와 동시 권한 변경의 batch 의미보존은 검증하지 않았다.'},
 {'packet_id':'RV-109','accepted':True,'proposed_label':'음성','strict_protocol_success':False,'acceptance_scope':'원 호출 실제 정상 완료 관측 + C4 keyset pagination/stream 구조 제외의 제한적 수용; I=N 일반 체크리스트 통과로 표시 금지','reason':'지원 batch size1에서 원201 iterator가 순차 last-id cursor0..N으로 SELECT를 N+1회 실행하고 CSV data N행을 성공적으로 출력한다. core는 각 batch 마지막 id를 다음 where id>cursor 인자로 저장하고 LIMIT를 사용한다. 마지막 빈 결과가 한 번 반환되어205/206 break가1회 실행된다. 읽기 증가 자체는 사실이나 C4 페이지네이션/stream 제외 때문에 연구 양성이 아니다.','terminal_iteration_exception':{'prior_plan_recorded':True,'observed_I_and_C':'N+1 = 2,6,21','data_batch_iterations':'N = 1,5,20','terminal_empty_iterations':1,'strict_rule':'I(N)=N 또는 고정 k*N와 문자상 불일치','exception_scope':'지원 batchsize1 및 원 iterator의 정상 종료를 위한 terminalempty1회에 한정. 임의 상수 추가·부분실행·실패를 허용하는 일반 예외 아님','requires_administrator_explicit_protocol_exception_for_primary_success_accounting':True}}],
 'fixture_review':{'real_pq_driver':True,'original_handlers_and_core_iterators':True,'separate_process_ids':pids,'schema_sql_and_query_templates_match_pinned':True,'original_auth_data_loaded':True,'frontend_placeholder_rendering_not_used':True,'plan_sha256':sha(F/'listmonk/plan.json'),'harness_sha256':sha(F/'listmonk/followup_test.go.txt')},
 'nonblocking_findings':['공통 C3 문구에066/109를 함께 적었으나 실제 출처는066 요청id목록,109 DBsubscriber행이다. N20은 상한이 아니다.','SELECT prefix만 사용하는 read flag는 analytics WITH 및 EXPLAIN을 false로 표시한다. 이는 목표 호출 밖이며 지정 SELECT q에는 영향 없지만 전체 nonread를 쓰기 수로 해석하면 안 된다.'],
 'limitations':['비가림 후속 AI 검토; 독립 사람 전문가 검증 아님.','원본·통계 수정 없이 저장된 로그12개를 재집계했다.','109는 strict I=N 기준의 예외를 별도 승인·공시할 때만 주 검증완료 계수에 반영할 수 있다.','원자료에 대한 새로운 실행 검증이나 원 결과와 독립된 표본 추가가 아니다.'],
 'result_inputs':[{'packet_id':k,'file':f'listmonk/{k}/result.json','sha256':sha(F/'listmonk'/k/'result.json')} for k in ['RV-066','RV-109']]}
(O/'listmonk.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'quality':'listmonk','runs_recounted':len(rows),'accepted_with_109_terminal_exception':['RV-066','RV-109']}))
