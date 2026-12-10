import pathlib,json,hashlib,datetime
out=pathlib.Path(__file__).resolve().parent;p=out/'blinding_log.json';v=json.loads(p.read_text());v['prohibited_exposure']='See exposure_log.json: incidental other NEW fixture input only, no old labels/results; influence on018/028 indeterminate';p.write_text(json.dumps(v,indent=2))
for d in sorted(out.glob('RV-*')):
 p=d/'result.json'
 if not p.exists():continue
 r=json.loads(p.read_text());r['evidence_files']=[str(f.relative_to(out)) for f in d.rglob('*') if f.is_file() and f.suffix!='.test' and f.name!='result.json'];r['source_integrity_manifest']='production_source_integrity.json';r['instrumentation_inventory']='added_instrumentation.json';p.write_text(json.dumps(r,ensure_ascii=False,indent=2))
(out/'ready_for_review.json').write_text(json.dumps({'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'packets':[f'RV-{i:03}' for i in range(13,31)],'result_sha256':{f'RV-{i:03}':hashlib.sha256((out/f'RV-{i:03}'/'result.json').read_bytes()).hexdigest() for i in range(13,31)},'primary_cycle_not_final_study_labels':True},indent=2))
