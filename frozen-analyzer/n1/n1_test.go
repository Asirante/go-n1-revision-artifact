package n1

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"testing"
)

var (
	wantRe = regexp.MustCompile(`// want (.*?)(// crit .*)?$`)
	critRe = regexp.MustCompile(`// crit (.*)$`)
)

// loadWants는 testdata의 `// want <kind> d=<depth> <iter_kind> [go]` 주석을 모은다. 키는 "파일:줄".
func loadWants(t *testing.T, root string) map[string][]string {
	return loadComments(t, root, wantRe, ";")
}

// loadComments는 re의 첫 묶음을 sep로 나눠 "파일:줄"별로 모은다.
func loadComments(t *testing.T, root string, re *regexp.Regexp, sep string) map[string][]string {
	wants := map[string][]string{}
	err := filepath.Walk(root, func(path string, info os.FileInfo, err error) error {
		if err != nil || info.IsDir() || !strings.HasSuffix(path, ".go") {
			return err
		}
		f, err := os.Open(path)
		if err != nil {
			return err
		}
		defer f.Close()
		rel, _ := filepath.Rel(root, path)
		sc := bufio.NewScanner(f)
		for line := 1; sc.Scan(); line++ {
			if m := re.FindStringSubmatch(sc.Text()); m != nil {
				for _, w := range strings.Split(m[1], sep) {
					key := fmt.Sprintf("%s:%d", filepath.ToSlash(rel), line)
					wants[key] = append(wants[key], strings.Join(strings.Fields(w), " "))
				}
			}
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	return wants
}

func describe(f Finding) string {
	s := fmt.Sprintf("%s d=%d %s", f.Kind, f.Depth, f.Loop.IterKind)
	if f.Call.InGo {
		s += " go"
	}
	return s
}

func TestTestdata(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	wants := loadWants(t, root)
	for _, deps := range []string{"export", "source"} {
		t.Run(deps, func(t *testing.T) {
			p, err := Load(Config{Dir: root, Deps: deps})
			if err != nil {
				t.Fatal(err)
			}
			if len(p.Stats.IllTyped) > 0 {
				t.Fatalf("ill-typed: %v", p.Stats.IllTyped)
			}
			got := map[string][]string{}
			for _, f := range p.Detect() {
				key := fmt.Sprintf("%s:%d", f.Call.File, f.Call.Line)
				got[key] = append(got[key], describe(f))
				t.Logf("%s  loop %s:%d  via %s  path %d steps  sink %s:%d", key, f.Loop.File, f.Loop.Line, f.Via, len(f.Path), f.Sink.File, f.Sink.Line)
			}
			keys := map[string]bool{}
			for k := range wants {
				keys[k] = true
			}
			for k := range got {
				keys[k] = true
			}
			var sorted []string
			for k := range keys {
				sorted = append(sorted, k)
			}
			sort.Strings(sorted)
			for _, k := range sorted {
				w, g := append([]string(nil), wants[k]...), append([]string(nil), got[k]...)
				sort.Strings(w)
				sort.Strings(g)
				if strings.Join(w, ";") != strings.Join(g, ";") {
					t.Errorf("%s: want [%s], got [%s]", k, strings.Join(w, "; "), strings.Join(g, "; "))
				}
			}
		})
	}
}

// 경로가 루프 안 호출에서 쿼리 지점까지 이어지는지 확인한다.
func TestPath(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	p, err := Load(Config{Dir: root})
	if err != nil {
		t.Fatal(err)
	}
	for _, f := range p.Detect() {
		if f.Loop.Func != "(app.Service).Names" || f.Kind != "read" {
			continue
		}
		if f.Via != "(sqlstore.SQLStore).Name -> (sql.DB).QueryRow" {
			t.Errorf("via = %q", f.Via)
		}
		if f.Sink.File != "store/sqlstore/sqlstore.go" || f.Sink.Line != 15 {
			t.Errorf("sink = %+v", f.Sink)
		}
		if len(f.Path) != 2 || f.Path[0].Line != f.Call.Line {
			t.Errorf("path = %+v", f.Path)
		}
		return
	}
	t.Fatal("interface case not found")
}

// 깊이 제한은 설정할 수 있다: 4로 올리면 FourLevels(depth.go:26)가 잡힌다.
func TestMaxDepth(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	for _, tc := range []struct {
		depth int
		want  bool
	}{{3, false}, {4, true}} {
		p, err := Load(Config{Dir: root, MaxDepth: tc.depth})
		if err != nil {
			t.Fatal(err)
		}
		found := false
		for _, f := range p.Detect() {
			if f.Call.File == "depth.go" && f.Call.Line == 26 && f.Kind == "read" {
				found = f.Depth == 4
			}
		}
		if found != tc.want {
			t.Errorf("MaxDepth=%d: found=%v, want %v", tc.depth, found, tc.want)
		}
	}
}

// TestCriteria는 `// crit key=value ...` 주석으로 기준2~4 판별을 확인한다(적은 키만 비교).
// 키: c2, src(c2_src), why(c2_why), c3(c3_source), c4, x(excluded_reason, 없으면 -).
func TestCriteria(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	crits := loadComments(t, root, critRe, "\x00")
	p, err := Load(Config{Dir: root})
	if err != nil {
		t.Fatal(err)
	}
	got := map[string]Finding{}
	for _, f := range p.Detect() {
		if f.Kind == "read" {
			got[fmt.Sprintf("%s:%d", f.Call.File, f.Call.Line)] = f
		}
	}
	for key, cs := range crits {
		f, ok := got[key]
		if !ok {
			t.Errorf("%s: no read finding", key)
			continue
		}
		c := f.Criteria
		x := f.ExcludedReason
		if x == "" {
			x = "-"
		}
		actual := map[string]string{"c2": c.C2, "src": c.C2Src, "why": c.C2Why, "c3": c.C3, "c4": c.C4, "x": x}
		for _, kv := range strings.Fields(cs[0]) {
			k, v, _ := strings.Cut(kv, "=")
			if actual[k] != v {
				t.Errorf("%s: %s = %q, want %q (criteria %+v, excluded %q)", key, k, actual[k], v, *c, f.ExcludedReason)
			}
		}
		if f.Likely != (f.ExcludedReason == "") {
			t.Errorf("%s: likely=%v but excluded=%q", key, f.Likely, f.ExcludedReason)
		}
	}
}

// 고루틴 탐색을 끄면(제거 실험) go 문과 WaitGroup.Go로 실행되는 호출은 탐지하지 않는다.
func TestNoGoroutines(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	p, err := Load(Config{Dir: root, NoGoroutines: true})
	if err != nil {
		t.Fatal(err)
	}
	for _, f := range p.Detect() {
		if f.Call.File == "goroutine.go" || f.Call.InGo {
			t.Errorf("goroutine finding with -no-goroutines: %s:%d", f.Call.File, f.Call.Line)
		}
	}
}

// 깊이 0(함수 안만)은 반복문 몸체(와 그 안에서 실행하는 클로저)에서 쿼리 API를 바로 부르는 것만 잡는다.
func TestIntra(t *testing.T) {
	root, _ := filepath.Abs("../testdata/src")
	p, err := Load(Config{Dir: root, Intra: true})
	if err != nil {
		t.Fatal(err)
	}
	n := 0
	for _, f := range p.Detect() {
		if f.Depth != 0 {
			t.Errorf("depth %d with Intra: %s:%d", f.Depth, f.Call.File, f.Call.Line)
		}
		if f.Kind == "read" {
			n++
		}
	}
	if n == 0 {
		t.Error("no depth-0 findings")
	}
}
