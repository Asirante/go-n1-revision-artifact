package main
import("database/sql";"fmt";"os";"regexp";_ "github.com/lib/pq")
func main(){if len(os.Args)!=3||!regexp.MustCompile(`^rv066_bootstrap_[0-9]+$`).MatchString(os.Args[2]){panic("invalid isolated fixture database")};db,e:=sql.Open("postgres","host=127.0.0.1 port=58432 user=postgres password=review-local-only sslmode=disable dbname=review");if e!=nil{panic(e)};defer db.Close();op:=os.Args[1];if op!="CREATE"&&op!="DROP"{panic("invalid op")};_,e=db.Exec(fmt.Sprintf("%s DATABASE %s",op,os.Args[2]));if e!=nil{panic(e)}}
