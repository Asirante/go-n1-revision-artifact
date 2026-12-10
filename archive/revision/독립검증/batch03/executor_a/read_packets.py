import pathlib,json,datetime
b=pathlib.Path(__file__).resolve().parent;packets=b.parents[2]/'가림패킷'
# parent directories: executor_a -> batch03 -> 독립검증 -> revision
packets=b.parent.parent.parent/'가림패킷'
rows=[]
for i in range(90,130):
 name=f'RV-{i:03d}';o=b/name;o.mkdir(exist_ok=True);p=json.loads((packets/(name+'.json')).read_text(encoding='utf-8-sig'));s=json.loads((packets/(name+'_callsite.json')).read_text(encoding='utf-8-sig'));(o/'packet.json').write_text(json.dumps(p,ensure_ascii=False,indent=2));(o/'callsite.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));rows.append({'packet':name,'repo':p['repository'],'commit':p['commit'],'file':p['file'],'loop':p['loop_line'],'line':p['call_line'],'callee':s['callee'],'expression':s['expression']})
(b/'assignment_source_summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print('\n'.join(f"{r['packet']} {r['repo']} {r['file']}:{r['line']} {r['expression']}" for r in rows));(b/'scope.txt').write_text('Prospective parent assignment RV090..129 fixed order, all40. Only assigned blinded packets+syntax sidecars and pinned source; no other executor artifacts/labels. All testing authorized on isolated copies. Actual model identity unknown. Batch02 must be finalized/audit-corrected before runtime observations here.')
