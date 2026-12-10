// query-controller(github.com/kiarash8112/query-controller) 분석기를 singlechecker로 감싼 실행 파일.
// 저장소의 golangci-lint 플러그인과 같은 Analyzer를 그대로 쓴다(코드 수정 없음). eval/compare/MAPPING.md 4절.
package main

import (
	linters "github.com/kiarash8112/query-controller"
	"golang.org/x/tools/go/analysis/singlechecker"
)

func main() { singlechecker.Main(linters.Analyzer) }
