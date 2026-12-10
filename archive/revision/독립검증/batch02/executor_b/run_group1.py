import pathlib,subprocess,concurrent.futures,json
out=pathlib.Path(__file__).resolve().parent
jobs=[('flipped-aurora__gin-vue-admin/server','./service/system','TestBlindRV016','RV-016'),('AlistGo__alist','./drivers/pikpak','TestBlindRV017','RV-017'),('AlistGo__alist','./drivers/wukong','TestBlindRV021','RV-021'),('flipped-aurora__gin-vue-admin/server','./plugin/plugin-tool/utils','TestBlindRV023','RV-023'),('mlogclub__bbs-go','./internal/handlers/render','TestBlindRV025','RV-025'),('casdoor__casdoor','./object','TestBlindRV027','RV-027'),('ArtalkJS__Artalk','./internal/notify_pusher','TestBlindRV029','RV-029'),('flipped-aurora__gin-vue-admin/server','./service/system','TestBlindRV030','RV-030')]
def run(job):
 with (out/job[3]/'orchestration.log').open('w') as f:r=subprocess.run(['python3',str(out/'run_harness.py'),*job],stdout=f,stderr=subprocess.STDOUT)
 print(job[3],'exit',r.returncode,flush=True)
 return {'packet':job[3],'exit':r.returncode}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:res=list(pool.map(run,jobs))
(out/'group1_status.json').write_text(json.dumps(res,indent=2))
