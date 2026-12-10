import pathlib
b=pathlib.Path(__file__).resolve().parent
for path,start,end in [('/home/researcher/go/pkg/mod/github.com/lor00x/goldap@v0.0.0-20180618054307-a546dffdd1a3/message/struct.go',450,500),('/home/researcher/go/pkg/mod/github.com/casdoor/xorm-adapter/v3@v3.1.0/adapter.go',140,177)]:
 p=pathlib.Path(path);print(path);print('\n'.join(p.read_text().splitlines()[start-1:end]))
r=b/'copies/casdoor__casdoor'
p=r/'object/user.go';ls=p.read_text().splitlines()
for i,l in enumerate(ls):
 if l.startswith('func UpdateUser('):print('\n'.join(ls[i:i+125]))
