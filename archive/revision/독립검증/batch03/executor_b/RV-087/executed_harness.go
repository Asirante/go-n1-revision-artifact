package task
import("context";"database/sql";"database/sql/driver";"encoding/json";"fmt";"os";"runtime/debug";"strconv";"strings";"sync";"sync/atomic";"testing";"time";"github.com/go-sql-driver/mysql";"github.com/zhenorzz/goploy/config";"github.com/zhenorzz/goploy/internal/model")
var blindGPActive atomic.Bool
var blindGPMu sync.Mutex
var blindGPQ int
var blindGPD=map[string]bool{}
var blindGPMarker string
type blindGPDriver struct{driver.Driver}
type blindGPConn struct{driver.Conn}
type blindGPStmt struct{driver.Stmt;q string}
func(d blindGPDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return blindGPConn{c},nil}
func(c blindGPConn)BeginTx(ctx context.Context,o driver.TxOptions)(driver.Tx,error){return c.Conn.(driver.ConnBeginTx).BeginTx(ctx,o)}
func(c blindGPConn)Prepare(q string)(driver.Stmt,error){s,e:=c.Conn.Prepare(q);if e!=nil{return nil,e};return blindGPStmt{s,q},nil}
func blindGPSQL(q string,a any,e error){if !blindGPActive.Load()||e==driver.ErrSkip{return};st:=string(debug.Stack());target:=strings.Contains(st,blindGPMarker);read:=strings.HasPrefix(strings.ToUpper(strings.TrimSpace(q)),"SELECT");blindGPMu.Lock();defer blindGPMu.Unlock();if target&&read{blindGPQ++;v,_:=json.Marshal(a);blindGPD[string(v)]=true};b,_:=json.Marshal(map[string]any{"event":"sql","sql":q,"args":a,"stack":st,"target":target,"read":read,"error":fmt.Sprint(e)});fmt.Println(string(b))}
func(c blindGPConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){r,e:=c.Conn.(driver.QueryerContext).QueryContext(ctx,q,a);blindGPSQL(q,a,e);return r,e}
func(c blindGPConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){r,e:=c.Conn.(driver.ExecerContext).ExecContext(ctx,q,a);blindGPSQL(q,a,e);return r,e}
func(s blindGPStmt)Query(a []driver.Value)(driver.Rows,error){r,e:=s.Stmt.Query(a);blindGPSQL(s.q,a,e);return r,e}
func(s blindGPStmt)Exec(a []driver.Value)(driver.Result,error){r,e:=s.Stmt.Exec(a);blindGPSQL(s.q,a,e);return r,e}

func TestBlindRV087(t *testing.T){n,_:=strconv.Atoi(os.Getenv("BLIND_N"));base:="root:review-local-only@tcp(127.0.0.1:58306)/";admin,e:=sql.Open("mysql",base);if e!=nil{t.Fatal(e)};name:=fmt.Sprintf("rv087_%d",os.Getpid());if _,e=admin.Exec("CREATE DATABASE "+name);e!=nil{t.Fatal(e)};runner,e:=model.Open(config.DBConfig{Type:"mysql",Host:"127.0.0.1",Port:"58306",User:"root",Password:"REDACTED_cb25cac4607a",Database:name});if e!=nil{t.Fatal(e)};model.DB=runner;if e=runner.ImportSQL("goploy.sql");e!=nil{t.Fatal(e)};runner.Close();sql.Register("blind_goploy_mysql",blindGPDriver{&mysql.MySQLDriver{}});observed,e:=sql.Open("blind_goploy_mysql",base+name);if e!=nil{t.Fatal(e)};model.DB.DB=observed;t.Cleanup(func(){observed.Close();admin.Exec("DROP DATABASE "+name);admin.Close()});blindGPMarker="task.monitorTask(";fmt.Println("WINDOW_START");blindGPActive.Store(true);startMonitorTask();deadline:=time.Now().Add(time.Duration(n+10)*time.Second);for time.Now().Before(deadline){blindGPMu.Lock();q:=blindGPQ;blindGPMu.Unlock();if q>=n{break};time.Sleep(5*time.Millisecond)};ctx,cancel:=context.WithTimeout(context.Background(),5*time.Second);defer cancel();if e=Shutdown(ctx);e!=nil{t.Fatal(e)};blindGPActive.Store(false);fmt.Println("WINDOW_END");blindGPMu.Lock();defer blindGPMu.Unlock();if blindGPQ!=n{t.Fatalf("expected %d original timer calls, observed %d",n,blindGPQ)};b,_:=json.Marshal(map[string]any{"event":"summary","N":n,"target_read_queries":blindGPQ,"distinct_target_read_args":len(blindGPD),"target_calls":blindGPQ,"raw_loop_iterations":blindGPQ+1,"scope":"unchanged original one-second timer, empty actual monitor table, original mutex and Shutdown; stop-select iteration retained"});fmt.Println(string(b))}
