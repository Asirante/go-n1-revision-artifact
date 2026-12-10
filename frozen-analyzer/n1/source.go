package n1

import (
	"go/token"
	"go/types"
	"sort"
	"strings"

	"golang.org/x/tools/go/ssa"

	"github.com/placeholder/go-n1/analyzer/sinks"
)

// 기준3(반복 횟수가 커질 수 있는가) 판별: range 대상의 출처를 거꾸로 추적한다.
// 코드 고정 목록(복합 리터럴, 상수, 초기화에서만 채우는 전역)만 기준3 X로 본다. 설계는 docs/analyzer-design.md 7.3절.

type srcKind uint8

// 합칠 때는 큰 쪽을 쓴다: 늘어날 수 있는 출처가 하나라도 있으면 고정 목록이 아니다.
const (
	srNone     srcKind = iota // 빈 값(nil, 길이 0)
	srFixed                   // 코드 고정 목록
	srUnknown                 // 불명
	srExternal                // 외부 시스템에서 가져온 데이터
	srRequest                 // 요청 입력
	srDB                      // DB 조회 결과
)

var srcKindNames = []string{"none", "fixed", "unknown", "external", "request", "db"}

func (k srcKind) String() string { return srcKindNames[k] }

type sres struct {
	k   srcKind
	why string // 불명의 첫 원인, 또는 판정 근거
}

func (a sres) join(b sres) sres {
	if b.k > a.k {
		return b
	}
	return a
}

type c3Result struct {
	Kind srcKind
	Note string
}

type sframe struct {
	fn      *ssa.Function
	parent  *sframe
	site    ssa.CallInstruction // 피호출 함수 프레임: parent 안의 호출
	mc      *ssa.MakeClosure    // 클로저 프레임: parent 안에서 만든 명령
	callers int                 // 호출자 쪽으로 올라간 단계
	callee  int                 // 반환값을 따라 들어간 단계
}

type stracer struct {
	d      *detector
	memo   map[skey]sres
	busy   map[skey]bool
	frames map[*ssa.Function]*sframe
	steps  int
}

type skey struct {
	fr  *sframe
	v   ssa.Value
	mem bool
}

const (
	maxCallerDepth = 3
	maxCallers     = 12
	maxCalleeDepth = 2
	maxSrcSteps    = 50000
)

func (d *detector) newTracer() *stracer {
	return &stracer{d: d, memo: map[skey]sres{}, busy: map[skey]bool{}, frames: map[*ssa.Function]*sframe{}}
}

// top은 fn의 바깥 프레임(호출자 추적의 시작점)이다. 클로저면 감싼 함수 프레임을 parent로 둔다.
func (t *stracer) top(fn *ssa.Function, callers int) *sframe {
	if f := t.frames[fn]; f != nil && f.callers <= callers {
		return f
	}
	f := &sframe{fn: fn, callers: callers}
	if fn.Parent() != nil {
		f.parent = t.top(fn.Parent(), callers)
		f.mc = findMakeClosure(fn.Parent(), fn)
	}
	t.frames[fn] = f
	return f
}

// loopSource는 반복문 lc의 반복 대상과 그 출처다.
func (t *stracer) loopSource(lc *loopCtx) c3Result {
	target, fr := t.target(lc)
	if target == nil {
		return c3Result{Kind: srUnknown, Note: "no-target"}
	}
	lc.target = target
	r := t.src(target, fr)
	if r.k == srNone {
		r = sres{srUnknown, "empty"}
	}
	return c3Result{Kind: r.k, Note: r.why}
}

