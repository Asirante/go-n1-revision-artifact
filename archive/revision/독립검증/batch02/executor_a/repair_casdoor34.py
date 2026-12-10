import pathlib
b=pathlib.Path(__file__).resolve().parent;o=b/'RV-034';s=o/'harness.go.txt';old=s.read_text();(o/'attempt1_harness.go.txt').write_text(old)
for p in list(o.glob('n*.log'))+list(o.glob('n*.cover'))+[o/'runs.json']:
 if p.exists():p.rename(p.with_name('attempt1_'+p.name))
new=old.replace('new(object.Group)))','new(object.Group),new(object.Syncer)))');assert new!=old;s.write_text(new);(b/'copies/casdoor__casdoor/scim/rv_blind_test.go').write_text(new);(o/'repair.txt').write_text('One justified schema-fixture repair: actual UpdateUser -> UpdateUserHash queries syncer even when no syncers configured. Initial incomplete schema lacked Syncer; add original object.Syncer model Sync2, leaving it empty as valid disabled-sync configuration. No production edits. Preserve initial target-reached failure logs; do not accept initial incomplete run.')
