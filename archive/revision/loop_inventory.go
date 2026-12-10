// Syntax inventory only. A literal or local condition is a review lead, not a proved runtime bound.
package main
import("encoding/json";"go/ast";"go/parser";"go/token";"os";"path/filepath")
type Entry struct { File string `json:"file"`; Line int `json:"line"`; End int `json:"end"`; Kind string `json:"kind"`; Header string `json:"header"`; LiteralElements *int `json:"literal_elements,omitempty"` }
func main(){
 root:=os.Args[1];var entries []Entry;var failures []string
 filepath.WalkDir(root,func(path string,d os.DirEntry,e error)error{
  if e!=nil {failures=append(failures,e.Error());return nil};if d.IsDir()||filepath.Ext(path)!=".go"{return nil}
  fset:=token.NewFileSet();b,e:=os.ReadFile(path);if e!=nil{failures=append(failures,e.Error());return nil};f,e:=parser.ParseFile(fset,path,b,0);if e!=nil{failures=append(failures,e.Error());return nil}
  ast.Inspect(f,func(n ast.Node)bool{
   var body *ast.BlockStmt;kind:="";var literal *int
   switch x:=n.(type){case *ast.RangeStmt:body=x.Body;kind="range";if c,ok:=x.X.(*ast.CompositeLit);ok{v:=len(c.Elts);literal=&v};case *ast.ForStmt:body=x.Body;kind="for";default:return true}
   rel,_:=filepath.Rel(root,path);a:=fset.Position(n.Pos());z:=fset.Position(body.Lbrace)
   entries=append(entries,Entry{filepath.ToSlash(rel),a.Line,fset.Position(n.End()).Line,kind,string(b[a.Offset:z.Offset]),literal});return true
  });return nil
 });json.NewEncoder(os.Stdout).Encode(map[string]any{"loops":entries,"errors":failures})
}
