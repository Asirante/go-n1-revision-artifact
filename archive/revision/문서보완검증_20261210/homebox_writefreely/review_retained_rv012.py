"""Review saved RV012 artifacts only. No app/build/download/test/process restart."""
from pathlib import Path
import datetime,difflib,hashlib,json,subprocess
B=Path(__file__).resolve().parent;N=B.parent;H=N.parent
Q=N/'quality_review';Q.mkdir(exist_ok=True)
P=B/'copies/writefreely__writefreely';R=B/'RV-012';A=R/'attempt1'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert not (R/'result.json').exists(),'Do not overwrite existing result'
packet=read(R/'packet.json');plan=read(R/'plan.json')
assert packet['packet_id']=='RV-012' and packet['commit']==plan['commit']
assert sha(P/'posts.go')==packet['full_source_sha256']==plan['target_sha256']
manifest=next(r for r in read(B/'source_copy_manifest.json') if r['repo']=='writefreely__writefreely')
assert manifest['commit']==packet['commit']
source_diffs=[r['path'] for r in manifest['files'] if sha(P/r['path'])!=r['sha256']]
assert not source_diffs
source_evidence=[]
repo='/home/researcher/projects/go-n1/repos/writefreely__writefreely'
for rel in ['posts.go','collections.go','database.go','config/config.go','sqlite.sql','migrations/v3.go','migrations/v10.go','go.mod','go.sum']:
 original=subprocess.check_output(['git','-C',repo,'show',packet['commit']+':'+rel])
 assert original==(P/rel).read_bytes(),'Pinned source mismatch '+rel
 source_evidence.append({'file':rel,'sha256':sha(P/rel),'matches_git_show_fixed_commit':True})
build=read(B/'writefreely_build/attempt1/build.command.json');assert build['exit_code']==0
assert read(B/'writefreely_build/attempt1/module_integrity.json')['unchanged'] is True
binary=B/'writefreely_build/attempt1/harness.test'
binary_hash=sha(binary);execution_hash=read(A/'binary_hash.json')
assert binary_hash==execution_hash['sha256']==read(B/'writefreely_build/attempt1/binary_hash.json')['sha256']
assert sha(A/'executed_harness.go')==sha(P/'document_test.go')==execution_hash['harness_sha256']
dep=read(R/'dependency/stdout.json');sums=(P/'go.sum').read_text()
assert dep['Version']=='v1.14.28' and dep['Path']=='github.com/mattn/go-sqlite3'
assert f"{dep['Path']} {dep['Version']} {dep['Sum']}" in sums
assert f"{dep['Path']} {dep['Version']}/go.mod {dep['GoModSum']}" in sums
assert (A/'executed_harness.go').read_text(encoding='utf-8-sig').count('addPost(app,w,r)')==1
prior=H/'독립검증/batch01/executor_b/copies/writefreely__writefreely/blind_rv012_test.go'
prov=read(B/'harness_provenance.json');assert sha(prior)==prov['writefreely_base_sha256']
delta=list(difflib.unified_diff(prior.read_text(encoding='utf-8-sig').splitlines(),(A/'executed_harness.go').read_text(encoding='utf-8-sig').splitlines(),fromfile='prior_harness',tofile='executed_harness',lineterm=''))
(R/'retained_harness_difference.txt').write_text('\n'.join(delta)+'\n',encoding='utf-8')
runs=[]
cutoff=datetime.datetime.fromisoformat('2026-12-10T13:18:44.424365+00:00')
for n in [1,5,20]:
 for rep in [1,2]:
  stem=f'sqlite_n{n}_r{rep}';cmd=A/(stem+'.command.json');log=A/(stem+'.log');cov=A/(stem+'.cover')
  meta=read(cmd);assert meta['exit_code']==0 and int(meta['DOC_N'])==n and meta['replicate']==rep
  assert datetime.datetime.fromisoformat(meta['started_utc'])>=datetime.datetime.fromisoformat(build['ended_utc'])
  assert datetime.datetime.fromisoformat(meta['ended_utc'])<cutoff
  raw=log.read_text(encoding='utf-8');lines=raw.splitlines();events=[json.loads(x) for x in lines if x.startswith('{')]
  summary=next(e for e in events if e.get('event')=='summary')
  target=[e for e in events if e.get('event')=='sql' and e.get('target')]
  assert len(target)==summary['target_read_queries']==summary['distinct_target_read_args']==n
  for e in target:
   assert e['sql']=='SELECT value FROM collectionattributes WHERE collection_id = ? AND attribute = ?'
   assert e['error']=='<nil>' and e['args'][1]['Value']=='email_subs'
   assert all(s in e['stack'] for s in ['posts.go:1017','(*Collection).EmailSubsEnabled','(*datastore).CollectionHasAttribute'])
  ids=sorted(e['args'][0]['Value'] for e in target);assert ids==list(range(1,n+1))
  writes=[e for e in events if e.get('event')=='sql' and not e['sql'].lstrip().upper().startswith('SELECT')]
  assert len(writes)==n and all(e['sql'].startswith('UPDATE posts SET owner_id') and not e['target'] and '(*datastore).AttemptClaim' in e['stack'] and e['error']=='<nil>' for e in writes)
  response=json.loads(next(x[len('RESPONSE 200 '):] for x in lines if x.startswith('RESPONSE 200 ')))
  coverage=[line for line in cov.read_text().splitlines() if '/posts.go:1017.' in line]
  assert coverage and any(int(line.rsplit(' ',1)[1])==n for line in coverage)
  assert 'PASS' in lines
  runs.append({'N':n,'repetition':rep,'exit_code':0,'target_read_queries':n,'distinct_target_read_args':n,'actual_collection_ids':ids,'attribute':'email_subs',
   'upstream_claim_writes':len(writes),'target_writes':0,'callsite_coverage':coverage,'response_http_status':200,
   'started_utc':meta['started_utc'],'ended_utc':meta['ended_utc'],
   'evidence':[{'path':str(p.relative_to(N)),'sha256':sha(p)} for p in [cmd,log,cov]]})
