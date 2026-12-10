package writefreely
import (
 "context"
 "database/sql"
 "database/sql/driver"
 "encoding/json"
 "fmt"
 "net/http/httptest"
 "os"
 "runtime/debug"
 "strconv"
 "strings"
 "testing"
 "github.com/mattn/go-sqlite3"
 "github.com/writeas/web-core/auth"
 "github.com/writefreely/writefreely/config"
)
var blindActive bool
var blindReads int
var blindDistinct=map[string]bool{}
type blindDriver struct {driver.Driver}
type blindConn struct {driver.Conn}
func(d blindDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return blindConn{c},nil}
func blindSQL(q string,a any,e error){if !blindActive{return};st:=string(debug.Stack());target:=strings.Contains(st,"(*Collection).EmailSubsEnabled");if target{blindReads++;blindDistinct[fmt.Sprint(a)]=true};b,_:=json.Marshal(map[string]any{"event":"sql","sql":q,"args":a,"stack":st,"target":target,"error":fmt.Sprint(e)});fmt.Println(string(b))}
func(c blindConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){r,e:=c.Conn.(driver.QueryerContext).QueryContext(ctx,q,a);blindSQL(q,a,e);return r,e}
func(c blindConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){r,e:=c.Conn.(driver.ExecerContext).ExecContext(ctx,q,a);blindSQL(q,a,e);return r,e}
func TestDocumentRV012(t *testing.T){
 n,e:=strconv.Atoi(os.Getenv("DOC_N"));if e!=nil{t.Fatal(e)};sql.Register("blind_sqlite",blindDriver{&sqlite3.SQLiteDriver{}});db,e:=sql.Open("blind_sqlite",":memory:");if e!=nil{t.Fatal(e)};defer db.Close();db.SetMaxOpenConns(1)
 exec:=func(q string,a ...any){if _,e:=db.Exec(q,a...);e!=nil{t.Fatal(e)}}
 schema,e:=os.ReadFile("sqlite.sql");if e!=nil{t.Fatal(e)};exec(string(schema));exec("ALTER TABLE users ADD COLUMN status INTEGER NOT NULL DEFAULT 0");exec("ALTER TABLE collections ADD COLUMN post_signature TEXT NULL")
 exec("INSERT INTO users(id,username,password) VALUES(1,'blind','unused')")
 header:="Token 01234567-89ab-cdef-0123-456789abcdef";token:=auth.GetToken(header);if len(token)==0{t.Fatal("invalid fixture auth token")};exec("INSERT INTO accesstokens(token,user_id) VALUES(?,1)",token)
 claims:=make([]map[string]any,0,n)
 for i:=0;i<n;i++{alias:=fmt.Sprintf("blind-%d",i);id:=fmt.Sprintf("post%08d",i);edit:=fmt.Sprintf("edit-%d",i);exec("INSERT INTO collections(id,alias,title,description,privacy,owner_id,view_count) VALUES(?,?,?,'',1,1,0)",i+1,alias,alias);exec("INSERT INTO posts(id,modify_token,privacy,view_count,title,content) VALUES(?,?,0,0,'Title','Body')",id,edit);claims=append(claims,map[string]any{"id":id,"token":edit,"collection":alias})}
 body,_:=json.Marshal(claims);cfg:=&config.Config{};cfg.Database.Type="sqlite3";cfg.App.Host="http://localhost";cfg.App.Federation=false;cfg.Email.Domain="example.invalid";cfg.Email.MailgunPrivate="local-fixture-unused"
 app:=&App{db:&datastore{DB:db,driverName:driverSQLite},cfg:cfg};w:=httptest.NewRecorder();r:=httptest.NewRequest("POST","/api/posts/claim",strings.NewReader(string(body)));r.Header.Set("Authorization",header)
 fmt.Println("FIXTURE",string(body));fmt.Println("WINDOW_START");blindActive=true;e=addPost(app,w,r);blindActive=false;fmt.Println("WINDOW_END");if e!=nil{t.Fatal(e)};fmt.Println("RESPONSE",w.Code,w.Body.String());if w.Code!=200{t.Fatal("http status",w.Code)};var claimed int; if err:=db.QueryRow("SELECT COUNT(*) FROM posts WHERE collection_id IS NOT NULL").Scan(&claimed);err!=nil||claimed!=n{t.Fatal("claim postcondition",claimed,err)};if blindReads!=n{t.Fatalf("target reached %d of %d",blindReads,n)}
 b,_:=json.Marshal(map[string]any{"event":"summary","N":n,"target_read_queries":blindReads,"distinct_target_read_args":len(blindDistinct)});fmt.Println(string(b))
}

type blindStmt struct {driver.Stmt;q string}
func(c blindConn)Prepare(q string)(driver.Stmt,error){s,e:=c.Conn.Prepare(q);if e!=nil{return nil,e};return blindStmt{s,q},nil}
func(c blindConn)PrepareContext(ctx context.Context,q string)(driver.Stmt,error){s,e:=c.Conn.(driver.ConnPrepareContext).PrepareContext(ctx,q);if e!=nil{return nil,e};return blindStmt{s,q},nil}
func(s blindStmt)Exec(a []driver.Value)(driver.Result,error){r,e:=s.Stmt.Exec(a);blindSQL(s.q,a,e);return r,e}
func(s blindStmt)Query(a []driver.Value)(driver.Rows,error){r,e:=s.Stmt.Query(a);blindSQL(s.q,a,e);return r,e}
func(s blindStmt)ExecContext(ctx context.Context,a []driver.NamedValue)(driver.Result,error){r,e:=s.Stmt.(driver.StmtExecContext).ExecContext(ctx,a);blindSQL(s.q,a,e);return r,e}
func(s blindStmt)QueryContext(ctx context.Context,a []driver.NamedValue)(driver.Rows,error){r,e:=s.Stmt.(driver.StmtQueryContext).QueryContext(ctx,a);blindSQL(s.q,a,e);return r,e}
