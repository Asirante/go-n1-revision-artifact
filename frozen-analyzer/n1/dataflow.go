package n1

import (
	"fmt"
	"go/token"
	"go/types"
	"strings"

	"golang.org/x/tools/go/ssa"

	"github.com/placeholder/go-n1/analyzer/sinks"
)

// 기준2(쿼리 인자가 반복 변수에 의존하는가)와 기준4(페이지·청크·반복 사이 의존) 판별에 쓰는
// SSA 값 평가. 값마다 반복 불변(I), 불확실(U), 반복마다 달라짐(V) 중 하나를 매긴다.
// 설계는 docs/analyzer-design.md 7절.

type vcls uint8

const (
	vInv vcls = iota // 반복 불변: 반복문 밖에서 정한 값, 상수, 그것에서 계산한 값
	vUnc             // 불확실: 전역, 인자를 모르는 매개변수, 추적 예산 초과 등
	vVar             // 반복마다 달라짐
)

// vsrc는 V 값이 어디서 달라지는지다(기준4 판별용).
type vsrc uint8

const (
	sElem    vsrc = 1 << iota // 반복 대상의 원소·키(range 원소, 인덱스로 꺼낸 값, rows.Scan으로 받은 값)
	sCounter                  // 반복마다 산술로 갱신되는 값(offset += n, page++, i*size)
	sQuery                    // 앞 반복의 쿼리 결과로 갱신되는 값(cursor, lastID, 부모 id)
	sChan                     // 채널에서 받은 값
	sChunk                    // 여러 원소를 묶은 조각(xs[i:j], slices.Chunk, [][]T의 원소)
	sOther                    // 그 밖의 반복 운반 값
)

var vsrcNames = []string{"elem", "counter", "query", "chan", "chunk", "other"}

func (s vsrc) String() string {
	var out []string
	for i, n := range vsrcNames {
		if s&(1<<i) != 0 {
			out = append(out, n)
		}
	}
	return strings.Join(out, "+")
}

// aval은 추상 값이다.
type aval struct {
	c     vcls
	src   vsrc   // c == vVar일 때 달라지는 출처
	query bool   // 쿼리 결과에서 온 값(반복 사이 의존 판별용)
	why   string // c == vUnc일 때 첫 원인
}

func unc(why string) aval { return aval{c: vUnc, why: why} }

func (a aval) join(b aval) aval {
	r := aval{c: max(a.c, b.c), query: a.query || b.query}
	if a.c == vVar {
		r.src |= a.src
	}
	if b.c == vVar {
		r.src |= b.src
	}
	if r.c == vUnc {
		if a.c == vUnc {
			r.why = a.why
		} else {
			r.why = b.why
		}
	}
	return r
}

type fkind uint8

const (
	fLoop    fkind = iota // 반복문을 가진 함수: 반복문 밖에서 정한 값은 불변
	fOutside              // range-over-func 반복문의 바깥 함수: 모든 값이 반복 전에 정해진다
	fInner                // 호출 경로의 함수, 반복문 몸체의 클로저
)

// loopCtx는 판정하는 반복문이다.
type loopCtx struct {
	fn     *ssa.Function
	loop   *ssaLoop // nil: range-over-func(yield 함수 전체가 몸체)
	yield  bool
	info   loopInfo
	c3     *c3Result
	target ssa.Value
}

func (lc *loopCtx) in(b *ssa.BasicBlock) bool {
	if lc.yield {
		return true
	}
	return lc.loop.blocks[b.Index]
}

func (lc *loopCtx) header() *ssa.BasicBlock {
	if lc.loop == nil {
		return nil
	}
	return lc.loop.header
}

// frame은 평가 문맥이다. 호출 경로를 따라 매개변수를 호출 지점 인자에 잇는다.
type frame struct {
	fn     *ssa.Function
	kind   fkind
	parent *frame
	site   ssa.CallInstruction // parent에서 fn을 부른 호출
	noArgs string              // 인자를 알 수 없을 때 이유(site를 쓰지 않음)
	mc     *ssa.MakeClosure    // fn을 만든 명령(parent 안). 자유 변수 바인딩
	lc     *loopCtx            // kind == fLoop
	memo   map[any]memoEntry
	busy   map[any]int // 계산 중인 키 → 평가 스택 위치
	cbusy  map[any]bool
	kids   map[kidKey]*frame // 호출 지점별 피호출 함수 프레임(다시 쓴다)
}

type kidKey struct {
	site ssa.CallInstruction
	fn   *ssa.Function
}

type pathKey struct {
	root ssa.Value
	path string
}

func newFrame(fn *ssa.Function, kind fkind, parent *frame) *frame {
	return &frame{fn: fn, kind: kind, parent: parent,
		memo: map[any]memoEntry{}, busy: map[any]int{}, cbusy: map[any]bool{}}
}

// evaluator는 반복문 하나의 루프 안 호출 하나를 평가한다.
type evaluator struct {
	d      *detector
	frames map[*ssa.Function]*frame // 반복문 함수부터 루프 안 호출을 가진 클로저까지의 프레임
	steps  int
	stack  []*int // 계산 중인 키들(순환 판별). 원소는 위치마다 고유한 표지
	minDep int    // 지금 계산이 기댄 가장 얕은 계산 중 키의 스택 위치
}

const maxEvalSteps = 200000

func (e *evaluator) budget() bool {
	e.steps++
	return e.steps > maxEvalSteps
}

