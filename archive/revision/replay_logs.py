"""Re-analyse stored observations; NEVER execute/overwrite original experiments."""
from prepare import *
import os,traceback,collections
sys.dont_write_bytecode=True
assert ROOT.is_dir()
work=HERE/'실행로그_재채점';work.mkdir(exist_ok=True)
dyn=work/'eval/dyn';dyn.mkdir(parents=True,exist_ok=True)
shutil.copy2(ROOT/'repos.lock',work/'repos.lock')
spec=importlib.util.spec_from_file_location('dynamic_analysis',ROOT/'scripts/dyn_analyze.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
mod.ROOT=str(work);mod.DYN=str(dyn)
records=[];source_hashes={};copybytes=0
for batch,struct in [('r1','structural.csv'),('r2','structural.csv'),('A-r1','expansion/A_structural.csv'),('A-r2','expansion/A_structural.csv'),('B-r1','expansion/B_structural.csv'),('B-r2','expansion/B_structural.csv')]:
 original_st=ROOT/'eval/dyn'/struct;stfile=dyn/struct;stfile.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original_st,stfile);mod.STRUCTURAL=str(stfile)
 st={r['unit_id']:r for r in readcsv(stfile)}
 for old in sorted((ROOT/'eval/dyn/runs'/batch).glob('*/analysis.json')):
  uid=old.parent.name;target=dyn/'runs'/batch/uid;target.mkdir(parents=True,exist_ok=True)
  for p in old.parent.rglob('*'):
   if p.is_file() and p.suffix not in ['.test','.exe'] and p.stat().st_size<25_000_000:
    q=target/p.relative_to(old.parent);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);source_hashes[str(p.relative_to(ROOT))]=sha(p);copybytes+=p.stat().st_size
  conf_src=ROOT/'eval/dyn/tests'/uid/'unit.json';conf_dst=dyn/'tests'/uid/'unit.json';conf_dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(conf_src,conf_dst)
  conf=json.loads(conf_src.read_text());rel=st[uid]['반복문_위치'].rsplit(':',1)[0]
  src=ROOT/'eval/dyn/work'/conf['slug']/rel;dst=dyn/'work'/conf['slug']/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
  original=json.loads(old.read_text());row={'run':batch,'unit_id':uid,'source':str(old.relative_to(ROOT)),'old_dynamic':original.get('동적_결과',''),'old_final':original.get('최종_정답','')}
  try:
   new,lines=mod.analyze_unit(uid,batch);dump(target/'analysis_replayed.json',new);(target/'replay_report.txt').write_text('\n'.join(lines),encoding='utf-8')
   diff={k:{'old':original.get(k),'new':new.get(k)} for k in set(original)|set(new) if original.get(k)!=new.get(k)}
   row.update(new_dynamic=new.get('동적_결과',''),new_final=new.get('최종_정답',''),exact_match=not diff,diff=json.dumps(diff,ensure_ascii=False),error='')
  except Exception as e:row.update(new_dynamic='',new_final='',exact_match=False,diff='',error=str(e));(target/'replay_error.txt').write_text(traceback.format_exc(),encoding='utf-8')
  records.append(row)
writecsv(HERE/'실행로그_재채점.csv',records)
unchanged=all(sha(ROOT/p)==v for p,v in source_hashes.items())
dump(HERE/'실행로그_원본해시.json',source_hashes)
summary={'time':stamp(),'operation':'saved-log reanalysis; not a new application run or independent label validation','runs':len(records),'unique_units':len({r['unit_id'] for r in records}),'exact_matches':sum(r['exact_match'] for r in records),'changed_classifications':[r for r in records if not r['error'] and (r['old_dynamic']!=r['new_dynamic'] or r['old_final']!=r['new_final'])],'errors':[r for r in records if r['error']],'original_files_unchanged':unchanged,'original_files':len(source_hashes),'copied_bytes':copybytes}
dump(HERE/'실행로그_재채점결과.json',summary);log('기존 실제 실행 로그 재채점',summary);print(json.dumps(summary,ensure_ascii=False))