// target은 SSA에서 반복 대상 값을 찾는다.
//   - range-over-func: 바깥 함수에서 yield 함수를 넘겨 부르는 반복자 함수 값
//   - slice/array/카운터 for: 머리 phi를 인덱스로 쓰는 IndexAddr/Index의 대상
//   - map/string: 머리의 Next → Range.X
//   - for rows.Next(): 머리에서 부르는 Next의 수신자
//   - 그 밖의 카운터 for(range int 포함): 머리 phi와 비교하는 상한
func (t *stracer) target(lc *loopCtx) (ssa.Value, *sframe) {
	if lc.yield {
		outer := lc.fn.Parent()
		fr := t.top(outer, 0)
		for _, b := range outer.Blocks {
			for _, instr := range b.Instrs {
				site, ok := instr.(ssa.CallInstruction)
				if !ok {
					continue
				}
				for _, a := range site.Common().Args {
					if a == lc.fn || (isMakeClosureOf(a, lc.fn)) {
						return site.Common().Value, fr
					}
				}
			}
		}
		return nil, nil
	}
	fr := t.top(lc.fn, 0)
	h := lc.loop.header
	// 머리 phi, 또는 머리에서 phi ± 1로 만든 값(range 문의 인덱스는 phi+1이다)
	isHeaderPhi := func(v ssa.Value) bool {
		if b, ok := v.(*ssa.BinOp); ok && b.Block() == h && (b.Op == token.ADD || b.Op == token.SUB) {
			v = b.X
		}
		p, ok := v.(*ssa.Phi)
		return ok && p.Block() == h
	}
	for i, in := range lc.loop.blocks {
		if !in {
			continue
		}
		for _, instr := range lc.fn.Blocks[i].Instrs {
			switch x := instr.(type) {
			case *ssa.IndexAddr:
				if isHeaderPhi(x.Index) {
					return x.X, fr
				}
			case *ssa.Index:
				if isHeaderPhi(x.Index) {
					return x.X, fr
				}
			}
		}
	}
	for _, instr := range h.Instrs {
		if n, ok := instr.(*ssa.Next); ok {
			if r, ok := n.Iter.(*ssa.Range); ok {
				return r.X, fr
			}
		}
	}
	for _, instr := range h.Instrs {
		if call, ok := instr.(*ssa.Call); ok && calleeName(call.Common()) == "Next" {
			if recv, _ := recvArgs(call.Common()); recv != nil {
				return recv, fr
			}
		}
	}
	for _, instr := range h.Instrs {
		if b, ok := instr.(*ssa.BinOp); ok {
			switch b.Op {
			case token.LSS, token.LEQ, token.GTR, token.GEQ:
				if isHeaderPhi(b.X) {
					return b.Y, fr
				}
				if isHeaderPhi(b.Y) {
					return b.X, fr
				}
			}
		}
	}
	return nil, nil
}

func isMakeClosureOf(v ssa.Value, fn *ssa.Function) bool {
	mc, ok := v.(*ssa.MakeClosure)
	return ok && mc.Fn == fn
}

func (t *stracer) src(v ssa.Value, fr *sframe) sres {
	if v == nil {
		return sres{srNone, ""}
	}
	k := skey{fr, v, false}
	if r, ok := t.memo[k]; ok {
		return r
	}
	if t.busy[k] {
		return sres{srNone, ""}
	}
	t.steps++
	if t.steps > maxSrcSteps {
		return sres{srUnknown, "budget"}
	}
	t.busy[k] = true
	r := t.srcInner(v, fr)
	delete(t.busy, k)
	t.memo[k] = r
	return r
}