// rootFrame은 루프 안 호출을 가진 함수(반복문 함수 또는 그 안의 클로저)의 프레임이다.
func (e *evaluator) rootFrame(lc *loopCtx, rfn *ssa.Function) *frame {
	e.frames = map[*ssa.Function]*frame{}
	var base *frame
	if lc.yield {
		outer := newFrame(lc.fn.Parent(), fOutside, nil)
		e.frames[outer.fn] = outer
		base = newFrame(lc.fn, fLoop, outer)
		base.mc = findMakeClosure(outer.fn, lc.fn)
	} else {
		base = newFrame(lc.fn, fLoop, nil)
	}
	base.lc = lc
	e.frames[lc.fn] = base
	var path []*ssa.Function
	for f := rfn; f != nil && f != lc.fn; f = f.Parent() {
		path = append([]*ssa.Function{f}, path...)
	}
	cur := base
	for _, c := range path {
		cur = e.closureFrame(c, findMakeClosure(c.Parent(), c), cur)
		e.frames[c] = cur
	}
	return cur
}

// closureFrame은 parent 안에서 만든 클로저 c의 프레임이다. parent에서 c를 바로 부르면 그 인자를 쓴다.
func (e *evaluator) closureFrame(c *ssa.Function, mc *ssa.MakeClosure, parent *frame) *frame {
	if f := e.frames[c]; f != nil {
		return f
	}
	f := newFrame(c, fInner, parent)
	f.mc = mc
	var cv ssa.Value = c
	if mc != nil {
		cv = mc
	}
	if site := directCall(parent.fn, cv); site != nil {
		f.site = site
	} else {
		f.noArgs = "closure-param"
	}
	return f
}

// calleeFrame은 호출 경로의 간선 ed를 따라 들어간 함수의 프레임이다.
func (e *evaluator) calleeFrame(ed edge, parent *frame) *frame {
	if ed.site == nil { // 클로저 간선
		return e.closureFrame(ed.to, findMakeClosure(parent.fn, ed.to), parent)
	}
	f := newFrame(ed.to, fInner, parent)
	switch {
	case ed.label == "funcarg":
		f.noArgs = "funcarg"
	default:
		f.site = ed.site
		if mc, ok := ed.site.Common().Value.(*ssa.MakeClosure); ok && mc.Fn == ed.to {
			f.mc = mc
		}
		if len(callArgs(ed.site)) != len(ed.to.Params) {
			f.noArgs = "arity"
		}
	}
	return f
}

func findMakeClosure(parent, c *ssa.Function) *ssa.MakeClosure {
	if parent == nil {
		return nil
	}
	for _, b := range parent.Blocks {
		for _, instr := range b.Instrs {
			if mc, ok := instr.(*ssa.MakeClosure); ok && mc.Fn == c {
				return mc
			}
		}
	}
	return nil
}

// directCall은 fn 안에서 함수 값 v를 바로 부르는 호출이다.
func directCall(fn *ssa.Function, v ssa.Value) ssa.CallInstruction {
	if fn == nil {
		return nil
	}
	for _, b := range fn.Blocks {
		for _, instr := range b.Instrs {
			if site, ok := instr.(ssa.CallInstruction); ok && site.Common().Value == v {
				return site
			}
		}
	}
	return nil
}

// callArgs는 피호출 함수의 매개변수 순서대로 놓은 호출 인자다(인터페이스 호출은 수신자를 앞에 붙인다).
func callArgs(site ssa.CallInstruction) []ssa.Value {
	c := site.Common()
	if c.IsInvoke() {
		return append([]ssa.Value{c.Value}, c.Args...)
	}
	return c.Args
}

// recvArgs는 호출을 수신자와 나머지 인자로 나눈다.
func recvArgs(c *ssa.CallCommon) (recv ssa.Value, args []ssa.Value) {
	if c.IsInvoke() {
		return c.Value, c.Args
	}
	if sc := c.StaticCallee(); sc != nil && sc.Signature.Recv() != nil && len(c.Args) > 0 {
		return c.Args[0], c.Args[1:]
	}
	return nil, c.Args // 함수, 함수 값 호출
}

func (e *evaluator) inLoopFrame(instr ssa.Instruction, fr *frame) bool {
	switch fr.kind {
	case fOutside:
		return false
	case fLoop:
		return fr.lc.in(instr.Block())
	}
	return true
}

// eval은 값 v의 추상 값이다(포인터는 주소 자체만 본다. 가리키는 내용은 evalMem).
func (e *evaluator) eval(v ssa.Value, fr *frame) aval {
	switch v := v.(type) {
	case nil, *ssa.Const, *ssa.Function, *ssa.Global, *ssa.Builtin:
		return aval{}
	case *ssa.Parameter:
		return e.param(v, fr)
	case *ssa.FreeVar:
		return e.freeVar(v, fr)
	}
	instr, ok := v.(ssa.Instruction)
	if !ok {
		return unc("value")
	}
	if !e.inLoopFrame(instr, fr) {
		return aval{}
	}
	return e.memoize(fr, v, func() aval { return e.evalInstr(v, fr) })
}

type memoEntry struct {
	r   aval
	dep int // < 0: 확정. 아니면 스택 dep 위치의 계산(at)이 끝나기 전까지만 유효한 잠정값
	at  *int
}

// memoize는 fr에서 key의 값을 한 번만 계산한다. 계산 중인 키를 다시 만나면(순환) 임시로 불변을 돌려주고,
// 그 임시값에 기댄 결과는 순환의 시작 계산이 끝날 때까지만 잠정값으로 기억한다(SCC 방식).
func (e *evaluator) memoize(fr *frame, key any, compute func() aval) aval {
	if m, ok := fr.memo[key]; ok {
		if m.dep < 0 {
			return m.r
		}
		if m.dep < len(e.stack) && e.stack[m.dep] == m.at {
			e.minDep = min(e.minDep, m.dep)
			return m.r
		}
	}
	if pos, ok := fr.busy[key]; ok {
		e.minDep = min(e.minDep, pos)
		return aval{}
	}
	if e.budget() {
		return unc("budget")
	}
	idx := len(e.stack)
	tok := new(int)
	e.stack = append(e.stack, tok)
	fr.busy[key] = idx
	saved := e.minDep
	e.minDep = idx + 1
	r := compute()
	delete(fr.busy, key)
	e.stack = e.stack[:idx]
	if e.minDep >= idx {
		fr.memo[key] = memoEntry{r: r, dep: -1}
		e.minDep = saved
	} else {
		fr.memo[key] = memoEntry{r: r, dep: e.minDep, at: e.stack[e.minDep]}
		e.minDep = min(saved, e.minDep)
	}
	return r
}

