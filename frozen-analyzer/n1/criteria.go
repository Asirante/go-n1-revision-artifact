package n1

import (
	"fmt"
	"strings"

	"golang.org/x/tools/go/ssa"

	"github.com/placeholder/go-n1/analyzer/sinks"
)

// Criteria는 읽기 결과 한 건에 대한 기준2~4 판별이다(판정 기준 v1, 설계 docs/analyzer-design.md 7절).
type Criteria struct {
	C2     string `json:"c2"`                // dep(반복 변수 의존), invariant(반복 불변 쿼리), uncertain(추적이 끊김)
	C2Src  string `json:"c2_src,omitempty"`  // dep일 때 달라지는 출처: elem, counter, query, chan, chunk, other
	C2Why  string `json:"c2_why,omitempty"`  // uncertain일 때 추적이 끊긴 이유
	C2Sink string `json:"c2_sink,omitempty"` // 판정을 정한 쿼리 지점 (file:line api)
	Sinks  int    `json:"c2_sinks"`          // 살펴본 읽기 쿼리 지점 수 (깊이 제한 안, 상한 200)
	C3     string `json:"c3_source"`         // 반복 대상 출처: db, request, external, fixed, unknown
	C3Why  string `json:"c3_why,omitempty"`
	C4     string `json:"c4"` // ok, channel(채널 반복), page(페이지·청크 반복), chain(반복 사이 의존)
}

// 제외 이유(excluded_reason)
const (
	exInvariant = "c2:invariant" // 반복 불변 쿼리
	exFixed     = "c3:fixed"     // 코드 고정 목록
	exChannel   = "c4:channel"
	exPage      = "c4:page"
	exChain     = "c4:chain"
)

// 한 행만 읽는 API(반복 사이 의존 중 "연쇄 조회"와 "커서 페이지"를 나눌 때 쓴다)
var singleRow = map[string]bool{
	"First": true, "Take": true, "Last": true, "FirstOrCreate": true, "FirstOrInit": true, "Row": true,
	"QueryRow": true, "QueryRowContext": true, "QueryRowx": true, "QueryRowxContext": true, "Get": true, "GetContext": true,
	"SelectOne": true, "SelectInt": true, "SelectNullInt": true, "SelectFloat": true, "SelectNullFloat": true, "SelectStr": true, "SelectNullStr": true,
	"Only": true, "OnlyX": true, "OnlyID": true, "OnlyIDX": true, "FirstX": true, "FirstID": true, "FirstIDX": true,
	"Count": true, "CountX": true, "Exist": true, "ExistX": true, "Int": true, "IntX": true, "String": true, "StringX": true,
	"Float64": true, "Float64X": true, "Bool": true, "BoolX": true, "Sum": true, "SumInt": true, "FindOne": true,
}

func apiMethod(name string) string {
	if i := strings.LastIndex(name, "."); i >= 0 {
		return name[i+1:]
	}
	return name
}

type sinkAt struct {
	site ssa.CallInstruction
	fr   *frame
	sink *sinks.Sink
}

// criteria는 루프 안 호출 r의 기준2~4를 판별하고 제외 이유를 돌려준다.
func (d *detector) criteria(lc *loopCtx, r rootSite, closures map[*ssa.Function]bool) (*Criteria, []string) {
	if lc.c3 == nil {
		t := d.tracer
		t.steps = 0
		res := t.loopSource(lc)
		lc.c3 = &res
	}
	e := &evaluator{d: d, minDep: 1 << 30}
	root := e.rootFrame(lc, r.fn)
	found := d.readSinks(e, root, r, closures)

	c := &Criteria{C3: lc.c3.Kind.String(), C3Why: lc.c3.Note, C4: "ok", Sinks: len(found)}
	type res struct {
		at sinkAt
		v  aval
		c4 string
	}
	var dep, unc, excl []res
	for _, f := range found {
		v := e.queryArgs(f.site, f.fr)
		switch v.c {
		case vVar:
			x := res{f, v, lc.c4(v, f.sink)}
			if x.c4 == "ok" {
				dep = append(dep, x)
			} else {
				excl = append(excl, x)
			}
		case vUnc:
			unc = append(unc, res{at: f, v: v})
		}
	}
	loc := func(x res) string {
		l := d.p.loc(x.at.site.Pos())
		return fmt.Sprintf("%s:%d %s", l.File, d.p.callLine(x.at.site), x.at.sink.Name)
	}
	var reasons []string
	switch {
	case len(dep) > 0:
		c.C2, c.C2Src, c.C2Sink = "dep", dep[0].v.src.String(), loc(dep[0])
	case len(unc) > 0:
		c.C2, c.C2Why, c.C2Sink = "uncertain", unc[0].v.why, loc(unc[0])
	case len(excl) > 0:
		c.C2, c.C2Src, c.C2Sink, c.C4 = "dep", excl[0].v.src.String(), loc(excl[0]), excl[0].c4
	default:
		c.C2 = "invariant"
		reasons = append(reasons, exInvariant)
	}
	if lc.info.kind == "channel" || lc.info.kind == "for-chan-recv" {
		c.C4 = "channel"
	}
	if lc.c3.Kind == srFixed {
		reasons = append(reasons, exFixed)
	}
	if c.C4 != "ok" {
		reasons = append(reasons, "c4:"+c.C4)
	}
	return c, reasons
}

