"""Build a new local review ZIP; never execute research scripts or publish anything."""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from datetime import datetime, timezone
import zipfile

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[3]
SUP = HERE.parents[2] / '투고준비_20261101/04_재현자료_보관용/보충자료'
FINAL = HERE / '최종통합'
PUBLIC = HERE / '공개준비'
ALLOWED = {'.json', '.jsonl', '.csv', '.tsv', '.txt', '.log', '.go', '.py', '.sh',
           '.md', '.mod', '.sum', '.out', '.cover', '.lock', '.diff', '.yaml', '.yml'}
EXCLUDED = {'.git', '.agents', '.codex', '.aws', '__pycache__', 'node_modules',
            'gocache', 'gotmp', 'go-build-cache', '.pytest_cache'}
PATTERNS = {
    'private_key_marker': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'possible_access_token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{32,})\b'),
    'local_user_path': re.compile(r'(?:/home/researcher/\s]+/|[A-Za-z]:[\\/]Users[\\/][^\\/\s]+[\\/])'),
    'email_literal': re.compile(r'\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}\b'),
    'synthetic_local_database_credential': re.compile('review-local-only'),
    'credential_assignment_review': re.compile(r'(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def inside(path, root=WORKSPACE):
    return path.resolve().is_relative_to(root.resolve())


def safe_path(path):
    path = Path(path).absolute()
    if not inside(path):
        raise ValueError('Path outside workspace')
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink() or getattr(ancestor, 'is_junction', lambda: False)():
            raise ValueError('Symlink/junction paths are not packaged or used as output')
        if ancestor == WORKSPACE:
            break
    if any(part in EXCLUDED for part in path.relative_to(WORKSPACE).parts):
        raise ValueError('Protected/cache path is excluded')
    return path


def relative_source(value):
    rel = PurePosixPath(value.replace('\\', '/'))
    if rel.is_absolute() or '..' in rel.parts or ':' in value:
        raise ValueError('Manifest path must be H-relative without traversal')
    return safe_path(HERE.joinpath(*rel.parts))


def walk_files(directory):
    if not directory.exists():
        return
    for p in sorted(directory.rglob('*')):
        if any(x in EXCLUDED for x in p.relative_to(directory).parts):
            continue
        if p.is_file():
            yield p


def current_validation_selection():
    # Mirror inventory_validation_release.py without importing its write side effects.
    for batch in (HERE / '독립검증').glob('batch*'):
        yield from (p for p in batch.glob('*') if p.is_file() and p.suffix in ALLOWED)
        for role in ('executor_a', 'executor_b', 'quality_review', 'environment'):
            d = batch / role
            yield from (p for p in d.glob('*') if p.is_file() and p.suffix in ALLOWED)
            roots = list(d.glob('RV-*')) if role.startswith('executor') else [d]
            for root in roots:
                yield from (p for p in walk_files(root) if p.suffix in ALLOWED)
    for folder in ('가림패킷', 'C3_보완출처검토', '라벨통합_관리자검토'):
        yield from (p for p in walk_files(HERE / folder) if p.suffix in ALLOWED)


def scan_text(data, archive_path, flags):
    if len(data) > 20_000_000:
        flags.append({'path': archive_path, 'category': 'oversize_manual_review'})
        return
    if data.startswith((b'MZ', b'\x7fELF')):
        raise ValueError('Compiled binary selected: ' + archive_path)
    if b'\x00' in data[:8192] or data.startswith(b'PK\x03\x04'):
        flags.append({'path': archive_path, 'category': 'binary_or_container_manual_review'})
        return
    text = data.decode('utf-8-sig', errors='replace')
    for category, pattern in PATTERNS.items():
        lines = [n for n, line in enumerate(text.splitlines(), 1) if pattern.search(line)]
        if lines:
            flags.append({'path': archive_path, 'category': category,
                          'line_numbers': lines, 'count': len(lines)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New ZIP path inside workspace')
    parser.add_argument('--dry-run', action='store_true', help='Write manifest only; no ZIP')
    parser.add_argument('--manifest', type=Path, help='New external JSON report path; never overwritten')
    args = parser.parse_args()
    out = safe_path(args.out)
    report = safe_path(args.manifest or out.with_suffix('.manifest.json'))
    if out.suffix.lower() != '.zip' or report.suffix.lower() != '.json':
        raise ValueError('--out must end in .zip and --manifest in .json')
    if out.exists() or report.exists():
        raise FileExistsError('Existing ZIP/report will not be overwritten')
    if not out.parent.is_dir() or not report.parent.is_dir():
        raise ValueError('Create output parent directories explicitly before running')
    if out == report:
        raise ValueError('ZIP and report paths must differ')

    selected = {}
    errors = []
    flags = []
    skipped = []
    expected = {}

    def add(path, archive_path=None, group='revision'):
        try:
            path = safe_path(path)
        except ValueError as exc:
            errors.append({'category': 'unsafe_source', 'detail': str(exc)})
            return
        if path in (out, report):
            return
        if not path.is_file():
            errors.append({'category': 'missing_file', 'path': str(path.relative_to(WORKSPACE))})
            return
        rel = archive_path or 'revision/' + path.relative_to(HERE).as_posix()
        member = PurePosixPath(rel)
        if member.is_absolute() or '..' in member.parts or ':' in rel:
            errors.append({'category': 'unsafe_archive_path', 'path': rel})
            return
        if rel in selected and selected[rel][0] != path:
            errors.append({'category': 'archive_collision', 'path': rel})
            return
        selected[rel] = (path, group)

    base_csv = PUBLIC / '검증근거_파일목록.csv'
    extra_json = PUBLIC / '추가_실행지원파일_목록.json'
    for manifest in (base_csv, extra_json):
        if not manifest.is_file():
            errors.append({'category': 'missing_required_manifest', 'path': manifest.name})
    if base_csv.is_file():
        with base_csv.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                source = relative_source(row['path'])
                add(source, group='validation_raw')
                expected[source] = row['sha256']
    if extra_json.is_file():
        extra = read_json(extra_json)
        for row in extra['files']:
            source = relative_source(row['path'])
            add(source, group='validation_support')
            expected[source] = row['sha256']
        # Preserve every insertion mapping target even if a future base inventory changes.
        for row in extra.get('harness_insertion_map', []):
            for rel in row.get('preserved_equivalent_paths', []):
                add(relative_source(rel), group='validation_raw')
    for path in current_validation_selection():
        add(path, group='validation_raw')

    for folder in ('고정코드', '고정분석기', 'C3_연결코드', 'C3_호출출처_추적',
                   '공개준비/고정저장소_라이선스'):
        for path in walk_files(HERE / folder):
            add(path, group='pinned_source_and_license')
    for path in HERE.glob('*'):
        if path.is_file() and path.suffix in ALLOWED:
            add(path, group='revision_scripts_and_records')
    for name in ('검증근거_파일목록.csv', '추가_실행지원파일_목록.json',
                 '고정저장소_라이선스_목록.json', '실행환경_재현안내.txt',
                 '공개전_표식점검.csv', '검증근거_공개준비_점검.json'):
        add(PUBLIC / name, group='release_documentation')
    privacy_review = PUBLIC / '민감표식_수동검토.json'
    if privacy_review.is_file():
        add(privacy_review, group='release_documentation')
    for history in PUBLIC.glob('목록갱신전_*'):
        for path in walk_files(history):
            add(path, group='inventory_history')

    if not SUP.is_dir():
        errors.append({'category': 'missing_original_submission'})
    for path in walk_files(SUP):
        add(path, 'original_submission/' + path.relative_to(SUP).as_posix(), 'original_submission')
    candidate = HERE / '재현자료_제공후보'
    if not candidate.is_dir():
        errors.append({'category': 'missing_prior_candidate'})
    for path in walk_files(candidate):
        add(path, 'prior_candidate/' + path.relative_to(candidate).as_posix(), 'prior_candidate_historical')
    for path in walk_files(FINAL):
        add(path, 'revised/' + path.relative_to(FINAL).as_posix(), 'revised_current')

    readiness = []
    for name in ('data', '통계', '문서'):
        if not any(walk_files(FINAL / name)):
            readiness.append({'category': 'missing_final_category', 'path': '최종통합/' + name})
    marker = FINAL / '패키지준비완료.json'
    if not marker.is_file():
        readiness.append({'category': 'missing_readiness_marker', 'path': '최종통합/패키지준비완료.json'})
    else:
        try:
            marker_data = read_json(marker)
            if not isinstance(marker_data, dict) or marker_data.get('ready') is not True:
                readiness.append({'category': 'readiness_marker_must_have_ready_true'})
        except (ValueError, OSError):
            readiness.append({'category': 'invalid_readiness_marker'})

    rows = []
    for rel, (path, group) in sorted(selected.items()):
        data = path.read_bytes()
        digest = sha(data)
        if path in expected and expected[path] != digest:
            errors.append({'category': 'source_manifest_hash_mismatch', 'path': rel})
        try:
            scan_text(data, rel, flags)
        except ValueError:
            errors.append({'category': 'compiled_binary_selected', 'path': rel})
        rows.append({'path': rel, 'source_workspace_relative': path.relative_to(WORKSPACE).as_posix(),
                     'bytes': len(data), 'sha256': digest, 'group': group})
    if privacy_review.is_file():
        reviews = read_json(privacy_review).get('reviews', [])
        hashes = {row['path']: row['sha256'] for row in rows}
        for flag in flags:
            for review in reviews:
                # A narrow, source-hash-bound review of PEM-format constants only.
                # Token findings and changed files never inherit this classification.
                if (flag['category'] == review.get('category') == 'private_key_marker'
                        and flag['path'] == review.get('archive_path')
                        and hashes.get(flag['path']) == review.get('sha256')
                        and flag.get('line_numbers') == review.get('line_numbers')
                        and review.get('classification') == 'formatting_marker_only'):
                    flag['reviewed_as'] = 'formatting_marker_only'
                    flag['review_reference'] = 'revision/공개준비/민감표식_수동검토.json'
    hard_sensitive = [x for x in flags if x['category'] in {'private_key_marker', 'possible_access_token'}
                      and not x.get('reviewed_as')]
    if hard_sensitive:
        errors.append({'category': 'possible_secret_requires_review', 'locations': len(hard_sensitive)})

    result = {
        'created_utc': datetime.now(timezone.utc).isoformat(), 'mode': 'dry-run' if args.dry_run else 'build',
        'local_only': True, 'published': False, 'application_tests_executed': False,
        'raw_sources_modified': False, 'zip_created': False,
        'planned_zip_workspace_relative': out.relative_to(WORKSPACE).as_posix(),
        'files': rows, 'counts': {'files': len(rows), 'bytes': sum(x['bytes'] for x in rows),
            'by_group': dict(collections.Counter(x['group'] for x in rows)),
            'sensitive_flags_by_category': dict(collections.Counter(x['category'] for x in flags))},
        'errors': errors, 'readiness_blockers': readiness,
        'sensitive_locations': flags, 'skipped': skipped,
        'limitations': [
            'Pattern flags are review leads; values are never copied into this report.',
            'No claim of complete credential clearance or one-command application replay.',
            'Binary/document containers and oversize files require manual review.',
            'prior_candidate is a historical snapshot, including its old README; revised is the current result.',
            'original_submission preserves the entire original supplement; revised/data is separate.',
            'revision preserves H-relative evidence/source paths. Internal absolute paths still need substitution.',
            'The readiness marker must contain ready=true and be authored after final integration checks.',
        ],
    }
    # Exclusive creation protects previous reports. No source file is modified.
    with report.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    if args.dry_run:
        print(json.dumps({'mode': 'dry-run', 'files': len(rows), 'errors': len(errors),
                          'readiness_blockers': len(readiness), 'zip_created': False,
                          'manifest': report.relative_to(WORKSPACE).as_posix()}, ensure_ascii=False))
        return 1 if errors else 0
    if errors or readiness:
        print('ZIP not created: inspect errors/readiness_blockers in the new report.', file=sys.stderr)
        return 2

    readme = ('LOCAL REVIEW PACKAGE — NOT PUBLISHED\n'
              'original_submission/: unchanged complete original supplement.\n'
              'revised/data, revised/통계, revised/문서: current integration files.\n'
              'revision/: raw validation and support files at preserved H-relative paths.\n'
              'prior_candidate/: historical package snapshot; its README is historical.\n'
              'See revision/공개준비/실행환경_재현안내.txt and manifest.json.\n'
              'No one-command replay or publication/license clearance is claimed.\n')
    # zipfile mode=x also rejects a race that creates --out after the initial check.
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for row in rows:
            data = selected[row['path']][0].read_bytes()
            if sha(data) != row['sha256']:
                raise RuntimeError('Source changed while building; partial ZIP retained for inspection')
            archive.writestr(row['path'], data)
        embedded_manifest = {key: value for key, value in result.items() if key != 'zip_created'}
        embedded_manifest['artifact_type'] = 'source_inventory_inside_local_zip'
        archive.writestr('manifest.json', json.dumps(embedded_manifest, ensure_ascii=False, indent=2))
        archive.writestr('README_LOCAL.txt', readme)
    with zipfile.ZipFile(out) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('ZIP CRC verification failed; output retained for inspection')
        for row in rows:
            if sha(archive.read(row['path'])) != row['sha256']:
                raise RuntimeError('ZIP member hash verification failed')
    # Report was reserved by this process, so updating only this new report is safe.
    result.update(zip_created=True, zip_sha256=sha(out.read_bytes()), zip_bytes=out.stat().st_size,
                  archive_crc_and_member_hashes_verified=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'zip_created': True, 'files': len(rows), 'zip_sha256': result['zip_sha256'],
                      'published': False}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        # Do not echo source contents or environment values on failure.
        print(type(error).__name__ + ': ' + str(error), file=sys.stderr)
        raise SystemExit(2)
