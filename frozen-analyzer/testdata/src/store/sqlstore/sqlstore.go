package sqlstore

import (
	"database/sql"

	"example.com/n1test/store"
)

type SQLStore struct{ DB *sql.DB }

var _ store.Store = (*SQLStore)(nil)

func (s *SQLStore) Name(id int) string {
	var n string
	s.DB.QueryRow("SELECT name FROM t WHERE id = ?", id).Scan(&n)
	return n
}
