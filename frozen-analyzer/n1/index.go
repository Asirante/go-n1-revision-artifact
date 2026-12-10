package n1

import (
	"go/ast"
	"go/token"
	"go/types"
	"os"
	"regexp"
	"sort"

	"golang.org/x/tools/go/packages"
)

// astIndex는 주 모듈 소스에서 보고용 위치를 찾기 위한 색인이다.
type astIndex struct {
	calls map[token.Pos]*ast.CallExpr // 여는 괄호 위치 -> 호출식
	files map[*token.File]*fileIndex
	src   map[string][]byte
}

// source는 보고용 식 문자열을 만들기 위해 파일 내용을 읽어 둔다.
func (idx *astIndex) source(name string) []byte {
	if b, ok := idx.src[name]; ok {
		return b
	}
	b, _ := os.ReadFile(name)
	idx.src[name] = b
	return b
}

type fileIndex struct {
	generated bool
	info      *types.Info
	loops     []ast.Stmt // *ast.ForStmt, *ast.RangeStmt (Pos 순)
}

var genRe = regexp.MustCompile(`^// Code generated .* DO NOT EDIT\.$`)

func isGenerated(f *ast.File) bool {
	for _, cg := range f.Comments {
		if cg.Pos() > f.Package {
			break
		}
		for _, c := range cg.List {
			if genRe.MatchString(c.Text) {
				return true
			}
		}
	}
	return false
}

func buildIndex(fset *token.FileSet, pkgs []*packages.Package) *astIndex {
	idx := &astIndex{calls: map[token.Pos]*ast.CallExpr{}, files: map[*token.File]*fileIndex{}, src: map[string][]byte{}}
	for _, p := range pkgs {
		for _, f := range p.Syntax {
			tf := fset.File(f.Pos())
			if tf == nil {
				continue
			}
			fi := &fileIndex{generated: isGenerated(f), info: p.TypesInfo}
			ast.Inspect(f, func(n ast.Node) bool {
				switch n := n.(type) {
				case *ast.CallExpr:
					idx.calls[n.Lparen] = n
				case *ast.ForStmt:
					fi.loops = append(fi.loops, n)
				case *ast.RangeStmt:
					fi.loops = append(fi.loops, n)
				}
				return true
			})
			sort.Slice(fi.loops, func(i, j int) bool { return fi.loops[i].Pos() < fi.loops[j].Pos() })
			idx.files[tf] = fi
		}
	}
	return idx
}

func (idx *astIndex) file(fset *token.FileSet, pos token.Pos) *fileIndex {
	if !pos.IsValid() {
		return nil
	}
	return idx.files[fset.File(pos)]
}

// astLoop은 positions를 모두 포함하는 가장 작은 for/range 문을 찾는다.
// 모두 포함하는 문이 없으면 가장 많이 포함하는 문(같으면 작은 것)을 고른다.
func (fi *fileIndex) astLoop(positions []token.Pos) ast.Stmt {
	var best ast.Stmt
	bestCnt, bestSize := 0, token.Pos(0)
	for _, l := range fi.loops {
		cnt := 0
		for _, p := range positions {
			if l.Pos() <= p && p < l.End() {
				cnt++
			}
		}
		if cnt == 0 {
			continue
		}
		size := l.End() - l.Pos()
		if cnt > bestCnt || (cnt == bestCnt && size < bestSize) {
			best, bestCnt, bestSize = l, cnt, size
		}
	}
	return best
}

// rangeKind는 range 대상 식의 타입으로 반복 대상 종류를 정한다.
func rangeKind(info *types.Info, x ast.Expr) string {
	if x == nil {
		return "other"
	}
	t := info.TypeOf(x)
	if t == nil {
		return "other"
	}
	if tp, ok := types.Unalias(t).(*types.TypeParam); ok {
		t = tp.Constraint()
	}
	u := t.Underlying()
	if p, ok := u.(*types.Pointer); ok {
		u = p.Elem().Underlying()
	}
	switch u := u.(type) {
	case *types.Slice:
		return "slice"
	case *types.Array:
		return "array"
	case *types.Map:
		return "map"
	case *types.Chan:
		return "channel"
	case *types.Signature:
		return "func"
	case *types.Basic:
		if u.Info()&types.IsString != 0 {
			return "string"
		}
		if u.Info()&types.IsInteger != 0 {
			return "int"
		}
	}
	return "other"
}
