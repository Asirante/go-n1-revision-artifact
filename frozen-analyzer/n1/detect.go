package n1

import (
	"go/token"
	"go/types"
	"path/filepath"
	"sort"
	"strings"
	"time"

	"golang.org/x/tools/go/ssa"

	"github.com/placeholder/go-n1/analyzer/sinks"
)

// Finding은 결과 한 건 = (반복문, 루프 안 호출, 종류)다.
type Finding struct {
	Kind   string `json:"kind"` // read, write
	Loop   Loc    `json:"loop"`
	Call   Call   `json:"call"`
	Sink   Sink   `json:"sink"`
	Path   []Step `json:"path"`
	Depth  int    `json:"depth"`
	Via    string `json:"via"`
	NSinks int    `json:"n_sinks"` // 깊이 제한 안에서 닿는 서로 다른 쿼리 지점 수 (상한 maxSinkCount)

	// 2단계(읽기 결과만): 기준2~4 판별. ExcludedReason이 비어 있으면 가능성 높은 N+1로 남는다(Likely).
	Criteria       *Criteria `json:"criteria,omitempty"`
	ExcludedReason string    `json:"excluded_reason,omitempty"` // 쉼표로 구분: c2:invariant, c3:fixed, c4:channel, c4:page, c4:chain
	Likely         bool      `json:"likely"`
}

type Loc struct {
	File     string `json:"file"`
	Line     int    `json:"line"`
	IterKind string `json:"iter_kind,omitempty"`
	Header   string `json:"header,omitempty"`
	Func     string `json:"func,omitempty"`
}

type Call struct {
	File       string `json:"file"`
	Line       int    `json:"line"`        // 호출식 시작 줄
	LparenLine int    `json:"lparen_line"` // 여는 괄호 줄 (SSA 위치)
	Callee     string `json:"callee"`
	Expr       string `json:"expr,omitempty"`
	InGo       bool   `json:"in_goroutine"`
	InClosure  bool   `json:"in_closure"`
}

type Sink struct {
	File   string `json:"file"`
	Line   int    `json:"line"`
	API    string `json:"api"`
	Access string `json:"access"`
}

// Step은 경로의 한 단계: Func 안의 File:Line 호출이 Callee로 이어진다.
type Step struct {
	Func   string `json:"func"`
	File   string `json:"file"`
	Line   int    `json:"line"`
	Callee string `json:"callee"`
	Edge   string `json:"edge,omitempty"` // call, invoke, dynamic, go(-…), defer(-…), closure, funcarg, …-cha
}

const maxSinkCount = 200

// edge는 탐색 그래프의 간선이다. site가 nil이면 클로저 간선(함수 안에서 만든 익명 함수).
type edge struct {
	site  ssa.CallInstruction
	to    *ssa.Function
	cost  int
	label string
}

type next struct {
	e    edge
	sink *sinks.Sink // 이 함수 안에서 바로 쿼리 지점을 부를 때 (e.to == nil)
}

type detector struct {
	p        *Program
	trav     map[*ssa.Function]bool
	out      map[*ssa.Function][]edge
	siteSink map[ssa.CallInstruction]*sinks.Sink
	siteOut  map[ssa.CallInstruction][]edge
	dist     [3]map[*ssa.Function]int // sinks.Kind -> 함수 -> 쿼리까지 최소 깊이
	nxt      [3]map[*ssa.Function]next
	loops    map[*ssa.Function][]*ssaLoop // 함수 -> 블록별 가장 안쪽 루프
	gw       map[*ssa.Global][]gwrite     // 전역 변수에 쓰는 명령 (기준3)
	tracer   *stracer                     // 반복 대상 출처 추적 (기준3)
	critSec  float64
}

