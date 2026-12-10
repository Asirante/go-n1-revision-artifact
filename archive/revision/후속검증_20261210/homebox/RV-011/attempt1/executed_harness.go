package services

import (
 "context"
 "database/sql"
 "database/sql/driver"
 "encoding/json"
 "fmt"
 "os"
 "runtime/debug"
 "strconv"
 "strings"
 "sync"
 "testing"

 "entgo.io/ent/dialect"
 entsql "entgo.io/ent/dialect/sql"
 "modernc.org/sqlite"
 "github.com/sysadminsmedia/homebox/backend/internal/data/ent"
 _ "github.com/sysadminsmedia/homebox/backend/internal/data/ent/runtime"
 "github.com/sysadminsmedia/homebox/backend/internal/data/repo"
 "github.com/sysadminsmedia/homebox/backend/internal/sys/config"
 "github.com/sysadminsmedia/homebox/backend/internal/core/services/reporting/eventbus"
)

type followObservation struct {mu sync.Mutex; active bool; target string; reads int; writes int; all int; distinct map[string]bool}
func (o *followObservation) record(q string,a any,e error) {
 o.mu.Lock();defer o.mu.Unlock();if !o.active{return}
 stack:=string(debug.Stack());target:=strings.Contains(stack,o.target)
 read:=strings.HasPrefix(strings.TrimSpace(strings.ToUpper(q)),"SELECT")
 o.all++;if target {if read{o.reads++;key,_:=json.Marshal(a);o.distinct[string(key)]=true}else{o.writes++}}
 raw,_:=json.Marshal(map[string]any{"event":"sql","sequence":o.all,"sql":q,"args":a,"stack":stack,"target":target,"read":read,"error":fmt.Sprint(e)})
 fmt.Println(string(raw))
}
func(o *followObservation)setActive(active bool){o.mu.Lock();o.active=active;o.mu.Unlock()}
type followDriver struct {driver.Driver;o *followObservation}
type followConn struct {driver.Conn;o *followObservation}
type followStmt struct {driver.Stmt;o *followObservation;q string}
func(d followDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return followConn{c,d.o},nil}
func(c followConn)BeginTx(ctx context.Context,o driver.TxOptions)(driver.Tx,error){return c.Conn.(driver.ConnBeginTx).BeginTx(ctx,o)}
func(c followConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){r,e:=c.Conn.(driver.QueryerContext).QueryContext(ctx,q,a);c.o.record(q,a,e);return r,e}
func(c followConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){r,e:=c.Conn.(driver.ExecerContext).ExecContext(ctx,q,a);c.o.record(q,a,e);return r,e}
func(c followConn)Prepare(q string)(driver.Stmt,error){s,e:=c.Conn.Prepare(q);if e!=nil{return nil,e};return followStmt{s,c.o,q},nil}
func(c followConn)PrepareContext(ctx context.Context,q string)(driver.Stmt,error){s,e:=c.Conn.(driver.ConnPrepareContext).PrepareContext(ctx,q);if e!=nil{return nil,e};return followStmt{s,c.o,q},nil}
func(s followStmt)Exec(a []driver.Value)(driver.Result,error){r,e:=s.Stmt.Exec(a);s.o.record(s.q,a,e);return r,e}
func(s followStmt)Query(a []driver.Value)(driver.Rows,error){r,e:=s.Stmt.Query(a);s.o.record(s.q,a,e);return r,e}
func(s followStmt)ExecContext(ctx context.Context,a []driver.NamedValue)(driver.Result,error){r,e:=s.Stmt.(driver.StmtExecContext).ExecContext(ctx,a);s.o.record(s.q,a,e);return r,e}
func(s followStmt)QueryContext(ctx context.Context,a []driver.NamedValue)(driver.Rows,error){r,e:=s.Stmt.(driver.StmtQueryContext).QueryContext(ctx,a);s.o.record(s.q,a,e);return r,e}

func followImport(t *testing.T,packet string){
 n,e:=strconv.Atoi(os.Getenv("FOLLOWUP_N"));if e!=nil||n<1{t.Fatal("invalid N",e)}
 target:="(*EntityRepository).CheckRef";if packet=="RV-046"{target="services.entityServiceTracer"}
 o:=&followObservation{target:target,distinct:map[string]bool{}}
 sql.Register("followup_sqlite",followDriver{&sqlite.Driver{},o})
 raw,e:=sql.Open("followup_sqlite",":memory:?_pragma=foreign_keys(1)");if e!=nil{t.Fatal(e)};raw.SetMaxOpenConns(1)
 client:=ent.NewClient(ent.Driver(entsql.OpenDB(dialect.SQLite,raw)));defer client.Close()
 if client.Sql()!=raw{t.Fatal("concrete Ent driver/SQL identity not retained")}
 ctx:=context.Background();if e=client.Schema.Create(ctx);e!=nil{t.Fatal(e)}
 group,e:=client.Group.Create().SetName("Followup local group").Save(ctx);if e!=nil{t.Fatal(e)}
 bus:=eventbus.New();busctx,cancel:=context.WithCancel(ctx);defer cancel();go bus.Run(busctx)
 repos:=repo.New(client,bus,config.Storage{},"",config.Thumbnail{},nil)
 svc:=EntityService{repo:repos,filepath:t.TempDir(),autoIncrementAssetID:false}
 var input strings.Builder
 if packet=="RV-011"{
  input.WriteString("HB.name,HB.import_ref,HB.quantity,HB.location\n")
  for i:=0;i<n;i++{fmt.Fprintf(&input,"Followup item %d,followup-ref-%d,1,Followup Room\n",i,i)}
 }else{
  input.WriteString("HB.name,HB.tags,HB.quantity,HB.location\n")
  for i:=0;i<n;i++{fmt.Fprintf(&input,"Followup item %d,followup-tag-%d,1,Followup Room\n",i,i)}
 }
 fixture,_:=json.Marshal(map[string]any{"event":"fixture","packet_id":packet,"N":n,"csv":input.String(),"concrete_ent_driver":true});fmt.Println(string(fixture))
 fmt.Println("WINDOW_START");o.setActive(true);finished,e:=svc.CsvImport(ctx,group.ID,strings.NewReader(input.String()));o.setActive(false);fmt.Println("WINDOW_END")
 if e!=nil{t.Fatal(e)};if finished!=n{t.Fatalf("imported %d expected %d",finished,n)}
 persisted,e:=client.Entity.Query().Count(ctx);if e!=nil{t.Fatal(e)};if persisted!=n+1{t.Fatalf("entities=%d expected=%d including one location",persisted,n+1)}
 tagcount,e:=client.Tag.Query().Count(ctx);if e!=nil{t.Fatal(e)};if packet=="RV-046"&&tagcount!=n{t.Fatalf("tags=%d expected=%d",tagcount,n)}
 row,_:=json.Marshal(map[string]any{"event":"summary","packet_id":packet,"N":n,"finished":finished,"persisted_entities":persisted,"tags":tagcount,"target_read_queries":o.reads,"target_nonread_queries":o.writes,"distinct_target_read_args":len(o.distinct),"all_window_sql":o.all,"target_stack_match":target});fmt.Println(string(row))
}
func TestFollowupRV011(t *testing.T){followImport(t,"RV-011")}
func TestFollowupRV046(t *testing.T){followImport(t,"RV-046")}
