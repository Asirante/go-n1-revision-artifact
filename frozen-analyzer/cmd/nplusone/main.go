// nplusone은 Go 모듈에서 반복문 안의 호출이 DB 쿼리 지점에 도달하는 경우(기준1)를 찾고,
// 읽기 결과마다 기준2~4를 판별해(2단계) JSON으로 출력한다. likely=true인 결과가 가능성 높은 N+1이다.
//
// usage: nplusone -dir <module dir> [-root <repo dir>] [-tags a,b] [-depth 3] [-no-goroutines] [-deps export|source] [-o out.json]
//
// -depth 0은 함수 안만 본다(호출 경로 탐색과 기준3의 함수 간 추적을 끈다).
package main

import (
	"bufio"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"runtime/debug"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/placeholder/go-n1/analyzer/n1"
)

type output struct {
	Repo       string       `json:"repo,omitempty"`
	Commit     string       `json:"commit,omitempty"`
	Module     string       `json:"module"`
	ModuleDir  string       `json:"module_dir"`
	BuildTags  string       `json:"build_tags"`
	MaxDepth   int          `json:"max_depth"`
	Intra      bool         `json:"intra"`
	NoGo       bool         `json:"no_goroutines"`
	Deps       string       `json:"deps"`
	CallGraph  string       `json:"callgraph"`
	Stats      n1.Stats     `json:"stats"`
	TotalSec   float64      `json:"total_sec"`
	MaxRSSMB   int64        `json:"max_rss_mb"`
	Findings   []n1.Finding `json:"findings"`
	GoVersion  string       `json:"go_version"`
	AnalyzedAt string       `json:"analyzed_at"`
}

func main() {
	var cfg n1.Config
	flag.StringVar(&cfg.Dir, "dir", ".", "module directory")
	flag.StringVar(&cfg.Root, "root", "", "repository root (report paths relative to it; default -dir)")
	flag.StringVar(&cfg.Tags, "tags", "", "build tags, comma separated (repos.lock build_tags)")
	flag.IntVar(&cfg.MaxDepth, "depth", 3, "max call depth from loop call to query (0 = intraprocedural only)")
	flag.BoolVar(&cfg.NoGoroutines, "no-goroutines", false, "do not follow calls run in goroutines (go statement, errgroup/WaitGroup.Go)")
	flag.StringVar(&cfg.Deps, "deps", "export", "dependency handling: export (module source only) or source (all packages from source)")
	flag.StringVar(&cfg.CallGraph, "cg", "vta", "call graph: vta or cha")
	flag.BoolVar(&cfg.IncludeGenerated, "include-generated", false, "report loops in generated files")
	repo := flag.String("repo", "", "repository name (owner/name), recorded in output")
	commit := flag.String("commit", "", "commit hash, recorded in output")
	outPath := flag.String("o", "-", "output file (- for stdout)")
	memGB := flag.Float64("mem-limit-gb", 8, "abort (exit 3) when RSS exceeds this many GB (0 = off)")
	flag.Parse()
	cfg.Intra = cfg.MaxDepth == 0

	for _, s := range []*string{&cfg.Dir, &cfg.Root} {
		if *s != "" {
			if abs, err := filepath.Abs(*s); err == nil {
				*s = abs
			}
		}
	}
	if *memGB > 0 {
		go watchMemory(int64(*memGB * (1 << 30)))
	}

	start := time.Now()
	prog, err := n1.Load(cfg)
	if err != nil {
		fmt.Fprintln(os.Stderr, "nplusone:", err)
		os.Exit(1)
	}
	findings := prog.Detect()
	if findings == nil {
		findings = []n1.Finding{}
	}
	out := output{
		Repo: *repo, Commit: *commit, Module: prog.ModulePath, ModuleDir: cfg.Dir, BuildTags: cfg.Tags,
		MaxDepth: prog.Cfg.MaxDepth, Intra: prog.Cfg.Intra, NoGo: prog.Cfg.NoGoroutines, Deps: prog.Cfg.Deps, CallGraph: prog.Cfg.CallGraph,
		Stats: prog.Stats, TotalSec: float64(time.Since(start).Milliseconds()) / 1000, MaxRSSMB: maxRSSMB(),
		Findings: findings, GoVersion: goVersion(), AnalyzedAt: time.Now().Format(time.RFC3339),
	}
	if len(prog.Stats.IllTyped) > 0 {
		fmt.Fprintf(os.Stderr, "warning: %d ill-typed packages skipped: %s\n", len(prog.Stats.IllTyped), strings.Join(prog.Stats.IllTyped, " "))
	}

	w := os.Stdout
	if *outPath != "-" {
		f, err := os.Create(*outPath)
		if err != nil {
			fmt.Fprintln(os.Stderr, "nplusone:", err)
			os.Exit(1)
		}
		defer f.Close()
		w = f
	}
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", " ")
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, "nplusone:", err)
		os.Exit(1)
	}
	fmt.Fprintf(os.Stderr, "%s: %d reads (%d likely), %d writes, %d loops, %.1fs, max RSS %d MB\n",
		*repo, prog.Stats.Reads, prog.Stats.Likely, prog.Stats.Writes, prog.Stats.Loops, out.TotalSec, out.MaxRSSMB)
}

// watchMemory는 RSS가 limit(바이트)을 넘으면 종료 코드 3으로 끝낸다.
func watchMemory(limit int64) {
	for range time.Tick(500 * time.Millisecond) {
		if rss := currentRSS(); rss > limit {
			fmt.Fprintf(os.Stderr, "nplusone: RSS %d MB exceeds limit %d MB, aborting\n", rss>>20, limit>>20)
			os.Exit(3)
		}
	}
}

func currentRSS() int64 {
	f, err := os.Open("/proc/self/status")
	if err != nil {
		return 0
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		if rest, ok := strings.CutPrefix(sc.Text(), "VmRSS:"); ok {
			kb, _ := strconv.ParseInt(strings.TrimSuffix(strings.TrimSpace(rest), " kB"), 10, 64)
			return kb << 10
		}
	}
	return 0
}

func maxRSSMB() int64 {
	var ru syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &ru); err != nil {
		return 0
	}
	return ru.Maxrss >> 10 // Linux: KB
}

func goVersion() string {
	if bi, ok := debug.ReadBuildInfo(); ok {
		return bi.GoVersion
	}
	return ""
}