func (t *stracer) srcInner(v ssa.Value, fr *sframe) sres {
	if k := typeKind(v.Type(), 0); k != srNone {
		return sres{k, "type:" + typeName(v.Type())}
	}
	switch v := v.(type) {
	case *ssa.Const:
		if v.Value == nil {
			return sres{srNone, ""}
		}
		return sres{srFixed, "const"}
	case *ssa.Function:
		return sres{srUnknown, "func-value"}
	case *ssa.Builtin:
		return sres{srNone, ""}
	case *ssa.Global:
		return t.global(v)
	case *ssa.Parameter:
		return t.param(v, fr)
	case *ssa.FreeVar:
		if b, pf := t.binding(v, fr); b != nil {
			return t.src(b, pf)
		}
		return sres{srUnknown, "freevar"}
	case *ssa.Phi:
		r := sres{srNone, ""}
		for _, x := range v.Edges {
			r = r.join(t.src(x, fr))
		}
		return r
	case *ssa.UnOp:
		switch v.Op {
		case token.MUL:
			return t.mem(v.X, fr)
		case token.ARROW:
			return sres{srUnknown, "channel"}
		}
		return t.src(v.X, fr)
	case *ssa.Call:
		return t.call(v, 0, fr)
	case *ssa.Extract:
		if call, ok := v.Tuple.(*ssa.Call); ok {
			return t.call(call, v.Index, fr)
		}
		return t.src(v.Tuple, fr)
	case *ssa.Slice:
		if al, ok := v.X.(*ssa.Alloc); ok && al.Comment == "varargs" && appendsTo(v) {
			// append(xs, a, b): 목록은 반복해 덧붙이며 자라므로 개수가 아니라 덧붙인 원소의 출처를 본다.
			// 그 밖의 가변 인자 f(a, b)는 인자 개수가 코드에 정해져 있다(아래 리터럴과 같음).
			return t.writers(al, fr)
		}
		if al, ok := v.X.(*ssa.Alloc); ok && isArrayPtr(al.Type()) {
			// 복합 리터럴 []T{…}: 원소 개수가 코드에 정해져 있다
			r := sres{srFixed, "literal"}
			if v.High != nil {
				r = r.join(t.src(v.High, fr))
			}
			return r
		}
		return t.src(v.X, fr)
	case *ssa.MakeSlice:
		if c, ok := v.Len.(*ssa.Const); ok && c.Int64() == 0 {
			return sres{srNone, ""}
		}
		return t.src(v.Len, fr)
	case *ssa.MakeMap:
		return t.mapKeys(v, fr)
	case *ssa.Alloc:
		return t.mem(v, fr)
	case *ssa.MakeClosure:
		r := sres{srNone, ""}
		for _, b := range v.Bindings {
			r = r.join(t.src(b, fr))
		}
		if r.k == srNone {
			return sres{srUnknown, "closure"}
		}
		return r
	case *ssa.Field:
		return t.src(v.X, fr)
	case *ssa.FieldAddr:
		return t.mem(v, fr)
	case *ssa.IndexAddr:
		return t.mem(v, fr)
	case *ssa.Index:
		return t.src(v.X, fr)
	case *ssa.Lookup:
		return t.src(v.X, fr)
	case *ssa.Range:
		return t.src(v.X, fr)
	case *ssa.Next:
		return t.src(v.Iter, fr)
	case *ssa.TypeAssert:
		return t.src(v.X, fr)
	case *ssa.Convert:
		return t.src(v.X, fr)
	case *ssa.ChangeType:
		return t.src(v.X, fr)
	case *ssa.ChangeInterface:
		return t.src(v.X, fr)
	case *ssa.MakeInterface:
		return t.src(v.X, fr)
	case *ssa.SliceToArrayPointer:
		return t.src(v.X, fr)
	case *ssa.BinOp:
		return t.src(v.X, fr).join(t.src(v.Y, fr))
	}
	return sres{srUnknown, "value"}
}

// appendsTo는 가변 인자 슬라이스 v를 append에 넘기는지 본다.
func appendsTo(v *ssa.Slice) bool {
	for _, ref := range *v.Referrers() {
		if call, ok := ref.(*ssa.Call); ok {
			if b, ok := call.Call.Value.(*ssa.Builtin); ok && b.Name() == "append" {
				return true
			}
		}
	}
	return false
}

func isArrayPtr(t types.Type) bool {
	p, ok := t.Underlying().(*types.Pointer)
	if !ok {
		return false
	}
	_, ok = p.Elem().Underlying().(*types.Array)
	return ok
}

func (t *stracer) binding(v *ssa.FreeVar, fr *sframe) (ssa.Value, *sframe) {
	if fr.mc == nil || fr.parent == nil || fr.mc.Parent() != fr.parent.fn {
		return nil, nil
	}
	for i, fv := range fr.fn.FreeVars {
		if fv == v && i < len(fr.mc.Bindings) {
			return fr.mc.Bindings[i], fr.parent
		}
	}
	return nil, nil
}