func (e *evaluator) evalInstr(v ssa.Value, fr *frame) aval {
	switch v := v.(type) {
	case *ssa.Phi:
		if fr.kind == fLoop && v.Block() == fr.lc.header() {
			return e.headerPhi(v, fr)
		}
		r := aval{}
		for _, x := range v.Edges {
			r = r.join(e.eval(x, fr))
		}
		return r
	case *ssa.UnOp:
		switch v.Op {
		case token.MUL:
			return e.evalMem(v.X, fr)
		case token.ARROW:
			if fr.kind == fLoop {
				return aval{c: vVar, src: sChan}
			}
			return unc("chan-recv")
		}
		return e.eval(v.X, fr)
	case *ssa.Call:
		return e.callResult(v, fr)
	case *ssa.Next:
		if fr.kind == fLoop {
			return aval{c: vVar, src: sElem}
		}
		return e.eval(v.Iter, fr)
	case *ssa.Select:
		if fr.kind == fLoop {
			return aval{c: vVar, src: sChan}
		}
		return unc("select")
	case *ssa.Extract:
		return e.eval(v.Tuple, fr)
	case *ssa.IndexAddr:
		return e.eval(v.X, fr).join(e.index(v.Index, isChunkSource(v.X, 0), fr))
	case *ssa.Index:
		return e.eval(v.X, fr).join(e.index(v.Index, isChunkSource(v.X, 0), fr))
	case *ssa.Lookup:
		return e.eval(v.X, fr).join(e.index(v.Index, false, fr))
	case *ssa.Slice:
		r := e.eval(v.X, fr)
		for _, b := range []ssa.Value{v.Low, v.High, v.Max} {
			if b != nil {
				r = r.join(asChunk(e.eval(b, fr)))
			}
		}
		return r
	case *ssa.Alloc:
		return aval{}
	case *ssa.MakeClosure:
		r := aval{}
		for _, b := range v.Bindings {
			r = r.join(e.evalArg(b, fr))
		}
		return r
	}
	instr := v.(ssa.Instruction)
	r := aval{}
	for _, op := range instr.Operands(nil) {
		if op != nil && *op != nil {
			r = r.join(e.eval(*op, fr))
		}
	}
	return r
}

// index는 인덱스 값이다. 반복마다 1씩 느는 카운터로 원소를 꺼내면 원소 의존이고, 청크 목록(chunks[i])의 원소면 청크다.
func (e *evaluator) index(i ssa.Value, chunk bool, fr *frame) aval {
	r := e.eval(i, fr)
	if r.c == vVar && r.src&sCounter != 0 {
		r.src &^= sCounter
		if chunk {
			r.src |= sChunk
		} else {
			r.src |= sElem
		}
	}
	return r
}

// asChunk는 슬라이스 경계에 쓰인 값이다: 카운터나 원소로 자른 조각은 여러 원소를 묶은 청크다.
func asChunk(r aval) aval {
	if r.c == vVar && r.src&(sCounter|sElem) != 0 {
		r.src = r.src&^(sCounter|sElem) | sChunk
	}
	return r
}

func isSliceLike(t types.Type) bool {
	switch t.Underlying().(type) {
	case *types.Slice, *types.Array:
		return true
	}
	return false
}

// headerPhi는 판정하는 반복문 머리의 phi(반복 운반 변수)다. back edge로 들어오는 값의 모양으로 출처를 정한다.
func (e *evaluator) headerPhi(p *ssa.Phi, fr *frame) aval {
	h := p.Block()
	be := aval{}
	self, counter := true, false
	for i, pred := range h.Preds {
		if !fr.lc.in(pred) {
			continue
		}
		x := p.Edges[i]
		if x == p {
			continue
		}
		self = false
		be = be.join(e.evalArg(x, fr))
		if isCounterUpdate(x, p, 0) {
			counter = true
		}
	}
	if self {
		return aval{}
	}
	r := aval{c: vVar}
	switch {
	case be.query:
		r.src = sQuery
	case counter:
		r.src = sCounter
	default:
		r.src = sOther
	}
	return r
}

// isCounterUpdate는 x가 p ± 값(조건 분기로 합쳐진 것 포함)인지 본다.
func isCounterUpdate(x ssa.Value, p *ssa.Phi, depth int) bool {
	if depth > 3 {
		return false
	}
	switch x := x.(type) {
	case *ssa.BinOp:
		if x.Op == token.ADD || x.Op == token.SUB {
			return stripConv(x.X) == p || stripConv(x.Y) == p
		}
	case *ssa.Phi:
		for _, y := range x.Edges {
			if y != p && isCounterUpdate(y, p, depth+1) {
				return true
			}
		}
	case *ssa.Convert, *ssa.ChangeType:
		return isCounterUpdate(stripConv(x.(ssa.Value)), p, depth+1)
	}
	return false
}

func stripConv(v ssa.Value) ssa.Value {
	for {
		switch x := v.(type) {
		case *ssa.Convert:
			v = x.X
		case *ssa.ChangeType:
			v = x.X
		default:
			return v
		}
	}
}

// 반복문 안에서 불리면 반복마다 다른 값을 내는 반복자 메서드
var iterMethods = map[string]bool{
	"Next": true, "Scan": true, "StructScan": true, "MapScan": true, "SliceScan": true, "ScanRows": true, "ScanStruct": true,
	"Value": true, "Values": true, "Text": true, "Bytes": true, "Read": true, "ReadString": true, "ReadLine": true, "ReadBytes": true,
	"Recv": true, "Receive": true, "Pop": true, "Dequeue": true, "Current": true, "Item": true, "Record": true,
}

