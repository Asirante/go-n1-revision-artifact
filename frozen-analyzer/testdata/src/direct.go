package n1test

// 직접 호출: 반복문 몸체에서 쿼리 API를 바로 부른다.
func Direct(ids []int) {
	for _, id := range ids {
		var s string
		db.QueryRow("SELECT name FROM t WHERE id = ?", id).Scan(&s) // want read d=0 slice // crit c2=dep src=elem c4=ok x=-
	}
}

// GORM 종결 메서드. 여러 줄 체인은 호출식 시작 줄로 보고한다.
func DirectGorm(ids map[int]bool) {
	for id := range ids {
		var u struct{ Name string }
		gdb.Where("id = ?", id). // want read d=0 map // crit c2=dep src=elem x=-
						First(&u)
	}
}

// 쓰기는 read가 아니라 write로 구분한다.
func DirectWrite(ids []int) {
	for _, id := range ids {
		db.Exec("UPDATE t SET n = n + 1 WHERE id = ?", id) // want write d=0 slice
	}
}
