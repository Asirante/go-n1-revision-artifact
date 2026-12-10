from prepare import *
import tarfile
assert ROOT.is_dir()
dest=HERE/'고정분석기';dest.mkdir(exist_ok=True);archive=HERE/'analyzer-v0.2.tar'
commit=run(['git','rev-parse','analyzer-v0.2^{commit}'],ROOT)['stdout'].strip()
with archive.open('wb') as f:subprocess.run(['git','archive',commit,'analyzer'],cwd=ROOT,stdout=f,check=True)
with tarfile.open(archive) as t:t.extractall(dest,filter='data')
files=[{'path':str(p.relative_to(dest)),'sha256':sha(p)} for p in sorted(dest.rglob('*')) if p.is_file()]
report={'tag':'analyzer-v0.2','commit':commit,'files':files,'source':'git archive pinned commit; current HEAD implementation not substituted'}
dump(HERE/'고정분석기_목록.json',report);log('평가 당시 분석기 구현 고정',{'commit':commit,'files':len(files)})
print(json.dumps({'commit':commit,'files':len(files)}))
