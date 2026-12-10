"""Read-only pinned git evidence check. Writes this research folder only; no app runs."""
import hashlib
import json
import pathlib
import subprocess

OUT = pathlib.Path(__file__).resolve().parent
H = OUT.parent.parent
F = H / '후속검증_20261210'
PROJECTS = {
    'semaphore': {
        'commit': 'a74639670a106d6a832f778b0a0798602602c9c4',
        'repo': '/home/researcher/projects/go-n1/repos/semaphoreui__semaphore',
        'github': 'https://github.com/semaphoreui/semaphore',
        'copy': F / 'semaphore/copy',
        'files': {
            'README.md': [[1, 110]],
            'CONTRIBUTING.md': [[9, 15], [30, 106], [108, 159]],
            '.gitmodules': [[1, 3]],
            'go.mod': [[3, 10], [24, 39]],
            'Taskfile.yml': [[45, 48], [169, 176]],
            'deployment/docker/server/Dockerfile': [[16, 30]],
            'AGENTS/tools/wf-stand/README.md': [[1, 6], [34, 43]],
            'AGENTS/tools/wf-stand/stand.sh': [[30, 39]],
            'pro/db/sql/workflow.go': [[7, 28], [46, 64]],
            'pro/db/factory/factory.go': [[14, 18]],
            'pro/pkg/features/features.go': [[8, 10]],
            'pro/services/server/workflow_svc.go': [[7, 35]],
            'pro/api/projects/workflows.go': [[7, 56]],
            'util/config.go': [[835, 841], [966, 973]],
            'db/sql/SqlDb.go': [[25, 36], [80, 84]],
            'db/sql/integration_alias.go': [[26, 44]],
            'services/project/backup.go': [[250, 263]],
            'services/tasks/TaskPool.go': [[903, 993]],
        },
    },
    'listmonk': {
        'commit': 'c13bba4e2f840b3d2628eb636202a878fd91e984',
        'repo': '/home/researcher/projects/go-n1/repos/knadh__listmonk',
        'github': 'https://github.com/knadh/listmonk',
        'copy': F / 'listmonk/copies/knadh__listmonk',
        'files': {
            'README.md': [[32, 47]],
            'CONTRIBUTING.md': [[1, 5], [18, 21]],
            'Makefile': [[10, 14], [59, 73], [97, 106]],
            'go.mod': [[1, 6]],
            'config.toml.sample': [[1, 80]],
            'dev/README.md': [[15, 43], [48, 62]],
            'dev/docker-compose.yml': [[1, 160]],
            'docs/docs/content/developer-setup.md': [[1, 45]],
            'docs/docs/content/maintenance/performance.md': [[1, 18]],
            'docs/docs/content/apis/campaigns.md': [[356, 402]],
            'internal/manager/manager.go': [[167, 197], [276, 330], [432, 486]],
            'internal/manager/pipe.go': [[27, 74], [158, 172], [190, 244]],
            'cmd/init.go': [[594, 620]],
            'cmd/main.go': [[258, 264], [311, 337]],
            'cmd/manager_store.go': [[36, 48]],
            'queries/campaigns.sql': [[174, 232]],
            'schema.sql': [[235, 239]],
        },
    },
}

def git(repo, *args):
    return subprocess.check_output(['git', '-C', repo, *args])

report = {'method': 'read-only git show COMMIT:path versus existing source-copy byte SHA-256; no fetch/build/test/application execution',
          'date': '2026-12-10', 'projects': {}}
for name, p in PROJECTS.items():
    tree = git(p['repo'], 'ls-tree', '-r', '--name-only', p['commit']).decode().splitlines()
    records = []
    for rel, ranges in p['files'].items():
        pinned = git(p['repo'], 'show', p['commit'] + ':' + rel)
        local = (p['copy'] / rel).read_bytes()
        nlines = len(pinned.decode('utf-8').splitlines())
        records.append({'path': rel, 'sha256': hashlib.sha256(pinned).hexdigest(),
                        'local_copy_sha256': hashlib.sha256(local).hexdigest(),
                        'matches_fixed_commit': local == pinned, 'line_count': nlines,
                        'relevant_lines': [[a, min(b, nlines)] for a, b in ranges],
                        'url': p['github'] + '/blob/' + p['commit'] + '/' + rel})
    report['projects'][name] = {
        'commit': p['commit'], 'git_commit_resolves': git(p['repo'], 'rev-parse', p['commit']).decode().strip() == p['commit'],
        'commit_metadata': git(p['repo'], 'show', '-s', '--format=%H%n%cI%n%s', p['commit']).decode().splitlines(),
        'local_copy': str(p['copy'].relative_to(H)), 'files': records,
        'tracked_go_tests': [r for r in tree if r.endswith('_test.go')],
        'tracked_test_docs': [r for r in tree if ('test' in r.lower() and r.endswith(('.md', '.yml', '.yaml')))],
    }
report['all_source_files_match_pinned_commit'] = all(r['matches_fixed_commit'] for p in report['projects'].values() for r in p['files'])
assert report['all_source_files_match_pinned_commit'], 'Source copy mismatch; do not infer pinned facts from mismatching copies.'
(OUT / '고정문서_파일해시.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'files_checked': sum(len(p['files']) for p in report['projects'].values()), 'all_match': True,
                  'listmonk_tracked_manager_tests': [r for r in report['projects']['listmonk']['tracked_go_tests'] if r.startswith('internal/manager/')]}, ensure_ascii=False))
