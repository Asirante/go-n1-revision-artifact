import pathlib,json,hashlib,datetime,collections
b=pathlib.Path(__file__).resolve().parent;integrity=json.loads((b/'source_integrity.json').read_text());assert all(not r['original_production_changes'] for r in integrity['records'])
rows=[]
for i in range(90,130):
 o=b/f'RV-{i:03d}';r=json.loads((o/'result.json').read_text());hashes={}
 for f in sorted(o.iterdir()):
  if f.is_file():hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
 rows.append({'packet_id':o.name,'status':r['status'],'execution_type':r['execution_type'],'artifact_sha256':hashes})
global_files=['source_integrity.json','argument_metadata_correction.json','source_search_incidental_exposure.json','bbs_binary_initialization_disassembly.json']
(b/'batch03_freeze.json').write_text(json.dumps({'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'assigned_frozen_packets':'RV-090 through RV-129 inclusive, no substitutions','counts':dict(collections.Counter(x['status'] for x in rows)),'packets':rows,'global_artifact_sha256':{n:hashlib.sha256((b/n).read_bytes()).hexdigest() for n in global_files},'human_expert_review':False,'final_study_labels':False,'model_identity':'unknown','remaining_execution_work':False,'note':'All allowed executions ended; one-repair limit retained. Control-held auxiliary artifacts not used as validation. Separate C3 source-only supplement follows and does not alter these execution observations.'},ensure_ascii=False,indent=2))
print('frozen',len(rows),'packets')
