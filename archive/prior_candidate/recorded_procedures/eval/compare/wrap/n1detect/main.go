// n1detect v1.0.1의 cmd/n1detect/main.go와 같은 내용. golang.org/x/tools만 v0.50.0으로 올려 빌드한다
// (v0.33.0은 Go 1.27 export data를 읽지 못해 "package without types" 내부 오류로 멈춤). eval/compare/MAPPING.md 4절.
package main

import (
	"github.com/renaldid/n1detect"
	"golang.org/x/tools/go/analysis/singlechecker"
)

func main() { singlechecker.Main(n1detect.Analyzer) }
