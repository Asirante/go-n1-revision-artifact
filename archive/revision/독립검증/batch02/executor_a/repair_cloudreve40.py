import pathlib,zipfile,shutil
b=pathlib.Path(__file__).resolve().parent;p=b/'copies/cloudreve__Cloudreve/application/statics/assets.zip'
with zipfile.ZipFile(p,'w') as z:z.writestr('assets/build/rv-placeholder.txt','Isolated offline static placeholder. Frontend never served.')
shutil.copyfile(b/'cloudreve40/build.log',b/'cloudreve40/build_attempt1.log');(b/'RV-040/repair.txt').write_text('One environment repair: original go:embed assets.zip absent from pinned archive. Added only isolated ZIP containing static placeholder; no frontend serving used. Initial compile failure preserved. No production Go changed. Any next failure remains unresolved.')
