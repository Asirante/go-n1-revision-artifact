import pathlib,json,hashlib,datetime
B=pathlib.Path(__file__).resolve().parent
assigned=json.loads((B.parent/'배정기록.json').read_text(encoding='utf-8-sig'))['execution_b']
files=sorted((B/'results').glob('C3-*.json'))
assert {p.stem for p in files}==set(assigned)
required=set('packet_id C3 exclusion_kind proven_bound variable_source operating_entrypoints evidence_files checked_alternative_paths assumptions C1_structural_observation limitations review_type final_reference_label'.split())
records={}
for p in json.loads((B/'source_index.json').read_text(encoding='utf-8')):
    records[(p['repository'],p['commit'],p['file'])]=p['sha256']
for s in (B/'supplemental_sources.jsonl').read_text(encoding='utf-8').splitlines():
    p=json.loads(s); k=(p['repository'],p['commit'],p['file'])
    if k in records: assert records[k]==p['sha256']
    records[k]=p['sha256']
evidence_count=0
for f in files:
    r=json.loads(f.read_text(encoding='utf-8')); assert required<=set(r)
    assert r['packet_id']==f.stem and r['C3'] in ['O','X','uncertain']
    assert r['review_type']=='source_only' and r['final_reference_label'] is None
    assert r['model_identity']=='unknown'
    assert r['proven_bound'] is None or isinstance(r['proven_bound'],int)
    p=json.loads((B.parent/'packets'/f.name).read_text(encoding='utf-8-sig'))
    for e in r['evidence_files']:
        assert e['repository']==p['repository'] and e['commit']==p['commit']
        raw=(B/e['local_copy']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==e['sha256']==records[(e['repository'],e['commit'],e['path'])]
        assert 1<=e['lines'][0]<=e['lines'][1]<=len(raw.decode('utf-8').splitlines())
        evidence_count+=1
    assert r['evidence_files'][0]['sha256']==p['source_sha256']
    if r['exclusion_kind']=='enforced_small_bound': assert r['C3']=='X' and r['proven_bound']<20
    if f.stem in ('C3-005','C3-017','C3-074'):
        assert r['target_call_bound']==1 and r['C3']=='O' and r['proven_bound'] is None
out=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifact_validation_only=True,application_or_test_execution=False,assigned_count=len(assigned),result_count=len(files),evidence_references_checked=evidence_count,exact_assigned_set=True,required_fields_present=True,pinned_source_hashes_and_line_ranges_valid=True,all_final_reference_labels_null=True,model_identity='unknown',prior_exposure_record_preserved=(B/'exposure_log.json').exists())
(B/'artifact_validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out,ensure_ascii=False))
