import pathlib
b=pathlib.Path(__file__).resolve().parent;o=b/'RV-046';s=o/'harness.go.txt';old=s.read_text();(o/'attempt1_harness.go.txt').write_text(old)
for p in list(o.glob('n*.log'))+list(o.glob('n*.cover'))+[o/'runs.json']:
 if p.exists():p.rename(p.with_name('attempt1_'+p.name))
new=old.replace('ent.Debug(),','');assert new!=old;s.write_text(new);(b/'copies/sysadminsmedia__homebox/backend/internal/core/services/rv_blind_test.go').write_text(new);(o/'repair.txt').write_text('One harness repair: Ent.Debug wraps dialect driver; pinned ent/external.go Sql asserts concrete *sql.Driver, so actual pre-loop Tree panicked. Reviewer source feedback arrived after compilation began; initial run completed before collection. Remove only ent.Debug option; retain concrete actual database driver. SQL callback no longer emits; target zero-SQL attribution uses pinned pure entityServiceTracer body plus exact315 reach, NOT absence of SQL log. Original attempt preserved. No production edits.')
