import pathlib,json,hashlib,datetime,collections,re
b=pathlib.Path(__file__).resolve().parent
rows=json.loads((b/'assigned_summary.json').read_text(encoding='utf-8'))
commands=json.loads((b/'source_commands.json').read_text(encoding='utf-8'))
known={(x.get('saved'),x.get('sha256')) for x in commands if x['exit']==0}
required='packet_id C3 exclusion_kind proven_bound variable_source operating_entrypoints evidence_files checked_alternative_paths assumptions C1_structural_observation limitations review_type final_reference_label'.split()
results=[];evidence_count=0
for r in rows:
 p=b/'results'/(r['packet_id']+'.json');d=json.loads(p.read_text(encoding='utf-8'))
 assert all(k in d for k in required),p
 assert d['packet_id']==r['packet_id'] and d['review_type']=='source_only' and d['final_reference_label'] is None and d['execution_performed'] is False
 assert d['C3'] in ['O','X','uncertain']
 for e in d['evidence_files']:
  raw=(b/e['snapshot']).read_bytes();assert hashlib.sha256(raw).hexdigest()==e['sha256']
  assert (e['snapshot'],e['sha256']) in known,(p,e)
  assert e['commit']==r['commit'] and e['repository']==r['repository']
  assert 1<=e['line_start']<=e['line_end']<=len(raw.decode().splitlines())
  assert not re.search(r'(^|/)(tests?|testdata|mocks?|eval|dyn)(/|$)|_test\.go$',e['path']),e
  evidence_count+=1
 results.append(dict(packet_id=d['packet_id'],C3=d['C3'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),path=str(p.relative_to(b)).replace('\\','/')))
assert len(results)==25
assert len(list((b/'results').glob('C3-*.json')))==25
migration=(b/'sources/C3-058/internal/migrations/migrations.go').read_text(encoding='utf-8')
literal=migration.split('var migrations = []Migration{',1)[1].split('\n}',1)[0]
assert literal.count('NewMigration(')==36
report=dict(review_type='source_only',created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),assigned_count=25,result_count=25,C3_counts=dict(collections.Counter(x['C3'] for x in results)),evidence_reference_count=evidence_count,all_pinned_source_hashes_match_saved_git_show_commands=True,all_evidence_line_ranges_valid=True,application_execution_performed=False,source_modified=False,final_reference_labels_assigned=False,results=results)
(b/'validation_manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False))
