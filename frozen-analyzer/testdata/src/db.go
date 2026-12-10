// Package n1test는 분석기 테스트 예제다. 기대 결과는 호출식이 시작하는 줄의 want 주석에 적는다.
// 형식: want <read|write> d=<깊이> <반복 대상 종류> [go]   (여러 개면 ; 로 구분)
package n1test

import (
	"database/sql"

	"gorm.io/gorm"
)

var db *sql.DB
var gdb *gorm.DB

func getName(id int) string {
	var s string
	db.QueryRow("SELECT name FROM t WHERE id = ?", id).Scan(&s)
	return s
}
