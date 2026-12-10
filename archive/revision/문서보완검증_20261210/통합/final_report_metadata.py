"""Summarize completed saved statistics; clarify historical stress metadata only."""
from pathlib import Path
import csv,hashlib,json
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
for folder in [D,D/'민감도_RV109_프로토콜제외']:
 p=folder/'불확실성_조건부외측범위.json';obj=read(p)
 obj['provenance_stress_policy'].update(historical_frozen_set_preserved=True,current_round_resolved_member='RV-012',
  limitation='초기 과거 실행의 하네스 출처 한계를 대상으로 정했던 RV007/008/009/012 고정 스트레스 집합을 비교 가능성 때문에 유지한다. RV012는 이번 해시 고정 실행 근거로 해결되었으며 현재 미확정이나 현재 근거 부족으로 분류하지 않는다.')
 dump(p,obj)
report=read(D/'최종통합_검증.json');gate=read(D/'통합완료_검증.json');bounds=read(D/'불확실성_조건부외측범위.json')
lines=['누적 문서 보완 통계 결과 — 승인 후 계산 완료',
 '누적 승인14 = 이전9(신규 실행7 + 기존 실행 재연결2) + 이번 신규 실행5. 이번 수용: RV012/020/022/063/088.',
 'Primary 129 중114 해결/15미확정. 원 양성69: POS44, WRITE16, 미확정9. 원 음성60: NEG53, WRITE1, 미확정6.',
 '4개 통계 단계마다 B216+A4=220행의 분자·분모·점추정을 독립 단순합으로 대조했고 기존 2단계 분산/paired matrix 검사도 통과했다.',
 '원 참조·기존 재심·이전 후속 truth, 표집/예측/AI/가중치 열, 이전9 승인 결과 해시를 보존했다. 원 참조 대비 라벨 변화25(양성→WRITE16, 음성→WRITE2, 음성→미확정7)는 이전 차수와 같다.',
 '이번5건은 모두 in_B=0 및 A likely 층 밖이며, 기존 final 유지 판정과 일치했다. 따라서 A/B 성능 점추정·구간은 이전 후속 통합과 같고 감사 미확정 범위가 줄었다.']
for name,folder in [('main',D),('strict remaining15',D/'민감도_추가검증미확정제외'),('anchored original29',D/'민감도_원미확정집합고정제외'),('RV109 excluded strict16',D/'민감도_RV109_프로토콜제외/민감도_추가검증미확정제외')]:
 s=read(folder/'원고용_재계산요약.json');a=s['A_weighted']['main'];b=s['B_tools']['analyzer'];g=s['B_tools']['ext_goperf']['recall_difference']
 lines.append(f"{name}: A 정밀도 {100*float(a['estimate']):.4f}%; B recall {100*float(b['recall']['estimate']):.4f}% ({b['recall']['numerator_B_scale']}/{b['recall']['denominator_B_scale']}), precision {100*float(b['precision']['estimate']):.4f}% ({b['precision']['numerator_B_scale']}/{b['precision']['denominator_B_scale']}); goperf 대비 recall 차95%CI [{100*float(g['ci95_low']):.4f}, {100*float(g['ci95_high']):.4f}]pp.")
lines.extend(['goperf 차이는 주/잔여제외에서 양수이나 잔여제외 하한이0.2758pp로 약하다. 원29 고정제외 구간은0을 포함하므로 모든 민감도에서 유의한 우위라고 주장하지 않는다.',
 '공통 운영기준 불일치(확정 AI 오류율 아님): 표집가중 점경계 5.1690–15.6643%, 유한모집단95% 합집합구간4.0094–23.8208%; 미확정 비무작위성을 가정으로 지우지 않아 단일점은null.',
 'RV109 프로토콜 제외는 primary미확정16, 주점은동일; 불일치 점경계5.1690–17.0597%, 95%경계4.0094–25.4717%.'])
for key,s in bounds['scenarios'].items():
 a=s['A'][0];br=next(r for r in s['B'] if r['tool']=='analyzer' and r['metric']=='recall');bp=next(r for r in s['B'] if r['tool']=='analyzer' and r['metric']=='precision')
 lines.append(f"외측점경계 {key}: 전체합집합{s['unresolved_total']}단위, A정밀도 {100*a['lower']:.4f}–{100*a['upper']:.4f}%, B recall {100*br['lower']:.4f}–{100*br['upper']:.4f}%, B precision {100*bp['lower']:.4f}–{100*bp['upper']:.4f}%.")
lines.extend(['외측 경계는 CI가 아니며 shared-loop joint constraint를 반영하지 않은 보수 범위다. 고정된세시나리오에서 analyzer의 comparator recall 차 점경계 하한은 모두 양수지만 이는 표집CI의유의성 보장이아니다.',
 '시나리오3은 과거 출처 스트레스 고정4집합을 유지한 정의다. 이번 해결된RV012를 현재 미확정으로 세지 않는다.',
 '이번 실제 프로세스: 수용 대상 성공30, 대상 실패1, 비수용RV084보조4, RV088과거초기화 성공6/실패1 = 총42. 이는 수용5개단위와 다른 집계이며 빌드·수집·검수유틸오류는별도다.',
 '성공저장소별 점추정·모든도구표·쌍체구간·중복제외 시나리오는 호환JSON/CSV에 저장했다. 도구별 성공저장소 범위가 달라 그 표를 도구간 순위표로 쓰지 않는다.'])
(D/'통계_결과보고.txt').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
dump(D/'최종산출_파일목록.json',{'approval_sha256':gate['quality_approval_hash_unchanged'] and read(D/'승인동결.json')['approval_sha256'],
 'core_outputs':[{'file':str(p.relative_to(D)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in D.rglob('*') if p.is_file() and p.suffix in ['.csv','.json','.txt'] and p.name!='최종산출_파일목록.json'],
 'statistics_not_recomputed_by_this_script':True,'numeric_results_not_modified':True})
print('Saved final readable report and historical-stress clarification; no statistical recalculation.')
