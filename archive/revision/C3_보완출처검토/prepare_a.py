import pathlib,json,shutil
b=pathlib.Path(__file__).resolve().parent;o=b/'execution_a';o.mkdir(exist_ok=True);(o/'results').mkdir(exist_ok=True);(o/'sources').mkdir(exist_ok=True)
assignment=json.loads((b/'배정기록.json').read_text());ids=assignment['execution_a'];rows=[]
for id in ids:
 p=json.loads((b/'packets'/f'{id}.json').read_text());d=o/id;d.mkdir(exist_ok=True);shutil.copy2(b/'packets'/f'{id}.json',d/'packet.json');rows.append({k:p[k] for k in ['packet_id','repository','commit','file','loop_line','call_line','callee','expression']})
(o/'assigned_summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));(o/'scope.txt').write_text('Source-only C3 review for assigned25 packets only. No oldlabels/admin mapping; no tests/execution. Use pinned production code, record alternative operating paths, numeric bounds only when enforced, configuration exclusions separately. Modelidentity unknown.\n')
for r in rows:print(r['packet_id'],r['repository'],r['file'],str(r['loop_line'])+':'+str(r['call_line']),r['callee'])
