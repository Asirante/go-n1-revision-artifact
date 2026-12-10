"""Read-only checks of retained evidence; does not run applications or tests."""
import json, pathlib, hashlib, re
Q = pathlib.Path(__file__).resolve().parent
F, H = Q.parent, Q.parent.parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return p.read_text(encoding='utf-8-sig')
def ref(p): return {'file_relative_to_H':p.relative_to(H).as_posix(),'sha256':sha(p)}
for new, old, batch, block in [('018','028','batch02','activity.go:141.4,141.86 2'),('003','050','batch03','archive.go:623.3,628.17 3')]:
    p=H/'독립검증'/batch/'executor_b'/f'RV-{old}'
    src=F/'source_review'/f'RV-{new}.json'; s=json.loads(read(src))
    assert sha(p/'target_source.go')==s['evidence'][0]['sha256']
    quality=H/'독립검증'/batch/'quality_review/packet_reviews.json'
    previous=next(x for x in json.loads(read(quality))['packets'] if x['packet_id']==f'RV-{old}')
    runs=[]
    for n in [1,5,20]:
        for r in [1,2]:
            stem=f'n{n}_r{r}'; log=p/f'{stem}.log'; cov=p/f'{stem}.cover'; cmd=p/f'{stem}.command.json'
            text=read(log); c=json.loads(read(cmd)); assert c['exit']==0 and c['N']==n
            assert f'^TestBlindRV{old}$' in c['cmd'] and f'--- PASS: TestBlindRV{old}' in text
            blocks=[x for x in read(cov).splitlines() if block in x]
            assert len(blocks)==1 and int(blocks[0].split()[-1])==n
            events=[]
            for line in text.splitlines():
                if line.startswith('{'):
                    try: events.append(json.loads(line))
                    except json.JSONDecodeError: pass
            summ=next(x for x in events if x.get('event')=='summary'); assert summ['N']==n
            extra={}
            if new=='018':
                rows=summ['timeline']['timeline']; assert len(rows)==n and all(x['activity_type']=='edited' and x['comment'] for x in rows)
                sql=[x for x in events if x.get('event')=='sql']; assert sql and not any('formatActivity(' in x.get('stack','') for x in sql)
                extra={'recorded_SQL_events':len(sql),'SQL_stack_matching_formatActivity':0,'timeline_rows':len(rows),'activity_type':'edited','target_query_counter_reused':False}
            else:
                assert summ['archive_entries']==n
                extra={'archive_entries':n,'hard_coded_summary_query_counts_used_as_measurement':False,'driver_SQL_observation_available':False}
            runs.append({'N':n,'repetition':r,'callsite_coverage':blocks[0],'pass':True,'evidence':[ref(x) for x in [log,cov,cmd]],**extra})
    report={'packet_id':f'RV-{new}','status':'existing_execution_plus_source_evidence_accepted','review_type':'post_result_cross_packet_evidence_reuse','blinded':False,'human_expert_review':False,'model_identity':'unknown','proposed_label':'음성','recommended_label':'음성','C1':'X','source_packet':f'RV-{old}','new_application_executions':0,'new_independent_experiment_count':0,'count_as_new_execution_success':False,'original_results_modified':False,'original_source_only_result_unchanged':True,'original_callsite_reached_in_retained_execution':True,'prior_quality_decision':previous['decision'],'runs':runs,'source_review':ref(src),'source_evidence':s['evidence'],'evidence':[ref(x) for x in [p/'executed_harness.go',p/'target_source.go',p/'result.json',quality]],'final_reference_label':None}
    if new=='018':
        report.update(basis='원 GetObjectTimeline을 실행한 RV028의 여섯 로그에서 원141 블록이 N회 도달했다. 실제 정상 config93 edited 분기로 N개 revision comment를 반환했다. formatActivity433-449의 완전한 정적 본문은 문자열 비교/상수 반환만 수행한다. RV028의 revision SQL 계수를 RV018에 전용하지 않고, 원 호출 도달과 C1 소스 폐쇄성을 결합한다.',limitations=['RV018 기존 configID1 fixture의 결함을 수정한 새 실험이 아니다. RV028의 기존 정상 실행을 사후 연결했다.','SQL stack에 formatActivity가 없는 관측만으로 무DB를 증명하지 않는다. 무DB 판정은 완전한 정적 함수 본문으로 뒷받침한다.','같은 여섯 프로세스는 RV028과 공유하므로 새 독립 실험 또는 새 실행 횟수로 합산하지 않는다.'])
    else:
        report.update(basis='RV050은 helper만이 아니라 실제 SlaveCreateArchiveTask.Do를 완료하고 ZIP N개 엔트리를 검증했다. 원625를 포함하는623-628의 straight-line 블록이 N회 도달했다. WithEntity의 정적 구현은 closure 생성이며 Apply도 메모리 필드 대입뿐이다. 지정 호출에 한한 C1 음성 근거와 실제 도달의 결합을 수용한다.',limitations=['RV050 summary의 q=0,d=0은 하네스 상수이며 SQL 드라이버 관측이 아니다. 이를 실측 무SQL로 사용하지 않는다.','원625는 독립 줄 계수가 아닌 원623-628 직선 블록과 완료 조건으로 도달을 증명한다.','지정 옵션 생성/적용 외 enclosing GetEntitySource 전체의 모든 경로에 일반화하지 않는다.','새 실행 성공·독립 실험으로 합산하지 않는다.'])
    out=Q/f'reuse_RV-{new}.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'RV-{new}: six retained runs checked; {sha(out)}')
