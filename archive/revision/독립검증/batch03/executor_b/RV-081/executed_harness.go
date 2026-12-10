package postgres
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
 "testing"
 "github.com/lib/pq"
)
var blindActive bool
var blindSurrounding int
var blindQ int
var blindDistinct=map[string]bool{}
type blindDriver struct{driver.Driver}
type blindConn struct{driver.Conn}
func(d blindDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return blindConn{c},nil}
func(c blindConn)BeginTx(ctx context.Context,o driver.TxOptions)(driver.Tx,error){return c.Conn.(driver.ConnBeginTx).BeginTx(ctx,o)}
func blindSQL(q string,a any,e error){if !blindActive{return};blindSurrounding++;st:=string(debug.Stack());target:=strings.Contains(st,"readPostgresMemoSpaceState")&&strings.Contains(st,"attachment_delete.go:96");if target{blindQ++;blindDistinct[fmt.Sprint(a)]=true};b,_:=json.Marshal(map[string]any{"event":"sql","sql":q,"args":a,"stack":string(debug.Stack()),"target":target,"read":true,"error":fmt.Sprint(e)});fmt.Println(string(b))}
func(c blindConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){r,e:=c.Conn.(driver.QueryerContext).QueryContext(ctx,q,a);blindSQL(q,a,e);return r,e}
func(c blindConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){r,e:=c.Conn.(driver.ExecerContext).ExecContext(ctx,q,a);blindSQL(q,a,e);return r,e}
func TestBlindRV081(t *testing.T){
 n,e:=strconv.Atoi(os.Getenv("BLIND_N"));if e!=nil{t.Fatal(e)};dsn:="host=127.0.0.1 port=58432 user=postgres password=review-local-only sslmode=disable dbname=";admin,e:=sql.Open("postgres",dsn+"review");if e!=nil{t.Fatal(e)};defer admin.Close();name:=fmt.Sprintf("rv081_%d",os.Getpid());if _,e=admin.Exec("CREATE DATABASE "+name);e!=nil{t.Fatal(e)};defer admin.Exec("DROP DATABASE "+name)
 sql.Register("blind_postgres",blindDriver{&pq.Driver{}});db,e:=sql.Open("blind_postgres",dsn+name);if e!=nil{t.Fatal(e)};defer db.Close();exec:=func(q string,a ...any){if _,e:=db.Exec(q,a...);e!=nil{t.Fatal(e)}};schema,e:=os.ReadFile("store/migration/postgres/LATEST.sql");if e!=nil{t.Fatal(e)};exec(string(schema));exec("INSERT INTO \"user\"(id,username,password_hash,avatar_url) VALUES(1,'blind','unused','')")
 ids:=make([]int32,n);expected:=map[int32]string{};for i:=0;i<n;i++{ids[i]=int32(i+1);expected[ids[i]]="body";exec("INSERT INTO space(id,uid,title) VALUES($1,$2,'blind')",i+1,fmt.Sprintf("space-%d",i));exec("INSERT INTO space_member(space_id,user_id,status,role) VALUES($1,1,'ACTIVE','ADMIN')",i+1);exec("INSERT INTO memo(id,uid,creator_id,content,visibility,space_id) VALUES($1,$2,1,'body','PRIVATE',$1)",i+1,fmt.Sprintf("memo-%d",i))}
 tx,e:=db.BeginTx(context.Background(),nil);if e!=nil{t.Fatal(e)};defer tx.Rollback();fmt.Println("WINDOW_START");blindActive=true;e=authorizePostgresAttachmentMutation(context.Background(),tx,1,false,ids,expected);blindActive=false;fmt.Println("WINDOW_END");if e!=nil{t.Fatal(e)};if e=tx.Commit();e!=nil{t.Fatal(e)}
 b,_:=json.Marshal(map[string]any{"event":"summary","N":n,"surrounding_read_queries":blindSurrounding,"target_read_queries":blindQ,"distinct_target_read_args":len(blindDistinct),"target_reachability":"Original attachment_delete.go:96 and real memo space state reads; legitimate author plus active membership"});fmt.Println(string(b))
}