// Detect는 반복문 안의 호출 중 쿼리 지점에 도달하는 것을 찾는다.
func (p *Program) Detect() []Finding {
	t0 := time.Now()
	d := &detector{
		p:        p,
		trav:     map[*ssa.Function]bool{},
		out:      map[*ssa.Function][]edge{},
		siteSink: map[ssa.CallInstruction]*sinks.Sink{},
		siteOut:  map[ssa.CallInstruction][]edge{},
		loops:    map[*ssa.Function][]*ssaLoop{},
	}
	d.tracer = d.newTracer()
	var funcs []*ssa.Function
	for fn := range p.all {
		if fn.Blocks == nil {
			continue
		}
		if isGlue(fn) || p.inModule(fn) {
			d.trav[fn] = true
			funcs = append(funcs, fn)
		}
	}
	sortFuncs(funcs)
	p.Stats.ModuleFuncs = len(funcs)
	for _, fn := range funcs {
		d.scan(fn)
	}
	for _, k := range []sinks.Kind{sinks.Read, sinks.Write} {
		d.propagate(k, funcs)
	}
	var out []Finding
	for _, fn := range funcs {
		if isGlue(fn) {
			continue
		}
		out = append(out, d.loopFindings(fn)...)
	}
	sort.SliceStable(out, func(i, j int) bool {
		a, b := out[i], out[j]
		if a.Call.File != b.Call.File {
			return a.Call.File < b.Call.File
		}
		if a.Loop.Line != b.Loop.Line {
			return a.Loop.Line < b.Loop.Line
		}
		if a.Call.Line != b.Call.Line {
			return a.Call.Line < b.Call.Line
		}
		return a.Kind < b.Kind
	})
	for _, f := range out {
		if f.Kind == "read" {
			p.Stats.Reads++
			if f.Likely {
				p.Stats.Likely++
			}
		} else {
			p.Stats.Writes++
		}
	}
	p.Stats.DetectSec = since(t0)
	p.Stats.CriteriaSec = float64(int(d.critSec*1000)) / 1000
	return out
}

// cost는 from에서 to로 가는 간선이 깊이에 더하는 값이다.
func cost(from, to *ssa.Function) int {
	if isGlue(to) {
		return 0
	}
	if to.Parent() != nil && topLevel(to) == topLevel(from) {
		return 0 // 같은 함수 안에 중첩된 익명 함수
	}
	return 1
}

// classifyFunc는 SSA 함수(구체 함수, wrapper, 인스턴스)를 쿼리 지점 표로 판정한다.
func classifyFunc(fn *ssa.Function) *sinks.Sink {
	if f, ok := fn.Object().(*types.Func); ok {
		return sinks.Classify(f)
	}
	return nil
}

// scan은 fn 안의 호출 지점을 쿼리 지점과 탐색 간선으로 나눈다.
func (d *detector) scan(fn *ssa.Function) {
	node := d.p.Graph.Nodes[fn]
	callees := map[ssa.CallInstruction][]*ssa.Function{}
	if node != nil {
		for _, e := range node.Out {
			callees[e.Site] = append(callees[e.Site], e.Callee.Func)
		}
	}
	// VTA가 대상을 하나도 찾지 못한 인터페이스 호출은 CHA로 보완한다
	// (구체 값이 분석 범위 밖에서 들어오는 경우: 의존 라이브러리 안의 생성, 대입하는 코드가 없는 필드 등).
	chaSites := map[ssa.CallInstruction]bool{}
	if cn := d.p.CHA.Nodes[fn]; cn != nil && d.p.CHA != d.p.Graph {
		for _, e := range cn.Out {
			if e.Site.Common().IsInvoke() && len(callees[e.Site]) == 0 {
				chaSites[e.Site] = true
			}
		}
		for _, e := range cn.Out {
			if chaSites[e.Site] {
				callees[e.Site] = append(callees[e.Site], e.Callee.Func)
			}
		}
	}
	// 클로저 간선: fn 안에서 만들어 실행하는(호출·go·defer하거나 인자로 넘기는) 익명 함수
	for _, b := range fn.Blocks {
		for _, instr := range b.Instrs {
			for _, cv := range closureValues(instr) {
				if cv.fn.Parent() == fn && d.executed(cv.v, 0) && !d.skipGo(instr, cv.fn) {
					d.out[fn] = append(d.out[fn], edge{to: cv.fn, cost: 0, label: "closure"})
				}
			}
		}
	}
	for _, b := range fn.Blocks {
		for _, instr := range b.Instrs {
			site, ok := instr.(ssa.CallInstruction)
			if !ok {
				continue
			}
			if _, isGo := site.(*ssa.Go); isGo && d.p.Cfg.NoGoroutines {
				continue // 고루틴 탐색 끄기(제거 실험)
			}
			common := site.Common()
			targets := callees[site]
			if sc := common.StaticCallee(); sc != nil && len(targets) == 0 {
				targets = []*ssa.Function{sc}
			}
			sortFuncs(targets)
			// 쿼리 지점 판정: 읽기를 쓰기보다 먼저 본다
			var sink *sinks.Sink
			consider := func(s *sinks.Sink) {
				if s != nil && (sink == nil || (s.Kind == sinks.Read && sink.Kind != sinks.Read)) {
					sink = s
				}
			}
			if common.IsInvoke() {
				consider(sinks.Classify(common.Method))
			}
			for _, t := range targets {
				consider(classifyFunc(t))
			}
			if sink != nil {
				d.siteSink[site] = sink
				continue
			}
			label := edgeLabel(site)
			if chaSites[site] {
				label += "-cha"
			}
			var es []edge
			libCall := true
			for _, t := range targets {
				if !d.trav[t] {
					continue
				}
				libCall = false
				es = append(es, edge{site: site, to: t, cost: cost(fn, t), label: label})
			}
			// 라이브러리에 넘긴 함수 값은 호출된다고 본다 (익명 함수는 클로저 간선이 이미 있음)
			if libCall && !(d.p.Cfg.NoGoroutines && isGoLauncher(common)) {
				for _, a := range common.Args {
					if t := d.funcArg(a); t != nil && d.trav[t] && t.Parent() == nil {
						es = append(es, edge{site: site, to: t, cost: cost(fn, t), label: "funcarg"})
					}
				}
			}
			if len(es) > 0 {
				d.siteOut[site] = es
				d.out[fn] = append(d.out[fn], es...)
			}
		}
	}
}

