"""Read-only pinned Git source exporter; does not import or execute application code."""
import hashlib, json, subprocess, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPOS = {
    'answer': ('apache__answer', '6744295fa888e0621fc9f9a8ace04f1a4daf8554'),
    'cloudreve': ('cloudreve__Cloudreve', '9f1e0b8333f5c7304a09e1dcb3f9c170dddd63f3'),
    'listmonk': ('knadh__listmonk', 'c13bba4e2f840b3d2628eb636202a878fd91e984'),
}
sys.stdout.reconfigure(encoding='utf-8')
key, path = sys.argv[1:3]
if key == 'stdlib':
    repo, commit = 'installed-Go', None
    cmd = ['wsl', '-e', 'cat', '/home/researcher/.local/go/' + path]
else:
    repo, commit = REPOS[key]
    cmd = ['wsl', '-e', 'git', '-C', '/home/researcher/projects/go-n1/repos/' + repo, 'show', commit + ':' + path]
raw = subprocess.check_output(cmd)
dest = OUT / 'sources' / key / path
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_bytes(raw)
meta = {'repository':repo, 'commit':commit, 'path':path, 'sha256':hashlib.sha256(raw).hexdigest(), 'line_count':len(raw.decode().splitlines()), 'local_copy':str(dest.relative_to(OUT)), 'read_command':cmd}
with (OUT / 'source_manifest.jsonl').open('a', encoding='utf-8') as f:
    f.write(json.dumps(meta, ensure_ascii=False) + '\n')
print(json.dumps(meta, ensure_ascii=False))
if len(sys.argv) > 3:
    spans = [tuple(map(int, x.split('-'))) for x in sys.argv[3].split(',')]
    for i,line in enumerate(raw.decode().splitlines(), 1):
        if any(a <= i <= b for a,b in spans): print(f'{i}: {line}')
