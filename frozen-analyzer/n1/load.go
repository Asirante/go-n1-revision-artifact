// Package n1은 반복문 안에서 호출 경로를 따라 DB 쿼리 지점에 도달하는 호출을 찾는다
// (판정 기준 v1의 기준1). 설계는 docs/analyzer-design.md에 있다.
package n1

import (
	"fmt"
	"go/ast"
	"go/token"
	"go/types"
	"sort"
	"strings"
	"time"

	"golang.org/x/tools/go/callgraph"
	"golang.org/x/tools/go/callgraph/cha"
	"golang.org/x/tools/go/callgraph/vta"
	"golang.org/x/tools/go/packages"
	"golang.org/x/tools/go/ssa"
	"golang.org/x/tools/go/ssa/ssautil"
)

// Config는 로드와 탐지 설정이다.
type Config struct {
	Dir       string   // 주 모듈 디렉터리 (packages.Load 작업 디렉터리)
	Root      string   // 보고할 파일 경로의 기준 디렉터리 (저장소 루트). 비면 Dir
	Tags      string   // 빌드 태그 (쉼표 구분, repos.lock build_tags)
	Patterns  []string // 비면 ./...
	Deps      string   // "source": 의존성까지 소스로 SSA(ssautil.AllPackages), "export": 주 모듈만 소스
	CallGraph string   // "vta"(기본) 또는 "cha"
	MaxDepth  int      // 루프 안 호출에서 쿼리 지점까지 최대 깊이 (기본 3)

	// Intra가 참이면 함수 안만 본다(깊이 0): 호출 경로 탐색, 기준3의 호출자·반환값 추적을 하지 않는다.
	Intra bool
	// NoGoroutines가 참이면 고루틴(go 문, errgroup/WaitGroup.Go)으로 실행되는 호출을 따라가지 않는다(제거 실험).
	NoGoroutines bool

	// IncludeGenerated가 참이면 생성 코드 파일의 반복문도 보고한다.
	IncludeGenerated bool
}

// Program은 로드와 SSA·호출 그래프 구성이 끝난 분석 대상이다.
type Program struct {
	Cfg        Config
	Fset       *token.FileSet
	Pkgs       []*packages.Package
	SSA        *ssa.Program
	Graph      *callgraph.Graph
	CHA        *callgraph.Graph // VTA가 대상을 찾지 못한 인터페이스 호출의 보완용
	ModulePath string
	idx        *astIndex
	all        map[*ssa.Function]bool
	Stats      Stats
}

// Stats는 실행 통계다. 시간은 초 단위.
type Stats struct {
	Packages      int      `json:"packages"`
	IllTyped      []string `json:"ill_typed,omitempty"`
	PackageErrors int      `json:"package_errors"`
	Functions     int      `json:"functions"`        // 프로그램 전체 SSA 함수 수
	ModuleFuncs   int      `json:"module_functions"` // 탐색 대상(주 모듈 + 합성) 함수 수
	Loops         int      `json:"loops"`            // 보고 대상 반복문 수
	LoadSec       float64  `json:"load_sec"`
	SSASec        float64  `json:"ssa_sec"`
	CallGraphSec  float64  `json:"callgraph_sec"`
	DetectSec     float64  `json:"detect_sec"`
	CriteriaSec   float64  `json:"criteria_sec"` // 탐지 시간 중 기준2~4 판별에 쓴 시간
	Reads         int      `json:"reads"`
	Writes        int      `json:"writes"`
	Likely        int      `json:"likely"` // 2단계에서 남은 읽기 결과(가능성 높은 N+1)
}

