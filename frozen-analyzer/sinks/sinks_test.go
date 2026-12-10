package sinks

import (
	"go/types"
	"path/filepath"
	"testing"

	"golang.org/x/tools/go/packages"
)

// testdata 모듈이 import하는 실제 gorm, database/sql 타입으로 표를 확인한다.
func TestClassify(t *testing.T) {
	dir, _ := filepath.Abs("../testdata/src")
	pkgs, err := packages.Load(&packages.Config{Mode: packages.LoadAllSyntax, Dir: dir}, ".")
	if err != nil || len(pkgs) != 1 || len(pkgs[0].Errors) > 0 {
		t.Fatalf("load: %v %v", err, pkgs)
	}
	imports := pkgs[0].Types.Imports()
	lookup := func(path, typ, method string) *types.Func {
		for _, p := range imports {
			if p.Path() != path {
				continue
			}
			T := p.Scope().Lookup(typ).Type()
			obj, _, _ := types.LookupFieldOrMethod(types.NewPointer(T), true, p, method)
			if f, ok := obj.(*types.Func); ok {
				return f
			}
		}
		t.Fatalf("%s.%s.%s not found", path, typ, method)
		return nil
	}
	for _, tc := range []struct {
		path, typ, method string
		want              Kind
	}{
		{"gorm.io/gorm", "DB", "First", Read},
		{"gorm.io/gorm", "DB", "Find", Read},
		{"gorm.io/gorm", "DB", "Count", Read},
		{"gorm.io/gorm", "DB", "Where", None},    // 조건만 쌓음
		{"gorm.io/gorm", "DB", "Preload", None},  // 조건만 쌓음
		{"gorm.io/gorm", "DB", "Raw", None},      // Scan/Rows를 불러야 실행
		{"gorm.io/gorm", "DB", "ScanRows", None}, // 이미 받은 rows 읽기 (기준1 X 예)
		{"gorm.io/gorm", "DB", "Create", Write},
		{"gorm.io/gorm", "DB", "Exec", Write},
		{"database/sql", "DB", "QueryRow", Read},
		{"database/sql", "Tx", "QueryContext", Read},
		{"database/sql", "Stmt", "Query", Read},
		{"database/sql", "DB", "ExecContext", Write},
		{"database/sql", "Rows", "Scan", None},
		{"database/sql", "Row", "Scan", None},
	} {
		got := None
		if s := Classify(lookup(tc.path, tc.typ, tc.method)); s != nil {
			got = s.Kind
		}
		if got != tc.want {
			t.Errorf("%s.%s.%s = %v, want %v", tc.path, tc.typ, tc.method, got, tc.want)
		}
	}
}