// edgeLabel은 호출 지점의 종류다: call(정적), invoke(인터페이스 메서드), dynamic(함수 값),
// go·defer 문이면 앞에 go-, defer-를 붙인다(정적 호출이면 go, defer만).
func edgeLabel(site ssa.CallInstruction) string {
	kind := "call"
	c := site.Common()
	switch {
	case c.IsInvoke():
		kind = "invoke"
	case c.StaticCallee() == nil:
		kind = "dynamic"
	}
	prefix := ""
	switch site.(type) {
	case *ssa.Go:
		prefix = "go"
	case *ssa.Defer:
		prefix = "defer"
	}
	switch {
	case prefix == "":
		return kind
	case kind == "call":
		return prefix
	}
	return prefix + "-" + kind
}

// funcValue는 값이 함수(또는 클로저, 바운드 메서드)면 그 함수를 돌려준다.
func funcValue(v ssa.Value) *ssa.Function {
	switch v := v.(type) {
	case *ssa.Function:
		return v
	case *ssa.MakeClosure:
		if f, ok := v.Fn.(*ssa.Function); ok {
			return f
		}
	case *ssa.ChangeType:
		return funcValue(v.X)
	}
	return nil
}

// funcArg는 라이브러리 호출 인자로 넘긴 함수 값이다. 라이브러리의 이름 붙은 함수 타입
// (http.HandlerFunc, gin.HandlerFunc 등)으로 바꿔 넘기는 것은 등록으로 보고 제외한다.
func (d *detector) funcArg(v ssa.Value) *ssa.Function {
	if ct, ok := v.(*ssa.ChangeType); ok && d.isLibFuncType(ct.Type()) {
		return nil
	}
	return funcValue(v)
}

// isLibFuncType은 주 모듈 밖에서 선언한 이름 붙은 함수 타입인지 본다.
func (d *detector) isLibFuncType(t types.Type) bool {
	var obj *types.TypeName
	switch t := t.(type) {
	case *types.Named:
		obj = t.Obj()
	case *types.Alias:
		obj = t.Obj()
	default:
		return false
	}
	if _, ok := t.Underlying().(*types.Signature); !ok || obj.Pkg() == nil {
		return false
	}
	path := obj.Pkg().Path()
	return path != d.p.ModulePath && !strings.HasPrefix(path, d.p.ModulePath+"/")
}

// executed는 함수 값 v가 실행되는지 본다: 직접 호출(call, go, defer)되거나 호출 인자로 넘겨지면 참.
// 필드·슬라이스에 저장, 반환, 가변 인자(슬라이스로 포장), 라이브러리의 이름 붙은 함수 타입으로
// 변환하는 경우는 실행으로 보지 않는다. 그런 값이 나중에 호출되는 경로는 VTA 간선이 맡는다.
func (d *detector) executed(v ssa.Value, depth int) bool {
	refs := v.Referrers()
	if refs == nil || depth > 3 {
		return false
	}
	for _, r := range *refs {
		switch r := r.(type) {
		case ssa.CallInstruction:
			c := r.Common()
			if c.Value == v {
				return true
			}
			for _, a := range c.Args {
				if a == v && !(d.p.Cfg.NoGoroutines && isGoLauncher(c)) {
					return true
				}
			}
		case *ssa.ChangeType:
			if !d.isLibFuncType(r.Type()) && d.executed(r, depth+1) {
				return true
			}
		}
	}
	return false
}

