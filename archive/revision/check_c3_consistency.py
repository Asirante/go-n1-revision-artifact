"""Check source-only C3 records without reading old labels or tool predictions."""
from prepare import *
from collections import defaultdict

root=HERE/'C3_보완출처검토';groups=defaultdict(list);issues=[];total=0;adjustments=[]
adminfile=HERE/'라벨통합_관리자검토/C3_통합판단_진행대장.json'
admin={r['packet_id']:r for r in json.loads(adminfile.read_text(encoding='utf-8-sig'))['entries']} if adminfile.exists() else {}
for role in ['execution_a','execution_b','quality_review']:
 for p in (root/role/'results').glob('C3-*.json'):
  d=json.loads(p.read_text(encoding='utf-8-sig'));pid=d['packet_id']
  packet=json.loads((root/'packets'/(pid+'.json')).read_text(encoding='utf-8-sig'))
  key=(packet['repository'].lower(),packet['file'],packet['loop_line'])
  effective=d['C3'];a=admin.get(pid,{})
  if a.get('reviewed') and a.get('result_sha256')==sha(p):
   effective=a['C3']
   if effective!=d['C3']:adjustments.append(dict(packet_id=pid,reviewer_C3=d['C3'],administrator_C3=effective,reason=a['reason']))
  groups[key].append(dict(packet_id=pid,C3=effective,reviewer_C3=d['C3'],kind=d.get('exclusion_kind'),bound=d.get('proven_bound'),file=str(p.relative_to(HERE))))
  total+=1
  kind=d.get('exclusion_kind') or ''
  if d['C3']=='X' and kind.startswith('selected_call_'):
   issues.append(dict(packet_id=pid,reason='목표 호출 상한을 반복문 상한과 분리해야 함'))
for key,rows in groups.items():
 if len({r['C3'] for r in rows})>1:
  issues.append(dict(loop=list(key),reason='같은 반복문 출처에 대한 C3 결과 차이; 기준 적용 대조 필요',records=rows))
report=dict(time=stamp(),source_records=total,distinct_loops=len(groups),issues=issues,explicit_administrator_adjustments=adjustments,
 original_labels_read=False,automatic_reclassification=False)
dump(HERE/'C3_출처판정_일관성검사.json',report)
print(json.dumps(report,ensure_ascii=False))
