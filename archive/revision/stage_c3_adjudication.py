"""Record administrator C3 decisions without reading old labels or changing truth."""
from prepare import *
from collections import Counter

APPROVED={3,6,9,12,15,18,21,24,27,30,33,36,39,42,45,48,51,54,57,60,63,66,69,72,75}
APPROVED.update({1,4,7,10,13,16,19,22,25,28,31,34,37,40,43,46,49,52,55,58,61,64,67,70,73})
APPROVED.update({2,5,8,11,14,17,20,23,26,29,32,35,38,41,44,47,50,53,56,59,62,65,68,71,74})
OVERRIDES={51:('O','반복 대상은 DB user_setting 행으로 확인된다. enum/UNIQUE만으로 수치 상한을 입증하지 못하므로 DB 출처 기본 규칙 O를 적용한다. 출처 미확인과 상한 미입증을 구분한다.')}
root=HERE/'C3_보완출처검토'; assignment=json.loads((root/'배정기록.json').read_text(encoding='utf-8-sig'))
out=HERE/'라벨통합_관리자검토';out.mkdir(exist_ok=True)
snap=out/'C3_근거스냅샷';snap.mkdir(exist_ok=True)
rows=[]
for role in ['execution_a','execution_b','quality_review']:
 for pid in assignment[role]:
  p=root/role/'results'/(pid+'.json');n=int(pid.split('-')[1])
  if not p.exists():
   rows.append(dict(packet_id=pid,reviewed=False,C3=None,result_sha256=None,reason='출처 검토 대기'));continue
  d=json.loads(p.read_text(encoding='utf-8-sig'));assert d['packet_id']==pid and d['review_type']=='source_only'
  digest=sha(p);q=snap/(pid+'_'+digest+'.json')
  if q.exists():assert q.read_bytes()==p.read_bytes()
  else:q.write_bytes(p.read_bytes())
  reviewed=n in APPROVED;c3=d['C3'] if reviewed else None;reason='고정 커밋의 출처·강제 상한·대체 운영 경로 근거를 적용한다.'
  if reviewed and n in OVERRIDES:c3,reason=OVERRIDES[n]
  assert c3 in (None,'O','X','uncertain')
  if c3=='X':assert d.get('exclusion_kind') and d.get('proven_bound') is not None
  rows.append(dict(packet_id=pid,reviewed=reviewed,C3=c3,reviewer_C3=d['C3'],
    exclusion_kind=d.get('exclusion_kind'),proven_bound=d.get('proven_bound'),target_call_bound=d.get('target_call_bound'),reason=reason,
    result_sha256=digest,evidence_snapshot=str(q.relative_to(HERE)),
    C1_structural_observation=d.get('C1_structural_observation'),
    original_label_comparison_performed=False,final_reference_label=None))
assert len(rows)==75 and len({r['packet_id'] for r in rows})==75
summary=dict(updated_at=stamp(),reviewed=sum(r['reviewed'] for r in rows),total=75,
 counts=dict(Counter(r['C3'] for r in rows if r['reviewed'])),source_only=True,
 original_labels_changed=False,extra_execution_sample=False,entries=sorted(rows,key=lambda r:r['packet_id']))
dest=out/'C3_통합판단_진행대장.json'
if dest.exists():
 archive=out/'이전초안';archive.mkdir(exist_ok=True)
 shutil.copy2(dest,archive/('C3_통합판단_'+sha(dest)[:12]+'.json'))
dump(dest,summary)
log('C3 출처 검토의 관리자 기준 적용 기록',{k:v for k,v in summary.items() if k!='entries'})
print(json.dumps({k:v for k,v in summary.items() if k!='entries'},ensure_ascii=False))
