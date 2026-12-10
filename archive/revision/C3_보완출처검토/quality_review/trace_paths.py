import json,pathlib,subprocess,re,hashlib
out=pathlib.Path(__file__).resolve().parent;repos=pathlib.Path('/home/researcher/projects/go-n1/repos')
rows=json.loads((out/'source_extracts.json').read_text());revs={r['repository']:r['commit'] for r in rows}
spec={
'go-admin-team/go-admin':r'CheckStorageSysApi|GetRouter|SetRouter|GetRouters',
'apache/answer':r'setActivityRankToZeroIfUserReachLimit|VoteOperationInfo|Activities:|\.Activities\s*=|getActivities\(|SetConfigFields\(|UserConfigFields|migrations =|GetMigrations\(|append\(migrations|GetFileRecordPage\(|GetCommentWithPage\(|GetCommentPage\(|type GetCommentWithPageReq|func Help\(|ValPageAndPageSize',
'flipped-aurora/gin-vue-admin':r'RegisterInit|initSlice|InitData\(|loadChildren\(',
'AlistGo/alist':r'getAndParseBuckets|S3Bucket|s3_buckets|UpgradePatches|Patches:|func .*Role|Role\s+\[\]int',
'muety/wakapi':r'\.RegisterRoutes\(|func .*RegisterRoutes',
'knadh/listmonk':r'getPendingMigrations|migList|migrations =|append\(migrations|func .*NextCampaigns|next-campaigns|next_campaigns',
'mlogclub/bbs-go':r'strategies\s*=|Register.*Strategy|append\(strategies',
'zhenorzz/goploy':r'middlewares|NewRouter\(|\.Middleware\(|\.Use\(',
'usememos/memos':r'deleteUserSettingKeysQuery|func .*UserSetting|user_setting.*CHECK|PRIMARY KEY.*key',
'semaphoreui/semaphore':r'func .*getLoadedKeysInt|func .*ProjectExporter.*load|GetProjects\(',
}
results=[]
for repo,pattern in spec.items():
 root=repos/repo.replace('/','__');rev=revs[repo]
 names=subprocess.check_output(['git','-C',str(root),'ls-tree','-r','--name-only',rev],text=True).splitlines()
 names=[f for f in names if f.endswith(('.go','.sql')) and not f.endswith('_test.go') and 'mock' not in f.lower() and not set(pathlib.PurePosixPath(f).parts)&{'test','tests','testdata','eval','dyn'}]
 data=subprocess.check_output(['git','-C',str(root),'cat-file','--batch'],input=''.join(f'{rev}:{f}\n' for f in names).encode());off=0
 for f in names:
  nl=data.index(b'\n',off);size=int(data[off:nl].split()[-1]);off=nl+1;raw=data[off:off+size];off+=size+1
  lines=raw.decode().splitlines();hits=[i for i,line in enumerate(lines) if re.search(pattern,line)]
  if hits:results.append({'repository':repo,'commit':rev,'file':f,'sha256':hashlib.sha256(raw).hexdigest(),'hits':[{'line':i+1,'text':lines[i]} for i in hits],'source':'\n'.join(f'{i+1}: {line}' for i,line in enumerate(lines))})
(out/'path_traces.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('production path files',len(results))
