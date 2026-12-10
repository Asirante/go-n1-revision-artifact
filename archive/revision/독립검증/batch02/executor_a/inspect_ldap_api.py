import pathlib
r=pathlib.Path('/home/researcher/go/pkg/mod/github.com/lor00x/goldap@v0.0.0-20180618054307-a546dffdd1a3/message')
for p in r.glob('*.go'):
 if p.name.endswith('_test.go'):continue
 ls=p.read_text().splitlines()
 for i,l in enumerate(ls):
  if l.startswith('type AttributeValueAssertion') or l.startswith('func ') and any(x in l for x in ['Compile','Read','NewSearch','Parse','NewBytes','NewAttribute']):print(p.name,i+1,'\n'.join(ls[i:i+6]))
