package n1test

import (
	"net/http"
	"slices"
)

// 기준2~4 판별 예제. 기대값은 crit 주석에 key=value로 적는다(n1_test.go TestCriteria).
// c2: dep|invariant|uncertain, src: 의존 출처, c3: 반복 대상 출처, c4: ok|channel|page|chain, x: 제외 이유(- 는 없음)

// ── 기준2: 반복 변수 의존 / 반복 불변 ──

// 반복마다 같은 행을 조회한다(반복 불변 쿼리, 기준2 X).
func SameRow(ids []int, owner int) {
	for _, id := range ids {
		_ = id
		_ = getName(owner) // want read d=1 slice // crit c2=invariant x=c2:invariant
	}
}

// 상수 조건만 쓰는 조회(루트 사용자 조회 모양).
func ConstRow(ids []int) {
	for range ids {
		var email string
		gdb.Model(&struct{ Role int }{}).Where("role = ?", 100).Select("email").Find(&email) // want read d=0 slice // crit c2=invariant x=c2:invariant
	}
}

type user struct {
	ID   int
	Name string
}

func loadUser(u *user) string { return getName(u.ID) }

// 원소의 주소를 함수 인자로 넘기고, 피호출 함수가 필드를 읽어 쿼리 인자로 쓴다(호출 지점 인자 → 매개변수).
func ViaArg(users []user) {
	for i := range users {
		_ = loadUser(&users[i]) // want read d=2 slice // crit c2=dep src=elem c4=ok x=-
	}
}

func findByUser(u user) user {
	var out user
	gdb.Where(&user{ID: u.ID}).First(&out)
	return out
}

// 반복 변수로 만든 구조체 값을 넘기고, 피호출 함수가 그 필드로 GORM 구조체 조건을 만든다.
func ViaStruct(ids []int) {
	for _, id := range ids {
		u := user{ID: id}
		_ = findByUser(u) // want read d=1 slice // crit c2=dep src=elem x=-
	}
}

func rolesName(roles []int) {
	for _, r := range roles {
		_ = getName(r) // want read d=1 slice // crit c2=dep src=elem x=-
	}
}

// 바깥 반복문의 호출이 닿는 쿼리는 피호출 함수 안쪽 반복의 변수에만 의존한다: 바깥 반복문 기준으로는 반복 불변.
func OuterInvariant(paths []string, roles []int) {
	for _, p := range paths {
		_ = p
		rolesName(roles) // want read d=2 slice // crit c2=invariant x=c2:invariant
	}
}

var defaultID = 1

// 전역 변수를 인자로 쓰면 추적이 끊긴다(불확실). 탐지에서 빼지 않는다.
func GlobalArg(ids []int) {
	for range ids {
		_ = getName(defaultID) // want read d=1 slice // crit c2=uncertain x=-
	}
}

// ── 기준3: 반복 대상 출처 ──

// 복합 리터럴(코드 고정 목록): 기준3 X.
func FixedLiteral() {
	for _, id := range []int{1, 2, 3} {
		_ = getName(id) // want read d=1 slice // crit c2=dep c3=fixed x=c3:fixed
	}
}

var seedIDs = []int{1, 2, 3}

// 초기화에서만 채우는 패키지 변수(시드 목록): 기준3 X.
func FixedGlobal() {
	for _, id := range seedIDs {
		_ = getName(id) // want read d=1 slice // crit c3=fixed x=c3:fixed
	}
}

func defaultIDs() []int { return []int{4, 5} }

// 리터럴을 돌려주는 함수의 결과: 기준3 X.
func FixedReturn() {
	for _, id := range defaultIDs() {
		_ = getName(id) // want read d=1 slice // crit c3=fixed x=c3:fixed
	}
}

func processList(ids []int) {
	for _, id := range ids {
		_ = getName(id) // want read d=1 slice // crit c3=fixed x=c3:fixed
	}
}

// 호출자가 모두 리터럴을 넘기면 매개변수도 고정 목록이다.
func callProcess() { processList([]int{7, 8}) }

func listIDs() []int {
	rows, _ := db.Query("SELECT id FROM t")
	defer rows.Close()
	var out []int
	for rows.Next() {
		var id int
		rows.Scan(&id)
		out = append(out, id)
	}
	return out
}

// DB 조회 결과를 돈다.
func FromDB() {
	for _, id := range listIDs() {
		_ = getName(id) // want read d=1 slice // crit c2=dep c3=db x=-
	}
}

func getNameS(s string) string {
	var n string
	db.QueryRow("SELECT name FROM t WHERE key = ?", s).Scan(&n)
	return n
}

// 요청 입력(쿼리 파라미터)을 돈다.
func Handler(w http.ResponseWriter, r *http.Request) {
	for _, key := range r.URL.Query()["key"] {
		_ = getNameS(key) // want read d=1 slice // crit c2=dep c3=request x=-
	}
}

// ── 기준4: 미리 가져올 수 없는 반복 ──

// 커서 페이지: 앞 페이지의 마지막 id(lastID)로 다음 페이지를 조회한다(바깥 조회 제외).
// 페이지 안에서 행마다 하는 조회는 유지한다.
func CursorPages() {
	lastID := 0
	for {
		rows, _ := db.Query("SELECT id FROM t WHERE id > ? ORDER BY id LIMIT 100", lastID) // want read d=0 for // crit c2=dep src=query c4=page x=c4:page
		n := 0
		for rows.Next() {
			rows.Scan(&lastID)
			_ = getName(lastID) // want read d=1 for // crit c2=dep src=elem c3=db c4=ok x=-
			n++
		}
		rows.Close()
		if n == 0 {
			return
		}
	}
}

func childID(parent int, name string) int {
	var id int
	db.QueryRow("SELECT id FROM t WHERE parent = ? AND name = ?", parent, name).Scan(&id)
	return id
}

// 경로 요소마다 앞 반복에서 찾은 부모로 자식을 조회한다(반복 사이 의존, 커서 체인).
func WalkPath(parts []string) int {
	parent := 0
	for _, name := range parts {
		parent = childID(parent, name) // want read d=1 slice // crit c2=dep c4=chain x=c4:chain
	}
	return parent
}

// 청크: 인덱스로 자른 조각을 IN 조건으로 조회한다.
func Chunks(ids []int) {
	for i := 0; i < len(ids); i += 100 {
		end := min(i+100, len(ids))
		var out []user
		gdb.Where("id IN ?", ids[i:end]).Find(&out) // want read d=0 for // crit c2=dep src=chunk c4=page x=c4:page
	}
}

// 청크(slices.Chunk): 반복 변수가 슬라이스 조각이다.
func ChunkIter(ids []int) {
	for chunk := range slices.Chunk(ids, 100) {
		var out []user
		gdb.Where("id IN ?", chunk).Find(&out) // want read d=0 func // crit c2=dep src=chunk c4=page x=c4:page
	}
}
