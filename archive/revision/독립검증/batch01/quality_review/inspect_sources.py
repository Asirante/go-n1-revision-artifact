import pathlib, json, hashlib, subprocess

ROOT = pathlib.Path('/mnt/d/Portfolio/Projects/Paper Go DB/작성/재심준비_20261209/dashboard/revision')
OUT = ROOT / '독립검증/batch01/quality_review'
REPOS = pathlib.Path('/home/researcher/projects/go-n1/repos')
records = []
for i in range(1, 13):
    pid = f'RV-{i:03d}'
    packet = json.loads((ROOT / f'가림패킷/{pid}.json').read_text())
    repo = REPOS / packet['repository'].replace('/', '__')
    rev = packet['commit']
    original = subprocess.check_output(['git', '-C', str(repo), 'show', f'{rev}:{packet["file"]}'])
    current = (repo / packet['file']).read_bytes()
    sidecar = ROOT / f'가림패킷/{pid}_callsite.json'
    records.append({'packet_id': pid, 'revision': rev, 'file': packet['file'],
        'pinned_sha256': hashlib.sha256(original).hexdigest(),
        'packet_hash_match': hashlib.sha256(original).hexdigest() == packet['full_source_sha256'],
        'original_worktree_matches_pinned': original == current,
        'syntax_identity': json.loads(sidecar.read_text()) if sidecar.exists() else None})
(OUT / 'independent_source_identity.json').write_text(json.dumps(records, indent=2, ensure_ascii=False))

# Only production source explicitly connected to designated packet calls is read.
files = {
    'semaphoreui__semaphore': [('services/export/Schedule.go', 13, 43), ('db/Event.go', 75, 147)],
    'apache__answer': [('internal/service/config/config_service.go', 98, 101), ('internal/repo/config/config_repo.go', 48, 73)],
    'cloudreve__Cloudreve': [('pkg/filemanager/fs/fs.go', 529, 534)],
    'songquanpeng__one-api': [('relay/adaptor/openai/compatible.go', 26, 91)],
    'writefreely__writefreely': [('collections.go', 382, 384), ('database.go', 1569, 1589), ('database.go', 1710, 1783), ('database.go', 2538, 2549)],
    'usememos__memos': [('store/memo.go', 372, 379)],
    'ArtalkJS__Artalk': [('internal/dao/query_del.go', 1, 50), ('internal/dao/query_find.go', 65, 98)],
    'mlogclub__bbs-go': [('internal/handlers/render/vote_render.go', 13, 60)],
    'sysadminsmedia__homebox': [('backend/internal/data/repo/repo_entities.go', 545, 561)]
}
extracts = []
for repo, ranges in files.items():
    for name, start, end in ranges:
        content = (REPOS / repo / name).read_bytes()
        lines = content.decode().splitlines()
        extracts.append({'file': f'{repo}/{name}', 'sha256': hashlib.sha256(content).hexdigest(),
            'lines': '\n'.join(f'{j+1}: {lines[j]}' for j in range(start-1, min(end, len(lines))))})
(OUT / 'independent_callee_extracts.json').write_text(json.dumps(extracts, indent=2))
print(json.dumps({'packets': len(records), 'all_packet_hashes_match': all(x['packet_hash_match'] for x in records), 'all_original_targets_unchanged': all(x['original_worktree_matches_pinned'] for x in records)}))
