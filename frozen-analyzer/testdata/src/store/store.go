// Package store는 인터페이스만 정의한다. 구현(sqlstore)이 이 패키지를 import한다.
package store

type Store interface {
	Name(id int) string
}
