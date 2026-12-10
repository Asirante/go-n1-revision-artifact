package n1test

var nameCache = map[int]string{}

// 캐시로 감싼 호출: 캐시 미스 경로에 쿼리가 있으므로 기준1 O (기준 v1 5.2 캐시 경유)
func cachedName(id int) string {
	if s, ok := nameCache[id]; ok {
		return s
	}
	s := getName(id)
	nameCache[id] = s
	return s
}

func WithCache(ids []int) {
	for _, id := range ids {
		_ = cachedName(id) // want read d=2 slice // crit c2=dep x=-
	}
}
