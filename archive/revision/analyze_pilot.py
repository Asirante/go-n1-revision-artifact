from prepare import *
import collections,tarfile
sys.dont_write_bytecode=True
pilot=HERE/'실행준비점검';spec=importlib.util.spec_from_file_location('pilot_analysis',HERE/'원자료사본/scripts/dyn_analyze.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.DYN=str(pilot/'eval/dyn')
conf=json.loads((HERE/'원자료사본/eval/dyn/tests/V028-2/unit.json').read_text(encoding='utf-8'));base=next(r for r in readcsv(HERE/'원자료사본/eval/dyn/expansion/B_structural.csv') if r['unit_id']=='V028-2')
summary=json.loads((HERE/'실행준비점검_결과.json').read_text(encoding='utf-8'));out=[]
targets=[('V028-1',108,'gorm.io/gorm.(*DB).First'),('V028-2',108,'gorm.io/gorm.(*DB).Where'),('V028-3',111,'github.com/flipped-aurora/gin-vue-admin/server/service/system.(*SysVersionService).createMenusRecursively'),('V028-5',169,'github.com/flipped-aurora/gin-vue-admin/server/service/system.(*SysVersionService).createMenusRecursively')]
for run in summary['runs']:
 folder=HERE/run['query_file'];folder=folder.parent
 meta,queries=a.read_jsonl(folder/'queries.jsonl')
 blocks=a.window_blocks(a.parse_covmap((folder/'covmap.txt').read_text(encoding='utf-8')),a.decode_raw_counters((folder/'covwin/begin.raw').read_bytes()),a.decode_raw_counters((folder/'covwin/end.raw').read_bytes()))
 for uid,line,callee in targets:
  st={**base,'unit_id':uid,'호출_위치':f'server/service/system/sys_version.go:{line}','호출_줄_범위':f'{line}-{line}','호출_대상_함수':callee}
  site=a.Site(st,conf);attributed=[q for q in queries if q.get('in_window',True) and site.attribute(q)]
  reads=[q for q in attributed if a.classify(q['sql'])=='read'];writes=[q for q in attributed if a.classify(q['sql'])=='write'];sigs={a.arg_signature(q,meta.get('record_start_unix_ns',0))[0] for q in reads}
  I,_=a.loop_body_count(blocks,conf,st['반복문_위치']);C,_=a.call_count(blocks,conf,st['호출_위치'])
  out.append({'unit_id':uid,'scenario':run['scenario'],'repeat':run['repeat'],'N':run['N'],'loop_window_count':I,'call_block_window_count':C,'attributed_reads':len(reads),'attributed_writes':len(writes),'distinct_read_arguments':len(sigs),'reference_label_changed':False})
writecsv(R/'신규_실행준비점검_관측값.csv',out)
checks=[]
with tarfile.open(pilot/'fixed_server.tar') as t:
 for m in t.getmembers():
  if m.isfile() and m.name.endswith('.go'):
   p=pilot/'eval/dyn/work'/conf['slug']/m.name
   checks.append(hashlib.sha256(t.extractfile(m).read()).hexdigest()==sha(p))
groups=[]
for scenario in ['flat','existing_children','new_children']:
 for uid,_,_ in targets:
  one=sorted([r for r in out if r['scenario']==scenario and r['unit_id']==uid and r['repeat']==1],key=lambda r:r['N']);two=sorted([r for r in out if r['scenario']==scenario and r['unit_id']==uid and r['repeat']==2],key=lambda r:r['N'])
  keys=['loop_window_count','call_block_window_count','attributed_reads','attributed_writes','distinct_read_arguments']
  groups.append({'scenario':scenario,'unit_id':uid,**{k:[r[k] for r in one] for k in keys},'two_repeats_match':all(x[k]==y[k] for x,y in zip(one,two) for k in keys)})
report={'time':stamp(),'application_runs':len(summary['runs']),'observations':len(out),'original_go_files_checked':len(checks),'all_original_go_files_unchanged':all(checks),'groups':groups,'interpretation':'New raw SQL/coverage observations. Current session knows old labels; not a blinded independent label review. Calls on unexecuted branches are unresolved for that scenario, not negatives. C3/C4 and read-modify-write adjudication remain before any revised label.'}
dump(HERE/'신규실행_관측검증.json',report);log('신규 실행 관측·분기 커버리지·운영 코드 불변 확인',{'runs':len(summary['runs']),'all_go_files_unchanged':all(checks),'go_files':len(checks),'repeat_consistency':all(g['two_repeats_match'] for g in groups)})
print(json.dumps(report,ensure_ascii=False))
