"""Non-blind engineering pilot. Does not change reference labels or claim independent validation."""
from prepare import *
import os,tarfile,signal,time
assert ROOT.is_dir()
pilot=HERE/'실행준비점검';pilot.mkdir(exist_ok=True)
slug='flipped-aurora__gin-vue-admin';source=ROOT/'repos'/slug
lock=next(r for r in readcsv(ROOT/'repos.lock','\t') if r['name']=='flipped-aurora/gin-vue-admin')
work=pilot/'eval/dyn/work'/slug;work.mkdir(parents=True,exist_ok=True)
archive=pilot/'fixed_server.tar'
if not (work/'server/go.mod').exists():
 with archive.open('wb') as f:subprocess.run(['git','archive',lock['commit'],'server'],cwd=source,stdout=f,check=True)
 with tarfile.open(archive) as t:t.extractall(work,filter='data')
inst=pilot/'eval/dyn/dyninst';shutil.copytree(HERE/'원자료사본/eval/dyn/dyninst',inst,dirs_exist_ok=True)
code=work/'server/service/system/sys_version.go';original_hash=sha(code)
test=(HERE/'원자료사본/eval/dyn/tests/V028-2/v028_2_dyn_test.go').read_text(encoding='utf-8')
test=test.replace('func TestDyn_V028_2(', 'func TestRevisionMenuPaths(')
test=test.replace('\tdyninst.Begin()', '''
 scenario := os.Getenv("DYN_SCENARIO")
 if scenario != "flat" && scenario != "existing_children" && scenario != "new_children" { t.Fatal("unknown scenario") }
 for i := range menus {
  if scenario == "existing_children" {
   parent := menus[i]
   if err := db.Create(&parent).Error; err != nil { t.Fatal(err) }
  }
  if scenario != "flat" {
   menus[i].Children = []model.SysBaseMenu{{Path:fmt.Sprintf("dynchildpath%d",i),Name:fmt.Sprintf("dynchildmenu%d",i),Component:"view/child.vue"}}
  }
 }
 dyninst.Begin()''')
test=test.replace('"unit": "V028-2", "n": n, "window": window','"pilot": "menu-paths-v1", "scenario": scenario, "n": n, "window": window')
testfile=work/'server/service/system/revision_menu_dyn_test.go';testfile.write_text(test,encoding='utf-8')
go='/home/researcher/.local/go/bin/go';env=dict(os.environ,PATH='/home/researcher/.local/go/bin:'+os.environ.get('PATH',''),GOCACHE=str(HERE/'go-build-cache'),GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOMODCACHE='/home/researcher/go/pkg/mod',GOFLAGS='-mod=mod',PYTHONDONTWRITEBYTECODE='1')
env['GOTMPDIR']=str(pilot/'tmp');Path(env['GOTMPDIR']).mkdir(exist_ok=True)
def execute(args,logfile,extra=None,timeout=600):
 started=stamp();p=subprocess.Popen(args,cwd=work/'server',env={**env,**(extra or {})},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
 try:out,_=p.communicate(timeout=timeout)
 except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);out,_=p.communicate();out+='\nTIMEOUT after '+str(timeout)+'s\n'
 logfile.parent.mkdir(parents=True,exist_ok=True);logfile.write_text(out,encoding='utf-8')
 record={'started':started,'ended':stamp(),'argv':list(map(str,args)),'exit':p.returncode,'log':str(logfile.relative_to(HERE))};log('실행 준비 점검 명령',record);return record
ed=execute([go,'mod','edit','-require=godyn/dyninst@v0.0.0','-replace=godyn/dyninst='+str(inst)],pilot/'module_edit.log')
binary=pilot/'menu.test';build=execute([go,'test','-c','-o',str(binary),'-vet=off','-gcflags=all=-l','-ldflags=-s=false','-covermode=atomic','-coverpkg=github.com/flipped-aurora/gin-vue-admin/server/service/system','./service/system'],pilot/'build.log')
records=[]
if build['exit']==0:
 for scenario in ['flat','existing_children','new_children']:
  for repeat in [1,2]:
   for n in [1,5,20]:
    outdir=pilot/'runs'/scenario/f'r{repeat}'/f'N{n}';outdir.mkdir(parents=True,exist_ok=True);cov=outdir/'gocov';cov.mkdir(exist_ok=True);win=outdir/'covwin';win.mkdir(exist_ok=True)
    opts={'DYN_N':str(n),'DYN_SCENARIO':scenario,'DYN_COVWIN':str(win),'DYN_OUT':str(outdir/'queries.jsonl'),'DYN_WORK':str(work),'DYN_WINDOW':'return'}
    r=execute([str(binary),'-test.run=^TestRevisionMenuPaths$','-test.v','-test.timeout=5m','-test.coverprofile='+str(outdir/'cover.out'),'-test.gocoverdir='+str(cov)],outdir/'test.log',opts,360)
    cm=execute([go,'tool','covdata','debugdump','-i='+str(cov)],outdir/'covmap.txt') if r['exit']==0 else None
    records.append({'scenario':scenario,'repeat':repeat,'N':n,'exit':r['exit'],'covmap_exit':cm['exit'] if cm else None,'log':r['log'],'query_file':str((outdir/'queries.jsonl').relative_to(HERE))})
    dump(pilot/'進行.json',{'completed_runs':len(records),'planned_runs':18,'last':records[-1]})
summary={'time':stamp(),'kind':'new application execution engineering pilot; not blind independent review','repository':lock['name'],'commit':lock['commit'],'build':build,'runs':records,'operating_source_unchanged':sha(code)==original_hash,'source_sha256':original_hash,'harness_sha256':sha(testfile),'module_changes':'require/replace godyn/dyninst only; go may update working-copy module metadata','original_reference_labels_changed':False,'counts_as_consensus_accuracy_validation':False,'protocol_sha256':sha(R/'07_C3_공통기준과_추가검증_프로토콜_v1.txt')}
dump(HERE/'실행준비점검_결과.json',summary);log('메뉴 경로 신규 실행 준비 점검',{'build_exit':build['exit'],'runs':len(records),'passed':sum(r['exit']==0 for r in records),'source_unchanged':summary['operating_source_unchanged']})
print(json.dumps({'build_exit':build['exit'],'runs':len(records),'successful_runs':sum(r['exit']==0 for r in records),'build_log':build['log']},ensure_ascii=False))
