import pathlib,json,subprocess,tarfile,io
base=pathlib.Path(__file__).resolve().parent
for i in range(1,7):
 out=base/f'RV-{i:03}'; p=json.loads((out/'source_metadata.json').read_text())['packet']; repo='/home/researcher/projects/go-n1/repos/'+p['repository'].replace('/','__')
 side=(base.parents[2]/'가림패킷'/f'RV-{i:03}_callsite.json').read_bytes(); (out/'callsite.json').write_bytes(side); print(side.decode())
 dest=base/'copies'/p['repository'].replace('/','__')
 if dest.exists(): continue
 dest.mkdir(parents=True)
 args=['git','-C',repo,'archive',p['commit']]; r=subprocess.run(args,capture_output=True,check=True)
 with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
  members=[m for m in tf.getmembers() if not m.name.endswith('_test.go') and not any(x in m.name.split('/') for x in ['eval','dyn','AGENTS'])]
  tf.extractall(dest,members=members,filter='data')
 (base/(p['repository'].replace('/','__')+'_archive_log.json')).write_text(json.dumps({'command':args,'excluded':'*_test.go and eval/dyn/AGENTS path components','members':len(members)}))