// param은 매개변수의 출처다: 피호출 함수 프레임이면 호출 인자, 아니면 호출 그래프의 호출자들(최대 3단계, 12곳).
func (t *stracer) param(p *ssa.Parameter, fr *sframe) sres {
	if fr.site != nil {
		args := callArgs(fr.site)
		for i, q := range fr.fn.Params {
			if q == p && i < len(args) {
				return t.src(args[i], fr.parent)
			}
		}
		return sres{srUnknown, "param"}
	}
	if fr.fn.Parent() != nil {
		var cv ssa.Value = fr.fn
		if fr.mc != nil {
			cv = fr.mc
		}
		if site := directCall(fr.fn.Parent(), cv); site != nil && fr.parent != nil {
			args := callArgs(site)
			for i, q := range fr.fn.Params {
				if q == p && i < len(args) {
					return t.src(args[i], fr.parent)
				}
			}
		}
		return sres{srUnknown, "closure-param"}
	}
	if t.d.p.Cfg.Intra {
		return sres{srUnknown, "param"}
	}
	if fr.callers >= maxCallerDepth {
		return sres{srUnknown, "caller-depth"}
	}
	node := t.d.p.Graph.Nodes[fr.fn]
	if node == nil || len(node.In) == 0 {
		// VTA가 호출자를 찾지 못하면(인터페이스 값이 분석 범위 밖에서 들어옴) CHA의 호출자를 쓴다
		node = t.d.p.CHA.Nodes[fr.fn]
	}
	if node == nil || len(node.In) == 0 {
		return sres{srUnknown, "no-caller"}
	}
	idx := -1
	for i, q := range fr.fn.Params {
		if q == p {
			idx = i
		}
	}
	type caller struct {
		site ssa.CallInstruction
		fn   *ssa.Function
	}
	var cs []caller
	for _, e := range node.In {
		if e.Site != nil && e.Caller.Func.Blocks != nil {
			cs = append(cs, caller{e.Site, e.Caller.Func})
		}
	}
	fset := t.d.p.Fset
	sort.Slice(cs, func(i, j int) bool {
		return posLess(fset, cs[i].site.Pos(), cs[j].site.Pos(), cs[i].fn.String(), cs[j].fn.String())
	})
	r := sres{srNone, ""}
	for n, c := range cs {
		if n >= maxCallers {
			r = r.join(sres{srUnknown, "many-callers"})
			break
		}
		args := callArgs(c.site)
		if idx < 0 || idx >= len(args) {
			r = r.join(sres{srUnknown, "arity"})
			continue
		}
		r = r.join(t.src(args[idx], t.top(c.fn, fr.callers+1)))
	}
	if r.k == srNone {
		return sres{srUnknown, "no-caller"}
	}
	return r
}

// call은 호출 결과(idx번째)의 출처다.
func (t *stracer) call(call *ssa.Call, idx int, fr *sframe) sres {
	c := call.Common()
	if b, ok := c.Value.(*ssa.Builtin); ok {
		switch b.Name() {
		case "append", "min", "max":
			r := sres{srNone, ""}
			for _, a := range c.Args {
				r = r.join(t.src(a, fr))
			}
			return r
		case "len", "cap":
			return t.src(c.Args[0], fr)
		}
		return sres{srUnknown, "builtin"}
	}
	if s := t.d.siteSink[call]; s != nil && s.Kind == sinks.Read {
		return sres{srDB, "query:" + s.Name}
	}
	if k := apiKind(c); k != srNone {
		return sres{k, "api:" + calleeName(c)}
	}
	var static *ssa.Function
	for _, ed := range t.d.siteOut[call] {
		if _, ok := t.d.dist[sinks.Read][ed.to]; ok {
			return sres{srDB, "via:" + shortName(ed.to)}
		}
		if ed.label != "funcarg" && ed.site == call {
			static = ed.to
		}
	}
	if static != nil && len(t.d.siteOut[call]) == 1 {
		if t.d.p.Cfg.Intra || fr.callee >= maxCalleeDepth {
			return sres{srUnknown, "call:" + shortName(static)}
		}
		return t.returns(static, call, idx, fr)
	}
	// 라이브러리 함수·대상을 모르는 함수 값: 결과는 인자에서 온다고 본다
	r := sres{srNone, ""}
	ops := append([]ssa.Value{}, c.Args...)
	if _, ok := c.Value.(*ssa.Function); !ok {
		ops = append(ops, c.Value)
	}
	for _, a := range ops {
		r = r.join(t.src(a, fr))
	}
	if r.k == srNone {
		return sres{srUnknown, "call:" + calleeName(c)}
	}
	return r
}

