"""Create a new local delivery and verify statistics from the resulting ZIP."""
from pathlib import Path
import os,json,hashlib,zipfile,shutil,subprocess,sys
N=Path(__file__).resolve().parent;H=N.parent;B=H.parent.parent
O=N/'통합';BASE=B/'재심보완_20261210';DEL=BASE/'06_문서근거_추가보완'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
 assert (O/'통합완료_검증.json').exists()
 docs=O/'문서';assert len(list((docs/'원고').glob('*클린본.hwpx')))==1
 assert len(list((docs/'원고').glob('*수정표시본.hwpx')))==1
 assert len(list((docs/'답변서').glob('심사위원*_답변서*.txt')))==3
 prior=BASE/'05_미확정_후속보완/04_재현자료/MSDIQ_재심_후속포함_재현자료_20261210.zip'
 prior_meta=json.loads((prior.parent/'패키지_검증.json').read_text(encoding='utf-8'))
 assert sha(prior)==prior_meta['zip_sha256']
 target=DEL/'04_재현자료/MSDIQ_재심_문서보완포함_재현자료_20261210.zip'
 assert not target.exists(),'Do not overwrite a completed archive.'
 for a,b in [('원고','01_원고'),('답변서','02_답변서')]:shutil.copytree(docs/a,DEL/b,dirs_exist_ok=True)
 for folder in [O,N/'quality_review',N]:
  sub=DEL/'03_검토기록'/folder.name;sub.mkdir(parents=True,exist_ok=True)
  for p in folder.iterdir():
   if p.is_file() and p.suffix in ['.txt','.json','.csv']:shutil.copy2(p,sub/p.name)
 excluded=[];files=[]
 ignore={'.git','node_modules','__pycache__','gocache','gotmp','tmp','cache','execution-cache','package_replay','testdb','db_snapshots'}
 # Preserve versioned documentation sources and all new successful/failed evidence.
 for source,namespace in [(N,'revision/문서보완검증_20261210'),(H/'문서기반_보완조사_20261210','revision/문서기반_보완조사_20261210')]:
  for root,dirs,names in os.walk(source):
   dirs[:]=[d for d in dirs if d not in ignore]
   for name in names:
    p=Path(root)/name;rel=p.relative_to(source).as_posix();archive_name=namespace+'/'+rel
    is_retained_migration_fixture='answer/runs088/' in rel and p.suffix.lower()=='.sqlite'
    if p.suffix.lower() in {'.bin','.test','.pyc','.tar','.zip','.db','.sqlite','.sqlite3'} and not is_retained_migration_fixture:
     excluded.append({'path':archive_name,'reason':'compiled binary, cached source archive, or generated test database'});continue
    try:
     if p.stat().st_size>10_000_000:
      excluded.append({'path':archive_name,'reason':'large generated artifact'});continue
     raw=p.read_bytes()
    except OSError as e:
     assert p.suffix not in ['.go','.json','.csv','.log','.cover'], 'Required evidence unreadable: '+str(p)
     excluded.append({'path':archive_name,'reason':'Windows-unreadable symlink/noncritical metadata; original Git commit and target source retained','error_class':type(e).__name__});continue
    files.append((archive_name,raw))
 target.parent.mkdir(parents=True,exist_ok=True);manifest={}
 with zipfile.ZipFile(prior) as src,zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as dst:
  for info in src.infolist():
   raw=src.read(info.filename);dst.writestr(info,raw);manifest[info.filename]=hashlib.sha256(raw).hexdigest()
  for name,raw in sorted(files):
   assert name not in manifest,name
   dst.writestr(name,raw);manifest[name]=hashlib.sha256(raw).hexdigest()
  readme=('최신 통계·원고·답변: revision/문서보완검증_20261210/통합/\n'
    '이전 후속검증/최종통합은 변경하지 않은 이전 단계 기록입니다.\n'
    '재계산: python revision/recompute_revision.py --data revision/문서보완검증_20261210/통합/data --out recomputed --revised-data\n'
    'Python3와 numpy가 필요합니다. 원 코드와 실제 실행 로그·실패·계측·검토 범위는 해당 폴더에 보존했습니다.\n'
    '문서 조사, 조건부 플러그인 실행, 원 평가단위 수용을 구분합니다. 미실행·미확정은 음성으로 바꾸지 않았습니다.\n'
    '전체 애플리케이션을 한 명령으로 재실행하는 배포물이 아닙니다. 빌드 캐시·바이너리·대형 산출물은 제외했습니다. Answer의 작은 합성 마이그레이션 DB는 검토 근거로 포함하고 나머지 생성 DB는 제외했습니다.\n'
    '현재 로컬 검토용이며 외부 공개·익명 심사 적합성·한글 실제 출력/PDF 검수는 별도입니다.\n')
  dst.writestr('LATEST_DOCUMENT_REVISION_README.txt',readme);manifest['LATEST_DOCUMENT_REVISION_README.txt']=hashlib.sha256(readme.encode()).hexdigest()
  dst.writestr('DOCUMENT_REVISION_manifest_sha256.json',json.dumps(manifest,ensure_ascii=False,indent=2))
  dst.writestr('DOCUMENT_REVISION_excluded_artifacts.json',json.dumps(excluded,ensure_ascii=False,indent=2))
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items())
  replay=N/'package_replay';replay.mkdir(exist_ok=False)
  code=replay/'recompute_revision.py';code.write_bytes(z.read('revision/recompute_revision.py'))
  data=replay/'data';data.mkdir()
  for p in (O/'data').iterdir():
   if p.is_file():(data/p.name).write_bytes(z.read('revision/문서보완검증_20261210/통합/data/'+p.name))
 r=subprocess.run([sys.executable,str(code),'--data',str(data),'--out',str(replay/'statistics'),'--revised-data'],capture_output=True,text=True,encoding='utf-8')
 (replay/'run.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf-8');assert r.returncode==0,r.stderr
 checks={name:sha(O/'통계'/name)==sha(replay/'statistics'/name) for name in ['S7_A_층화_정밀도.csv','S7_B_표집반영_지표.csv']}
 assert all(checks.values())
 result={'zip_sha256':sha(target),'bytes':target.stat().st_size,'prior_zip_preserved':sha(prior)==prior_meta['zip_sha256'],
         'members_hashed':len(manifest),'added_files':len(files),'excluded_artifacts':len(excluded),
         'all_members_crc_and_hash_verified':True,'statistics_csv_byte_identical':checks,
         'external_access_verified':False,'manuscript_application_render_verified':False,
         'scope':'Statistics replay verified; not complete application replay or independent human label validation.'}
 dump(DEL/'04_재현자료/패키지_검증.json',result)
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
