import json,pathlib
out=pathlib.Path(__file__).resolve().parent
sources={r['packet_id']:r for r in json.loads((out/'source_extracts.json').read_text())}
spec={
 'C3-003':('X','closed_local_literal_list',4,'Per-entry source is a function-local four-element array of watch-time strategies; user/feed/entry inputs select branch but cannot enlarge it.',['updateEntryReadingTime internal/reader/processor/reading_time.go:61'],['All four literal array entries73-76 checked; no append, alias mutation or external parameter supplies the array.','Both entryIsNew branches inspected. Unconditional break99 after the first matching shouldFetch means designated fetch83 runs at most once; loop upper bound remains4, separate from call bound1.'],'Target is one of four external watch-time fetch functions. No new execution or complete C1 callgraph claim.'),
 'C3-039':('X','enforced_numeric_loop_bound',3,'maxRetries is assigned local constant3 at101 and never changed; callback or DB state affects early return/retry only.',['SQLiteDatabase.withTxRetry internal/database/sqlite.go:100'],['Success106 and non-lock error116 exit earlier; locked error continues within i<3.','Caller-supplied fn cannot access/reassign local maxRetries; any callback-internal loops are outside designated loop scope.'],'withTx executes supplied callback in a transaction; C1 depends on that callback and is not declared pure.'),
 'C3-045':('X','closed_local_branch_lists',2,'Local actions is assigned only literals of length2 for question/answer or1 for comment; unsupported object type leaves zero.',['VoteService.getActivities internal/service/content/vote_service.go:264'],['All ObjectType and VoteUp switch branches269-284 inspected.','actions is not appended or externally mutated before/within target loop; successful config reads append to a different activities slice.'],'GetConfigByKey may consult cache/repository. No execution in this supplement.'),
}
spec.update(json.loads((out/'extra_specs.json').read_text()))
traces=json.loads((out/'path_traces.json').read_text())
(out/'results').mkdir(exist_ok=True)
for pid,(c3,kind,bound,source,entries,alts,c1) in spec.items():
 s=sources[pid]
 r={'packet_id':pid,'C3':c3,'exclusion_kind':kind,'proven_bound':bound,'variable_source':source,'operating_entrypoints':entries,'evidence_files':[{'repository':s['repository'],'commit':s['commit'],'path':s['file'],'loop_line':s['loop_line'],'call_line':s['call_line'],'sha256':s['sha256'],'packet_hash_match':s['hash_match']}],'checked_alternative_paths':alts,'assumptions':['Scope is this designated loop in the pinned commit; repeated invocations or nested callback work do not change its per-invocation bound.'],'C1_structural_observation':c1,'limitations':['Source-only; no runtime test and no final reference label.','Not an added execution sample or AI-error-rate denominator.'],'review_type':'source_only','final_reference_label':None}
 r['supporting_path_evidence']=[{'repository':t['repository'],'commit':t['commit'],'path':t['file'],'sha256':t['sha256'],'matching_lines':[h['line'] for h in t['hits']]} for t in traces if t['repository']==s['repository']]
 r['supporting_path_artifact']='quality_review/path_traces.json'
 if c3=='uncertain':r['assumptions']=['Do not substitute a missing call-path/domain proof with a small-bound assertion.']
 (out/'results'/f'{pid}.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print('source-only results',len(spec))
