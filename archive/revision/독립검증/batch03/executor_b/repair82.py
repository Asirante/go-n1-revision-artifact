import pathlib,json,shutil,datetime
B=pathlib.Path(__file__).resolve().parent;d=B/'RV-082';h=B/'copies/muety__wakapi/services/blind_rv082_test.go';a=d/'attempt1';a.mkdir(exist_ok=False);shutil.copy2(h,a/'executed_harness.go')
for p in list(d.iterdir()):
 if p.name in ('build.log','build_command.json','harness.test','orchestration.log') or p.name.startswith('n1_r1'):shutil.move(str(p),a/p.name)
s=h.read_text().replace('"runtime/debug"','"runtime";"runtime/debug"')
old='done:=make(chan struct{});srv.queue.Dispatch(func(){close(done)});select{case <-done:case <-time.After(40*time.Second):t.Fatal("original worker queue did not drain")}'
new='deadline:=time.Now().Add(40*time.Second);complete:=false;for time.Now().Before(deadline){mu.Lock();observed:=writes;mu.Unlock();if observed==n{buf:=make([]byte,1<<20);size:=runtime.Stack(buf,true);if !strings.Contains(string(buf[:size]),"(*DurationService).Regenerate("){complete=true;break}};time.Sleep(5*time.Millisecond)};if !complete{t.Fatal("original jobs did not all complete")}'
assert old in s;s=s.replace(old,new).replace('observation-only sentinel after original jobs on original default single worker','N real per-user DELETE completions and no original Regenerate goroutine frame; original lazy-init single-worker queue')
h.write_text(s)
(d/'repair.json').write_text(json.dumps({'repair_number':1,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'initial_failure':'Observation sentinel completed before original Regenerate work; zero completed target writes at window end followed by database-closed errors','repair':'replace invalid sentinel ordering assumption with actual N target DELETE observations plus absence of live Regenerate frames; close SQL window and DB only afterward; original services/queue/DB unchanged','scope':'original lazy GetQueue initialization creates one worker, not normal StartJobs HalfCPUs claim','no_further_retry':True},indent=2))
