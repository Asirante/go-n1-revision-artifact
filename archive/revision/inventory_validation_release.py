"""Inventory evidence for a local release candidate; never publish or alter raw data."""
from prepare import *
from collections import Counter

allowed={'.json','.jsonl','.csv','.tsv','.txt','.log','.go','.py','.sh','.md','.mod','.sum','.out','.cover'}
files=set()
for batch in (HERE/'독립검증').glob('batch*'):
 for p in batch.glob('*'):
  if p.is_file() and p.suffix in allowed:files.add(p)
 for role in ['executor_a','executor_b','quality_review','environment']:
  d=batch/role
  for p in d.glob('*'):
   if p.is_file() and p.suffix in allowed:files.add(p)
  if role.startswith('executor'):
   for packet in d.glob('RV-*'):
    if packet.is_dir():
     for p in packet.rglob('*'):
      if p.is_file() and p.suffix in allowed and '__pycache__' not in p.parts:files.add(p)
  else:
   for p in d.rglob('*'):
    if p.is_file() and p.suffix in allowed and '__pycache__' not in p.parts:files.add(p)
for folder in ['가림패킷','C3_보완출처검토','라벨통합_관리자검토']:
 for p in (HERE/folder).rglob('*'):
  if p.is_file() and p.suffix in allowed and '__pycache__' not in p.parts:files.add(p)
patterns={
 'private_key_marker':re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
 'possible_access_token':re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{32,})\b'),
 'local_user_path':re.compile(r'(?:/home/researcher/\s]+/|[A-Za-z]:[\\/]Users[\\/][^\\/\s]+[\\/])'),
 'email_literal':re.compile(r'\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}\b'),
}
inventory=[];flags=[]
for p in sorted(files):
 content=p.read_bytes();rel=p.relative_to(HERE).as_posix()
 inventory.append(dict(path=rel,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
 if len(content)>20_000_000:
  flags.append(dict(path=rel,category='oversize_manual_review',count=1));continue
 text=content.decode('utf-8',errors='replace')
 for category,pattern in patterns.items():
  count=sum(1 for _ in pattern.finditer(text))
  if count:flags.append(dict(path=rel,category=category,count=count))
dest=HERE/'공개준비';dest.mkdir(exist_ok=True)
writecsv(dest/'검증근거_파일목록.csv',inventory)
if flags:writecsv(dest/'공개전_표식점검.csv',flags)
summary=dict(time=stamp(),files=len(inventory),bytes=sum(r['bytes'] for r in inventory),
 flags_by_category=dict(Counter(f['category'] for f in flags)),
 inventory_scope='Saved per-packet evidence, protocol/review/source-only records; excludes copied repositories, build caches and compiled binaries.',
 limitations='Pattern matches are review leads, not proof of secrets or publication clearance. Original evidence is untouched. Partial evidence may still change until both executors and review finish.',
 published=False,raw_evidence_changed=False)
dump(dest/'검증근거_공개준비_점검.json',summary)
log('추가 검증 근거 공개 후보 목록·경로 및 비밀키 표식 점검',summary)
print(json.dumps(summary,ensure_ascii=False))
