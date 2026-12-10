import pathlib,json,datetime
b=pathlib.Path(__file__).resolve().parent
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
incidental=[]
for pid in ['C3-022','C3-055']:
 for p in sorted((b/pid).glob('search_*.json')):
  d=json.loads(p.read_text(encoding='utf-8'))
  lines=[x for x in d['output'].splitlines() if 'mocks/' in x or '/mock/' in x]
  if lines:incidental.append(dict(search_log=str(p.relative_to(b)).replace('\\','/'),incidental_lines=lines))
exposure=dict(recorded_at=now,phase='C3 source-only supplement',incidents=[dict(kind='incidental_mock_declaration_search_hits',details=incidental,scope='Production-oriented git grep initially excluded tests/eval paths but omitted mocks. Output included generated mock function declarations only; no test assertions, outcomes, old study labels or analysis were read.',action='Discarded as source/bound evidence; added root and nested mocks/mock path exclusions. Final result search_evidence omits affected logs; no mock source is cited in evidence_files.',influence='No bound or operating producer inference uses those declarations.'),dict(kind='shell_regex_transport_failure',scope='Earlier direct regex arguments passed through PowerShell/WSL were split as shell pipelines. No mutation was attempted.',action='Discarded partial/unpinned findings; subsequent queries run Python subprocess arrays with regex literals inside scripts and an explicit packet commit. Source snapshots were obtained by pinned git show only.')],old_labels_exposed=False,original_study_results_exposed=False)
(b/'source_exposure_log.json').write_text(json.dumps(exposure,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
corrections=dict(recorded_at=now,review_type='source_only',no_execution_or_retry=True,changes=[
dict(packets=['C3-001'],change='Changed O to uncertain: confirmed external producer interface/registration consumer but no concrete operating UserConfigFields implementation in pinned repository.'),
dict(packets=['C3-028','C3-067'],change='Changed X/selected-call bound1 to C3 O/proven_bound null. Preserved target_call_bound1 separately; variable iterable is not bounded by the immediate exit.'),
dict(packets=['C3-058'],change='Retained X using a newly verified closed literal36 migration list; proven_bound36 is the raw-list bound. target_call_bound1 records the error exit separately.'),
dict(packets=['C3-022'],change='Corrected producer linkage from unused direct repository.GetByUserAndKeyAndType to user-specific cache/getFiltered, populated by GetByUser and maintained under alias.UserID. Bound1 remains scoped to visible operational paths.'),
dict(packets=['C3-031','C3-043','C3-049','C3-070'],change='Corrected enclosing function name to addRecoverPermission and cited the v1.2.0 migration registration.'),
dict(packets=['C3-025'],change='Citation endpoints beyond short source-file ends were clamped to actual line count. Validation checks every final source range.')],provenance='Corrections document actual editing during this review. No historical artifact is represented as an original preserved pre-correction result.')
(b/'review_corrections.json').write_text(json.dumps(corrections,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Recorded exposure and source-only corrections; incidental log count:',len(incidental))
