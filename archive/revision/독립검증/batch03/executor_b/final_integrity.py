import pathlib,subprocess,json,hashlib,datetime
B=pathlib.Path(__file__).resolve().parent
entries=json.loads((B/'source_inventory.json').read_text());seen=set();records=[]
for r in entries:
 if r['repo'] in seen:continue
 seen.add(r['repo']);key=pathlib.Path(r['repo']).name;root=B/'copies'/key
 cmd=['git','-C',r['repo'],'ls-tree','-r',r['commit']]
 rows=subprocess.check_output(cmd).decode().splitlines();compared=0;modified=[];omitted=[]
 for line in rows:
  meta,name=line.split('\t',1);mode,typ,expected=meta.split();p=pathlib.PurePosixPath(name)
  if not (name.endswith('.go') or p.name in ('go.mod','go.sum')) or name.endswith('_test.go') or any(x in ('test','tests','testdata','eval','dyn','.git','.github') for x in p.parts):continue
  f=root/name
  if not f.exists():
   omitted.append(name);continue
  raw=f.read_bytes();actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();compared+=1
  if actual!=expected:modified.append({'path':name,'expected_git_blob':expected,'actual_git_blob':actual})
 records.append({'repository':key,'commit':r['commit'],'command':cmd,'compared_production_go_and_module_files':compared,'modified':modified,'omitted_original_files':omitted})
out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Original pinned git tree blob identities compared with local copies, without reading original test/eval content. New harness files not in original tree excluded. Generated UI fixture assets documented separately.','repositories':records,'total_compared':sum(x['compared_production_go_and_module_files'] for x in records),'total_modified':sum(len(x['modified']) for x in records)}
(B/'final_source_integrity.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps({'repositories':len(records),'compared':out['total_compared'],'modified':out['total_modified']}))