// propagate는 쿼리 지점을 직접 부르는 함수에서 시작해 역방향 0-1 BFS로
// 각 함수의 "쿼리까지 최소 깊이"와 다음 간선을 구한다.
func (d *detector) propagate(k sinks.Kind, funcs []*ssa.Function) {
	dist := map[*ssa.Function]int{}
	nxt := map[*ssa.Function]next{}
	type redge struct {
		from *ssa.Function
		e    edge
	}
	rev := map[*ssa.Function][]redge{}
	var deque []*ssa.Function
	for _, fn := range funcs {
		for _, e := range d.out[fn] {
			rev[e.to] = append(rev[e.to], redge{fn, e})
		}
		// 함수 안의 첫 쿼리 지점(위치 순)
		for _, b := range fn.Blocks {
			for _, instr := range b.Instrs {
				site, ok := instr.(ssa.CallInstruction)
				if !ok {
					continue
				}
				if s := d.siteSink[site]; s != nil && s.Kind == k {
					if _, done := dist[fn]; !done || site.Pos() < nxt[fn].e.site.Pos() {
						dist[fn] = 0
						nxt[fn] = next{e: edge{site: site}, sink: s}
					}
				}
			}
		}
	}
	for _, fn := range funcs {
		if _, ok := dist[fn]; ok {
			deque = append(deque, fn)
		}
	}
	max := d.p.Cfg.MaxDepth
	for len(deque) > 0 {
		g := deque[0]
		deque = deque[1:]
		dg := dist[g]
		for _, r := range rev[g] {
			nd := dg + r.e.cost
			if nd > max {
				continue
			}
			if old, ok := dist[r.from]; ok && old <= nd {
				continue
			}
			dist[r.from] = nd
			nxt[r.from] = next{e: r.e}
			if r.e.cost == 0 {
				deque = append([]*ssa.Function{r.from}, deque...)
			} else {
				deque = append(deque, r.from)
			}
		}
	}
	d.dist[k], d.nxt[k] = dist, nxt
}

// rootSite는 반복문 안의 호출 하나다.
type rootSite struct {
	site      ssa.CallInstruction
	fn        *ssa.Function // site를 가진 함수 (반복문 함수 또는 그 안의 클로저)
	inGo      bool
	inClosure bool
}

func (d *detector) innermost(fn *ssa.Function) []*ssaLoop {
	if in, ok := d.loops[fn]; ok {
		return in
	}
	_, in := findLoops(fn)
	d.loops[fn] = in
	return in
}

func (d *detector) loopFindings(fn *ssa.Function) []Finding {
	loops, in := findLoops(fn)
	d.loops[fn] = in
	var out []Finding
	emit := func(lc *loopCtx, inLoop func(b *ssa.BasicBlock) bool) {
		if lc.info.gen && !d.p.Cfg.IncludeGenerated {
			return
		}
		d.p.Stats.Loops++
		roots, closures := d.roots(fn, inLoop)
		for _, r := range roots {
			for _, k := range []sinks.Kind{sinks.Read, sinks.Write} {
				if f, ok := d.finding(fn, lc, r, closures, k); ok {
					out = append(out, f)
				}
			}
		}
	}
	for _, l := range loops {
		emit(&loopCtx{fn: fn, loop: l, info: d.p.describeLoop(fn, l)}, func(b *ssa.BasicBlock) bool { return in[b.Index] == l })
	}
	// range-over-func: SSA가 반복문 몸체를 yield 함수로 만든다. 그 함수의 몸체(자기 안쪽 루프 제외)가 반복문 몸체다.
	if isYield(fn) {
		emit(&loopCtx{fn: fn, yield: true, info: d.p.describeRangeFunc(fn)}, func(b *ssa.BasicBlock) bool { return in[b.Index] == nil })
	}
	return out
}

func isYield(fn *ssa.Function) bool { return fn.Synthetic == "range-over-func yield" }