// 이미 받은 rows에서 값을 읽어 포인터 인자에 쓰는 메서드
var scanMethods = map[string]bool{"Scan": true, "StructScan": true, "MapScan": true, "SliceScan": true, "ScanRows": true, "ScanStruct": true}

// 입력과 상관없이 호출마다 다른 값을 내는 함수(패키지 경로 → 이름, 빈 이름은 패키지 전체)
var nondet = map[string]string{"time.Now": "", "time.Since": "", "math/rand": "*", "math/rand/v2": "*", "github.com/google/uuid": "*", "github.com/gofrs/uuid": "*"}

func isNondet(c *ssa.CallCommon) bool {
	fn := c.StaticCallee()
	if fn == nil || fn.Pkg == nil && fn.Object() == nil {
		return false
	}
	obj := fn.Object()
	if obj == nil || obj.Pkg() == nil {
		return false
	}
	path := obj.Pkg().Path()
	if nondet[path] == "*" {
		return true
	}
	_, ok := nondet[path+"."+obj.Name()]
	return ok
}

func calleeName(c *ssa.CallCommon) string {
	if c.IsInvoke() {
		return c.Method.Name()
	}
	if sc := c.StaticCallee(); sc != nil {
		return sc.Name()
	}
	return ""
}

// callResult는 호출 결과다. 호출 결과는 인자(수신자 포함)로 정해진다고 가정한다(결정적 가정).
// 예외: 반복문 몸체의 반복자 메서드(rows.Next, it.Value 등)는 반복마다 다르고, 시각·난수는 불확실이다.
func (e *evaluator) callResult(call *ssa.Call, fr *frame) aval {
	c := call.Common()
	if s := e.d.siteSink[call]; s != nil {
		r := e.queryArgs(call, fr)
		r.query = r.query || s.Kind == sinks.Read
		return r
	}
	r := aval{}
	if _, ok := c.Value.(*ssa.Builtin); !ok {
		if _, ok := c.Value.(*ssa.Function); !ok {
			r = r.join(e.eval(c.Value, fr))
		}
	}
	for _, a := range c.Args {
		r = r.join(e.evalArg(a, fr))
	}
	if e.reachesRead(call) {
		r.query = true
	}
	if r.c == vInv {
		switch {
		case fr.kind == fLoop && iterMethods[calleeName(c)]:
			return aval{c: vVar, src: sElem, query: r.query}
		case isNondet(c):
			return unc("nondet:" + calleeName(c))
		}
	}
	return r
}

// reachesRead는 호출이 탐색 대상 함수를 거쳐 읽기 쿼리에 닿는지 본다.
func (e *evaluator) reachesRead(site ssa.CallInstruction) bool {
	for _, ed := range e.d.siteOut[site] {
		if _, ok := e.d.dist[sinks.Read][ed.to]; ok {
			return true
		}
	}
	return false
}

func (e *evaluator) param(p *ssa.Parameter, fr *frame) aval {
	switch fr.kind {
	case fLoop:
		if fr.lc.yield { // range-over-func의 반복 변수
			if isSlice(p.Type()) {
				return aval{c: vVar, src: sChunk}
			}
			return aval{c: vVar, src: sElem}
		}
		return aval{}
	case fOutside:
		return aval{}
	}
	if fr.noArgs != "" || fr.site == nil {
		return unc(fr.noArgs)
	}
	args := callArgs(fr.site)
	for i, q := range fr.fn.Params {
		if q == p && i < len(args) {
			// 포인터·슬라이스는 주소만 넘긴다(가리키는 내용은 evalMem이 경로를 붙여 따라간다)
			if isPointerLike(p.Type()) || isSliceLike(p.Type()) {
				return e.eval(args[i], fr.parent)
			}
			return e.evalArg(args[i], fr.parent)
		}
	}
	return unc("param")
}

func (e *evaluator) freeVar(v *ssa.FreeVar, fr *frame) aval {
	if fr.kind == fLoop && !fr.lc.yield {
		return aval{} // 반복문 전에 잡은 변수의 주소
	}
	if b, pf := e.binding(v, fr); b != nil {
		return e.eval(b, pf)
	}
	if fr.kind == fOutside {
		return aval{}
	}
	return unc("freevar")
}

