import pathlib,json,hashlib,datetime
B=pathlib.Path(__file__).resolve().parent
for i in (76,86):
 d=B/f'RV-{i:03}';p=json.loads((d/'packet.json').read_text(encoding='utf-8'));r=json.loads((B/'RV-054/result.json').read_text(encoding='utf-8'));reason='Parent explicitly holds this packet unverified/control-overlap with interrupted RV054 manager/DBFS harness. No alternative route, retry, transfer or runtime test performed. Original-package compile preflight is not a runtime failure or behavior observation.'
 r.update(packet_id=d.name,limitations=[reason],evidence_files=[d.name+'/'+x for x in ('plan.json','packet.json','callsite.json','target_source.go','preflight_command.json') if (d/x).exists()],command_log={'preflight':d.name+'/preflight_command.json','build':None,'runs':[]},source_hashes={'target_sha256':hashlib.sha256((d/'target_source.go').read_bytes()).hexdigest(),'expected':p['full_source_sha256']})
 r['source_hashes']['matches']=r['source_hashes']['target_sha256']==r['source_hashes']['expected'];r['C1']['basis']=reason;r['C4']['basis']=reason
 (d/'result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
bl=json.loads((B/'blinding_log.json').read_text());bl['additional_limited_metadata_exposure']='Read-only WSL resource ps displayed other executor build command paths/package names, not outputs, results, fixtures or old labels. No other executor files were opened.'
(B/'blinding_log.json').write_text(json.dumps(bl,indent=2))
(B/'transient_tool_interruption.json').write_text(json.dumps({'saved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'message':'aborted before dispatch','operation':'Read-only own Gotify source Get-Content/rg. A follow-up collaboration message also aborted.','root_clarification':'No new security/approval rejection notice; exact benign read authorized for one unchanged retry.','retry':'Same unchanged read dispatched normally and returned source; shell exit1 for absent copied docs directory, not security rejection.','held_packets':[54,76,86],'new_test_launches_during_uncertainty':0},indent=2))
print('control/exposure records saved')