// loopOwner는 yield 함수면 반복문을 쓴 바깥 함수를 돌려준다.
func loopOwner(fn *ssa.Function) *ssa.Function {
	for isYield(fn) && fn.Parent() != nil {
		fn = fn.Parent()
	}
	return fn
}

// roots는 반복문 몸체 블록(inLoop)의 호출과, 몸체에서 만든 클로저 안의 호출을 모은다.
// 클로저 안에서도 그 클로저 자신의 반복문 안에 있는 호출은 그 반복문 몫이다.
// range-over-func의 yield 함수는 그 자체가 반복문이므로 클로저로 펼치지 않는다.
func (d *detector) roots(fn *ssa.Function, inLoop func(b *ssa.BasicBlock) bool) ([]rootSite, map[*ssa.Function]bool) {
	var roots []rootSite
	closures := map[*ssa.Function]bool{}
	var addClosure func(c *ssa.Function, inGo bool)
	addClosure = func(c *ssa.Function, inGo bool) {
		if closures[c] || c.Blocks == nil || isYield(c) {
			return
		}
		closures[c] = true
		cin := d.innermost(c)
		for _, b := range c.Blocks {
			own := cin[b.Index] == nil
			for _, instr := range b.Instrs {
				if own {
					if site, ok := instr.(ssa.CallInstruction); ok {
						if _, isGo := site.(*ssa.Go); !(isGo && d.p.Cfg.NoGoroutines) {
							roots = append(roots, rootSite{site: site, fn: c, inGo: inGo, inClosure: true})
						}
					}
				}
				for _, cv := range closureValues(instr) {
					if cv.fn.Parent() == c && d.executed(cv.v, 0) && !d.skipGo(instr, cv.fn) {
						addClosure(cv.fn, inGo || isGoCallee(instr, cv.fn))
					}
				}
			}
		}
	}
	for _, b := range fn.Blocks {
		if !inLoop(b) {
			continue
		}
		for _, instr := range b.Instrs {
			if site, ok := instr.(ssa.CallInstruction); ok {
				_, isGo := site.(*ssa.Go)
				if !(isGo && d.p.Cfg.NoGoroutines) {
					roots = append(roots, rootSite{site: site, fn: fn, inGo: isGo})
				}
			}
			for _, cv := range closureValues(instr) {
				if cv.fn.Parent() == fn && d.executed(cv.v, 0) && !d.skipGo(instr, cv.fn) {
					addClosure(cv.fn, isGoCallee(instr, cv.fn))
				}
			}
		}
	}
	return roots, closures
}

type closureVal struct {
	fn *ssa.Function
	v  ssa.Value // MakeClosure 또는 자유 변수 없는 익명 함수 자체
}

// closureValues는 명령어가 값으로 쓰는 익명 함수들이다.
func closureValues(instr ssa.Instruction) []closureVal {
	var out []closureVal
	if mc, ok := instr.(*ssa.MakeClosure); ok {
		if f, ok := mc.Fn.(*ssa.Function); ok {
			out = append(out, closureVal{f, mc})
		}
		return out
	}
	for _, op := range instr.Operands(nil) {
		if op == nil || *op == nil {
			continue
		}
		if f, ok := (*op).(*ssa.Function); ok && f.Parent() != nil {
			out = append(out, closureVal{f, f})
		}
	}
	return out
}

// isGoCallee는 instr가 go 문이고 c가 그 대상이거나, c를 만든 MakeClosure가 go 문의 대상인지 본다.
func isGoCallee(instr ssa.Instruction, c *ssa.Function) bool {
	if g, ok := instr.(*ssa.Go); ok {
		return funcValue(g.Call.Value) == c
	}
	if mc, ok := instr.(*ssa.MakeClosure); ok {
		for _, r := range *mc.Referrers() {
			if g, ok := r.(*ssa.Go); ok && g.Call.Value == mc {
				return true
			}
			if call, ok := r.(ssa.CallInstruction); ok && isGoLauncher(call.Common()) && hasArg(call.Common(), mc) {
				return true
			}
		}
	}
	if call, ok := instr.(ssa.CallInstruction); ok && isGoLauncher(call.Common()) && hasArg(call.Common(), c) {
		return true
	}
	return false
}

func hasArg(c *ssa.CallCommon, v ssa.Value) bool {
	for _, a := range c.Args {
		if a == v {
			return true
		}
	}
	return false
}

