from pathlib import Path
import json,hashlib,re,datetime
O=Path(__file__).resolve().parent;H=O.parent.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
packet=json.loads((H/'가림패킷/RV-022.json').read_text(encoding='utf-8'))
assert packet['call_line']==71
src=O/'copy'/packet['file'];assert sha(src)==packet['full_source_sha256']
manifest=json.loads((O/'pinned_source_manifest.json').read_text())
assert all(sha(O/'copy'/f)==v for f,v in manifest['files'].items())
runs=[]
for r in json.loads((O/'attempt1/runs.json').read_text()):
    assert r['exit']==0
    cover=O/'attempt1'/r['coverage'];log=O/'attempt1'/r['log'];lines=cover.read_text().splitlines()
    def blocks(suffix,line):
        out=[]
        for raw in lines:
            m=re.match(r'(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$',raw)
            if m and m[1].endswith(suffix) and int(m[2])<=line<=int(m[3]):out.append((raw,int(m[4])))
        assert len(out)==1 and out[0][1]==r['N'], (suffix,line,out)
        return out[0][0]
    exact=blocks(packet['file'],71);constructor=blocks('dbfs/options.go',128);apply=blocks('dbfs/options.go',129)
    log_text=log.read_text(encoding='utf-8')
    assert f"OBS N={r['N']} links={r['N']} original_GetDirectLink=true" in log_text
    runs.append({'N':r['N'],'repetition':r['rep'],'pass':True,'callsite_count':r['N'],
                 'callsite_coverage':exact,'constructor_coverage':constructor,'closure_apply_coverage':apply,
                 'caller_SQL_log_events':log_text.count('SQL ['),
                 'target_read_queries':0,'target_read_queries_basis':'closed source contains no database or other function call; constructor and application reached in original caller',
                 'evidence':[{'file_relative_to_H':p.relative_to(H).as_posix(),'sha256':sha(p)} for p in [log,cover]]})
dump(O/'plan_line_correction.json',{'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'original_plan_sha256':sha(O/'plan.json'),'original_plan_line':74,'correct_packet_line':71,
    'reason':'Plan named the correct dbfs.WithRequiredCapabilities call, but typed line74 (adjacent error branch). Frozen packet and unchanged source locate it at71. Execution harness called the named original method; no test, source, input or acceptance rule changed after runs.',
    'source_sha256':sha(src),'plan_preserved':True})
result={'packet_id':'RV-022','status':'execution_complete','proposed_label':'음성','blinded':False,
        'human_expert_review':False,'strict_protocol_success':True,'new_application_executions':6,
        'execution_type':'actual_original_caller_plus_closed_source_attribution','runs':runs,
        'proposed_label_basis':'C1 false for the evaluated option constructor: WithRequiredCapabilities constructs a closure assigning a slice field and calls no DB. Original GetDirectLink call71 and closure application both execute N times in each successful real SQLite run.',
        'source_evidence':[{'path':p.relative_to(O/'copy').as_posix(),'commit':packet['commit'],'sha256':sha(p),'local_file':p.relative_to(O).as_posix()} for p in [src,O/'copy/pkg/filemanager/fs/dbfs/options.go']],
        'production_source_integrity':{'pinned_files':len(manifest['files']),'changed':[]},
        'plan_sha256':sha(O/'plan.json'),'harness_sha256':sha(O/'executed_harness.go'),
        'limitations':['Past results were read; this is not blinded or human expert validation.',
                      'Neighboring filesystem reads and DirectLink writes in GetDirectLink are not SQL from the option constructor.',
                      'The supported RedirectedSource fixture proves the original option call, not every storage provider.',
                      'Plan line typo74 corrected in a separate preserved erratum to frozen call71; no post-run test changes.'],
        'final_reference_label':None}
dump(O/'RV-022.json',result)
for ident,reason in [('RV-035','The designated URI.String is in a storage-policy driver error branch. A normal local provider successful path cannot prove that branch. No invented invalid provider or direct-helper repetition was substituted for original-call evidence.'),('RV-050','The documented local provider does not close the full configuration/provider scope. Prior source and executed slave path remain supplementary; no new representative multi-provider evidence was obtained.')]:
    dump(O/(ident+'.json'),{'packet_id':ident,'status':'unresolved','proposed_label':'미확정','reason':reason,'new_application_executions':0,'blinded':False,'final_reference_label':None})
print(json.dumps({'RV-022_runs':len(runs),'all_pinned_files_unchanged':True,'label_proposed':'NEG','awaiting_quality_review':True}))