// returns는 모듈 함수 callee의 반환값(idx번째)의 출처다.
func (t *stracer) returns(callee *ssa.Function, site ssa.CallInstruction, idx int, fr *sframe) sres {
	nf := &sframe{fn: callee, parent: fr, site: site, callers: fr.callers, callee: fr.callee + 1}
	if mc, ok := site.Common().Value.(*ssa.MakeClosure); ok && mc.Fn == callee {
		nf.mc = mc
	}
	if len(callArgs(site)) != len(callee.Params) {
		nf.site = nil
	}
	r := sres{srNone, ""}
	for _, b := range callee.Blocks {
		if ret, ok := b.Instrs[len(b.Instrs)-1].(*ssa.Return); ok && idx < len(ret.Results) {
			r = r.join(t.src(ret.Results[idx], nf))
		}
	}
	if r.k == srNone {
		return sres{srUnknown, "returns:" + shortName(callee)}
	}
	return r
}

// mem은 주소 addr이 가리키는 내용의 출처다.
func (t *stracer) mem(addr ssa.Value, fr *sframe) sres {
	k := skey{fr, addr, true}
	if r, ok := t.memo[k]; ok {
		return r
	}
	if t.busy[k] {
		return sres{srNone, ""}
	}
	t.steps++
	if t.steps > maxSrcSteps {
		return sres{srUnknown, "budget"}
	}
	t.busy[k] = true
	r := t.memInner(addr, fr)
	delete(t.busy, k)
	t.memo[k] = r
	return r
}

func (t *stracer) memInner(addr ssa.Value, fr *sframe) sres {
	switch a := addr.(type) {
	case *ssa.Global:
		return t.global(a)
	case *ssa.Alloc:
		r := t.writers(a, fr)
		if r.k == srNone {
			return sres{srNone, ""}
		}
		return r
	case *ssa.FieldAddr:
		if al, ok := a.X.(*ssa.Alloc); ok {
			return t.writers(al, fr)
		}
		if g, ok := a.X.(*ssa.Global); ok {
			return t.global(g)
		}
		return t.src(a.X, fr)
	case *ssa.IndexAddr:
		if al, ok := a.X.(*ssa.Alloc); ok {
			return t.writers(al, fr)
		}
		return t.src(a.X, fr)
	case *ssa.FreeVar:
		if b, pf := t.binding(a, fr); b != nil {
			return t.mem(b, pf)
		}
		return sres{srUnknown, "freevar"}
	}
	return t.src(addr, fr)
}

// writers는 지역 변수(Alloc)에 쓰는 명령들의 출처를 모은다.
func (t *stracer) writers(al *ssa.Alloc, fr *sframe) sres {
	r := sres{srNone, ""}
	var walk func(x ssa.Value, fr *sframe, depth int)
	walk = func(x ssa.Value, fr *sframe, depth int) {
		refs := x.Referrers()
		if refs == nil || depth > 5 {
			return
		}
		for _, ref := range *refs {
			switch ref := ref.(type) {
			case *ssa.Store:
				if ref.Addr == x {
					r = r.join(t.src(ref.Val, fr))
				} else if call := varargsCall(ref); call != nil {
					r = r.join(t.writerCall(call, x, fr))
				}
			case *ssa.FieldAddr:
				walk(ref, fr, depth+1)
			case *ssa.IndexAddr:
				// 원소에 쓰는 값은 목록의 개수와 상관없다. 가변 인자 배열만 원소의 출처를 본다.
				if al.Comment == "varargs" {
					walk(ref, fr, depth+1)
				}
			case *ssa.Slice:
				walk(ref, fr, depth+1)
			case *ssa.ChangeType:
				walk(ref, fr, depth+1)
			case *ssa.MakeInterface:
				walk(ref, fr, depth+1)
			case *ssa.MakeClosure:
				c, _ := ref.Fn.(*ssa.Function)
				for i, b := range ref.Bindings {
					if b == x && c != nil && i < len(c.FreeVars) {
						cf := &sframe{fn: c, parent: fr, mc: ref, callers: fr.callers, callee: fr.callee}
						walk(c.FreeVars[i], cf, depth+1)
					}
				}
			case ssa.CallInstruction:
				r = r.join(t.writerCall(ref, x, fr))
			}
		}
	}
	walk(al, fr, 0)
	return r
}

