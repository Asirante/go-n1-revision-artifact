"""New combined delivery, retaining all historical evidence and ZIP."""
from pathlib import Path
import zipfile,json,hashlib,os,sys,subprocess,shutil
F=Path(__file__).resolve().parent;H=F.parent;B=H.parent.parent
BASE=B/'재심보완_20261210';DEL=BASE/'05_미확정_후속보완';O=F/'통합'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
 doc=O/'문서'
 assert (O/'통합완료_검증.json').is_file()
 assert len(list((doc/'원고').glob('*클린본.hwpx')))==1
 assert len(list((doc/'원고').glob('*수정표시본.hwpx')))==1
 assert len(list((doc/'답변서').glob('심사위원*_답변서*.txt')))==3
 old=BASE/'04_재현자료/MSDIQ_재심_재현자료_20261210.zip'
 assert sha(old)=='8a90b3b3ff4e409589eca83b28ec29df9fe6008fb69bf3b834528a2e1be90559'
 target=DEL/'04_재현자료/MSDIQ_재심_후속포함_재현자료_20261210.zip'
 assert not target.exists(),'Existing archive preserved; select a new version.'
 DEL.mkdir(exist_ok=True)
 for a,b in [('원고','01_원고'),('답변서','02_답변서')]:shutil.copytree(doc/a,DEL/b,dirs_exist_ok=True)
 for folder in [O,F,F/'quality_review']:
  sub=DEL/'03_검토기록'/folder.name;sub.mkdir(parents=True,exist_ok=True)
  for p in folder.iterdir():
   if p.is_file() and p.suffix in ['.txt','.json','.csv']:shutil.copy2(p,sub/p.name)
 excluded=[];files=[]
 ignore={'.git','node_modules','__pycache__','gocache','go-build-cache','gotmp','tmp','cache','execution-cache','package_replay'}
 for root,dirs,names in os.walk(F):
  dirs[:]=[d for d in dirs if d not in ignore]
  for name in names:
   p=Path(root)/name;rel=p.relative_to(F)
   if p.suffix.lower() in {'.bin','.test','.pyc','.tar','.zip'} or p.stat().st_size>10_000_000:
    excluded.append({'path':str(rel),'bytes':p.stat().st_size,'reason':'binary, duplicate source archive, or large generated artifact'});continue
   files.append((p,'revision/후속검증_20261210/'+rel.as_posix()))
 manifest={};target.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(old) as src,zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as dst:
  for info in src.infolist():
   data=src.read(info.filename);dst.writestr(info,data);manifest[info.filename]=hashlib.sha256(data).hexdigest()
  for p,name in sorted(files,key=lambda x:x[1]):
   assert name not in manifest
   data=p.read_bytes();dst.writestr(name,data);manifest[name]=hashlib.sha256(data).hexdigest()
  guidance='최신 결과: revision/후속검증_20261210/통합/data·통계·문서. 이전 최종통합은 이전 단계 기록입니다.\n통계 재계산: python revision/recompute_revision.py --data revision/후속검증_20261210/통합/data --out recomputed --revised-data\nPython3와 numpy가 필요합니다. 새 실행7·기존 실행 재연결2·소스보조검토를 구분합니다. 앱 전체 자동 재실행을 보장하는 묶음이 아니며 실행환경·하네스·명령·관측·실패 기록을 제공합니다. 컴파일결과·캐시·중복TAR는 제외합니다. 외부 공개 전 경로·계정·익명심사·라이선스 확인이 필요하고 공개 URL은 미확정입니다.\n'
  dst.writestr('LATEST_FOLLOWUP_README.txt',guidance);manifest['LATEST_FOLLOWUP_README.txt']=hashlib.sha256(guidance.encode()).hexdigest()
  dst.writestr('FOLLOWUP_manifest_sha256.json',json.dumps(manifest,ensure_ascii=False,indent=2));dst.writestr('FOLLOWUP_excluded_artifacts.json',json.dumps(excluded,ensure_ascii=False,indent=2))
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  assert all(hashlib.sha256(z.read(n)).hexdigest()==v for n,v in manifest.items())
  replay=F/'package_replay';replay.mkdir(exist_ok=True)
  code=replay/'recompute_revision.py';code.write_bytes(z.read('revision/recompute_revision.py'))
  data=replay/'data';data.mkdir(exist_ok=True)
  for p in (O/'data').iterdir():
   if p.is_file():(data/p.name).write_bytes(z.read('revision/후속검증_20261210/통합/data/'+p.name))
 r=subprocess.run([sys.executable,str(code),'--data',str(data),'--out',str(replay/'statistics'),'--revised-data'],capture_output=True,text=True,encoding='utf-8')
 (replay/'run.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf-8');assert r.returncode==0,r.stderr
 checks={n:sha(O/'통계'/n)==sha(replay/'statistics'/n) for n in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']};assert all(checks.values())
 dump(DEL/'04_재현자료/패키지_검증.json',{'zip_sha256':sha(target),'bytes':target.stat().st_size,'prior_zip_preserved':sha(old),'all_members_crc_verified':True,'hashed_members':len(manifest),'added_followup_files':len(files),'statistics_csv_byte_identical':checks,'external_access_verified':False,'manuscript_render_verified':False})
 print(json.dumps({'delivery':str(DEL),'zip_bytes':target.stat().st_size,'members':len(manifest),'statistics_replay':checks},ensure_ascii=False))
if __name__=='__main__':main()