// binding은 자유 변수에 묶인 값과 그 값이 있는 프레임이다.
func (e *evaluator) binding(v *ssa.FreeVar, fr *frame) (ssa.Value, *frame) {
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

// evalArg는 인자로 넘기는 값이다. 포인터·슬라이스·맵·클로저는 담긴 내용까지 본다.
func (e *evaluator) evalArg(v ssa.Value, fr *frame) aval {
	r := e.eval(v, fr)
	switch x := v.(type) {
	case *ssa.MakeInterface:
		return r.join(e.evalArg(x.X, fr))
	case *ssa.ChangeType:
		return r.join(e.evalArg(x.X, fr))
	case *ssa.ChangeInterface:
		return r.join(e.evalArg(x.X, fr))
	case *ssa.Convert:
		return r.join(e.evalArg(x.X, fr))
	case *ssa.MakeMap:
		return r.join(e.mapContents(x, fr))
	}
	switch {
	case isPointerLike(v.Type()):
		r = r.join(e.evalMem(v, fr))
	case isSlice(v.Type()):
		// 슬라이스는 원소까지 본다(가변 인자 args...를 넘겨받아 쿼리에 쓰는 경우)
		root, path, ri := e.split(v, fr)
		r = r.join(ri).join(e.memPath(root, concat(path, []int{-1}), fr))
	}
	return r
}

// isContext는 context.Context 값인지 본다. 컨텍스트는 조회할 행을 정하지 않으므로 쿼리 인자에서 뺀다.
func isContext(t types.Type) bool {
	n, ok := types.Unalias(t).(*types.Named)
	return ok && n.Obj().Pkg() != nil && n.Obj().Pkg().Path() == "context" && n.Obj().Name() == "Context"
}

func isSlice(t types.Type) bool {
	_, ok := t.Underlying().(*types.Slice)
	return ok
}

func isPointerLike(t types.Type) bool {
	_, ok := t.Underlying().(*types.Pointer)
	return ok
}

func (e *evaluator) mapContents(m *ssa.MakeMap, fr *frame) aval {
	r := aval{}
	for _, ref := range *m.Referrers() {
		if u, ok := ref.(*ssa.MapUpdate); ok && u.Map == m && e.inLoopFrame(u, fr) {
			r = r.join(e.evalArg(u.Key, fr)).join(e.evalArg(u.Value, fr))
		}
	}
	return r
}

// evalMem은 주소 addr이 가리키는 내용이다.
func (e *evaluator) evalMem(addr ssa.Value, fr *frame) aval {
	return e.memoize(fr, memMark{addr}, func() aval { return e.evalMemInner(addr, fr) })
}

// busy 표에서 값(eval), 주소 내용(evalMem), 빌더 체인(chain)을 구분하기 위한 표지
type memMark struct{ ssa.Value }
type qMark struct{ ssa.CallInstruction }
type chainMark struct{ ssa.Value }

func (e *evaluator) evalMemInner(addr ssa.Value, fr *frame) aval {
	root, path, r := e.split(addr, fr)
	return r.join(e.memPath(root, path, fr))
}

// isChunkSource는 x가 여러 원소를 묶은 조각들의 목록인지 본다: 이름에 Chunk·Batch가 든 함수의 결과
// (lo.Chunk, batchInCondition 등). [][]string(CSV 행)처럼 타입만 슬라이스의 슬라이스인 것은 청크가 아니다.
func isChunkSource(x ssa.Value, depth int) bool {
	if depth > 6 {
		return false
	}
	switch v := x.(type) {
	case *ssa.Call:
		n := strings.ToLower(calleeName(v.Common()))
		return strings.Contains(n, "chunk") || strings.Contains(n, "batch")
	case *ssa.Extract:
		return isChunkSource(v.Tuple, depth+1)
	case *ssa.Phi:
		for _, y := range v.Edges {
			if isChunkSource(y, depth+1) {
				return true
			}
		}
	case *ssa.Slice:
		return isChunkSource(v.X, depth+1)
	case *ssa.ChangeType:
		return isChunkSource(v.X, depth+1)
	case *ssa.UnOp:
		if al, ok := v.X.(*ssa.Alloc); ok && v.Op == token.MUL {
			for _, ref := range *al.Referrers() {
				if st, ok := ref.(*ssa.Store); ok && st.Addr == al && isChunkSource(st.Val, depth+1) {
					return true
				}
			}
		}
	}
	return false
}

// accessPath는 주소를 바탕 값과 필드·인덱스 경로로 나눈다(&xs[i].f → xs, [-1 f]). 인덱스는 -1이다.
func accessPath(addr ssa.Value) (root ssa.Value, path []int, idx []*ssa.IndexAddr) {
	for {
		switch a := addr.(type) {
		case *ssa.FieldAddr:
			path = append([]int{a.Field}, path...)
			addr = a.X
			continue
		case *ssa.IndexAddr:
			path = append([]int{-1}, path...)
			idx = append(idx, a)
			addr = a.X
			continue
		case *ssa.Slice:
			// 다시 자른 슬라이스·배열의 원소는 원래 배열의 원소다
			addr = a.X
			continue
		}
		return addr, path, idx
	}
}

// split은 주소를 바탕 값과 경로로 나누고, 경로에 쓰인 인덱스 값을 평가한다.
func (e *evaluator) split(addr ssa.Value, fr *frame) (ssa.Value, []int, aval) {
	root, path, idx := accessPath(addr)
	r := aval{}
	for _, ia := range idx {
		r = r.join(e.index(ia.Index, isChunkSource(ia.X, 0), fr))
	}
	return root, path, r
}

// pathCompatible은 두 접근 경로가 겹칠 수 있는지 본다(한쪽이 다른 쪽의 앞부분이고, 인덱스는 무엇과도 겹친다).
func pathCompatible(a, b []int) bool {
	for i := 0; i < len(a) && i < len(b); i++ {
		if a[i] != b[i] && a[i] != -1 && b[i] != -1 {
			return false
		}
	}
	return true
}

func concat(a, b []int) []int { return append(append([]int{}, a...), b...) }

// memPath는 바탕 값 root에서 경로 path를 따라간 메모리의 내용이다.
// 매개변수·자유 변수는 호출 지점 인자·바인딩으로 이어 경로를 붙여 따라간다.
func (e *evaluator) memPath(root ssa.Value, path []int, fr *frame) aval {
	return e.memoize(fr, pathKey{root, fmt.Sprint(path)}, func() aval { return e.memPathInner(root, path, fr) })
}

func (e *evaluator) memPathInner(root ssa.Value, path []int, fr *frame) aval {
	switch a := root.(type) {
	case *ssa.Alloc:
		return e.writers(a, path, fr)
	case *ssa.Global:
		return unc("global")
	case *ssa.Parameter:
		r := e.eval(a, fr)
		if fr.kind == fInner && fr.site != nil && fr.noArgs == "" {
			args := callArgs(fr.site)
			for i, q := range fr.fn.Params {
				if q == a && i < len(args) {
					cr, cp, ci := e.split(args[i], fr.parent)
					r = r.join(ci).join(e.memPath(cr, concat(cp, path), fr.parent))
				}
			}
		}
		return r.join(e.writers(a, path, fr))
	case *ssa.FreeVar:
		if b, pf := e.binding(a, fr); b != nil {
			cr, cp, ci := e.split(b, pf)
			return ci.join(e.memPath(cr, concat(cp, path), pf)).join(e.writers(a, path, fr))
		}
		if fr.kind == fLoop && !fr.lc.yield {
			return e.writers(a, path, fr)
		}
		return unc("freevar")
	}
	// 메모리에서 읽은 포인터, 호출 결과, 슬라이스 값: 바탕 값이 달라지면 내용도 달라진다
	return e.eval(root, fr).join(e.writers(root, path, fr))
}

// writers는 root의 path 부분에 쓰는 명령들의 값을 모은다: Store, 포인터를 받는 호출,
// root를 잡은 클로저 안의 Store. 반복문 함수에서는 반복문 안의 쓰기만 센다(밖의 쓰기는 반복 전에 정해진 값).
func (e *evaluator) writers(root ssa.Value, path []int, fr *frame) aval {
	r := aval{}
	// 반복문 함수에서 반복문 밖에 있는 변수(반복 사이에 살아 있는 메모리)에 반복문 안에서 쓰면 반복 운반 값이다
	carried := fr.kind == fLoop
	if ri, ok := root.(ssa.Instruction); ok && carried && fr.lc.in(ri.Block()) {
		carried = false
	}
	// varIdx: 경로에 반복마다 달라지는 인덱스가 있다(xs[i].f = …: 반복마다 다른 원소에 쓰므로 다음 반복으로 운반되지 않는다)
	var walk func(x ssa.Value, cur []int, fr *frame, depth int, varIdx bool)
	walk = func(x ssa.Value, cur []int, fr *frame, depth int, varIdx bool) {
		refs := x.Referrers()
		if refs == nil || depth > 6 {
			return
		}
		ok := pathCompatible(cur, path)
		for _, ref := range *refs {
			if mc, isMC := ref.(*ssa.MakeClosure); isMC {
				c, _ := mc.Fn.(*ssa.Function)
				for i, b := range mc.Bindings {
					if b == x && c != nil && i < len(c.FreeVars) {
						walk(c.FreeVars[i], cur, e.closureFrame(c, mc, fr), depth+1, varIdx)
					}
				}
				continue
			}
			if !e.inLoopFrame(ref, fr) {
				continue
			}
			carry := carried && fr.kind == fLoop && !varIdx
			switch ref := ref.(type) {
			case *ssa.Store:
				if !ok {
					continue
				}
				if ref.Addr == x {
					r = r.join(e.stored(ref.Val, fr, carry))
				} else if call := varargsCall(ref); call != nil {
					r = r.join(e.carry(e.writerCall(call, x, rest(cur, path), fr), carry)) // f(…, &x): 가변 인자 배열에 담아 넘김
				}
			case *ssa.FieldAddr:
				if nc := concat(cur, []int{ref.Field}); pathCompatible(nc, path) {
					walk(ref, nc, fr, depth+1, varIdx)
				}
			case *ssa.IndexAddr:
				if nc := concat(cur, []int{-1}); pathCompatible(nc, path) {
					walk(ref, nc, fr, depth+1, varIdx || (carried && e.eval(ref.Index, fr).c == vVar))
				}
			case *ssa.Slice:
				walk(ref, cur, fr, depth+1, varIdx)
			case *ssa.ChangeType:
				walk(ref, cur, fr, depth+1, varIdx)
			case *ssa.MakeInterface:
				walk(ref, cur, fr, depth+1, varIdx)
			case ssa.CallInstruction:
				if ok {
					r = r.join(e.carry(e.writerCall(ref, x, rest(cur, path), fr), carry))
				}
			}
		}
	}
	walk(root, nil, fr, 0, false)
	return r
}

// carry는 반복 사이에 살아 있는 메모리에 쓴 쿼리 결과를 반복 운반 값으로 표시한다.
func (e *evaluator) carry(r aval, carried bool) aval {
	if carried && r.query {
		return r.join(aval{c: vVar, src: sQuery})
	}
	return r
}

// stored는 Store로 쓴 값이다. 반복 사이에 살아 있는 메모리(carried)에 반복문 안에서 쓴 값은 반복 운반 값이다.
func (e *evaluator) stored(v ssa.Value, fr *frame, carried bool) aval {
	r := e.evalArg(v, fr)
	if !carried {
		return r
	}
	switch {
	case r.query:
		return r.join(aval{c: vVar, src: sQuery})
	case isMemCounter(v):
		return r.join(aval{c: vVar, src: sCounter})
	}
	return r
}

// varargsCall은 가변 인자 배열의 원소에 값을 담는 Store면 그 배열을 받는 호출을 돌려준다.
func varargsCall(st *ssa.Store) ssa.CallInstruction {
	ia, ok := st.Addr.(*ssa.IndexAddr)
	if !ok {
		return nil
	}
	al, ok := ia.X.(*ssa.Alloc)
	if !ok {
		return nil
	}
	for _, ref := range *al.Referrers() {
		if sl, ok := ref.(*ssa.Slice); ok {
			for _, r2 := range *sl.Referrers() {
				if call, ok := r2.(ssa.CallInstruction); ok {
					return call
				}
			}
		}
	}
	return nil
}

// isVarargsOf는 op가 ptr(또는 그 인터페이스 값)을 담은 가변 인자 슬라이스인지 본다.
func isVarargsOf(op, ptr ssa.Value) bool {
	sl, ok := op.(*ssa.Slice)
	if !ok {
		return false
	}
	al, ok := sl.X.(*ssa.Alloc)
	if !ok {
		return false
	}
	for _, ref := range *al.Referrers() {
		if ia, ok := ref.(*ssa.IndexAddr); ok {
			for _, r2 := range *ia.Referrers() {
				if st, ok := r2.(*ssa.Store); ok && st.Addr == ia {
					v := st.Val
					if mi, ok := v.(*ssa.MakeInterface); ok {
						v = mi.X
					}
					if v == ptr {
						return true
					}
				}
			}
		}
	}
	return false
}

// isMemCounter는 v가 (메모리에서 읽은 값) ± 값인지 본다(필드에 둔 offset += n).
func isMemCounter(v ssa.Value) bool {
	b, ok := stripConv(v).(*ssa.BinOp)
	if !ok || (b.Op != token.ADD && b.Op != token.SUB) {
		return false
	}
	for _, x := range []ssa.Value{b.X, b.Y} {
		if u, ok := stripConv(x).(*ssa.UnOp); ok && u.Op == token.MUL {
			return true
		}
	}
	return false
}

// 쿼리 라이브러리의 쿼리 지점이 아닌 메서드(Where, Model, Table 등)는 포인터 인자에 쓰지 않는다고 본다.
var queryLibs = []string{"gorm.io/gorm", "github.com/jinzhu/gorm", "database/sql", "github.com/jmoiron/sqlx", "xorm.io/xorm",
	"github.com/xorm-io/xorm", "github.com/Masterminds/squirrel", "github.com/go-gorp/gorp", "gopkg.in/gorp.v1", "gopkg.in/gorp.v2",
	"github.com/jackc/pgx", "entgo.io/ent", "gorm.io/gen", "github.com/mlogclub/simple/sqls"}

func isQueryLib(c *ssa.CallCommon) bool {
	var obj types.Object
	if c.IsInvoke() {
		obj = c.Method
	} else if sc := c.StaticCallee(); sc != nil {
		obj = sc.Object()
	}
	if obj == nil || obj.Pkg() == nil {
		return false
	}
	path := obj.Pkg().Path()
	for _, p := range queryLibs {
		if path == p || strings.HasPrefix(path, p+"/") {
			return true
		}
	}
	return false
}

// writerCall은 포인터 ptr을 받는 호출이 그 내용에 쓰는 값이다.
func (e *evaluator) writerCall(call ssa.CallInstruction, ptr ssa.Value, sub []int, fr *frame) aval {
	c := call.Common()
	if s := e.d.siteSink[call]; s != nil {
		if !isQueryDest(s, c, ptr) {
			return aval{}
		}
		r := e.queryArgs(call, fr)
		r.query = true
		return r
	}
	if scanMethods[calleeName(c)] {
		// 반복 전에 받은 rows를 반복문에서 읽으면 반복 대상의 원소다. 그 밖에는 rows를 만든 쿼리의 결과다.
		recv, _ := recvArgs(c)
		if fr.kind == fLoop {
			if ri, ok := recv.(ssa.Instruction); !ok || !fr.lc.in(ri.Block()) {
				return aval{c: vVar, src: sElem}
			}
		}
		r := e.eval(recv, fr)
		r.query = true
		return r
	}
	if isQueryLib(c) {
		return aval{}
	}
	if fr.kind == fLoop && iterMethods[calleeName(c)] {
		return aval{c: vVar, src: sElem}
	}
	// 모듈 함수: 피호출 함수 안에서 그 매개변수에 쓰는 값을 본다(호출 지점 인자에 이어 평가)
	if e.moduleCallee(c) {
		return e.calleeWrites(call, ptr, sub, fr)
	}
	// 라이브러리 함수: 수신자를 고치는 빌더 메서드(sb.Where(…))와 값을 채우는 함수(json.Unmarshal, Decode, Bind 등)만
	// 다른 인자·수신자의 값이 ptr에 들어간다고 본다. append, 로그 함수처럼 읽기만 하는 호출은 쓰기가 아니다.
	if _, ok := c.Value.(*ssa.Builtin); ok {
		if calleeName(c) != "copy" {
			return aval{}
		}
	} else if recv, _ := recvArgs(c); recv != ptr && !isFillName(calleeName(c)) {
		return aval{}
	}
	r := aval{}
	for _, op := range append([]ssa.Value{c.Value}, c.Args...) {
		if op == ptr || isVarargsOf(op, ptr) {
			continue
		}
		switch op.(type) {
		case *ssa.Function, *ssa.Builtin:
			continue
		}
		r = r.join(e.evalArg(op, fr))
	}
	r.query = false // 쿼리 결과를 직접 쓰는 호출(쿼리 지점, Scan)만 반복 운반 판별에 쓴다
	return r
}

// paramWrites는 피호출 함수 프레임 cf에서 매개변수 p(의 sub 경로)에 쓰는 값이다(기억해 둔다).
func (e *evaluator) paramWrites(p *ssa.Parameter, sub []int, cf *frame) aval {
	return e.memoize(cf, pathKey{p, "w" + fmt.Sprint(sub)}, func() aval { return e.writers(p, sub, cf) })
}

var fillPrefixes = []string{"Unmarshal", "Decode", "Scan", "Bind", "ShouldBind", "MustBind", "Copy", "Parse", "Read", "Fill",
	"Load", "Populate", "Convert", "Set", "Get", "Find", "Select", "Query"}

// isFillName은 포인터 인자에 값을 채우는 라이브러리 함수 이름인지 본다.
func isFillName(name string) bool {
	for _, p := range fillPrefixes {
		if strings.HasPrefix(name, p) {
			return true
		}
	}
	return false
}

// isQueryDest는 ptr가 읽기 쿼리의 결과를 받는 인자(db.First(&u), sqlx Get(&u, …))인지 본다.
// 수신자(핸들·빌더)와 database/sql·pgx의 인자(쿼리 입력)는 결과를 받지 않는다.
func isQueryDest(s *sinks.Sink, c *ssa.CallCommon, ptr ssa.Value) bool {
	if s.Kind != sinks.Read || s.Access == "sql" || s.Access == "pgx" {
		return false
	}
	recv, _ := recvArgs(c)
	return recv != ptr
}

// rest는 root에서 cur까지 온 뒤 남은 경로다(피호출 함수 매개변수 기준).
func rest(cur, path []int) []int {
	if len(path) > len(cur) {
		return path[len(cur):]
	}
	return nil
}

const maxFrameDepth = 8

func frameDepth(fr *frame) int {
	n := 0
	for ; fr != nil; fr = fr.parent {
		n++
	}
	return n
}

// calleeWrites는 모듈 함수 호출 call이 인자 ptr가 가리키는 곳(sub 경로)에 쓰는 값이다.
// 호출 그래프의 대상(최대 3개) 안에서 해당 매개변수에 쓰는 명령을 모은다.
func (e *evaluator) calleeWrites(call ssa.CallInstruction, ptr ssa.Value, sub []int, fr *frame) aval {
	args := callArgs(call)
	idx := -1
	for i, a := range args {
		if a == ptr {
			idx = i
		}
	}
	if idx < 0 || frameDepth(fr) > maxFrameDepth {
		return aval{}
	}
	var targets []*ssa.Function
	for _, ed := range e.d.siteOut[call] {
		if ed.site == call && ed.label != "funcarg" && ed.to.Blocks != nil {
			targets = append(targets, ed.to)
		}
	}
	r := aval{}
	for i, t := range targets {
		if i >= 3 || idx >= len(t.Params) || len(args) != len(t.Params) {
			break
		}
		k := kidKey{call, t}
		cf := fr.kids[k]
		if cf == nil {
			cf = newFrame(t, fInner, fr)
			cf.site = call
			if fr.kids == nil {
				fr.kids = map[kidKey]*frame{}
			}
			fr.kids[k] = cf
		}
		r = r.join(e.paramWrites(t.Params[idx], sub, cf))
	}
	return r
}

// moduleCallee는 호출 대상이 주 모듈의 함수(메서드)인지 본다.
func (e *evaluator) moduleCallee(c *ssa.CallCommon) bool {
	if c.IsInvoke() {
		return c.Method.Pkg() != nil && e.d.p.inModulePath(c.Method.Pkg().Path())
	}
	if sc := c.StaticCallee(); sc != nil {
		return e.d.p.inModule(sc)
	}
	return false
}

// queryArgs는 쿼리 지점의 인자다: 호출 인자(수신자 제외)와, 수신자가 빌더 체인(db.Where(…).Order(…))이면
// 체인 호출들의 인자. 체인의 바탕(전역 db, 필드 s.db, 매개변수 tx)은 인자가 아니다.
func (e *evaluator) queryArgs(call ssa.CallInstruction, fr *frame) aval {
	return e.memoize(fr, qMark{call}, func() aval {
		recv, args := recvArgs(call.Common())
		r := aval{}
		for _, a := range args {
			if !isContext(a.Type()) {
				r = r.join(e.evalArg(a, fr))
			}
		}
		if recv != nil {
			r = r.join(e.sideCalls(recv, fr))
		}
		return r.join(e.chain(recv, fr, 0))
	})
}

// sideCalls는 빌더 값 b에 따로 부른 쿼리 라이브러리 메서드의 인자다(xorm 세션처럼 수신자를 고치는 빌더:
// session.Where("object_id = ?", id); session.Find(&out)).
func (e *evaluator) sideCalls(b ssa.Value, fr *frame) aval {
	r := aval{}
	refs := b.Referrers()
	if refs == nil {
		return r
	}
	for _, ref := range *refs {
		call, ok := ref.(ssa.CallInstruction)
		if !ok || !e.inLoopFrame(call, fr) || !isQueryLib(call.Common()) || e.d.siteSink[call] != nil {
			continue
		}
		if recv, args := recvArgs(call.Common()); recv == b {
			for _, a := range args {
				if !isContext(a.Type()) {
					r = r.join(e.evalArg(a, fr))
				}
			}
		}
	}
	return r
}

func (e *evaluator) chain(v ssa.Value, fr *frame, depth int) aval {
	if v == nil || depth > 40 {
		return aval{}
	}
	if instr, ok := v.(ssa.Instruction); ok && !e.inLoopFrame(instr, fr) {
		return aval{} // 반복문 전에 만든 빌더
	}
	switch x := v.(type) {
	case *ssa.ChangeType:
		return e.chain(x.X, fr, depth+1)
	case *ssa.MakeInterface:
		return e.chain(x.X, fr, depth+1)
	case *ssa.ChangeInterface:
		return e.chain(x.X, fr, depth+1)
	case *ssa.TypeAssert:
		return e.chain(x.X, fr, depth+1)
	case *ssa.Extract:
		return e.chain(x.Tuple, fr, depth+1)
	case *ssa.Call:
		recv, args := recvArgs(x.Common())
		r := aval{}
		for _, a := range args {
			if !isContext(a.Type()) {
				r = r.join(e.evalArg(a, fr))
			}
		}
		return r.join(e.sideCalls(x, fr)).join(e.chain(recv, fr, depth+1))
	case *ssa.Phi:
		if fr.cbusy[chainMark{x}] {
			return aval{}
		}
		fr.cbusy[chainMark{x}] = true
		r := aval{}
		for _, y := range x.Edges {
			r = r.join(e.chain(y, fr, depth+1))
		}
		delete(fr.cbusy, chainMark{x})
		return r
	case *ssa.Parameter:
		if fr.kind == fInner && fr.site != nil && fr.noArgs == "" {
			args := callArgs(fr.site)
			for i, q := range fr.fn.Params {
				if q == x && i < len(args) {
					return e.chain(args[i], fr.parent, depth+1)
				}
			}
		}
	}
	return aval{}
}