// Load는 패키지를 테스트 없이 로드하고 SSA와 호출 그래프를 만든다.
func Load(cfg Config) (*Program, error) {
	switch {
	case cfg.Intra:
		cfg.MaxDepth = 0
	case cfg.MaxDepth <= 0:
		cfg.MaxDepth = 3
	}
	if cfg.Deps == "" {
		cfg.Deps = "export"
	}
	if cfg.CallGraph == "" {
		cfg.CallGraph = "vta"
	}
	if cfg.Root == "" {
		cfg.Root = cfg.Dir
	}
	if len(cfg.Patterns) == 0 {
		cfg.Patterns = []string{"./..."}
	}
	p := &Program{Cfg: cfg}

	t0 := time.Now()
	mode := packages.LoadSyntax | packages.NeedModule
	if cfg.Deps == "source" {
		mode = packages.LoadAllSyntax | packages.NeedModule
	}
	pcfg := &packages.Config{Mode: mode, Dir: cfg.Dir, Tests: false}
	if cfg.Tags != "" {
		pcfg.BuildFlags = []string{"-tags=" + cfg.Tags}
	}
	pkgs, err := packages.Load(pcfg, cfg.Patterns...)
	if err != nil {
		return nil, fmt.Errorf("load: %w", err)
	}
	if len(pkgs) == 0 {
		return nil, fmt.Errorf("load: no packages")
	}
	p.Pkgs = pkgs
	p.Fset = pkgs[0].Fset
	for _, pk := range pkgs {
		p.Stats.PackageErrors += len(pk.Errors)
		if pk.IllTyped {
			p.Stats.IllTyped = append(p.Stats.IllTyped, pk.PkgPath)
		}
		if p.ModulePath == "" && pk.Module != nil {
			p.ModulePath = pk.Module.Path
		}
	}
	p.Stats.Packages = len(pkgs)
	p.Stats.LoadSec = since(t0)

	t0 = time.Now()
	var prog *ssa.Program
	if cfg.Deps == "source" {
		prog, _ = ssautil.AllPackages(pkgs, ssa.InstantiateGenerics)
	} else {
		prog, _ = ssautil.Packages(pkgs, ssa.InstantiateGenerics)
	}
	prog.Build()
	p.SSA = prog
	p.idx = buildIndex(p.Fset, pkgs)
	p.Stats.SSASec = since(t0)

	t0 = time.Now()
	all := ssautil.AllFunctions(prog)
	// AllFunctions는 공개 함수·공개 타입의 메서드에서 출발한 도달 가능 함수만 모은다.
	// 호출되지 않는 비공개 메서드 안의 반복문도 보려고 주 모듈 소스의 모든 함수 선언을 더한다.
	for _, fn := range sourceFunctions(prog, pkgs) {
		all[fn] = true
	}
	p.all = all
	p.Stats.Functions = len(all)
	p.CHA = cha.CallGraph(prog)
	switch cfg.CallGraph {
	case "cha":
		p.Graph = p.CHA
	case "vta":
		p.Graph = vta.CallGraph(all, p.CHA)
	default:
		return nil, fmt.Errorf("unknown call graph %q", cfg.CallGraph)
	}
	p.Stats.CallGraphSec = since(t0)
	return p, nil
}

// sourceFunctions는 pkgs(주 모듈) 소스의 모든 함수 선언과 그 안의 익명 함수다.
func sourceFunctions(prog *ssa.Program, pkgs []*packages.Package) []*ssa.Function {
	var out []*ssa.Function
	var add func(fn *ssa.Function)
	add = func(fn *ssa.Function) {
		out = append(out, fn)
		for _, a := range fn.AnonFuncs {
			add(a)
		}
	}
	for _, pk := range pkgs {
		if pk.TypesInfo == nil || pk.IllTyped {
			continue
		}
		for _, f := range pk.Syntax {
			for _, decl := range f.Decls {
				fd, ok := decl.(*ast.FuncDecl)
				if !ok || fd.Body == nil {
					continue
				}
				if obj, ok := pk.TypesInfo.Defs[fd.Name].(*types.Func); ok {
					if fn := prog.FuncValue(obj); fn != nil {
						add(fn)
					}
				}
			}
		}
	}
	return out
}

