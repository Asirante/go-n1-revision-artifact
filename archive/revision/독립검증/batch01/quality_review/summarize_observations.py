import pathlib,json,re
base=pathlib.Path(__file__).resolve().parent.parent
specs={'RV-001':('executor_a','services/export/Schedule.go',25),'RV-002':('executor_a','internal/service/activity/activity.go',133),'RV-003':('executor_a','pkg/filemanager/workflows/archive.go',625),'RV-004':('executor_a','controller/model.go',89),'RV-005':('executor_a','db/Event.go',99),'RV-006':('executor_a','admin.go',293),'RV-007':('executor_b','store/db/mysql/memo_attachment.go',114),'RV-008':('executor_b','internal/dao/query_del.go',114),'RV-009':('executor_b','store/db/postgres/attachment_delete.go',93),'RV-010':('executor_b','internal/handlers/admin/topic_handlers.go',92),'RV-011':('executor_b','internal/core/services/service_entities.go',294),'RV-012':('executor_b','posts.go',1017)}
out=[]
for pid,(group,src,line) in specs.items():
    for n in ((17,) if pid=='RV-004' else (1,5,20)):
        for rep in (1,2):
            path=base/group/pid/f'n{n}_r{rep}.log'
            if not path.exists():continue
            raw=path.read_text()
            events=[]
            for text in raw.splitlines():
                if text.startswith('{'):
                    try:events.append(json.loads(text))
                    except json.JSONDecodeError: pass
            blocks=[]
            cover=path.with_suffix('.cover')
            if cover.exists():
                for row in cover.read_text().splitlines():
                    m=re.match(r'(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)$',row)
                    if m and m[1].endswith(src) and int(m[2])<=line<=int(m[4]):blocks.append(row)
            sql_events=[e for e in events if e.get('event')=='sql']
            target_reads=[e for e in sql_events if e.get('target') and (e.get('kind')=='read' or e.get('sql','').lstrip().upper().startswith('SELECT'))]
            trace_sql=re.findall(r' SQL (.*)',raw)
            trace_args=re.findall(r' SQL .*?(\[[^\]]+\])',raw)
            follower_segments=[s for s in re.split(r'(?=    .*SQL query=)',raw) if s.startswith('    ') and '(*datastore).GetAPFollowers' in s]
            follower_args=[re.search(r'args=(\[[^\]]+\])',s)[1] for s in follower_segments if re.search(r'args=(\[[^\]]+\])',s)]
            out.append({'packet_id':pid,'N':n,'rep':rep,'log':str(path.relative_to(base)),
              'pass': bool(re.search(r'^PASS$',raw,re.M)),'coverage_target_blocks':blocks,
              'json_summaries':[e for e in events if e.get('event')=='summary'],
              'result_rows_affected_events':[{'rows':e.get('rows'),'error':e.get('error'),'exact_site_in_stack':'memo_attachment.go:114' in e.get('stack','')} for e in events if e.get('event')=='target_rows_affected'],
              'json_target_reads_counted_independently':len(target_reads),
              'json_target_read_distinct_arg_vectors':len({json.dumps(e.get('args'),sort_keys=True) for e in target_reads}),
              'trace_SQL_count':len(trace_sql),'trace_distinct_arg_vectors':len(set(trace_args)),
              'trace_target_stack_entries':raw.count('db.getEventUsername('),
              'follower_query_count':len(follower_segments),'follower_distinct_argument_vectors':len(set(follower_args)),
              'sql_errors':[e.get('error') for e in sql_events if e.get('error') not in (None,'<nil>')],
              'window_start_count':raw.count('WINDOW_START'),'window_end_count':raw.count('WINDOW_END')})
(base/'quality_review/independent_observations.json').write_text(json.dumps(out,indent=2))
for r in out:
 print(r['packet_id'],r['N'],r['rep'],'pass',r['pass'],'traceQ',r['trace_SQL_count'],'traceD',r['trace_distinct_arg_vectors'],'jsonQ',r['json_target_reads_counted_independently'],'jsonD',r['json_target_read_distinct_arg_vectors'],'cover',r['coverage_target_blocks'])
