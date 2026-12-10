"""Read research originals; write revision evidence only under this workspace."""
from pathlib import Path
import csv,json,hashlib,subprocess,shutil,sys,platform,importlib.util,io,contextlib,zipfile,re
from datetime import datetime,timezone,timedelta
HERE=Path(__file__).resolve().parent
B=HERE.parent.parent;R=B/'심사의견_20261210';PROJECT=B.parent.parent
SUP=B.parent/'투고준비_20261101/04_재현자료_보관용/보충자료'
ROOT=Path('/home/researcher/projects/go-n1')
def stamp():return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readcsv(p,sep=','):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=sep))
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def writecsv(p,rs):
 if not rs:return
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def run(args,cwd=None):
 try:
  p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace');return {'argv':list(map(str,args)),'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 except OSError as e:return {'argv':list(map(str,args)),'exit':127,'stdout':'','stderr':str(e)}
def log(action,result):
 with (HERE/'실행기록.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'time':stamp(),'action':action,**result},ensure_ascii=False)+'\n')
def snapshot_wsl():
 assert ROOT.is_dir()
 dest=HERE/'원자료사본';manifest=[]
 files=[ROOT/'repos.lock',ROOT/'BUILD_REPORT.md',ROOT/'README.md']
 for folder in ['docs','scripts','analyzer','eval/compare/wrap','eval/compare/mapped','eval/compare/fixture','eval/test','feasibility/verify','eval/dyn/tests','eval/dyn/methodcheck','eval/dyn/frame_check']:
  files += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '.git' not in p.parts and p.suffix.lower() in ['.md','.txt','.json','.csv','.tsv','.py','.sh','.go','.mod','.sum','.lock']]
 for folder in ['eval/compare','eval/compare/out','eval/dyn','eval/dyn/expansion']:
  files += [p for p in (ROOT/folder).glob('*') if p.is_file() and p.suffix.lower() in ['.md','.txt','.json','.csv','.tsv','.py','.sh','.lock']]
 # Raw AI responses have sometimes used no conventional suffix; preserve bounded files.
 files += [p for p in (ROOT/'feasibility/verify/verdicts_test').rglob('*') if p.is_file() and p.stat().st_size<10_000_000]
 for p in sorted(set(files)):
  target=dest/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
  if not target.exists() or sha(target)!=sha(p):shutil.copy2(p,target)
  manifest.append({'source':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p),'copy_matches':sha(p)==sha(target)})
 dump(HERE/'원자료_파일목록.json',manifest)
 go=shutil.which('go') or next((str(p) for p in [Path('/usr/local/go/bin/go'),Path('/home/researcher/go/bin/go')] if p.exists()),'go')
 versions={'collected_at':stamp(),'project_head':run(['git','rev-parse','HEAD'],ROOT),'project_status':run(['git','status','--short'],ROOT),'tags':run(['git','show-ref','--tags'],ROOT),'go':run([go,'version'],ROOT),'python':sys.version}
 repos=[]
 for r in readcsv(ROOT/'repos.lock','\t'):
  d=ROOT/'repos'/r['name'].replace('/','__');head=run(['git','rev-parse','HEAD'],d);changes=run(['git','status','--porcelain','--untracked-files=no'],d)
  repos.append({'repo':r['name'],'locked_commit':r['commit'],'actual_head':head['stdout'].strip(),'commit_matches':head['stdout'].strip()==r['commit'],'tracked_changes':changes['stdout'].strip(),'module_dir':r['module_dir'],'build_tags':r['build_tags']})
 versions['repositories']=repos
 tools=[]
 for r in readcsv(ROOT/'eval/compare/tools.lock','\t'):
  p=ROOT/'.tools/compare'/r['binary'];tools.append({**r,'binary_exists':p.is_file(),'actual_sha256':sha(p) if p.is_file() else '', 'hash_matches':p.is_file() and sha(p)==r['binary_sha256']})
 versions['tools']=tools;dump(HERE/'버전_커밋_확인.json',versions)
 # Source files from pinned commits, not mutable dynamic work copies.
 truth=readcsv(SUP/'data/final_truth.csv');locks={r['name'].lower():r for r in readcsv(ROOT/'repos.lock','\t')};source_index=[]
 for repo,file in sorted({(r['repo'],r['file']) for r in truth}):
  lock=locks[repo.lower()];d=ROOT/'repos'/lock['name'].replace('/','__');res=run(['git','show',lock['commit']+':'+file],d)
  target=HERE/'고정코드'/lock['name'].replace('/','__')/file
  if res['exit']==0:target.parent.mkdir(parents=True,exist_ok=True);target.write_text(res['stdout'],encoding='utf-8')
  source_index.append({'repo':repo,'file':file,'commit':lock['commit'],'read_ok':res['exit']==0,'snapshot':str(target.relative_to(HERE)),'sha256':sha(target) if target.is_file() else '', 'error':res['stderr']})
 dump(HERE/'고정코드_목록.json',source_index)
 # Retain exact comparison outputs referred to by status rows.
 status=readcsv(ROOT/'eval/compare/out/status.tsv','\t');outfiles=[]
 for folder in ['n1detect','goone','goperf','qcontroller']:
  for p in (ROOT/'eval/compare/out'/folder).rglob('*'):
   if p.is_file() and p.stat().st_size<15_000_000:
    q=dest/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    outfiles.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size})
 dump(HERE/'비교출력_파일목록.json',outfiles)
 log('WSL 원자료 보존·고정 커밋 코드 확보',{'copied_files':len(manifest),'source_files':len(source_index),'code_missing':sum(not x['read_ok'] for x in source_index),'repositories_matching':sum(r['commit_matches'] for r in repos),'comparison_outputs':len(outfiles)})
 print(json.dumps({'files':len(manifest),'source_files':len(source_index),'commits_matching':sum(r['commit_matches'] for r in repos),'tools_matching':sum(r['hash_matches'] for r in tools),'output_files':len(outfiles)},ensure_ascii=False))
