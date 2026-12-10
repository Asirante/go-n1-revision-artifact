from pathlib import Path
import json,hashlib,subprocess,collections,sqlite3
N=Path(__file__).resolve().parent.parent;H=N.parent;P=N/'answer'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
r=read(P/'RV-088.json');packet=read(H/'가림패킷/RV-088.json')
assert r['status']=='execution_complete' and r['target_success_count']==6
assert sha(P/'copy088'/packet['file'])==packet['full_source_sha256']
core=r['core_commit'];repo='/home/researcher/projects/go-n1/repos/apache__answer'
original=subprocess.check_output(['git','-C',repo,'show',core+':internal/base/data/data.go']).decode()
actual=(P/'copy088/internal/base/data/data.go').read_text(encoding='utf-8')
hook='\tif DocumentFollowupObserver != nil { DocumentFollowupObserver(engine) }\n'
assert actual.count(hook)==1 and actual.replace(hook,'')==original
manifests=[('copy088','copy088_original_manifest.json'),('historical_copies/N20','historical_N20_manifest.json'),('historical_copies/N5','N5_original_manifest.json'),('historical_copies/N1','N1_original_manifest.json')]
source_checks=[]
for folder,fn in manifests:
 m=read(P/fn);differences=[]
 for item in m['files']:
  name,value=item['path'],item['sha256']
  if sha(P/folder/name)!=value:differences.append(name)
 assert differences==(['internal/base/data/data.go'] if folder=='copy088' else [])
 source_checks.append({'copy':folder,'files_checked':len(m['files']),'differences':differences})
counts=collections.Counter();checks=[]
for run in r['runs']:
 n=run['expected_target_count'];counts[n]+=1
 assert run['before_version']==36-n and run['after_version']==36
 assert run['forced_from_version']=='' and not run['version_or_site_key_rewriting']
 files=[]
 for ev in run['evidence']:
  p=H/ev['path'];assert sha(p)==ev['sha256'];files.append(p)
 cover=next(p for p in files if p.name=='coverage.out')
 assert run['target_coverage']['block'] in cover.read_text() and run['target_coverage']['count']==n
 for name,version in [('historical_fixture.sqlite',36-n),('fixture.sqlite',36)]:
  p=next(p for p in files if p.name==name)
  conn=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
  rows=conn.execute('SELECT version_number FROM version').fetchall();conn.close()
  assert rows==[(version,)],(p,rows,version)
 log=next(p for p in files if p.name=='migration.log').read_text(encoding='utf-8');assert '\nPASS\n' in log
 events=read(next(p for p in files if p.name=='sql.json'))
 assert all('(*migration).Description' not in e.get('stack','') for e in events)
 checks.append({'name':run['name'],'N':n,'coverage':n,'readonly_fixture_version':36-n,'readonly_final_version':36,'evidence_hashes_verified':len(files)})
assert counts=={1:2,5:2,20:2}
s=(P/'copy088/internal/migrations/migrations.go').read_text(encoding='utf-8')
assert 'func (m *migration) Description() string {\n\treturn m.description\n}' in s
assert s.count('NewMigration(')==37 # constructor plus 36 fixed registrations
entry={'packet_id':'RV-088','accepted':True,'recommended_label':'음성','result_file':'answer/RV-088.json',
       'result_sha256':sha(P/'RV-088.json'),'strict_protocol_success':True,'reviewer':'root; separate from executing author; unblinded AI artifact review','human_expert_review':False,
       'reason':'Six real historical initialization-to-current Migrate paths reach original Description N times. All fixed registry entries use concrete migration; Description returns a string field only. Callback SQL/DDL at line181 is not attributed to Description at180.',
       'instrumentation_review':'One NewDB observer-hook line and added test observer files are disclosed. Removing the hook makes data.go byte-identical to the fixed Git blob; target migrations.go and all other tracked files are unchanged.',
       'source_integrity_checks':source_checks,'runs':checks,'repair_scope':'One historical N1 initialization timeout; one Linux-native temporary-path repair with the same binary and timeout, no DB version or key editing.',
       'limits':['Historical initialization is supporting fixture preparation, not extra audit units.','Migration callbacks do execute SQL; only the designated Description call has no database activity.','No blind or human expert review claim.']}
(N/'quality_review/RV-088.json').write_text(json.dumps(entry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'accepted':'RV-088','six_runs_verified':True,'instrumentation_difference_disclosed':True}))