// isGoLauncher는 넘긴 함수를 새 고루틴에서 실행하는 라이브러리 메서드다(errgroup.Group.Go, sync.WaitGroup.Go, conc).
func isGoLauncher(c *ssa.CallCommon) bool {
	sc := c.StaticCallee()
	if sc == nil || (sc.Name() != "Go" && sc.Name() != "TryGo") || sc.Signature.Recv() == nil {
		return false
	}
	obj := sc.Object()
	if obj == nil || obj.Pkg() == nil {
		return false
	}
	switch obj.Pkg().Path() {
	case "sync", "golang.org/x/sync/errgroup", "github.com/sourcegraph/conc", "github.com/sourcegraph/conc/pool":
		return true
	}
	return false
}

// skipGo는 고루틴 탐색을 끈 실행(-no-goroutines)에서 고루틴으로 실행되는 클로저를 뺀다.
func (d *detector) skipGo(instr ssa.Instruction, c *ssa.Function) bool {
	return d.p.Cfg.NoGoroutines && isGoCallee(instr, c)
}

func (d *detector) finding(fn *ssa.Function, lc *loopCtx, r rootSite, closures map[*ssa.Function]bool, k sinks.Kind) (Finding, bool) {
	p := d.p
	info := lc.info
	var hops []edge // 루프 안 호출에서 쿼리 지점이 있는 함수까지의 간선
	var sinkSite ssa.CallInstruction
	var sink *sinks.Sink
	depth := 0
	if s := d.siteSink[r.site]; s != nil {
		if s.Kind != k {
			return Finding{}, false
		}
		sinkSite, sink = r.site, s
	} else {
		var ok bool
		depth, hops, ok = d.search(r, closures, k)
		if !ok {
			return Finding{}, false
		}
		last := hops[len(hops)-1].to
		sinkSite, sink = d.nxt[k][last].e.site, d.nxt[k][last].sink
	}

	f := Finding{Kind: k.String(), Depth: depth}
	f.Loop = p.loc(info.pos)
	f.Loop.IterKind, f.Loop.Header, f.Loop.Func = info.kind, info.header, shortName(loopOwner(fn))
	f.Call = p.callInfo(r.site)
	f.Call.InGo, f.Call.InClosure = r.inGo, r.inClosure

	var via []string
	cur := r.fn
	for _, e := range hops {
		st := Step{Func: shortName(cur), Callee: shortName(e.to), Edge: e.label}
		if e.site != nil {
			st.File, st.Line = p.loc(e.site.Pos()).File, p.callLine(e.site)
		}
		f.Path = append(f.Path, st)
		if !isGlue(e.to) && e.cost > 0 {
			via = append(via, shortName(e.to))
		}
		cur = e.to
	}
	sl := p.loc(sinkSite.Pos())
	line := p.callLine(sinkSite)
	f.Path = append(f.Path, Step{Func: shortName(cur), File: sl.File, Line: line, Callee: sink.Name, Edge: edgeLabel(sinkSite)})
	f.Sink = Sink{File: sl.File, Line: line, API: sink.Name, Access: sink.Access}
	f.Via = strings.Join(append(via, sink.Name), " -> ")
	f.NSinks = d.countSinks(r, closures, k)
	if k == sinks.Read {
		t0 := time.Now()
		var reasons []string
		f.Criteria, reasons = d.criteria(lc, r, closures)
		f.ExcludedReason = strings.Join(reasons, ",")
		f.Likely = len(reasons) == 0
		d.critSec += time.Since(t0).Seconds()
	}
	return f, true
}

