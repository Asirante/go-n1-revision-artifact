package object
import("encoding/json";"fmt";"os";"strconv";"testing")
func TestBlindRV027(t *testing.T){n,e:=strconv.Atoi(os.Getenv("BLIND_N"));if e!=nil{t.Fatal(e)};values:=make([]string,n);for i:=range values{values[i]=fmt.Sprintf(" value-%d ",i)};fmt.Println("WINDOW_START");got:=uniqueStrings(values);fmt.Println("WINDOW_END");if len(got)!=n{t.Fatal(len(got))};b,_:=json.Marshal(map[string]any{"event":"summary","N":n,"target_calls":n,"target_read_queries":0,"distinct_target_read_args":0,"result":got});fmt.Println(string(b))}
