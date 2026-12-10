// goone v1.4.1의 cmd/goone/main.go와 같은 내용. golang.org/x/tools만 v0.50.0으로 올려 빌드한다
// (v0.1.11은 Go 1.27 export data를 읽지 못해 "package without types" 내부 오류로 멈춤). eval/compare/MAPPING.md 4절.
package main

import (
	"github.com/masibw/goone"
	"golang.org/x/tools/go/analysis/unitchecker"
)

func main() { unitchecker.Main(goone.Analyzer) }
