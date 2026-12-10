from prepare import *
names=['msdiq-review-20261210-pg','msdiq-review-20261210-mysql']
command=['docker.exe','inspect',*names];p=subprocess.run(command,capture_output=True,text=True,check=True)
rows=[]
for x in json.loads(p.stdout):
 rows.append({'name':x['Name'].lstrip('/'),'id':x['Id'],'created':x['Created'],'image':x['Config']['Image'],'image_id':x['Image'],'running':x['State']['Running'],'port_bindings':x['HostConfig']['PortBindings'],'tmpfs':x['HostConfig']['Tmpfs'],'memory_bytes':x['HostConfig']['Memory'],'nano_cpus':x['HostConfig']['NanoCpus']})
report={'recorded_at':stamp(),'purpose':'new isolated revision-test databases; existing containers not modified','containers':rows,'WSL_connectivity':json.loads((HERE/'격리DB_연결확인.json').read_text()),'credentials':'disposable local test values; no original application credentials used'}
out=HERE/'독립검증/batch01/environment/격리DB_환경기록.json';dump(out,report);log('신규 격리 DB 환경 기록',{'path':str(out.relative_to(HERE)),'containers':names});print(str(out))