func since(t time.Time) float64 { return float64(time.Since(t).Milliseconds()) / 1000 }

// pkgPath는 함수가 속한 패키지 경로다(익명 함수는 바깥 함수, 인스턴스는 원본 기준).
func pkgPath(fn *ssa.Function) string {
	for fn != nil {
		if fn.Pkg != nil {
			return fn.Pkg.Pkg.Path()
		}
		if o := fn.Origin(); o != nil && o != fn {
			fn = o
			continue
		}
		if fn.Parent() != nil {
			fn = fn.Parent()
			continue
		}
		if obj := fn.Object(); obj != nil && obj.Pkg() != nil {
			return obj.Pkg().Path()
		}
		return ""
	}
	return ""
}

func (p *Program) inModule(fn *ssa.Function) bool {
	return p.inModulePath(pkgPath(fn))
}

func (p *Program) inModulePath(path string) bool {
	return path != "" && (path == p.ModulePath || strings.HasPrefix(path, p.ModulePath+"/"))
}

// isGlue는 바운드 메서드, 인터페이스 thunk, 임베딩 wrapper 같은 합성 함수다.
// 탐색은 통과하되 깊이에는 더하지 않는다.
func isGlue(fn *ssa.Function) bool {
	return fn.Synthetic != "" && fn.Origin() == nil && fn.Parent() == nil &&
		fn.Synthetic != "package initializer" && fn.Synthetic != "from type information"
}

// topLevel은 익명 함수를 감싼 최상위 함수(인스턴스는 원본)다.
func topLevel(fn *ssa.Function) *ssa.Function {
	for fn.Parent() != nil {
		fn = fn.Parent()
	}
	if o := fn.Origin(); o != nil {
		return o
	}
	return fn
}

// shortName은 quickscan과 같은 형식의 짧은 함수 이름이다: pkg.F, (pkg.T).M, pkg.F$1
func shortName(fn *ssa.Function) string {
	if fn.Parent() != nil {
		return shortName(fn.Parent()) + fn.Name()[strings.LastIndex(fn.Name(), "$"):]
	}
	if o := fn.Origin(); o != nil && o != fn {
		return shortName(o)
	}
	pkg := ""
	if obj := fn.Object(); obj != nil && obj.Pkg() != nil {
		pkg = obj.Pkg().Name()
	} else if fn.Pkg != nil {
		pkg = fn.Pkg.Pkg.Name()
	}
	if recv := fn.Signature.Recv(); recv != nil {
		t := recv.Type().String()
		t = strings.TrimPrefix(t, "*")
		if i := strings.LastIndex(t, "/"); i >= 0 {
			t = t[i+1:]
		}
		if i := strings.Index(t, "["); i >= 0 {
			t = t[:i]
		}
		return fmt.Sprintf("(%s).%s", t, fn.Name())
	}
	if pkg == "" {
		return fn.Name()
	}
	return pkg + "." + fn.Name()
}

// sortFuncs는 함수를 소스 위치(파일 이름, 오프셋) 순으로 정렬한다. token.Pos는 go/packages가 파일을
// 읽는 순서에 따라 실행마다 달라지므로 쓰지 않는다(대표 경로 선택이 실행마다 같도록).
func sortFuncs(fs []*ssa.Function) {
	sort.Slice(fs, func(i, j int) bool {
		return posLess(fs[i].Prog.Fset, fs[i].Pos(), fs[j].Pos(), fs[i].String(), fs[j].String())
	})
}

// posLess는 두 위치를 (파일 이름, 오프셋, 보조 문자열) 순으로 비교한다.
func posLess(fset *token.FileSet, a, b token.Pos, sa, sb string) bool {
	pa, pb := fset.Position(a), fset.Position(b)
	if pa.Filename != pb.Filename {
		return pa.Filename < pb.Filename
	}
	if pa.Offset != pb.Offset {
		return pa.Offset < pb.Offset
	}
	return sa < sb
}
