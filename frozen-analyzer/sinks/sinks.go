// Package sinks는 DB 쿼리를 실제로 실행하는 호출(쿼리 지점)을 라이브러리별로 정의한다.
//
// 조건만 쌓는 메서드(Where, Select 빌더, Joins, Preload, Limit 등)는 쿼리 지점이 아니다.
// 쓰기(Exec, Create, Save, Update, Delete 등)는 Write로 따로 구분해 "반복 쓰기"로 셀 수 있게 한다.
// 표 전체와 근거는 docs/analyzer-design.md 3절에 있다.
package sinks

import (
	"fmt"
	"go/types"
	"strings"
)

// Kind는 쿼리 지점의 종류다.
type Kind int

const (
	None  Kind = iota
	Read       // 읽기 쿼리 (기준1 대상)
	Write      // 쓰기 (반복 쓰기로 따로 셈)
)

func (k Kind) String() string {
	switch k {
	case Read:
		return "read"
	case Write:
		return "write"
	}
	return "none"
}

// Sink는 분류된 쿼리 지점 API다.
type Sink struct {
	Kind   Kind
	Access string // gorm, sql, sqlx, xorm, ent, squirrel, gorp, pgx, gen
	Name   string // 예: (gorm.DB).First
}

type table struct{ read, write map[string]bool }

func (t table) kind(name string) Kind {
	switch {
	case t.read[name]:
		return Read
	case t.write[name]:
		return Write
	}
	return None
}

func set(xs ...string) map[string]bool {
	m := make(map[string]bool, len(xs))
	for _, x := range xs {
		m[x] = true
	}
	return m
}

var (
	gorm = table{
		set("First", "Take", "Last", "Find", "FindInBatches", "Scan", "Count", "Pluck", "Row", "Rows", "FirstOrCreate", "FirstOrInit", "Related"),
		set("Create", "CreateInBatches", "Save", "Update", "Updates", "UpdateColumn", "UpdateColumns", "Delete", "Exec"),
	}
	gormAssoc = table{set("Find", "Count"), set("Append", "Replace", "Delete", "Clear")}
	sql       = table{set("Query", "QueryContext", "QueryRow", "QueryRowContext"), set("Exec", "ExecContext")}
	sqlx      = table{
		set("Get", "GetContext", "Select", "SelectContext", "Queryx", "QueryxContext", "QueryRowx", "QueryRowxContext",
			"NamedQuery", "NamedQueryContext", "Query", "QueryContext", "QueryRow", "QueryRowContext"),
		set("Exec", "ExecContext", "MustExec", "MustExecContext", "NamedExec", "NamedExecContext"),
	}
	xorm = table{
		set("Get", "Find", "FindAndCount", "Count", "Exist", "Iterate", "Rows", "Sum", "Sums", "SumInt", "SumsInt",
			"Query", "QueryString", "QueryInterface", "QuerySliceString"),
		set("Insert", "InsertOne", "InsertMulti", "Update", "Delete", "Exec", "Upsert"),
	}
	squirrel     = table{set("Query", "QueryRow", "QueryContext", "QueryRowContext", "Scan", "ScanContext"), set("Exec", "ExecContext")}
	squirrelFunc = table{set("QueryWith", "QueryRowWith", "QueryContextWith", "QueryRowContextWith"), set("ExecWith", "ExecContextWith")}
	gorp         = table{
		set("Select", "SelectOne", "SelectInt", "SelectNullInt", "SelectFloat", "SelectNullFloat", "SelectStr", "SelectNullStr", "Get", "Query", "QueryRow"),
		set("Insert", "Update", "Delete", "Exec", "UpdateColumns"),
	}
	pgx     = table{set("Query", "QueryRow", "QueryFunc", "SendBatch"), set("Exec", "CopyFrom")}
	entRead = set("All", "AllX", "Only", "OnlyX", "OnlyID", "OnlyIDX", "First", "FirstX", "FirstID", "FirstIDX",
		"IDs", "IDsX", "Count", "CountX", "Exist", "ExistX", "Scan", "ScanX", "Strings", "StringsX", "String", "StringX",
		"Ints", "IntsX", "Int", "IntX", "Float64s", "Float64sX", "Float64", "Float64X", "Bools", "BoolsX", "Bool", "BoolX", "Aggregate")
	entWrite      = set("Save", "SaveX", "Exec", "ExecX")
	entWriteRecvs = []string{"Create", "CreateBulk", "Update", "UpdateOne", "Delete", "DeleteOne", "Upsert", "UpsertOne", "UpsertBulk"}
	simpleSqls    = table{set("Find", "FindOne", "Count"), nil}
)

