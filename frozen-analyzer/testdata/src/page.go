package n1test

// 페이지 반복: offset으로 여러 행씩 가져온다. 기준1은 O, 2단계에서 기준4 X(페이지 반복)로 뺀다.
func Pages() int {
	n := 0
	for offset := 0; ; offset += 100 {
		rows, err := db.Query("SELECT id FROM t LIMIT 100 OFFSET ?", offset) // want read d=0 for // crit c2=dep src=counter c4=page x=c4:page
		if err != nil {
			return n
		}
		got := 0
		for rows.Next() {
			got++
		}
		rows.Close()
		if got == 0 {
			return n
		}
		n += got
	}
}

type scanner struct{}

// 호출되지 않는 비공개 타입의 메서드 안 반복문도 본다(커서 반복).
// 커서가 앞 반복의 쿼리 결과로 갱신되고 한 행 조회(QueryRow)라 반복 사이 의존(chain)으로 뺀다.
func (scanner) scanAll(fn func(int)) {
	cursor := 0
	for {
		n := countAfter(cursor) // want read d=1 for // crit c2=dep src=query c4=chain x=c4:chain
		if n == 0 {
			break
		}
		fn(n)
		cursor += n
	}
}

func countAfter(cursor int) int {
	var n int
	db.QueryRow("SELECT count(*) FROM t WHERE id > ?", cursor).Scan(&n)
	return n
}
