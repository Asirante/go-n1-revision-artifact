package n1test

// 1단계: 반복문 → 함수 → 쿼리
func OneLevel(ids []int) []string {
	var out []string
	for _, id := range ids {
		out = append(out, getName(id)) // want read d=1 slice
	}
	return out
}

func level3(id int) string { return level2(id) }
func level2(id int) string { return getName(id) }
func level4(id int) string { return level3(id) }

// 3단계: 반복문 → level3 → level2 → getName → 쿼리
func ThreeLevels(ids []int) {
	for i := 0; i < len(ids); i++ {
		_ = level3(ids[i]) // want read d=3 for
	}
}

// 4단계는 기본 깊이 제한(3)을 넘으므로 보고하지 않는다.
func FourLevels(ids []int) {
	for _, id := range ids {
		_ = level4(id)
	}
}

// 중첩 반복문: 호출은 가장 안쪽 반복문으로만 보고한다.
func Nested(groups [][]int) {
	for _, g := range groups {
		for _, id := range g {
			_ = getName(id) // want read d=1 slice
		}
	}
}

// 바깥에서 선언한 변수를 안쪽 반복문에서 고쳐도 호출은 안쪽 반복문으로 보고한다
// (SSA Phi는 변수 선언 위치를 가진다).
func NestedAccumulate(groups [][]int) []string {
	for _, g := range groups {
		all := []string{}
		for _, id := range g {
			all = append(all, getName(id)) // want read d=1 slice
		}
		_ = all
	}
	return nil
}
