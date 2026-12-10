package n1test

import "sync"

// 고루틴 경유: go 문의 대상 함수
func GoNamed(ids []int) {
	var wg sync.WaitGroup
	for _, id := range ids {
		wg.Add(1)
		go fetch(&wg, id) // want read d=2 slice go // crit c2=dep src=elem x=-
	}
	wg.Wait()
}

func fetch(wg *sync.WaitGroup, id int) {
	defer wg.Done()
	_ = getName(id)
}

// 고루틴 경유: go 문에 넘긴 클로저 안의 쿼리
func GoClosure(ids []int) {
	for _, id := range ids {
		go func() {
			var s string
			db.QueryRow("SELECT 1 WHERE id = ?", id).Scan(&s) // want read d=0 slice go // crit c2=dep src=elem x=-
		}()
	}
}

// 라이브러리(WaitGroup.Go)가 고루틴에서 실행하는 클로저
func WaitGroupGo(ids []int) {
	var wg sync.WaitGroup
	for _, id := range ids {
		wg.Go(func() {
			_ = getName(id) // want read d=1 slice go // crit c2=dep x=-
		})
	}
	wg.Wait()
}
