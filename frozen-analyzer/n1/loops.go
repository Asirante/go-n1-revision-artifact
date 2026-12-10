package n1

import (
	"go/ast"
	"go/token"
	"strings"

	"golang.org/x/tools/go/ssa"
)

// ssaLoop은 back edge로 찾은 자연 루프다.
type ssaLoop struct {
	header *ssa.BasicBlock
	blocks []bool // 블록 Index -> 몸체 여부
	size   int
}

// findLoops는 fn의 자연 루프와, 블록마다 그 블록을 포함하는 가장 안쪽 루프를 돌려준다.
// back edge: latch -> header 이고 header가 latch를 지배한다.
func findLoops(fn *ssa.Function) (loops []*ssaLoop, innermost []*ssaLoop) {
	n := len(fn.Blocks)
	byHeader := map[*ssa.BasicBlock]*ssaLoop{}
	for _, b := range fn.Blocks {
		for _, h := range b.Succs {
			if !h.Dominates(b) {
				continue
			}
			l := byHeader[h]
			if l == nil {
				l = &ssaLoop{header: h, blocks: make([]bool, n)}
				l.blocks[h.Index] = true
				byHeader[h] = l
				loops = append(loops, l)
			}
			// latch에서 거꾸로 header를 지나지 않고 닿는 블록
			stack := []*ssa.BasicBlock{b}
			for len(stack) > 0 {
				x := stack[len(stack)-1]
				stack = stack[:len(stack)-1]
				if l.blocks[x.Index] {
					continue
				}
				l.blocks[x.Index] = true
				stack = append(stack, x.Preds...)
			}
		}
	}
	innermost = make([]*ssaLoop, n)
	for _, l := range loops {
		for _, in := range l.blocks {
			if in {
				l.size++
			}
		}
	}
	for _, l := range loops {
		for i, in := range l.blocks {
			if in && (innermost[i] == nil || l.size < innermost[i].size) {
				innermost[i] = l
			}
		}
	}
	return loops, innermost
}

// loopInfo는 SSA 루프에 대응하는 소스 위치와 반복 대상 종류다.
type loopInfo struct {
	pos    token.Pos
	kind   string
	header string
	gen    bool // 생성 코드 파일
}

func (p *Program) describeLoop(fn *ssa.Function, l *ssaLoop) loopInfo {
	var positions []token.Pos
	chanRecv := false
	for i, in := range l.blocks {
		if !in {
			continue
		}
		for _, instr := range fn.Blocks[i].Instrs {
			// Phi와 DebugRef는 변수 선언 위치를 가지므로 반복문 밖을 가리킬 수 있다
			switch instr.(type) {
			case *ssa.Phi, *ssa.DebugRef:
			default:
				if pos := instr.Pos(); pos.IsValid() {
					positions = append(positions, pos)
				}
			}
			switch x := instr.(type) {
			case *ssa.Select:
				chanRecv = true
			case *ssa.UnOp:
				if x.Op == token.ARROW {
					chanRecv = true
				}
			}
		}
	}
	info := loopInfo{kind: "other"}
	var fi *fileIndex
	if len(positions) > 0 {
		fi = p.idx.file(p.Fset, positions[0])
	} else {
		fi = p.idx.file(p.Fset, fn.Pos())
	}
	if fi == nil {
		info.pos = fn.Pos()
		return info
	}
	info.gen = fi.generated
	st := fi.astLoop(positions)
	if st == nil {
		info.pos = fn.Pos()
		info.header = "goto"
		return info
	}
	info.pos = st.Pos()
	switch s := st.(type) {
	case *ast.RangeStmt:
		info.kind = rangeKind(fi.info, s.X)
		info.header = "range " + p.nodeStr(s.X)
	case *ast.ForStmt:
		info.kind = "for"
		if chanRecv {
			info.kind = "for-chan-recv"
		}
		info.header = "for"
		if s.Init != nil || s.Cond != nil || s.Post != nil {
			info.header = "for " + p.nodeStr(s.Init) + "; " + p.nodeStr(s.Cond) + "; " + p.nodeStr(s.Post)
		}
	}
	return info
}

// describeRangeFunc는 range-over-func yield 함수에 대응하는 range 문을 설명한다.
func (p *Program) describeRangeFunc(fn *ssa.Function) loopInfo {
	info := loopInfo{kind: "func", pos: fn.Pos()}
	rs, ok := fn.Syntax().(*ast.RangeStmt)
	if !ok {
		return info
	}
	info.pos = rs.Pos()
	info.header = "range " + p.nodeStr(rs.X)
	if fi := p.idx.file(p.Fset, rs.Pos()); fi != nil {
		info.gen = fi.generated
		info.kind = rangeKind(fi.info, rs.X)
	}
	return info
}

func (p *Program) nodeStr(n ast.Node) string {
	if n == nil || (n.Pos() == token.NoPos) {
		return ""
	}
	start, end := p.Fset.Position(n.Pos()), p.Fset.Position(n.End())
	src := p.idx.source(start.Filename)
	if src == nil || end.Offset > len(src) || start.Offset > end.Offset {
		return ""
	}
	s := strings.Join(strings.Fields(string(src[start.Offset:end.Offset])), " ")
	if len(s) > 120 {
		s = s[:120] + "…"
	}
	return s
}