func (t *stracer) writerCall(call ssa.CallInstruction, ptr ssa.Value, fr *sframe) sres {
	c := call.Common()
	if s := t.d.siteSink[call]; s != nil {
		if isQueryDest(s, c, ptr) {
			return sres{srDB, "query:" + s.Name}
		}
		return sres{srNone, ""}
	}
	if isQueryLib(c) {
		return sres{srNone, ""}
	}
	if k := apiKind(c); k != srNone {
		return sres{k, "api:" + calleeName(c)}
	}
	for _, ed := range t.d.siteOut[call] {
		if _, ok := t.d.dist[sinks.Read][ed.to]; ok {
			return sres{srDB, "via:" + shortName(ed.to)}
		}
	}
	r := sres{srNone, ""}
	for _, op := range append([]ssa.Value{c.Value}, c.Args...) {
		switch op.(type) {
		case *ssa.Function, *ssa.Builtin:
			continue
		}
		if op != ptr && !isVarargsOf(op, ptr) {
			r = r.join(t.src(op, fr))
		}
	}
	if r.k == srNone {
		return sres{srUnknown, "call-write:" + calleeName(c)}
	}
	return r
}

func (t *stracer) mapKeys(m *ssa.MakeMap, fr *sframe) sres {
	r := sres{srNone, ""}
	for _, ref := range *m.Referrers() {
		switch ref := ref.(type) {
		case *ssa.MapUpdate:
			if ref.Map == m {
				r = r.join(t.src(ref.Key, fr))
			}
		case ssa.CallInstruction:
			r = r.join(t.writerCall(ref, m, fr))
		}
	}
	return r
}

// global은 패키지 변수의 출처다: 모듈 안에서 그 변수에 쓰는 모든 곳(패키지 초기화 포함)을 모은다.
func (t *stracer) global(g *ssa.Global) sres {
	ws := t.d.globalWrites()[g]
	if len(ws) == 0 {
		return sres{srUnknown, "global:" + g.Name()}
	}
	r := sres{srNone, ""}
	for _, w := range ws {
		fr := t.top(w.fn, maxCallerDepth-1) // 쓰는 함수의 매개변수는 호출자 한 단계까지만 따라간다
		switch {
		case w.store != nil:
			r = r.join(t.src(w.store.Val, fr))
		case w.update != nil:
			r = r.join(t.src(w.update.Key, fr))
		default:
			r = r.join(t.writerCall(w.call, w.ptr, fr))
		}
	}
	if r.k == srFixed {
		r.why = "global-literal:" + g.Name()
	}
	return r
}

type gwrite struct {
	fn     *ssa.Function
	store  *ssa.Store
	update *ssa.MapUpdate // 전역 맵에 넣기(M[k] = v): 개수는 키가 정한다
	call   ssa.CallInstruction
	ptr    ssa.Value
}

// globalWrites는 모듈 함수에서 전역 변수(또는 그 필드)에 쓰는 명령의 색인이다: Store, &g를 받는 호출,
// 전역 맵에서 읽은 값에 넣기(MapUpdate). 원소에 쓰는 것(g[i].f = …)은 목록의 개수와 상관없어 뺀다.
func (d *detector) globalWrites() map[*ssa.Global][]gwrite {
	if d.gw != nil {
		return d.gw
	}
	d.gw = map[*ssa.Global][]gwrite{}
	var walk func(g *ssa.Global, fn *ssa.Function, x ssa.Value, depth int)
	walk = func(g *ssa.Global, fn *ssa.Function, x ssa.Value, depth int) {
		refs := x.Referrers()
		if refs == nil || depth > 4 {
			return
		}
		for _, ref := range *refs {
			if ref.Parent() != fn {
				continue
			}
			switch ref := ref.(type) {
			case *ssa.Store:
				if ref.Addr == x {
					d.gw[g] = append(d.gw[g], gwrite{fn: fn, store: ref})
				}
			case *ssa.FieldAddr:
				walk(g, fn, ref, depth+1)
			case *ssa.UnOp:
				if ref.Op == token.MUL {
					for _, r2 := range *ref.Referrers() {
						if u, ok := r2.(*ssa.MapUpdate); ok && u.Map == ref {
							d.gw[g] = append(d.gw[g], gwrite{fn: fn, update: u})
						}
					}
				}
			case *ssa.MakeInterface:
				walk(g, fn, ref, depth+1)
			case ssa.CallInstruction:
				d.gw[g] = append(d.gw[g], gwrite{fn: fn, call: ref, ptr: x})
			}
		}
	}
	for fn := range d.trav {
		for _, b := range fn.Blocks {
			for _, instr := range b.Instrs {
				for _, op := range instr.Operands(nil) {
					if op == nil {
						continue
					}
					g, ok := (*op).(*ssa.Global)
					if !ok {
						continue
					}
					switch instr := instr.(type) {
					case *ssa.Store:
						if instr.Addr == g {
							d.gw[g] = append(d.gw[g], gwrite{fn: fn, store: instr})
						}
					case *ssa.FieldAddr:
						walk(g, fn, instr, 1)
					case *ssa.UnOp:
						if instr.Op == token.MUL {
							for _, r2 := range *instr.Referrers() {
								if u, ok := r2.(*ssa.MapUpdate); ok && u.Map == instr {
									d.gw[g] = append(d.gw[g], gwrite{fn: fn, update: u})
								}
							}
						}
					case ssa.CallInstruction:
						d.gw[g] = append(d.gw[g], gwrite{fn: fn, call: instr, ptr: g})
					}
				}
			}
		}
	}
	return d.gw
}

