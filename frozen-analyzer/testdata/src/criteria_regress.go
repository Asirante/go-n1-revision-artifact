package n1test

import "context"

// 기준2~4 판별 규칙의 회귀 예제(실제 저장소에서 오판했던 모양). 기대값 형식은 criteria.go와 같다.

type ctxKey struct{}

func getNameCtx(ctx context.Context, id int) string {
	var s string
	db.QueryRowContext(ctx, "SELECT name FROM t WHERE id = ?", id).Scan(&s)
	return s
}

// 컨텍스트는 쿼리 인자로 보지 않는다: 앞 반복의 쿼리 결과를 담아 다시 넘겨도 반복 사이 의존이 아니다(Cloudreve-13).
func CtxCarry(ctx context.Context, ids []int) {
	for _, id := range ids {
		ctx = context.WithValue(ctx, ctxKey{}, getName(id)) // want read d=1 slice
		_ = getNameCtx(ctx, id)                             // want read d=1 slice // crit c2=dep src=elem c4=ok x=-
	}
}

// 수신자를 고치는 빌더: 따로 부른 조건 메서드의 인자도 쿼리 인자다(xorm 세션, answer-11).
func SideCalls(ids []int) {
	for _, id := range ids {
		q := gdb.Model(&user{})
		q.Where("id = ?", id)
		var out []user
		q.Find(&out) // want read d=0 slice // crit c2=dep src=elem x=-
	}
}

// 슬라이스의 슬라이스라도 청크가 아니다(CSV 행): 행에서 꺼낸 값 하나로 조회한다(shiori-01).
func CSVRows(records [][]string) {
	for _, cols := range records {
		_ = getNameS(cols[1]) // want read d=1 slice // crit c2=dep src=elem c4=ok x=-
	}
}

func chunkIDs(ids []int, n int) [][]int {
	var out [][]int
	for i := 0; i < len(ids); i += n {
		out = append(out, ids[i:min(i+n, len(ids))])
	}
	return out
}

// 이름에 Chunk·Batch가 든 함수가 만든 조각 목록을 돌며 조각 전체를 IN 조건으로 조회한다(lo.Chunk, Cloudreve-12).
func NamedChunks(ids []int) {
	for _, part := range chunkIDs(ids, 100) {
		var out []user
		gdb.Where("id IN ?", part).Find(&out) // want read d=0 slice // crit c2=dep src=chunk c4=page x=c4:page
	}
}

type event struct {
	ObjectID int
	Name     string
}

// 현재 원소에 쓰기(events[i].Name = …)와 append는 다음 반복으로 운반되는 값이 아니다(semaphore-02, v2-06).
func FillNames(events []event) []event {
	var out []event
	for i, ev := range events {
		name := getName(ev.ObjectID) // want read d=1 slice // crit c2=dep src=elem c4=ok x=-
		events[i].Name = name
		out = append(out, ev)
	}
	return out
}

type filter struct{ ID int }

func fill(f *filter, id int) { f.ID = id }

// 모듈 함수가 포인터 인자에 쓰는 값은 피호출 함수 안의 Store로 본다.
func ViaFill(ids []int) {
	var f filter
	for _, id := range ids {
		fill(&f, id)
		var out user
		gdb.Where(&f).First(&out) // want read d=0 slice // crit c2=dep src=elem x=-
	}
}

type svc struct{ n int }

func (s *svc) load(id int) string { return getName(id) }

// 서비스 핸들의 메서드는 핸들에 쓰지 않으면 쓰기가 아니다: s.n은 반복 불변이다(Artalk-11).
func ServiceHandle(s *svc, ids []int, owner int) {
	for _, id := range ids {
		_ = s.load(id)           // want read d=2 slice // crit c2=dep x=-
		_ = getName(owner + s.n) // want read d=1 slice // crit c2=invariant x=c2:invariant
	}
}

func statuses(ids ...int) {
	for _, id := range ids {
		_ = getName(id) // want read d=1 slice // crit c3=fixed x=c3:fixed
	}
}

// 가변 인자로 값을 몇 개 나열해 넘기면 개수가 코드에 정해져 있다(memos-12: actor와 대상 사용자 2명).
func TwoUsers(actor, target int) { statuses(actor, target) }
