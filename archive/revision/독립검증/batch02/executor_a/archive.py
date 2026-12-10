import pathlib,json,subprocess,tarfile,io,concurrent.futures
b=pathlib.Path(__file__).resolve().parent;unique={}
for f in b.glob('RV-*/packet.json'):
 p=json.loads(f.read_text());unique[p['repository']]=p
def copy(p):
 if p['repository']=='writefreely/writefreely':return
 repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__');dest=b/'copies'/p['repository'].replace('/','__');dest.mkdir(parents=True,exist_ok=True)
 args=['git','-C',repo,'archive',p['commit']];r=subprocess.run(args,capture_output=True,check=True)
 with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
  ms=[m for m in tf.getmembers() if not m.name.endswith('_test.go') and not any(x in m.name.split('/') for x in ['eval','dyn','AGENTS','node_modules'])];tf.extractall(dest,members=ms,filter='data')
 (b/(p['repository'].replace('/','__')+'_archive.json')).write_text(json.dumps({'command':args,'files':len(ms),'excluded':'*_test.go and path components eval/dyn/AGENTS/node_modules'}));print('ready',p['repository'],flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as ex:list(ex.map(copy,unique.values()))
