"""Apply explicit evidence decisions to a new truth copy; preserve all design fields.

Administrator integration is unblinded. Supplemental source review is not part
of the randomized agreement-label audit denominator.
"""
from prepare import *
from collections import Counter

OUT=HERE/'최종통합'
POS,NEG,WRITE='가능성 높음','아님','반복 쓰기'

def main():
 original=readcsv(SUP/'data/final_truth.csv')
 frozen=json.loads((OUT/'근거확정_스냅샷.json').read_text(encoding='utf-8'))
 assert sha(SUP/'data/final_truth.csv')==frozen['original_truth_sha256']
 comparison=readcsv(OUT/'원판정_새근거_대조대장.csv')
 decisions=json.loads((OUT/'C3_후속_관리자결정.json').read_text(encoding='utf-8'))
 evidence=OUT/'C3_후속_다른기준_근거.json'
 assert sha(evidence)==decisions['source_sha256']
 assert decisions['administrator_blinded'] is False
 extra={r['packet_id']:r for r in decisions['entries']}
 expected={f'C3-{n:03d}' for n in [5,6,9,11,17,27,28,33,36,46,51,55,67,74]}
 assert set(extra)==expected
 truth={r['unit_id']:dict(r) for r in original};ledger=[]
 for r in comparison:
  old=truth[r['unit_id']];label=old['final'];how=old['how'];why=r['evidence_reason']
  candidate=r['candidate_label'];status='';cause='';basis=r['criterion']
  if r['source']=='primary_validation':
   if candidate:
    label=candidate;status='추가 근거로 분류'
    cause='일치' if label==old['final'] else 'RMW 운영 해석 통일'
    assert label==old['final'] or basis=='same_row_or_key_RMW'
    how='재심 실행·구조 판정'
   elif r['packet_id']=='RV-084':
    label='';how='재심 미확정(C3 출처·사용자 지정 콜백 미확인)';status='추가 검증 미확정·기존 근거 유보'
    cause='C3 출처 미입증';why+=' 동일 plugin_user_schema.go:49 반복문의 구체 producer/Translator Fn을 확인하지 못해 기존 C3 음성 근거를 유지하지 않는다.'
   else:
    status='추가 검증 미확정·원 참조 유지';cause='새 근거 불충분'
    how='재심 검증 보류(기존 유지): '+old['how']
  elif r['packet_id'] in extra:
   e=extra[r['packet_id']];label=e['label'];assert label in ('',POS,NEG,WRITE)
   basis=e['criterion'];cause=e['change_cause'];why=e['reason']
   if label:
    status='후속 출처 근거로 분류';how='재심 출처·구조 판정'
   else:
    status='C3 재검토 후 미확정';how='재심 미확정(C3 및 다른 기준 근거 불충분)'
  elif basis=='C3_X':
   assert candidate==NEG;label=NEG;status='공통 C3 제외 근거 확인';cause='공통 C3 기준 적용';how='재심 C3 구조 판정'
  elif basis=='C3_O' and old['final']==POS:
   assert candidate==POS;status='C3 확인·다른 기준 기존 유지';cause='C3 포함 확인';how='재심 C3 확인(다른 기준 기존 유지): '+old['how']
  else:
   assert r['packet_id'] in {f'C3-{n:03d}' for n in [1,30,41,59,62]}
   label='';how='재심 미확정(C3 출처·사용자 지정 콜백 미확인)';status='C3 재검토 후 미확정';cause='C3 출처 미입증'
  old_label=old['final'];old_how=old['how'];old['final']=label;old['how']=how
  ledger.append(dict(packet_id=r['packet_id'],unit_id=r['unit_id'],source=r['source'],
    original_label=old_label,original_how=old_how,final_label=label,final_how=how,
    label_changed=label!=old_label,verification_status=status,change_cause=cause,
    criterion=basis,reason=why,administrator_blinded=False,
    human_expert_verification=False,primary_candidate_unresolved=r['source']=='primary_validation' and not candidate))
 assert len(ledger)==204 and len({r['unit_id'] for r in ledger})==204
 revised=[truth[r['unit_id']] for r in original]
 assert all(a[k]==b[k] for a,b in zip(original,revised) for k in a if k not in ('final','how'))
 data=OUT/'data';data.mkdir(exist_ok=True)
 for p in (SUP/'data').iterdir():
  if p.is_file() and p.name!='final_truth.csv':shutil.copy2(p,data/p.name)
 writecsv(data/'final_truth.csv',revised);writecsv(OUT/'최종판정대장.csv',ledger)
 # A separate sensitivity copy excludes all 29 inconclusive primary reviews.
 strict=OUT/'민감도_추가검증미확정제외/data';strict.mkdir(parents=True,exist_ok=True)
 unknown={r['unit_id'] for r in ledger if r['primary_candidate_unresolved']}
 assert len(unknown)==29
 for p in data.iterdir():
  if p.is_file() and p.name!='final_truth.csv':shutil.copy2(p,strict/p.name)
 stricter=[dict(r) for r in revised]
 for r in stricter:
  if r['unit_id'] in unknown:r['final']='';r['how']='재심 미확정(추가 검증 미확정 전체 제외 민감도)'
 writecsv(strict/'final_truth.csv',stricter)
 changes=[r for r in ledger if r['label_changed']]
 report=dict(time=stamp(),source_truth_sha256=sha(SUP/'data/final_truth.csv'),
   revised_truth_sha256=sha(data/'final_truth.csv'),source_truth_unchanged=True,
   source_snapshot_sha256=sha(OUT/'근거확정_스냅샷.json'),
   followup_evidence_sha256=sha(evidence),followup_decisions_sha256=sha(OUT/'C3_후속_관리자결정.json'),
   reviewed_units=len(ledger),label_changes=len(changes),
   change_transitions=dict(Counter(r['original_label']+' → '+(r['final_label'] or '미확정') for r in changes)),
   verification_status_counts=dict(Counter(r['verification_status'] for r in ledger)),
   primary_unresolved_count=len(unknown),
   preserved_originals_when_validation_inconclusive=sum('원 참조 유지' in r['verification_status'] for r in ledger),
   original_dynamic_pending=sum(r['how'].startswith('동적 미확정') for r in revised),
   new_pending=sum(r['how'].startswith('재심 미확정') for r in revised),
   all_sampling_prediction_and_original_AI_columns_preserved=True,
   independent_expert_review=False,administrator_blinded=False,
   limitations=['주 자료에 검증 미확정의 원 라벨과 검증하지 않은 기존 라벨이 남는다.',
    '75개 C3 출처 검토는 별도 구조 검토이며 129개 감사의 오류율 분모에 더하지 않는다.',
    'RMW 재분류는 공통 운영 해석 적용이며 모두 기존 AI 추론 오류라고 단정하지 않는다.',
    '추가 검증 미확정 제외 민감도에서도 다른 미검증 원 라벨은 남는다.'])
 dump(OUT/'최종통합_검증.json',report)
 log('최종 라벨 새 사본 통합',report)
 print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
