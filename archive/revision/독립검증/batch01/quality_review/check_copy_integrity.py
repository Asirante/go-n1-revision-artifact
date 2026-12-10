import pathlib, json, subprocess, hashlib
BASE = pathlib.Path(__file__).resolve().parent.parent
PACKETS = BASE.parents[1] / '가림패킷'
REPOS = pathlib.Path('/home/researcher/projects/go-n1/repos')
checks = []
for group, ids in [('executor_a', range(1,7)), ('executor_b', range(7,13))]:
    seen = set()
    for i in ids:
        packet = json.loads((PACKETS / f'RV-{i:03}.json').read_text())
        key = packet['repository'].replace('/', '__')
        if key in seen:
            continue
        seen.add(key)
        copy = BASE / group / 'copies' / key
        if not copy.exists():
            continue
        repo = REPOS / key
        rev = packet['commit']
        paths = subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','--name-only',rev], text=True).splitlines()
        changed, missing, hashed = [], [], []
        for path in paths:
            if not path.endswith('.go') or path.endswith('_test.go'):
                continue
            if set(pathlib.PurePosixPath(path).parts) & {'test','tests','testdata','eval','dyn'}:
                continue
            dest = copy / path
            if not dest.exists():
                missing.append(path)
                continue
            src = subprocess.check_output(['git','-C',str(repo),'show',f'{rev}:{path}'])
            actual = dest.read_bytes()
            if src != actual:
                changed.append(path)
            hashed.append({'path': path, 'sha256': hashlib.sha256(actual).hexdigest()})
        checks.append({'executor':group, 'repository':key, 'revision':rev, 'changed_production_go':changed, 'missing_production_go':missing, 'go_hashes':hashed})
(BASE/'quality_review/copy_integrity.json').write_text(json.dumps(checks,indent=2))
print(json.dumps([{'executor':r['executor'],'repo':r['repository'],'checked':len(r['go_hashes']),'changed':r['changed_production_go'],'missing':len(r['missing_production_go'])} for r in checks],indent=2))