// Classify는 fn이 쿼리 지점이면 그 정보를, 아니면 nil을 돌려준다.
// fn은 구체 함수·메서드이거나 인터페이스 메서드(추상 메서드)일 수 있다.
func Classify(fn *types.Func) *Sink {
	if fn == nil || fn.Pkg() == nil {
		return nil
	}
	fn = fn.Origin()
	path, name := fn.Pkg().Path(), fn.Name()
	recv, isMethod := recvName(fn)
	mk := func(access string, k Kind) *Sink {
		if k == None {
			return nil
		}
		full := fn.Pkg().Name() + "." + name
		if recv != "" {
			full = fmt.Sprintf("(%s.%s).%s", fn.Pkg().Name(), recv, name)
		}
		return &Sink{Kind: k, Access: access, Name: full}
	}

	switch {
	case path == "gorm.io/gorm" || path == "github.com/jinzhu/gorm":
		switch recv {
		case "DB":
			return mk("gorm", gorm.kind(name))
		case "Association":
			return mk("gorm", gormAssoc.kind(name))
		}
		return nil
	case path == "gorm.io/gen":
		if isMethod {
			return mk("gen", gorm.kind(name))
		}
		return nil
	case path == "github.com/mlogclub/simple/sqls":
		if recv == "Cnd" {
			return mk("gorm", simpleSqls.kind(name))
		}
		return nil
	case path == "database/sql":
		switch recv {
		case "DB", "Tx", "Conn", "Stmt":
			return mk("sql", sql.kind(name))
		}
		return nil
	case path == "github.com/jmoiron/sqlx":
		return mk("sqlx", sqlx.kind(name))
	case hasPathPrefix(path, "github.com/jackc/pgx/v4", "github.com/jackc/pgx/v5"):
		if isMethod {
			return mk("pgx", pgx.kind(name))
		}
		return nil
	case hasPathPrefix(path, "xorm.io/xorm", "github.com/xorm-io/xorm"):
		if isMethod {
			return mk("xorm", xorm.kind(name))
		}
		return nil
	case path == "github.com/Masterminds/squirrel":
		if isMethod {
			return mk("squirrel", squirrel.kind(name))
		}
		return mk("squirrel", squirrelFunc.kind(name))
	case hasPathPrefix(path, "github.com/go-gorp/gorp", "gopkg.in/gorp.v1", "gopkg.in/gorp.v2"):
		if isMethod {
			return mk("gorp", gorp.kind(name))
		}
		return nil
	}

	if !isMethod || recv == "" {
		return nil
	}
	// ent 생성 코드: <X>Query/<X>Select/<X>GroupBy 종결 메서드, <X>Client.Get.
	// 생성 패키지는 sqlgraph를 import한다. entgo.io/ent/dialect/sql만 쓰는 사용자 패키지의
	// 인터페이스·타입(예: Cloudreve inventory.SettingClient)은 쿼리 지점이 아니다.
	if !isInterfaceMethod(fn) && importsAny(fn.Pkg(), "entgo.io/ent/dialect/sql/sqlgraph") {
		switch {
		case hasSuffixAny(recv, "Query", "Select", "GroupBy") && entRead[name]:
			return mk("ent", Read)
		case strings.HasSuffix(recv, "Client") && (name == "Get" || name == "GetX"):
			return mk("ent", Read)
		case hasSuffixAny(recv, entWriteRecvs...) && entWrite[name]:
			return mk("ent", Write)
		}
	}
	// gorm/gen 생성 DAO(xxxDo)의 종결 메서드
	if strings.HasSuffix(recv, "Do") && importsAny(fn.Pkg(), "gorm.io/gen") {
		return mk("gen", gorm.kind(name))
	}
	return nil
}

// recvName은 메서드 수신자의 이름 붙은 타입 이름을 돌려준다. 함수면 isMethod=false.
func recvName(fn *types.Func) (name string, isMethod bool) {
	sig, _ := fn.Type().(*types.Signature)
	if sig == nil || sig.Recv() == nil {
		return "", false
	}
	t := sig.Recv().Type()
	if p, ok := t.(*types.Pointer); ok {
		t = p.Elem()
	}
	switch t := t.(type) {
	case *types.Named:
		return t.Obj().Name(), true
	case *types.Alias:
		return t.Obj().Name(), true
	}
	return "", true // 이름 없는 인터페이스의 메서드
}

func isInterfaceMethod(fn *types.Func) bool {
	sig := fn.Type().(*types.Signature)
	return sig.Recv() != nil && types.IsInterface(sig.Recv().Type())
}

func hasPathPrefix(path string, prefixes ...string) bool {
	for _, p := range prefixes {
		if path == p || strings.HasPrefix(path, p+"/") {
			return true
		}
	}
	return false
}

func hasSuffixAny(s string, suffixes ...string) bool {
	for _, x := range suffixes {
		if strings.HasSuffix(s, x) {
			return true
		}
	}
	return false
}

func importsAny(pkg *types.Package, paths ...string) bool {
	for _, imp := range pkg.Imports() {
		for _, p := range paths {
			if imp.Path() == p {
				return true
			}
		}
	}
	return false
}