// c4는 반복 변수에 의존하는 쿼리 하나의 기준4 판별이다.
//   - 채널에서 받은 값에 의존: channel
//   - 청크(xs[i:j], slices.Chunk)에 의존: page
//   - 앞 반복의 쿼리 결과로 갱신되는 값에 의존: 조건·세 절 for 문이고 원소 의존이 없고 여러 행을 읽으면 page(커서), 아니면 chain
//   - 산술로 갱신되는 카운터 값에 의존하고, 조건·세 절 for 문이며 원소 의존이 없으면 page(offset)
func (lc *loopCtx) c4(v aval, s *sinks.Sink) string {
	isFor := lc.info.kind == "for"
	switch {
	case v.src&sChan != 0:
		return "channel"
	case v.src&sChunk != 0:
		return "page"
	case v.src&sQuery != 0:
		if isFor && v.src&sElem == 0 && !singleRow[apiMethod(s.Name)] {
			return "page"
		}
		return "chain"
	case v.src&sCounter != 0 && isFor && v.src&sElem == 0:
		return "page"
	}
	return "ok"
}

// readSinks는 루프 안 호출에서 깊이 제한 안에 닿는 읽기 쿼리 지점과 그곳까지의 프레임을 모은다(0-1 BFS 트리, 상한 200).
// 함수마다 가장 얕은 경로 하나로만 매개변수를 잇는다.
func (d *detector) readSinks(e *evaluator, root *frame, r rootSite, closures map[*ssa.Function]bool) []sinkAt {
	if s := d.siteSink[r.site]; s != nil {
		if s.Kind == sinks.Read {
			return []sinkAt{{r.site, root, s}}
		}
		return nil
	}
	max := d.p.Cfg.MaxDepth
	dist := d.dist[sinks.Read]
	best := map[*ssa.Function]int{}
	frames := map[*ssa.Function]*frame{}
	type item struct {
		fn   *ssa.Function
		cost int
	}
	var deque []item
	push := func(parent *frame, ed edge, c int) {
		if closures[ed.to] {
			return
		}
		dg, ok := dist[ed.to]
		if !ok || c+dg > max {
			return
		}
		if old, seen := best[ed.to]; seen && old <= c {
			return
		}
		best[ed.to] = c
		frames[ed.to] = e.calleeFrame(ed, parent)
		if ed.cost == 0 {
			deque = append([]item{{ed.to, c}}, deque...)
		} else {
			deque = append(deque, item{ed.to, c})
		}
	}
	for _, ed := range d.siteOut[r.site] {
		push(root, ed, ed.cost)
	}
	var out []sinkAt
	seen := map[ssa.CallInstruction]bool{}
	done := map[*ssa.Function]bool{}
	for len(deque) > 0 && len(out) < maxSinkCount && len(best) < 5000 {
		it := deque[0]
		deque = deque[1:]
		if it.cost > best[it.fn] || done[it.fn] {
			continue
		}
		done[it.fn] = true
		fr := frames[it.fn]
		for _, b := range it.fn.Blocks {
			for _, instr := range b.Instrs {
				if site, ok := instr.(ssa.CallInstruction); ok {
					if s := d.siteSink[site]; s != nil && s.Kind == sinks.Read && !seen[site] {
						seen[site] = true
						out = append(out, sinkAt{site, fr, s})
					}
				}
			}
		}
		for _, ed := range d.out[it.fn] {
			push(fr, ed, it.cost+ed.cost)
		}
	}
	return out
}