// search는 루프 안 호출 r에서 쿼리 지점(종류 k)이 있는 함수까지 가장 얕은 경로를 전방 0-1 BFS로 찾는다.
// 루프 몸체에서 만든 클로저(closures)는 이미 시작점으로 펼쳤으므로 어느 단계에서도 다시 들어가지 않는다.
// 역방향으로 구한 dist는 이 제외를 무시한 하한이라 가지치기에 쓸 수 있다.
func (d *detector) search(r rootSite, closures map[*ssa.Function]bool, k sinks.Kind) (int, []edge, bool) {
	max := d.p.Cfg.MaxDepth
	dist := d.dist[k]
	best := map[*ssa.Function]int{}
	parent := map[*ssa.Function]edge{}
	from := map[*ssa.Function]*ssa.Function{}
	type item struct {
		fn   *ssa.Function
		cost int
	}
	var deque []item
	push := func(prev *ssa.Function, e edge, c int) {
		if closures[e.to] {
			return
		}
		dg, ok := dist[e.to]
		if !ok || c+dg > max {
			return
		}
		if old, seen := best[e.to]; seen && old <= c {
			return
		}
		best[e.to], parent[e.to], from[e.to] = c, e, prev
		if e.cost == 0 {
			deque = append([]item{{e.to, c}}, deque...)
		} else {
			deque = append(deque, item{e.to, c})
		}
	}
	for _, e := range d.siteOut[r.site] {
		push(nil, e, e.cost)
	}
	for len(deque) > 0 {
		it := deque[0]
		deque = deque[1:]
		if it.cost > best[it.fn] {
			continue
		}
		if d.nxt[k][it.fn].sink != nil { // 이 함수 안에서 바로 쿼리 지점을 부른다 (dist 0은 비용 0 간선을 거친 경우도 포함)
			var hops []edge
			for fn := it.fn; fn != nil; fn = from[fn] {
				hops = append([]edge{parent[fn]}, hops...)
			}
			return it.cost, hops, true
		}
		for _, e := range d.out[it.fn] {
			push(it.fn, e, it.cost+e.cost)
		}
	}
	return 0, nil, false
}

// countSinks는 루프 안 호출에서 깊이 제한 안에 닿는 서로 다른 쿼리 지점 수를 센다(상한 maxSinkCount).
func (d *detector) countSinks(r rootSite, closures map[*ssa.Function]bool, k sinks.Kind) int {
	if d.siteSink[r.site] != nil {
		return 1
	}
	max := d.p.Cfg.MaxDepth
	seen := map[ssa.CallInstruction]bool{}
	best := map[*ssa.Function]int{}
	type item struct {
		fn    *ssa.Function
		depth int
	}
	var queue []item
	add := func(e edge, nd int) {
		if closures[e.to] {
			return
		}
		if dg, ok := d.dist[k][e.to]; ok && nd+dg <= max {
			queue = append(queue, item{e.to, nd})
		}
	}
	for _, e := range d.siteOut[r.site] {
		add(e, e.cost)
	}
	for len(queue) > 0 && len(seen) < maxSinkCount && len(best) < 5000 {
		it := queue[0]
		queue = queue[1:]
		if old, ok := best[it.fn]; ok && old <= it.depth {
			continue
		}
		best[it.fn] = it.depth
		for _, b := range it.fn.Blocks {
			for _, instr := range b.Instrs {
				if site, ok := instr.(ssa.CallInstruction); ok {
					if s := d.siteSink[site]; s != nil && s.Kind == k {
						seen[site] = true
					}
				}
			}
		}
		for _, e := range d.out[it.fn] {
			add(e, it.depth+e.cost)
		}
	}
	return len(seen)
}

func (p *Program) loc(pos token.Pos) Loc {
	if !pos.IsValid() {
		return Loc{}
	}
	ps := p.Fset.Position(pos)
	return Loc{File: p.rel(ps.Filename), Line: ps.Line}
}

func (p *Program) rel(name string) string {
	if r, err := filepath.Rel(p.Cfg.Root, name); err == nil && !strings.HasPrefix(r, "..") {
		return filepath.ToSlash(r)
	}
	return name
}

// callLine은 호출식이 시작하는 줄이다(여는 괄호 위치로 AST 호출식을 찾는다).
func (p *Program) callLine(site ssa.CallInstruction) int {
	pos := site.Common().Pos()
	if ce := p.idx.calls[pos]; ce != nil {
		return p.Fset.Position(ce.Pos()).Line
	}
	if site.Pos().IsValid() {
		return p.Fset.Position(site.Pos()).Line
	}
	return p.Fset.Position(pos).Line
}

func (p *Program) callInfo(site ssa.CallInstruction) Call {
	c := Call{}
	pos := site.Common().Pos()
	if !pos.IsValid() {
		pos = site.Pos()
	}
	l := p.loc(pos)
	c.File, c.LparenLine = l.File, l.Line
	c.Line = p.callLine(site)
	if ce := p.idx.calls[site.Common().Pos()]; ce != nil {
		c.Expr = p.nodeStr(ce)
	}
	common := site.Common()
	switch {
	case common.IsInvoke():
		c.Callee = common.Method.FullName()
	case common.StaticCallee() != nil:
		c.Callee = shortName(common.StaticCallee())
	default:
		c.Callee = "(dynamic)"
	}
	return c
}
