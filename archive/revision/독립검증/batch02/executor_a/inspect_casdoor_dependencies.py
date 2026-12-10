import pathlib,re
b=pathlib.Path(__file__).resolve().parent;outs=[]
for root,pattern in [('/home/researcher/go/pkg/mod/github.com/casdoor/xorm-adapter/v3@v3.1.0',r'^func NewAdapter'),('/home/researcher/go/pkg/mod/github.com/lor00x/goldap@v0.0.0-20180618054307-a546dffdd1a3',r'^func .*Filter|^func New.*(Attribute|Filter)|^type FilterEqualityMatch'),('/home/researcher/go/pkg/mod/github.com/casdoor/ldapserver',r'^func .*Filter')]:
 roots=list(pathlib.Path(root).parent.glob(pathlib.Path(root).name+'*'))
 for rt in roots:
  for f in rt.rglob('*.go'):
   if f.name.endswith('_test.go'):continue
   for i,line in enumerate(f.read_text(errors='replace').splitlines(),1):
    if re.search(pattern,line):outs.append(f'{f}:{i}:{line}')
(b/'casdoor_dependency_signatures.txt').write_text('\n'.join(outs));print('\n'.join(outs)[:12000])