// 요청 입력 타입(패키지 경로 → 타입 이름)
var requestTypes = map[string][]string{
	"net/http":                                     {"Request"},
	"mime/multipart":                               {"FileHeader", "Form", "Part", "Reader", "File"},
	"github.com/gin-gonic/gin":                     {"Context"},
	"github.com/labstack/echo/v4":                  {"Context"},
	"github.com/labstack/echo":                     {"Context"},
	"github.com/gofiber/fiber/v2":                  {"Ctx"},
	"github.com/gofiber/fiber/v3":                  {"Ctx"},
	"github.com/beego/beego/v2/server/web":         {"Controller"},
	"github.com/beego/beego/v2/server/web/context": {"Context", "BeegoInput"},
	"connectrpc.com/connect":                       {"Request"},
}

// 외부 데이터 타입
var externalTypes = map[string][]string{
	"net/http":                   {"Response"},
	"github.com/go-ldap/ldap/v3": {"Entry", "SearchResult"},
	"github.com/go-ldap/ldap":    {"Entry", "SearchResult"},
	"github.com/mmcdole/gofeed":  {"Feed", "Item"},
}

// typeKind는 값의 타입만으로 알 수 있는 출처다(포인터·슬라이스 원소, 1단계 임베딩까지 본다).
func typeKind(t types.Type, depth int) srcKind {
	if depth > 3 {
		return srNone
	}
	switch u := types.Unalias(t).(type) {
	case *types.Pointer:
		return typeKind(u.Elem(), depth+1)
	case *types.Slice:
		return typeKind(u.Elem(), depth+1)
	case *types.Named:
		obj := u.Obj()
		if obj.Pkg() != nil {
			path := obj.Pkg().Path()
			for _, n := range requestTypes[path] {
				if n == obj.Name() {
					return srRequest
				}
			}
			for _, n := range externalTypes[path] {
				if n == obj.Name() {
					return srExternal
				}
			}
		}
		if st, ok := u.Underlying().(*types.Struct); ok && depth == 0 {
			for i := 0; i < st.NumFields(); i++ {
				if f := st.Field(i); f.Embedded() {
					if k := typeKind(f.Type(), depth+1); k == srRequest {
						return k
					}
				}
			}
		}
	}
	return srNone
}

func typeName(t types.Type) string {
	s := t.String()
	if i := strings.LastIndex(s, "/"); i >= 0 {
		s = s[i+1:]
	}
	return s
}

// apiKind는 결과가 요청 입력이나 외부 데이터인 라이브러리 호출이다.
func apiKind(c *ssa.CallCommon) srcKind {
	var obj types.Object
	if c.IsInvoke() {
		obj = c.Method
	} else if sc := c.StaticCallee(); sc != nil {
		obj = sc.Object()
	}
	if obj == nil || obj.Pkg() == nil {
		return srNone
	}
	path, name := obj.Pkg().Path(), obj.Name()
	switch {
	case path == "net/http":
		switch name {
		case "Get", "Post", "PostForm", "Head", "Do":
			return srExternal
		}
	case strings.HasPrefix(path, "github.com/go-ldap/ldap"):
		if strings.HasPrefix(name, "Search") {
			return srExternal
		}
	}
	return srNone
}