def baseline():
 target=HERE/'기준통계_재현';target.mkdir(exist_ok=True)
 for p in SUP.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts:
   q=target/p.relative_to(SUP);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 oldmanifest=json.loads((SUP/'manifest_sha256.json').read_text(encoding='utf-8-sig'))
 result=run([sys.executable,str(target/'analysis/recompute_statistics.py')]);(target/'실행로그.txt').write_text(result['stdout']+'\nSTDERR\n'+result['stderr'],encoding='utf-8')
 assert result['exit']==0,result['stderr']
 compare=[]
 for name in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']:
  a=readcsv(SUP/name);b=readcsv(target/name);assert len(a)==len(b)
  diffs=[]
  for i,(x,y) in enumerate(zip(a,b)):
   for k in x:
    if x[k]==y[k]:continue
    try:equal=abs(float(x[k])-float(y[k]))<=1e-12
    except ValueError:equal=False
    if not equal:diffs.append({'row':i+1,'column':k,'before':x[k],'after':y[k]})
  compare.append({'file':name,'rows':len(a),'byte_identical':sha(SUP/name)==sha(target/name),'differences':diffs})
 report={'time':stamp(),'comparison':compare,'all_values_match':all(not c['differences'] for c in compare),'original_data_unchanged':all(sha(p)==sha(target/'data'/p.name) for p in (SUP/'data').iterdir() if p.is_file()),'python':sys.version,'platform':platform.platform(),'label_accuracy_validated':False}
 dump(HERE/'기준통계_재현결과.json',report);log('기존 통계 재계산',report);print(json.dumps(report,ensure_ascii=False))
def manuscripts():
 paths=[PROJECT/'MSDIQ_20261027.hwp',PROJECT/'Mask_Static Detection of Interprocedural N+1 Queries in Go Web Applications.hwp']+list((B.parent/'투고준비_20261101/01_제출원고').glob('*'))
 records=[];dest=HERE/'원고기준_보관';dest.mkdir(exist_ok=True)
 for p in paths:
  if p.is_file():
   q=dest/p.name;shutil.copy2(p,q);records.append({'path':str(p.relative_to(PROJECT)),'copy':str(q.relative_to(B)),'sha256':sha(p),'bytes':p.stat().st_size,'actual_uploaded_file_confirmed':False})
 dump(HERE/'원고기준_파일목록.json',records)
 # The existing parser is reused without running its script entry point.
 spec=importlib.util.spec_from_file_location('hwp_parser',PROJECT/'.review_tmp/compare_hwp.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);mod.OUT=dest
 for p in paths:
  if p.suffix.lower()=='.hwp' and p.is_file():mod.extract(p.stem,p)
 for p in paths:
  if p.suffix.lower()=='.hwpx':
   import xml.etree.ElementTree as ET
   with zipfile.ZipFile(p) as z:
    paras=[]
    for n in sorted(z.namelist()):
     if re.fullmatch(r'Contents/section\d+\.xml',n):
      rt=ET.fromstring(z.read(n));paras += [''.join(el.itertext()) for el in rt.iter() if el.tag.endswith('}t')]
   (dest/(p.stem+'.txt')).write_text('\n'.join(paras),encoding='utf-8')
 log('로컬 원고 후보 보존·본문 추출',{'files':len(records),'submission_identity':'미확정; 로컬 파일만으로 실제 업로드 파일 동일성 단정하지 않음'})
if __name__=='__main__':
 HERE.mkdir(exist_ok=True)
 {'wsl':snapshot_wsl,'baseline':baseline,'manuscripts':manuscripts}[sys.argv[1]]()
