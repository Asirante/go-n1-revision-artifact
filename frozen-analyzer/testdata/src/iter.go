package n1test

import "slices"

// range-over-func(Go 1.23 반복자): SSA에서는 몸체가 yield 함수가 되어 back edge가 없다.
func RangeFunc(ids []int) {
	for _, id := range slices.Backward(ids) {
		_ = getName(id) // want read d=1 func // crit c2=dep src=elem c4=ok x=-
	}
}

// 청크 반복 안의 안쪽 반복문: 안쪽 호출은 안쪽 반복문으로, 바깥 호출은 청크 반복문으로 보고한다.
// 청크마다 한 번 조회하는 것은 청크 반복(기준4 X)으로 본다.
func RangeChunk(ids []int) {
	for chunk := range slices.Chunk(ids, 10) {
		for _, id := range chunk {
			_ = getName(id) // want read d=1 slice
		}
		_ = getName(chunk[0]) // want read d=1 func // crit c2=dep src=chunk c4=page x=c4:page
	}
}
