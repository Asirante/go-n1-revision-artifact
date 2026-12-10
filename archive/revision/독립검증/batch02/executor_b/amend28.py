import pathlib,json
out=pathlib.Path(__file__).resolve().parent;p=out/'copies/apache__answer/internal/service/activity/blind_batch02_test.go';s=p.read_text();(out/'RV-018/executed_harness.go').write_text(s)
s=s.replace('n,e:=strconv.Atoi(os.Getenv("BLIND_N"));','configID:=1;userID:="1";if strings.Contains(target,"getTimelineActivityComment"){configID=93;userID="10020000000000001"};n,e:=strconv.Atoi(os.Getenv("BLIND_N"));')
s=s.replace('ID:"1",Username','ID:userID,Username').replace('UserID:"1"','UserID:userID').replace('Config{ID:1,Key:"question.edited",Value:"{}"}','Config{ID:configID,Key:"question.edited",Value:"0"}').replace('ActivityType:1,RevisionID','ActivityType:configID,RevisionID')
p.write_text(s)
(out/'RV-028/plan_amendment.json').write_text(json.dumps({'before_execution':True,'normal_mapping':'source init_data.go uses config93 question.edited value0; use full persisted question and user IDs. Shared helper retains018 variant; no new018 execution authorized.'},indent=2))
