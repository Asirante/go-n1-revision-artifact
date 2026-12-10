from pathlib import Path
import subprocess, tarfile, io, json, hashlib, urllib.request, datetime
OUT=Path(__file__).resolve().parent
PIN='6744295fa888e0621fc9f9a8ace04f1a4daf8554'
PPIN='27f129f9ef49d2e49b0fae20292ab36963cd016a'
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'local-research-source-review'}),timeout=60).read()
core=OUT/'copy'
if not core.exists():
    raw=subprocess.check_output(['wsl','-e','git','-C','/home/researcher/projects/go-n1/repos/apache__answer','archive',PIN])
    core.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar: tar.extractall(core,filter='data')
    manifest=[{'path':str(f.relative_to(core)).replace('\\','/'),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in core.rglob('*') if f.is_file()]
    (OUT/'original_manifest.json').write_text(json.dumps({'commit':PIN,'files':manifest},indent=2),encoding='utf-8')
tree=json.loads(get(f'https://api.github.com/repos/apache/answer-plugins/git/trees/{PPIN}?recursive=1'))
manifest=[]
for entry in tree['tree']:
    path=entry['path']
    if entry['type']!='blob' or not path.startswith('notification-slack/'):continue
    if path.endswith('_test.go'):continue
    raw=get(f'https://raw.githubusercontent.com/apache/answer-plugins/{PPIN}/{path}')
    dst=OUT/'plugins'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
    manifest.append({'path':path,'git_blob':entry['sha'],'sha256':hashlib.sha256(raw).hexdigest(),'url':f'https://raw.githubusercontent.com/apache/answer-plugins/{PPIN}/{path}'})
(OUT/'plugin_manifest.json').write_text(json.dumps({'commit':PPIN,'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':manifest},indent=2),encoding='utf-8')
print('core_files',len(json.loads((OUT/'original_manifest.json').read_text())['files']),'plugin_files',len(manifest))
