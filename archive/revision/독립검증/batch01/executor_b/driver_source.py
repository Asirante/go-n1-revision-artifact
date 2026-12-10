import pathlib,json,subprocess,hashlib
out=pathlib.Path(__file__).resolve().parent
mod=out/'copies/usememos__memos/go.mod';version=[line.split()[1] for line in mod.read_text().splitlines() if 'github.com/go-sql-driver/mysql ' in line][0]
p=pathlib.Path('/home/researcher/go/pkg/mod/github.com/go-sql-driver/mysql@'+version)/'result.go';data=p.read_bytes();(out/'RV-007/mysql_driver_result.go').write_bytes(data)
print(data.decode())
print('Driver source sha256',hashlib.sha256(data).hexdigest())