review={'packet_id':'RV-012','review_kind':'read_only_review_of_previously_completed_execution','reviewer':'statistics_audit AI; different agent from executor; not human expert validation',
 'new_application_executions_during_review':0,'new_builds_downloads_or_restarts':0,'safety_stop_preserved':True,
 'all_six_completed_before_handover':True,'source_manifest_checked_files':len(manifest['files']),'source_manifest_differences':source_diffs,'pinned_git_source_checks':source_evidence,
 'binary_sha256':binary_hash,'harness_sha256':execution_hash['harness_sha256'],'dependency_fixed_version':'github.com/mattn/go-sqlite3 v1.14.28',
 'dependency_checksums_match_pinned_go_sum':True,'dependency_sumdb_note':'Review checked saved dependency/go.sum artifacts only; no network request or new download.',
 'harness_difference_file':str((R/'retained_harness_difference.txt').relative_to(N)),
 'fixture_scope':'Authenticated original addPost handler on in-memory SQLite with valid owned collection/post claims. Application production source not modified. Email config gate true, collection email_subs attribute absent/false prevents scheduling; federation false.',
 'schema_scope':'sqlite.sql plus users.status and collections.post_signature columns matching pinned migrations v3/v10; not a full migration-run validation.',
 'writes_scope':'Fixture writes and ClaimPosts updates are confined to in-memory SQLite. All N measured writes are upstream posts ownership/collection claims, before target loop. Target is N SELECTs of collectionattributes, not post read-modify-write; target writes 0. No send/job/federation execution established or claimed.',
 'C1':'actual SELECT from CollectionHasAttribute under exact EmailSubsEnabled caller stack',
 'C2':'callsite posts.go:1017 coverage N in all six processes',
 'C3':'one lookup per collection; distinct real collection IDs1..N and fixed email_subs key; q=d=N in both repetitions',
 'C4':'separate collectionattributes read, not same-row posts update confirmation; no pagination/streaming semantics at this call',
 'limitations':['Prior outcomes viewed; AI review is not blinded or human expert validation.','Fresh processes evidenced by separate saved subprocess commands and timestamps; PID was not logged.','Email-enabled predicate and absent subscription flag were exercised; actual sending, scheduling and federation were not exercised.','Approval applies to already saved evidence only; no restart/resumption of auto-classification-stopped application work.'],
 'runs':runs,'accepted':True,'recommended_label':'양성'}
review_path=Q/'RV-012_읽기전용검토.json';dump(review_path,review)
result={'packet_id':'RV-012','status':'execution_complete','proposed_label':'양성','final_reference_label':None,'blinded':False,'human_expert_review':False,'prior_results_seen':True,
 'execution_origin':'homebox_writefreely executor completed saved six runs before automatic-classification handover; this agent performed read-only artifact review',
 'new_application_executions_during_result_review':0,'completed_current_round_measurement_processes':6,'current_round_experiment_units':1,
 'commit':packet['commit'],'target_file':'posts.go','target_line':1017,'target_source_sha256':packet['full_source_sha256'],'strict_protocol_success':True,
 'proposed_label_basis':'Original EmailSubsEnabled lookup executes actual collectionattributes SELECT once for each distinct collection; q=d=I=N at N1/5/20 twice. Upstream ClaimPosts UPDATE is separate relation and not attributed to the designated read.',
 'execution_scope_exception':None,'runs':runs,'limitations':review['limitations']+[review['schema_scope']],
 'quality_review_file':str(review_path.relative_to(N)),'quality_review_sha256':sha(review_path),'production_source_preserved':True,
 'harness_sha256':execution_hash['harness_sha256'],'binary_sha256':binary_hash,'plan_sha256':sha(R/'plan.json')}
dump(R/'result.json',result)
approval={'review_scope':'Only already-saved RV012 evidence; no further app execution authorized or performed by this review.',
 'entries':[{'packet_id':'RV-012','accepted':True,'recommended_label':'양성','result_file':str((R/'result.json').relative_to(N)),
             'result_sha256':sha(R/'result.json'),'quality_review_file':str(review_path.relative_to(N)),'quality_review_sha256':sha(review_path),
             'reason':'Six saved normal isolated original-handler executions, exact caller coverage and real distinct target SQL args verified; pinned production source/module hashes unchanged. AI artifact review after safety stop, not a new experiment.'}]}
dump(Q/'RV-012_승인.json',approval)
print(json.dumps(approval,ensure_ascii=False))
