package repo
import("context";"database/sql";"database/sql/driver";"encoding/json";"fmt";"os";"runtime/debug";"strconv";"strings";"testing";"entgo.io/ent/dialect";entsql "entgo.io/ent/dialect/sql";"modernc.org/sqlite";"github.com/sysadminsmedia/homebox/backend/internal/data/ent";_ "github.com/sysadminsmedia/homebox/backend/internal/data/ent/runtime";"github.com/sysadminsmedia/homebox/backend/internal/sys/config";"github.com/sysadminsmedia/homebox/backend/internal/core/services/reporting/eventbus")
const TARGET="(*AttachmentRepo).Delete"

var blindActive bool
var blindQ int
var blindDistinct=map[string]bool{}
type blindDriver struct{driver.Driver}
type blindConn struct{driver.Conn}
func(d blindDriver)Open(s string)(driver.Conn,error){c,e:=d.Driver.Open(s);if e!=nil{return nil,e};return blindConn{c},nil}
func(c blindConn)BeginTx(ctx context.Context,o driver.TxOptions)(driver.Tx,error){return c.Conn.(driver.ConnBeginTx).BeginTx(ctx,o)}
func blindSQL(q string,a any,e error){if !blindActive{return};st:=string(debug.Stack());target:=strings.Contains(st,TARGET);read:=strings.HasPrefix(strings.TrimSpace(strings.ToUpper(q)),"SELECT");if target&&read{blindQ++;blindDistinct[fmt.Sprint(a)]=true};b,_:=json.Marshal(map[string]any{"event":"sql","sql":q,"args":a,"stack":st,"target":target,"read":read,"error":fmt.Sprint(e)});fmt.Println(string(b))}
func(c blindConn)QueryContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Rows,error){r,e:=c.Conn.(driver.QueryerContext).QueryContext(ctx,q,a);blindSQL(q,a,e);return r,e}
func(c blindConn)ExecContext(ctx context.Context,q string,a []driver.NamedValue)(driver.Result,error){r,e:=c.Conn.(driver.ExecerContext).ExecContext(ctx,q,a);blindSQL(q,a,e);return r,e}

func TestBlindRV015(t *testing.T){n,e:=strconv.Atoi(os.Getenv("BLIND_N"));if e!=nil{t.Fatal(e)};sql.Register("blind_sqlite",blindDriver{&sqlite.Driver{}});raw,e:=sql.Open("blind_sqlite",":memory:?_pragma=foreign_keys(1)");if e!=nil{t.Fatal(e)};raw.SetMaxOpenConns(1);cl:=ent.NewClient(ent.Driver(entsql.OpenDB(dialect.SQLite,raw)));defer cl.Close();ctx:=context.Background();if e=cl.Schema.Create(ctx);e!=nil{t.Fatal(e)};g,e:=cl.Group.Create().SetName("blind group").Save(ctx);if e!=nil{t.Fatal(e)};entity,e:=cl.Entity.Create().SetName("blind item").SetGroup(g).Save(ctx);if e!=nil{t.Fatal(e)};for i:=0;i<n;i++{if _,e=cl.Attachment.Create().SetEntity(entity).SetTitle(fmt.Sprintf("link%d",i)).SetPath(fmt.Sprintf("https://example.invalid/%d",i)).SetMimeType(MimeTypeLinkURL).Save(ctx);e!=nil{t.Fatal(e)}};repos:=New(cl,eventbus.New(),config.Storage{},"",config.Thumbnail{},nil);fmt.Println("WINDOW_START");blindActive=true;e=repos.Entities.DeleteByGroup(ctx,g.ID,entity.ID);blindActive=false;fmt.Println("WINDOW_END");if e!=nil{t.Fatal(e)};count,e:=cl.Attachment.Query().Count(ctx);if e!=nil||count!=0{t.Fatalf("remaining %d err %v",count,e)};b,_:=json.Marshal(map[string]any{"event":"summary","N":n,"target_read_queries":blindQ,"distinct_target_read_args":len(blindDistinct),"branch":"valid supported external link attachments; no network fetch or file removal"});fmt.Println(string(b))}
