// Package app은 인터페이스 경유 호출을 보여 준다: 반복문 → store.Store.Name → (*SQLStore).Name → 쿼리
package app

import (
	"database/sql"

	"example.com/n1test/store"
	"example.com/n1test/store/sqlstore"
)

type Service struct{ St store.Store }

func New(db *sql.DB) *Service { return &Service{St: &sqlstore.SQLStore{DB: db}} }

func (s *Service) Names(ids []int) []string {
	var out []string
	for _, id := range ids {
		out = append(out, s.St.Name(id)) // want read d=1 slice // crit c2=dep src=elem x=-
	}
	return out
}

// Migrator.Old에 값을 넣는 코드가 프로그램 안에 없다. VTA는 대상을 찾지 못하므로 CHA(모듈 안 구현)로 보완한다.
type Migrator struct{ Old store.Store }

func (m *Migrator) Run(ids []int) {
	for _, id := range ids {
		_ = m.Old.Name(id) // want read d=1 slice
	}
}
