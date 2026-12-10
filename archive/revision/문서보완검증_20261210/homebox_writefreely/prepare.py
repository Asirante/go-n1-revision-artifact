from pathlib import Path
import json,subprocess,tarfile,io,hashlib,datetime
B=Path(__file__).resolve().parent;H=B.parent.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
specs={'RV-015':dict(scenarios=['local','shared','thumbnail'],design='Actual EntityRepository.DeleteByGroup original1563, normal uploaded local attachments; shared paths and valid thumbnail relations; actual files and DB state asserted.'),
 'RV-119':dict(scenarios=['png','jpeg','gif'],design='Actual registerRecurringTasks consumer160 via official CreateMissingThumbnails producer, valid distinct groups/images/local blob. N valid messages/target calls, persistent-loop termination header can be N+1/N+2; explicitly not generic I=N success. Output thumbnail bytes and associations checked.'),
 'RV-012':dict(scenarios=['sqlite'],design='Exact sqlite driver v1.14.28 checksum verified against pinned go.sum and official sumdb; original addPost1017 via synthetic authenticated ClaimPosts HTTP request; email collection subscription false avoids any email job/external contact, federation false. SQL reads/writes before target and target itself separately recorded.')}
originals={}
for pid,spec in specs.items():
 d=B/pid;d.mkdir(parents=True,exist_ok=False)
 packet=json.loads((H/'가림패킷'/f'{pid}.json').read_text(encoding='utf8'))
 for source,name in [(H/'가림패킷'/f'{pid}.json','packet.json'),(H/'가림패킷'/f'{pid}_callsite.json','callsite.json')]: (d/name).write_bytes(source.read_bytes())
 plan=dict(packet_id=pid,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=packet['commit'],target_file=packet['file'],target_sha256=packet['full_source_sha256'],N=[1,5,20],replicates=2,independent_processes=True,**spec,prior_results_viewed=True,blinded=False,human_expert=False,first_attempt_plus_simple_repair_maximum=1,production_changes=False,scope='normal isolated application fixtures only; no external services, no restricted RV paths',proposed_label_predeclared=False)
 dump(d/'plan.json',plan)
for source in [H/'후속검증_20261210/homebox'/pid/'result.json' for pid in specs]:originals[str(source.relative_to(H))]=sha(source)
dump(B/'prior_results_hashes.json',originals)
records=[]
for repo,pid in [('sysadminsmedia__homebox','RV-015'),('writefreely__writefreely','RV-012')]:
 packet=json.loads((B/pid/'packet.json').read_text());dest=B/'copies'/repo;dest.mkdir(parents=True,exist_ok=False)
 command=['git','-C','/home/researcher/projects/go-n1/repos/'+repo,'archive',packet['commit']]
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(command))) as tf:
  members=[m for m in tf.getmembers() if not m.name.endswith('_test.go') and not any(x in {'test','tests','testdata','eval','dyn','.git','node_modules'} for x in Path(m.name).parts)]
  tf.extractall(dest,members=members,filter='data')
 files=[dict(path=q.relative_to(dest).as_posix(),sha256=sha(q)) for q in sorted(dest.rglob('*')) if q.is_file() and (q.suffix=='.go' or q.name in {'go.mod','go.sum'})]
 records.append(dict(repo=repo,commit=packet['commit'],archive_command=command,files=files))
 assert sha(dest/packet['file'])==packet['full_source_sha256']
dump(B/'source_copy_manifest.json',records)
print('Frozen 3 plans and created 2 pinned copies; no app tests executed.')
