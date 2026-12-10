package n1test

// 인터페이스에 실제로 들어가는 구현만 따라간다(VTA).
// costly는 쿼리를 하지만 strategies에 등록되지 않으므로 탐지되면 안 된다(CHA라면 탐지됨).
type Strategy interface{ Check(id int) error }

type cheap struct{}

func (cheap) Check(int) error { return nil }

type costly struct{}

func (costly) Check(id int) error { _ = getName(id); return nil }

var strategies = []Strategy{cheap{}}

func CheckAll(id int) {
	for _, s := range strategies {
		_ = s.Check(id)
	}
}
