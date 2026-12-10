package n1test

import (
	"strings"

	"gorm.io/gorm"
)

// 반복문 밖 쿼리: 탐지되면 안 된다.
func Outside(ids []int) []string {
	rows, _ := db.Query("SELECT name FROM t")
	defer rows.Close()
	var out []string
	for rows.Next() {
		var s string
		rows.Scan(&s) // 이미 받은 rows 읽기: 쿼리 지점 아님
		out = append(out, strings.ToUpper(s))
	}
	for _, id := range ids {
		out = append(out, format(id))
	}
	return out
}

func format(id int) string { return strings.Repeat("x", id) }

// 조건만 쌓는 빌더: 종결 메서드가 없으므로 탐지되면 안 된다.
func BuilderOnly(ids []int) *gorm.DB {
	q := gdb.Model(&struct{}{})
	for _, id := range ids {
		q = q.Or("id = ?", id).Where("deleted = ?", false).Limit(10)
	}
	return q
}

// 무조건 return하는 for는 한 번만 돈다(back edge 없음): 반복문으로 보지 않는다.
func FirstOnly(ids []int) string {
	for _, id := range ids {
		return getName(id)
	}
	return ""
}
