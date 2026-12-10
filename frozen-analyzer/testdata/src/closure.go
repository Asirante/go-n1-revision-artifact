package n1test

import "net/http"

// 모듈 함수에 넘겨 실행하는 클로저: 클로저 몸체의 호출을 반복문 안 호출로 본다.
func withTx(fn func() error) error { return fn() }

func SaveAll(ids []int) {
	for _, id := range ids {
		_ = withTx(func() error {
			_ = getName(id) // want read d=1 slice
			return nil
		})
	}
}

// 필드에 저장만 하는 클로저(ent의 이전 값 지연 로더와 같은 모양): 실행되지 않으므로 탐지되면 안 된다.
type mutation struct{ old func() string }

func withID(id int) func(*mutation) {
	return func(m *mutation) { m.old = func() string { return getName(id) } }
}

func newMutation(opts ...func(*mutation)) *mutation {
	m := &mutation{}
	for _, o := range opts {
		o(m)
	}
	return m
}

func CreateAll(ids []int) {
	for _, id := range ids {
		_ = newMutation(withID(id))
	}
}

// 핸들러 등록: 라이브러리의 이름 붙은 함수 타입(http.HandlerFunc)으로 넘기는 것은 실행이 아니다.
func Routes(paths []string) {
	for _, p := range paths {
		http.Handle(p, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			_ = getName(1)
		}))
	}
}

// 비용 0 간선(같은 함수 안의 실행되는 클로저)을 거쳐 쿼리에 닿는 함수를 반복문에서 부른다.
func viaInnerClosure(id int) string {
	var s string
	run := func() { db.QueryRow("SELECT name FROM t WHERE id = ?", id).Scan(&s) }
	run()
	return s
}

func InnerClosure(ids []int) {
	for _, id := range ids {
		_ = viaInnerClosure(id) // want read d=1 slice
	}
}
