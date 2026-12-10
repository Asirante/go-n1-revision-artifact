import pathlib,subprocess,json
b=pathlib.Path(__file__).resolve().parent
items={'apache__answer':['internal/service/config/config_service.go','internal/repo/config/config_repo.go','internal/repo/activity/activity_repo.go'],'cloudreve__Cloudreve':[],'songquanpeng__one-api':[],'writefreely__writefreely':[],'semaphoreui__semaphore':[]}
patterns={'cloudreve__Cloudreve':['func WithEntity'],'songquanpeng__one-api':['func GetCompatibleChannelMeta','CompatibleChannels ='],'writefreely__writefreely':['func (','GetAPFollowers'],'semaphoreui__semaphore':['func (d *SqlDb) GetUser']}
for r,files in items.items():
 p=next(json.loads(x.read_text())['packet'] for x in b.glob('RV-*/source_metadata.json') if json.loads(x.read_text())['packet']['repository'].replace('/','__')==r)
 repo='/home/researcher/projects/go-n1/repos/'+r
 if r in patterns:
  ps=patterns[r]
  if r=='writefreely__writefreely': ps=['GetAPFollowers','func (db *datastore) GetCollections']
  args=['git','-C',repo,'grep','-n','-F']+sum([['-e',x] for x in ps],[])+[p['commit'],'--','*.go',':!*_test.go']
  res=subprocess.run(args,capture_output=True,text=True); (b/(r+'_locate.txt')).write_text(res.stdout); print(res.stdout)
 for f in files:
  res=subprocess.run(['git','-C',repo,'show',p['commit']+':'+f],capture_output=True,text=True); (b/(r+'_'+f.replace('/','_')+'.txt')).write_text(res.stdout);print(f,res.stdout)
