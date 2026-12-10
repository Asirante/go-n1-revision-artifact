"""Read license/notice files from locked Git commits; no repository mutations."""
from prepare import *

assert ROOT.is_dir(), 'Run in the existing WSL environment.'
out=HERE/'공개준비/고정저장소_라이선스';out.mkdir(parents=True,exist_ok=True)
records=[]
for lock in readcsv(ROOT/'repos.lock','\t'):
 repo=ROOT/'repos'/lock['name'].replace('/','__')
 result=run(['git','ls-tree','--name-only',lock['commit']],repo)
 assert result['exit']==0,result['stderr']
 names=[name for name in result['stdout'].splitlines()
        if re.match(r'^(licen[sc]e|copying|notice|copyright)(?:\.|$)',name,re.I)]
 found=[]
 for name in names:
  body=run(['git','show',lock['commit']+':'+name],repo)
  if body['exit']!=0:continue
  target=out/lock['name'].replace('/','__')/name
  target.parent.mkdir(parents=True,exist_ok=True)
  target.write_text(body['stdout'],encoding='utf-8')
  found.append(dict(source=name,snapshot=str(target.relative_to(HERE)),sha256=sha(target)))
 records.append(dict(repository=lock['name'],commit=lock['commit'],root_license_files=found,
   note='File existence only. Does not establish redistribution rights for every dependency, generated file or new derivative.'))
dump(HERE/'공개준비/고정저장소_라이선스_목록.json',dict(time=stamp(),repositories=records,
   published=False,redistribution_clearance_claimed=False,original_repositories_changed=False))
log('고정 커밋의 루트 라이선스·NOTICE 파일 보존',dict(repositories=len(records),with_root_license=sum(bool(r['root_license_files']) for r in records)))
print(json.dumps(dict(repositories=len(records),with_root_license=sum(bool(r['root_license_files']) for r in records),published=False)))
