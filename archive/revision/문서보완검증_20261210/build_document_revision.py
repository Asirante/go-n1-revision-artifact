"""Prepare/generate documents only after cumulative approval and statistics gates.
No application build, test, dependency download or blocked-work retry is invoked.
"""
from pathlib import Path
import argparse, ast, csv, hashlib, html, json, re, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from zipfile import ZipFile
from lxml import etree as ET

F=Path(__file__).resolve().parent
H=F.parent
O=F/'통합'
D=O/'문서'
STEM='MSDIQ_20261210_문서보완'
sys.dont_write_bytecode=True
sys.path.insert(0,str(H))
from hwpx_revision_package import Revision, text, NS, HP

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvread(p):
 with p.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def fmt(x):return 'n/a' if x in ('',None) else f'{float(x):.3f}'
def percent(x):return f'{100*float(x):.2f}%'
def cint(r):return f"{fmt(r['estimate'])} [{fmt(r['ci95_low'])}, {fmt(r['ci95_high'])}]"
def inclusion(r):return '0을 포함한다' if float(r['ci95_low'])<=0<=float(r['ci95_high']) else '0보다 높다' if float(r['ci95_low'])>0 else '0보다 낮다'

def context():
 gate=O/'통합완료_검증.json'
 if not gate.exists():raise RuntimeError('Approved followup statistics are not complete; no manuscript generated.')
 completed=read(gate)
 for key in ['all_220_saved_statistic_rows_independently_summed_each_stage','previous_followup_truth_unchanged','original_and_previous_input_hashes_unchanged','quality_approval_hash_unchanged','quality_scope_metadata_preserved']:
  assert completed[key] is True,key
 assert completed['source_only_counted_as_execution'] is False
 s=read(O/'원고용_재계산요약.json');u=read(O/'불확실성_조건부외측범위.json')
 strict=read(O/'민감도_추가검증미확정제외/원고용_재계산요약.json')
 anchored=read(O/'민감도_원미확정집합고정제외/원고용_재계산요약.json')
 report=read(O/'최종통합_검증.json');application=read(O/'후속적용_원장.json')
 assert s['truth_sha256']==sha(O/'data/final_truth.csv')
 assert s['statistics_input_provenance_verified'] and s['statistics_output_hashes_verified']
 approval=Path(application['approval_file']);assert sha(approval)==application['approval_sha256']
 for item in application['applied']:
  matching=next(x for x in read(approval)['entries'] if x['packet_id']==item['packet_id'])
  scope=item['quality_approval_and_scope']
  assert scope['accepted'] is True and sha(F/matching['result_file'])==item['result_sha256']
  if not matching['accepted']:
   assert item['packet_id']=='RV-109' and scope['strict_protocol_success'] is False
   assert sha(Path(scope['administrator_exception_file']))==scope['administrator_exception_sha256']
  assert read(F/matching['result_file'])['status'] in ('execution_complete','execution_evidence_complete_proposed','existing_execution_evidence_reused','existing_execution_plus_source_evidence_accepted')
 rows=csvread(O/'원판정_새근거_대조대장.csv');primary=[r for r in rows if r['source']=='primary_validation']
 old=[r for r in csvread(H/'최종통합/원판정_새근거_대조대장.csv') if r['source']=='primary_validation']
 assert len(primary)==len(old)==129
 pending=sum(not r['candidate_label'] for r in primary)
 same=sum(bool(r['candidate_label']) and r['candidate_label']==r['original_label'] for r in primary)
 changed=sum(bool(r['candidate_label']) and r['candidate_label']!=r['original_label'] for r in primary)
 groups={label:Counter(r['candidate_label'] for r in primary if r['original_label']==label) for label in ['가능성 높음','아님']}
 oldpending=sum(not r['candidate_label'] for r in old)
 assert pending+same+changed==129
 assert oldpending-pending==len(application['applied'])
 truth_by_unit={r['unit_id']:r for r in csvread(O/'data/final_truth.csv')}
 preserved=sum(not r['candidate_label'] and bool(truth_by_unit[r['unit_id']]['final']) for r in primary)
 assert preserved==report['preserved_originals_when_validation_inconclusive']
 relinked=report['approved_existing_execution_reuse_units']
 assert len(application['applied'])==report['approved_followup_units']==report['approved_followup_executions']+relinked
 round_meta=read(O/'차수_준비메타.json')
 previous_ids={item['packet_id'] for item in round_meta['old_accepted']}
 applied_ids={item['packet_id'] for item in application['applied']}
 assert previous_ids<=applied_ids and len(previous_ids)==round_meta['old_round_counts']['accepted_units']
 current_ids=applied_ids-previous_ids
 previous_rows=[row for row in csvread(H/'후속검증_20261210/통합/원판정_새근거_대조대장.csv') if row['source']=='primary_validation']
 previous_pending=sum(not row['candidate_label'] for row in previous_rows)
 assert previous_pending-pending==len(current_ids)
 assert oldpending-previous_pending==len(previous_ids)
 current_relinked=relinked-round_meta['old_round_counts']['reused_existing_execution_units']
 assert 0<=current_relinked<=len(current_ids)
 assert not {'RV-015','RV-119','RV-084'}&current_ids,'Held/auxiliary-only evidence must not enter primary success.'
 rounds=completed['round_counts']
 assert rounds==report['round_counts']==application['round_counts']
 assert rounds['current_round_accepted_packets']==sorted(current_ids)
 assert rounds['prior_round_accepted_packets']==sorted(previous_ids)
 assert rounds['current_round_accepted_units']==len(current_ids)
 assert rounds['cumulative_accepted_units']==len(applied_ids)
 assert rounds['current_round_new_execution_units']==len(current_ids)-current_relinked
 assert rounds['cumulative_existing_execution_reuse_units']==relinked
 current_applications=[item for item in application['applied'] if item['packet_id'] in current_ids]
 current_units={item['unit_id'] for item in current_applications}
 current_truth=[row for row in csvread(O/'data/final_truth.csv') if row['unit_id'] in current_units]
 assert len(current_truth)==len(current_ids)
 assert all(row['in_B']=='0' and not row['a_stratum'] for row in current_truth)
 assert all(item['label_changed'] is False for item in current_applications)
 previous_summary=read(H/'후속검증_20261210/통합/원고용_재계산요약.json')
 for key in ['A_unweighted','A_weighted','B_tools']:
  assert s[key]==previous_summary[key],f'Unexpected performance change: {key}'
 return dict(s=s,u=u,strict=strict,anchored=anchored,report=report,application=application,
             primary=primary,pending=pending,same=same,changed=changed,groups=groups,
             oldpending=oldpending,oldresolved=129-oldpending,added=len(application['applied']),
             preserved=preserved,relinked=relinked,new_execution=len(application['applied'])-relinked,
             previous_added=len(previous_ids),previous_execution=round_meta['old_round_counts']['new_independent_execution_units'],
             previous_relinked=round_meta['old_round_counts']['reused_existing_execution_units'],
             current_added=len(current_ids),current_ids=sorted(current_ids),current_relinked=current_relinked,
             current_execution=len(current_ids)-current_relinked,
             oldsummary=read(H/'최종통합/원고용_재계산요약.json'))

def content(c):
 s,u,t=c['s'],c['u'],c['s']['B_tools'];a=s['A_unweighted'];wf=s['A_write_as_FP'];aw=s['A_weighted']['main'];bw=t['analyzer']
 strict=c['strict'];anchored=c['anchored'];r=c['report'];pending=c['pending'];added=c['added']
 gp,gn=c['groups']['가능성 높음'],c['groups']['아님']
 def grouptext(g):return '·'.join(f'{label} {g.get(key,0)}' for label,key in [('양성','가능성 높음'),('음성','아님'),('반복 쓰기','반복 쓰기'),('미확정','')])
 def bound(scenario,metric='recall',tool='analyzer'):
  return next(x for x in u['scenarios'][scenario]['B'] if x['metric']==metric and x['tool']==tool and not x['comparator'])
 scenario='including_original_dynamic_unresolved';stress='provenance_stress_including_original_and_new_unresolved'
 rb,pb,sb=bound(scenario),bound(scenario,'precision'),bound(stress)
 audit=u['audit_disagreement'];point=audit['weighted_sample_point_envelope'];interval=audit['finite_population_ci95_envelope']
 def success(comp,tool):return next(x for x in u['successful_repository_point_estimates'] if x['comparator']==comp and x['detector']==tool)
 go,goown=success('goone','ext_goone'),success('goone','analyzer')
 qc,qcown=success('qcontroller','ext_qcontroller'),success('qcontroller','analyzer')
 dr=s['B_domains']['exclude_same_call'];dl=s['B_domains']['exclude_same_loop']
 diff=t['ext_goperf']['recall_difference'];sdiff=strict['B_tools']['ext_goperf']['recall_difference'];adiff=anchored['B_tools']['ext_goperf']['recall_difference']
 allpositive=all(float(t[k]['recall_difference']['ci95_low'])>0 for k in t if k.startswith('ext_'))
 comparison_head='네 비교 도구와의 쌍체 재현율 차이의 95% 근사 구간은 모두 0보다 컸다.' if allpositive else '비교 도구별 쌍체 재현율 차이와 95% 근사 구간을 함께 보고했다.'
 protocol=(f"초기 가림 검증은 {c['oldresolved']}개를 분류하고 {c['oldpending']}개를 미확정으로 남겼다. 1차 비가림 후속에서 새 실행 {c['previous_execution']}개와 기존 실행 근거 재연결 {c['previous_relinked']}개를 수용했다. 이번 문서 근거 보완에서 {c['current_added']}개를 추가해 누적 {129-pending}개를 분류했으며 {pending}개는 미확정이다. 재연결은 새 독립 실험이 아니다.")
 round_limitations='이번 문서 조사 뒤 첨부 삭제·썸네일 보완은 도구의 자동 분류 중단으로 추가 실행을 완료하지 못했으며 미확정을 유지했다. 이를 정상 실행 실패나 음성의 증거로 해석하지 않았다. 원 평가 빌드에 없던 공식 알림 플러그인의 보조 실행도 원 단위 검증 성공에 포함하지 않았다.'
 if 'RV-063' in c['current_ids']:
  round_limitations+=' 구체 오류 객체의 문자열 변환 관측은 기록된 정상 지원 오류 조건에 한정하며 임의 공급자 구현 전체로 일반화하지 않았다.'
 if 'RV-088' in c['current_ids']:
  round_limitations+=' 마이그레이션 사례는 확인한 역사적 DB와 고정 버전의 유한 단계 목록에 한정하며 임의 callback 공급자 전체의 검증을 뜻하지 않는다. 대상 migrations.go는 보존했으며 data.go에는 DB 관측 연결 한 줄을 추가한 계측 차이를 기록했다. 마이그레이션 callback의 SQL을 설명 문자열 반환 호출에 귀속하지 않았다.'
 exception_note=''
 if any(x['packet_id']=='RV-109' for x in c['application']['applied']):
  exception_note=' 페이지 내보내기는 종료 빈 배치까지 조회해 I=N+1이었다. 계획에 기록된 동작을 관리자 사후 예외로 실제 도달·C4 구조 근거에 한정해 수용했으며 일반 I=N 또는 kN 조건의 성공으로 보고하지 않았다. 예외를 미확정으로 되돌린 민감도도 제시했다.'
 methods=('합의 양성 69개 전수와 합의 음성 355개 중 단순무작위 60개(시드 20261210)를 선정했다. 기존 라벨·도구 출력을 가린 별도 에이전트가 실행·출처 근거를 확보하고 다른 에이전트가 도달·SQL 귀속·입력·소스 일치를 검토했다. N=1, 5, 20의 각 2회 독립 실행이 기본 절차였으며 고정 호출·부분 경로·실패는 구분했다. 후속은 이전 결과를 읽은 상태에서 계획을 먼저 기록하고 새 사본의 실제 앱 코드·DB 드라이버 실행과 기존 실행의 지정 호출 재연결을 분리했다. 소스만 보완한 단위는 감사 미확정을 유지했다.'+exception_note+' 최종 통합 관리자는 원 결과를 알고 있었으며 후속도 비가림이었다. 사람 전문가의 독립 판정이나 새 세 모델의 합의는 아니다.')
 rates=(f"현재 원 합의 양성 69개는 {grouptext(gp)}개, 음성 표본 60개는 {grouptext(gn)}개다. 같은 범주 {c['same']}개, 다른 범주 {c['changed']}개, 미확정 {pending}개를 모두 선정 분모에 유지했다. 공통 운영기준 대비 불일치율의 표집 가중 점추정 범위는 {percent(point[0])}~{percent(point[1])}, 미확정 결과와 음성 표집을 반영한 유한모집단 95% 구간의 포락은 {percent(interval[0])}~{percent(interval[1])}이다. 읽기-수정-쓰기 해석을 통일한 변경을 포함하므로 이를 순수 AI 추론 오류율로 해석하지 않는다. 검증하지 않은 반복 쓰기 합의 56개를 포함한 480개 전체로 확대하지 않는다.")
 metrics=(f"원본을 보존한 라벨 사본에서 모든 도구를 재계산했다. 표집 가중치·원 AI 층·도구 예측·저장소 집합은 유지했다. 후속 반영 B의 N1Trace 가중 재현율·정밀도는 {fmt(bw['recall']['estimate'])}·{fmt(bw['precision']['estimate'])}, A 비가중 정밀도는 {a['k']}/{a['n']}={fmt(a['estimate'])}, 층 가중 값은 {fmt(aw['estimate'])}이다. 반복 쓰기도 오탐에 포함하면 A는 {wf['k']}/{wf['n']}={fmt(wf['estimate'])}(층 가중 {fmt(s['A_weighted']['write_negative']['estimate'])})이다. 잔여 검증 미확정 {pending}개 중 원 라벨을 유지한 {c['preserved']}개를 검증 성공으로 세지 않았다. 잔여 미확정 전체 제외 시 B 재현율·정밀도는 {fmt(strict['B_tools']['analyzer']['recall']['estimate'])}·{fmt(strict['B_tools']['analyzer']['precision']['estimate'])}, 초기 미확정 {c['oldpending']}개 집합을 고정 제외하면 {fmt(anchored['B_tools']['analyzer']['recall']['estimate'])}·{fmt(anchored['B_tools']['analyzer']['precision']['estimate'])}이다.")
 round_effect=f"이번 추가 분류 {c['current_added']}개는 모두 B 표본과 A 양성 경고 지표 대상 밖이며 이전 참조 라벨과 일치했다. 따라서 주 A·B 지표와 구간은 이전 보완본과 같고, 이번 근거는 합의 라벨 감사 범위를 넓혀 미확정을 줄인 것이며 B 성능의 추가 개선 증거가 아니다."
 metrics+=' '+round_effect
 comparison=(comparison_head+f" goperf 대비 차이는 {cint(diff)}이며 잔여 미확정 제외 시 {cint(sdiff)}로 {inclusion(sdiff)}. 초기 미확정 {c['oldpending']}개를 고정 제외하면 {cint(adiff)}로 {inclusion(adiff)}. 다중비교 보정은 하지 않았다. 미확정 분류를 달리한 점추정 외측범위는 표집 불확실성을 반영한 유의성 검정과 구분했다. 모든 민감도에서 유의한 우위가 유지된다고 일반화하지 않았다.")
 overlap=(f"개발·평가의 저장소 공유와 B의 동일 호출 17개·공유 반복문을 명시했다. 후속 수정 라벨의 N1Trace 재현율·정밀도는 전체 {fmt(bw['recall']['estimate'])}·{fmt(bw['precision']['estimate'])}, 동일 호출 제외 {fmt(dr['recall']['estimate'])}·{fmt(dr['precision']['estimate'])}, 공유 반복문 제외 {fmt(dl['recall']['estimate'])}·{fmt(dl['precision']['estimate'])}이다. 원 표집 틀과 가중치를 유지한 영역 분석이며 새 저장소의 독립 평가가 아니다.")
 domain=(f"goone의 실행 성공 {go['successful_repository_count']}개 저장소에서 N1Trace/해당 도구의 가중 재현율은 {fmt(goown['weighted_recall'])}/{fmt(go['weighted_recall'])}, QC의 {qc['successful_repository_count']}개에서는 {fmt(qcown['weighted_recall'])}/{fmt(qc['weighted_recall'])}이다. 도구마다 성공 영역이 달라 이 영역값으로 도구 간 순위를 정하지 않는다.")
 uncertainty=(f"기존 동적 미확정까지 포함한 {u['scenarios'][scenario]['unresolved_total']}개 집합에서 N1Trace의 B 재현율 외측범위는 {fmt(rb['lower'])}~{fmt(rb['upper'])}, 정밀도는 {fmt(pb['lower'])}~{fmt(pb['upper'])}이다. 초기 하네스 4개의 출처 불확실성을 추가한 {u['scenarios'][stress]['unresolved_total']}개 스트레스 집합에서는 재현율 범위가 {fmt(sb['lower'])}~{fmt(sb['upper'])}이다. 집합 밖 라벨·가중치·예측을 고정하고 호출별 가능한 범주를 독립적으로 허용한 보수 범위이며, 공유 반복문 제약을 모두 반영한 달성 가능한 극값이나 신뢰구간이 아니다.")
 uncertainty+=' 이 출처 스트레스는 과거 계측 자료의 불확실성에 대한 고정 민감도 정의이다. RV-012는 이번 실행 근거로 분류됐지만 과거 출처 스트레스 집합에는 남기므로 현재 감사 미확정과 구분한다.'
 if any(x['packet_id']=='RV-109' for x in c['application']['applied']):
  protocol_difference=read(O/'RV109_프로토콜민감도_차이.json')
  protocol_summary=read(O/'민감도_RV109_프로토콜제외/민감도_추가검증미확정제외/원고용_재계산요약.json')
  ps=protocol_summary['B_tools']['analyzer']
  pa=protocol_difference['protocol_strict_audit']['finite_population_ci95_envelope']
  assert protocol_difference['main_point_estimates_unchanged']
  uncertainty+=f" 페이지 내보내기의 I 프로토콜 예외를 미확정으로 되돌리면 감사 미확정은 {protocol_difference['protocol_strict_primary_unresolved']}개이고 주 성능 점추정은 같다. 이 집합을 제외한 B 재현율·정밀도는 {fmt(ps['recall']['estimate'])}·{fmt(ps['precision']['estimate'])}, A 층 가중 정밀도는 {fmt(protocol_summary['A_weighted']['main']['estimate'])}(기본 잔여 제외 {fmt(strict['A_weighted']['main']['estimate'])})이며 감사 불일치율 95% 구간의 포락은 {percent(pa[0])}~{percent(pa[1])}이다. 미확정 제외는 비무작위 민감도 분석이며 편향을 제거한 추정으로 보지 않는다."
 transitions=r.get('change_transitions',{})
 trans='; '.join(f'{key} {value}개' for key,value in transitions.items())
 c3=(f"기존 다른 제외 근거를 유지하는 조건에서 C3 영향 156개를 선별했다. 합의 검증과 겹치는 81개 외 75개를 고정 커밋의 출처·강제 상한으로 검토했다. 그 출처 판단은 제외 38·포함 30·미확정 7개였고, 다른 기준을 추가 확인한 14개를 포함해 원 음성 1개를 반복 쓰기, 6개를 미확정으로 변경했다. 75개는 합의 검증의 오류율 분모에 더하지 않았다. 후속 실행까지 반영한 전체 참조 라벨 변경은 {r['label_changes']}개({trans})이며 탐지 출력·추출 확률은 그대로다.")
 paragraphs={
 'Abstract':f"N+1 queries issue additional database queries for list items and can increase response time as lists grow. We propose N1Trace, which traces indirect calls in Go and filters candidates using query arguments and loop structure. In an exploratory evaluation of samples from 20 open-source Go web applications, increasing call depth from 0 to 3 raised weighted recall from {fmt(t['depth0']['recall']['estimate'])} to {fmt(bw['recall']['estimate'])}; filtering raised weighted precision from {fmt(t['analyzer_s1']['precision']['estimate'])} to {fmt(bw['precision']['estimate'])} without changing recall. Batching reduced query counts in four cases. Blinded, AI-assisted checks initially classified {c['oldresolved']} of 129 agreement labels. Unblinded followup execution resolved {added} additional units, leaving {pending} unresolved. All tools were rescored with the revised reference labels. Interpretation remains conditional on unverified labels, changes in read-modify-write interpretation, and shared development and evaluation repositories.",
 '요약':f"N+1 질의는 목록 항목마다 추가 질의를 실행하여 항목 수에 따라 응답 시간을 늘릴 수 있다. 본 논문은 Go의 간접 호출을 추적하고 질의 인자·반복 구조로 후보를 걸러 내는 N1Trace를 제안한다. 오픈소스 Go 웹 애플리케이션 20개의 표본을 탐색적으로 평가했다. 호출 깊이 0→3에서 가중 재현율은 {fmt(t['depth0']['recall']['estimate'])}→{fmt(bw['recall']['estimate'])}, 필터 전후 가중 정밀도는 {fmt(t['analyzer_s1']['precision']['estimate'])}→{fmt(bw['precision']['estimate'])}였으며 재현율은 같았다. 네 수정 사례에서 질의 수가 감소했다. AI 합의 라벨 129개의 가림 보조 검증으로 {c['oldresolved']}개를 분류했고, 이전 결과를 열람한 후속 실행에서 {added}개를 추가 분류해 {pending}개를 미확정으로 남겼다. 수정 참조 라벨로 모든 도구를 재계산했다. 결과는 남은 미검증 라벨, 읽기-수정-쓰기 해석 변경, 개발·평가 자료의 중복에 조건부이다.",
 'IV.6 / 변경 이력':'기존 실행 규칙은 진입·귀속 보완(v1.1~v1.2), 테스트·계측·읽기-수정-쓰기 및 구조 판정 정정(v1.3), 표본 확대 후 인자 변화 조건에 따른 재판정(v1.4)을 거쳤다. 마지막 개정은 기존 최종 점수 확인 전이었다. 재심 통합 지침은 일부 새 실행 근거를 본 뒤 작성했으므로 사전등록이 아니다. 초기 검증 판단을 저장한 뒤 원 라벨과 대조했고, 후속 보완에서는 이전 결과를 읽은 상태에서 계획을 먼저 기록했다. 각 단계의 원자료·해시·판정 이력을 분리해 보존했다.',
 'IV.6 / 자료 접근':'구현·테스트 작성과 실행, 원고 교정·기록 대조·통계 재계산에는 AI 에이전트를 사용했다. 재심과 후속 보완은 실제 실행·소스 근거를 이용한 작업이며 과거 세 모델의 재투표나 독립 전문가 평가가 아니다. 고정 저장소·커밋, 판정 지침, 원·수정 라벨, 실행 근거와 재계산 코드를 로컬 자료에 보존했다. 후속 자료는 이전 보완본과 별도 경로에 두었으며 최종 배포 묶음과 심사자 접근 URL은 아직 확정하지 않았다.',
 'V.1 / 미확정 영향':f"주 결과에서는 기존 동적 미확정 {r['original_dynamic_pending']}개와 재심에서 새로 미확정으로 변경한 {r['new_pending']}개를 비율 계산에서 제외했다. 후속 검증 뒤 남은 {pending}개 전체를 제외하면 B 가중 재현율·정밀도는 {fmt(strict['B_tools']['analyzer']['recall']['estimate'])}·{fmt(strict['B_tools']['analyzer']['precision']['estimate'])}이다. 초기 미확정 {c['oldpending']}개를 고정 제외한 값은 {fmt(anchored['B_tools']['analyzer']['recall']['estimate'])}·{fmt(anchored['B_tools']['analyzer']['precision']['estimate'])}로 별도 제시한다. 기존 동적 미확정까지 포함한 분류 변화의 보수 범위는 재현율 {fmt(rb['lower'])}~{fmt(rb['upper'])}, 정밀도 {fmt(pb['lower'])}~{fmt(pb['upper'])}이다. 공유 반복문 제약을 모두 반영한 극값이나 신뢰구간은 아니다.",
 }
 paragraphs['Abstract']=paragraphs['Abstract'].replace(f'Unblinded followup execution resolved {added} additional units',f'Unblinded followup resolved {added} additional units through {c["new_execution"]} new execution checks and {c["relinked"]} links to existing execution evidence')
 paragraphs['요약']=paragraphs['요약'].replace(f'이전 결과를 열람한 후속 실행에서 {added}개를 추가 분류해',f'이전 결과를 열람한 후속에서 새 실행 {c["new_execution"]}개와 기존 실행 근거 재연결 {c["relinked"]}개를 추가 분류해')
 paragraphs['Abstract']=paragraphs['Abstract'].replace(f'Unblinded followup resolved {added} additional units through {c["new_execution"]} new execution checks and {c["relinked"]} links to existing execution evidence',f'Across two unblinded followup rounds, {added} additional units were classified ({c["previous_added"]} in the first round and {c["current_added"]} in the documentation-guided round), using new execution evidence and reviewed existing evidence')
 paragraphs['요약']=paragraphs['요약'].replace(f'이전 결과를 열람한 후속에서 새 실행 {c["new_execution"]}개와 기존 실행 근거 재연결 {c["relinked"]}개를 추가 분류해',f'비가림 후속 두 차수에서 1차 {c["previous_added"]}개와 문서 근거 보완 차수 {c["current_added"]}개를 추가 분류해')
 original=read(H/'원고기준_보관/MSDIQ_20261027.json')
 paragraphs['IV.3 / 추가 합의 검증']=original[95]['text'].replace('본 연구의 합의 라벨에 대한 별도의 독립 검증은 수행하지 않았다.',methods)
 paragraphs['IV.4']=original[101]['text']+f' 검증 미확정이어도 원 근거를 반박하지 못하면 주 결과에서 원 라벨을 유지한다. 원 제외 근거가 성립하지 않고 대체 판정도 불가능하면 미확정으로 바꾼다. 잔여 {pending}개 제외와 초기 {c["oldpending"]}개 고정 제외를 구분해 민감도를 보고한다.'
 tail={
 166:('V.2 / 비교 조건·중복 영향',comparison+' 정밀도 차이에 대한 별도 검정은 수행하지 않았다. '+domain+' '+overlap),
 199:('V.4 제목','4. Additional Validation of Reference Labels'),
 200:('V.4 / 합의 검증 결과',protocol+' '+rates+' '+round_effect),
 201:('V.4 / C3 재검토 결과',c3+' 기존 음성 12개는 C1·C4 또는 지정 호출 최대 1회의 제외 근거를 확인했고, 양성 18개는 C3를 확인하되 다른 기준은 기존 근거를 유지했다. 기존 지침 참고 기록의 개발 비교 가능 25개 중 23개가 일치했다(Cohen의 κ=0.840). 원 AI 859개 판정의 Fleiss의 κ는 0.680이며 수정 라벨 정확성의 검증값은 아니다.'),
 203:('V.5 / 미탐지 해석',f"후속 수정 라벨에서 B의 미탐지는 {bw['raw_false_negatives']}개다. 기본 깊이를 넘는 경로와 캐시 라이브러리에 저장된 로더 콜백은 원 오류 분석에서 확인한 탐색 한계다. 라벨 변경 뒤에도 깊이 3과 원 탐지 출력을 유지했다. 기존 사후 깊이 4 성능값은 수정 주 결과와 섞지 않는다. Fig. 4는 원 오류 원인별 집계 대신 추가 검증 전체 결과와 미확정을 보여준다."),
 204:('V.5 / 경고 분모·오류 해석',f"A의 읽기 경고 40개에는 음성 {s['A_label_counts'].get('아님',0)}개와 반복 쓰기 {s['A_label_counts'].get('반복 쓰기',0)}개가 포함된다. 반복 쓰기 제외 정밀도는 {a['k']}/{a['n']}={fmt(a['estimate'])}, 쓰기도 오탐으로 세면 {wf['k']}/{wf['n']}={fmt(wf['estimate'])}이다(Table 2). 호출 상한, 지정 호출 한 번 실행, 채널·최신 상태 의존을 충분히 구별하지 못하면 불필요한 경고가 남는다. 필터 오제외 {s['false_exclusion']['k']}건은 기존 원인 분석의 함수형 옵션·인터페이스 경유 인자 변화 사례다."),
 205:('Fig. 4 caption',f"Fig. 4. Outcomes for all 129 selected agreement labels after blinded initial checks and unblinded followup. Counts include {pending} unresolved units. Positive census and negative sample have different inclusion probabilities."),
 207:('V.6 / 적용 범위',f"저장소 목적 표집과 개발·평가 자료의 저장소·호출 공유 때문에 결과를 이 대상의 탐색적 평가로 한정한다. 수정 B 양성은 {s['B_label_counts']['가능성 높음']}개다. 추가 확인 집단의 양성 3개가 한 반복문에 몰려 추정 구간이 넓다. 잔여 검증 미확정 {pending}개 중 {c['preserved']}개는 원 라벨을 유지했으며 검증 성공을 뜻하지 않는다. 검증하지 않은 합의 음성·반복 쓰기도 남는다. C3의 20 미만 기준은 운영상 정의이며 새 저장소·독립 전문가 평가는 후속 과제다."),
 208:('V.6 / 검증·재현 한계','과거 모델은 표시명·CLI 식별자만 남아 실행별 스냅샷을 확인하지 못했다. 새 테스트도 AI가 작성했고 최종 통합과 후속 검증은 이전 결과를 알고 수행했다. 초기 하네스 4개의 실행 당시 바이트를 확정하지 못하는 한계를 별도 스트레스 분석에 반영했다. '+uncertainty+' 소스만 보완한 사례와 실행하지 않은 분기는 새 실행 성공에 포함하지 않았다. 현재 로컬 자료만으로 심사자 접근성이 확보되었다고 보지 않는다.'),
 212:('VI / 결과와 결론',f"동일 도구의 변형 비교에서 함수 간 분석은 탐지 범위를 넓혔고 필터는 불필요한 경고를 줄였다. 후속 수정 참조 라벨에서 B의 가중 재현율은 N1Trace {fmt(bw['recall']['estimate'])}, 네 비교 도구 {fmt(min(float(v['recall']['estimate']) for k,v in t.items() if k.startswith('ext_')))}~{fmt(max(float(v['recall']['estimate']) for k,v in t.items() if k.startswith('ext_')))}였다. 네 수정 사례 모두 질의 수가 감소했고 세 사례는 항목 수와 무관하게 일정해졌다. 이 대상에서 간접 호출 N+1 후보 점검의 활용 가능성을 확인했으며 미확정 라벨·해석 변경·평가 중복을 고려해 일반적인 성능 우위로 확대하지 않는다."),
 }
 loc,value=tail[208];tail[208]=(loc,value+' '+round_limitations)
 paragraphs['IV.6 / 변경 이력']+=' 이번 차수는 공식 README·개발·설정·테스트 문서와 고정 커밋을 대조한 뒤 보완했으며, 새 실행과 기존 실행 기록의 검토를 구분했다.'
 paragraphs['IV.6 / 자료 접근']=paragraphs['IV.6 / 자료 접근'].replace('후속 자료는 이전 보완본과 별도 경로에 두었으며','이번 문서 근거 보완 자료는 앞선 두 보완본과 별도 경로에 두었으며')
 for key,value in paragraphs.items():paragraphs[key]=re.sub(r'(?<=\d)였', '이었', value)
 tail={i:(loc,re.sub(r'(?<=\d)였','이었',value)) for i,(loc,value) in tail.items()}
 return dict(paragraphs=paragraphs,tail=tail,methods=methods,protocol=protocol,rates=rates,metrics=metrics,
             comparison=comparison,overlap=overlap,domain=domain,uncertainty=uncertainty,c3=c3,round_limitations=round_limitations)

def figures(c):
 out=D/'그림';out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,'-B',str(H/'render_revised_fig2.py'),'--statistics',str(O/'통계/S7_B_표집반영_지표.csv'),'--out',str(out)],check=True)
 source=(H/'render_validation_figure.py').read_text(encoding='utf-8-sig')
 assert source.count("HERE/'최종통합/")==3
 source=source.replace("HERE/'최종통합/","HERE/'문서보완검증_20261210/통합/")
 exec(compile(source,str(H/'render_validation_figure.py'),'exec'),{'__name__':'followup_figure','__file__':str(H/'render_validation_figure.py')})
 plotted=read(out/'figure_data.json')['plotted']
 for row in plotted:
  expected=c['s']['B_tools'][row['tool']][row['metric']]['estimate']
  assert row['estimate']==(float(expected) if expected not in ('',None) else None)

def manuscript(c,p):
 dump(O/'원고_해석문단.json',dict(paragraphs=[dict(index=i,location=loc,text=value,comments='후속 승인 근거·최신 통계 반영') for i,(loc,value) in p['tail'].items()]))
 class FollowupRevision(Revision):
  def paragraph(self,prefix,value,location,comments):
   return super().paragraph(prefix,p['paragraphs'].get(location,value),location,comments)
  def image(self,member,path,location,comments):
   if member=='BinData/image4.png':comments=f"선정 129개와 잔여 미확정 {c['pending']}개를 모두 표시"
   return super().image(member,path,location,comments)
 source=(H/'build_revised_manuscript.py').read_text(encoding='utf-8-sig')
 assert source.count("O=HERE/'최종통합'")==1
 source=source.replace("O=HERE/'최종통합'","O=HERE/'문서보완검증_20261210/통합'").replace('MSDIQ_20261210_재심보완',STEM)
 namespace={'__name__':'followup_manuscript','__file__':str(H/'build_revised_manuscript.py')}
 exec(compile(source,str(H/'build_revised_manuscript.py'),'exec'),namespace)
 namespace['Revision']=FollowupRevision
 namespace['main']()

def responses(c,p):
 source=(H/'build_revision_responses.py').read_text(encoding='utf-8-sig')
 items_node=next(n.value for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='items' for t in n.targets))
 metadata={ast.literal_eval(k):(ast.literal_eval(v.elts[0]),ast.literal_eval(v.elts[2]),ast.literal_eval(v.elts[3])) for k,v in zip(items_node.keys,items_node.values)}
 s=c['s'];t=s['B_tools'];a=p['methods'];rates=p['rates'];metrics=p['metrics']
 counts=p['protocol']+'\n\n'+p['round_limitations']
 answers={
 'R1-01a':a+'\n\n'+counts+'\n\n'+rates,
 'R1-01b':p['overlap']+' 초록·IV.2·V.6·결론의 해석을 탐색적 평가로 한정했습니다.',
 'R1-01c':'지원 API·간접 호출 범위, 의존 라이브러리 조정, 동일 시간·메모리 상한과 실패 저장소 처리 규칙을 유지했습니다. '+p['domain']+' 동일 N1Trace의 깊이·필터 변형을 별도 설계 근거로 제시했습니다.',
 'R3-01a':'코드에 닫힌 고정 목록과 가변 목록의 강제 상한을 구분했습니다. 가변 목록은 정상 운영 경로에서 20 미만의 상한이 입증될 때 제외하며, 상한 20과 단순 기본 설정값은 제외하지 않습니다. N=20 실행 입력은 상한 증거가 아닙니다. return/break에 따른 지정 호출 최대 1회도 목록 크기와 구분합니다. 기존 규칙을 통일한 운영 기준이며 보편적 성능 임계값은 아닙니다. 도구 구현은 평가 당시 버전을 유지했습니다.',
 'R3-01b':p['c3']+' 기존 음성 12개는 C1·C4·지정 호출 최대 1회로 근거를 정정했고 양성 18개는 C3를 확인하되 다른 기준의 기존 근거를 유지했습니다.',
 'R3-01c':metrics+' 초기 보완과 후속 실행을 분리한 원장·민감도 결과를 보존했습니다. 적용 순서에 조건부인 변화이며 C3 또는 후속 검증의 순수 인과 효과로 해석하지 않았습니다.',
 'R3-02a1':a+'\n\n'+counts,
 'R3-02a2':metrics+' '+p['uncertainty'],
 'R3-02b':'현재 결과를 탐색적 평가로 한정하는 경로를 반영했습니다. 개발·평가 저장소와 일부 호출의 중복, 중간 점수 확인 뒤 참조 라벨 절차·규칙을 수정한 이력을 유지했습니다. 재심 통합 지침도 일부 새 근거를 본 뒤 작성했고 이번 후속은 이전 결과를 읽은 비가림 절차입니다. 새 저장소의 독립 평가를 수행했거나 개발 독립성을 회복했다고 표현하지 않습니다. 새 저장소에서 도구와 규칙을 고정한 독립 평가는 후속 과제입니다.',
 'R3-02c':'고정 저장소 URL·커밋, 구현·판정 지침, 원·수정 라벨, 변경 이력, 원시 근거와 하네스·삽입 위치, 재계산 코드·해시를 로컬 경로에 보존했습니다. 후속 자료는 기존 자료와 분리했습니다. 일부 초기 하네스의 실행 당시 바이트를 확인하지 못한 한계를 남겼으며, 실행환경 안내는 완전한 단일 명령 재실행을 보장하지 않습니다. 외부 업로드·심사자 접근 확인은 아직 수행하지 않았으므로 이 항목은 대기 상태입니다.\n자료 접근 위치: [실제 공개/익명 심사용 URL 확정 후 입력]\n접근 확인: [로그아웃 또는 심사자 권한으로 확인 후 기록]',
 'R5-01a':a+'\n\n'+counts,
 'R5-01b':rates+' 원 지침과 후속 규약의 해석 차이를 제거한 순수 AI 오류율은 확정하지 못했습니다. 공통 기준 대비 일치·불일치·미확정 및 성능 영향을 보고하고, 규칙을 고정한 독립 전문가 확인의 필요성을 남겼습니다.',
 'R5-01c':metrics,
 'R5-01d':p['comparison']+f" 동일 도구의 깊이 0→3 가중 재현율은 {fmt(t['depth0']['recall']['estimate'])}→{fmt(t['analyzer']['recall']['estimate'])}, 필터 전후 정밀도는 {fmt(t['analyzer_s1']['precision']['estimate'])}→{fmt(t['analyzer']['precision']['estimate'])}이며 재현율은 같습니다. 비교 도구 간 결과와 자체 변형의 근거를 구분했습니다."
 }
 def courteous(value):
  endings={'아니다':'아닙니다','않는다':'않습니다','없다':'없습니다','있다':'있습니다','했다':'했습니다',
           '한다':'합니다','된다':'됩니다','이다':'입니다','같다':'같습니다','컸다':'컸습니다',
           '높다':'높습니다','낮다':'낮습니다','그대로다':'그대로입니다','남겼다':'남겼습니다',
           '바꾼다':'바꿉니다','않았다':'않았습니다','이었다':'이었습니다','개다':'개입니다'}
  for old,new in endings.items():value=re.sub(re.escape(old)+r'(?=[.!?](?:\s|$))',new,value)
  return value
 answers={key:courteous(value) for key,value in answers.items()}
 assert not any(re.search(r'(?<!니)다[.!?](?=\s|$)',value) for value in answers.values()),'Response courtesy conversion incomplete.'
 metadata={key:(title,loc,'답변·근거 작성 완료' if status=='보완자료 준비' else status) for key,(title,loc,status) in metadata.items()}
 assert set(answers)==set(metadata) and len(answers)==14
 target=D/'답변서';target.mkdir(exist_ok=True)
 source_root=H.parent.parent/'심사의견_20261210'
 page=['<!doctype html><meta charset="utf-8"><title>문서 근거 보완 답변서 검토본</title><style>body{max-width:1050px;margin:32px auto;padding:20px;font:16px/1.75 system-ui}section{border-top:1px solid #bbb;margin-top:30px}blockquote{background:#f4f5f7;padding:15px;white-space:pre-wrap}h2{font-size:22px}.status{color:#925212}</style><h1>문서 근거 보완 답변서 검토본</h1><p>공개 URL과 한글 쪽 배치·PDF 검수 전이므로 제출 확정본은 아닙니다.</p>']
 rows=[];quote_hashes={}
 for reviewer in [1,3,5]:
  old=(source_root/f'심사위원{reviewer}_답변서_진행본.txt').read_text(encoding='utf-8')
  quotes={m[1]:m[2] for m in re.finditer(r'\[(R\d-[^\]]+)\][^\n]*\n심사의견 원문: (.*?)\n현재 답변:',old,re.S)}
  ids=[k for k in metadata if k.startswith(f'R{reviewer}-')];assert set(ids)<=quotes.keys()
  body=f'심사위원 {reviewer} 답변서 — 문서 근거 보완 검토본\n작성일: 2026-12-10\n\n각 요청의 수행 내용과 남은 한계를 답변드립니다. 최초 제출본과 달라진 문단은 파란색이며 동일 내용의 클린본을 함께 준비했습니다. 쪽수는 한글 최종 출력 후 기입하며 현재는 장·절·표·그림으로 특정합니다.\n'
  filename=f'심사위원{reviewer}_답변서_문서보완.txt'
  for key in ids:
   title,loc,status=metadata[key];answer=answers[key]
   body+=f'\n[{key}] {title}\n심사의견:\n{quotes[key]}\n\n답변:\n{answer}\n\n수정 위치: {loc}\n내부 처리 상태: {status}\n'
   page.append(f'<section id="{key}"><h2>{key} · {html.escape(title)}</h2><blockquote>{html.escape(quotes[key])}</blockquote><p>{html.escape(answer).replace(chr(10),"<br>")}</p><p>수정 위치: {html.escape(loc)}</p><p class="status">내부 상태: {status}</p></section>')
   rows.append(dict(comment_id=key,title=title,status=status,location=loc,response_file=filename))
   quote_hashes[key]=hashlib.sha256(quotes[key].encode()).hexdigest()
  (target/filename).write_text(body,encoding='utf-8')
 (target/'답변서_통합검토.html').write_text('\n'.join(page),encoding='utf-8')
 with (D/'심사의견_대응현황.csv').open('w',encoding='utf-8-sig',newline='') as stream:
  w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 dump(O/'답변서_검증.json',dict(comment_items=14,response_items=14,original_comment_sha256=quote_hashes,
  original_comments_included=True,local_evidence_ready=12,qualified_partial=1,publication_pending=1,
  submission_ready=False,source_truth_sha256=s['truth_sha256']))

def verify(c,old_hashes):
 clean=D/f'원고/{STEM}_클린본.hwpx';marked=D/f'원고/{STEM}_수정표시본.hwpx'
 def inspect(path):
  with ZipFile(path) as z:
   assert z.testzip() is None
   sections=[ET.fromstring(z.read(n)) for n in sorted(z.namelist()) if re.fullmatch(r'Contents/section\d+\.xml',n)]
   for n in z.namelist():
    if n.endswith('.xml'):ET.fromstring(z.read(n))
   body='\n'.join(text(p) for r in sections for p in r.iter(f'{{{HP}}}p'))
   counts={tag:sum(len(r.findall(f'.//{{{HP}}}{tag}')) for r in sections) for tag in ('tbl','pic','p')}
   for member,filename in [('image2.png','Fig2_재심_재계산.png'),('image4.png','Fig4_validation_outcomes.png')]:
    assert z.read('BinData/'+member)==(D/'그림'/filename).read_bytes()
   return body,counts
 body,counts=inspect(clean);markedbody,markedcounts=inspect(marked)
 assert body==markedbody and counts==markedcounts
 assert body==(D/f'원고/{STEM}_본문.txt').read_text(encoding='utf-8')
 baseline=read(H/'최종통합/문서/원고/MSDIQ_20261210_재심보완_수정기록.json')
 current=read(D/f'원고/{STEM}_수정기록.json')
 assert {e['location'] for e in baseline['text_changes']}=={e['location'] for e in current['text_changes']}
 assert baseline['source_sha256']==current['source_sha256']
 with ZipFile(clean) as package:
  section=ET.fromstring(package.read('Contents/section1.xml'))
  tables=section.findall('.//hp:tbl',NS)
  def cell(table,row,col):return text(tables[table].findall('hp:tr',NS)[row].findall('hp:tc',NS)[col].find('.//hp:p',NS))
  s=c['s'];tools=['analyzer','analyzer_s1','depth0','ext_goperf','ext_n1detect','ext_goone','ext_qcontroller']
  for row,tool in enumerate(tools,1):
   value=s['B_tools'][tool]
   assert cell(5,row,1)==fmt(value['recall']['estimate'])+f" ({value['raw_true_positives']})"
   assert cell(5,row,2)==fmt(value['precision']['estimate'])+f" ({value['raw_read_detections']})"
   if tool.startswith('ext_'):assert cell(5,row,3)==fmt(value['recall_difference']['estimate'])
  assert cell(4,2,1)==cint(s['B_tools']['analyzer']['recall'])
  assert cell(4,4,1)==cint(s['false_exclusion'])
  assert cell(4,1,1)==cint(s['A_unweighted'])+'\n\n'+fmt(s['A_write_as_FP']['estimate'])+f" ({s['A_write_as_FP']['k']}/{s['A_write_as_FP']['n']})"
  assert cell(4,3,1)==cint(s['A_weighted']['main'])+'\n\n'+fmt(s['A_weighted']['write_negative']['estimate'])
 with ZipFile(Path(current['source'])) as original:
  roots=[ET.fromstring(original.read(n)) for n in original.namelist() if re.fullmatch(r'Contents/section\d+\.xml',n)]
  assert all(counts[tag]==sum(len(r.findall(f'.//{{{HP}}}{tag}')) for r in roots) for tag in ('tbl','pic','p'))
 for path,digest in old_hashes.items():assert sha(Path(path))==digest
 for needle in ['85개는 범주가 같았고','15개는 공통 해석','추가 검증 미확정 29개를 모두 제외하면','미확정 29개를 모두 표시']:
  assert needle not in body
 report=dict(time=datetime.now(timezone.utc).isoformat(),baseline_source_sha256=current['source_sha256'],
  text_changes=len(current['text_changes']),old_revision_locations_preserved=True,counts=counts,
  clean_marked_text_identical=True,zip_xml_valid=True,embedded_figures_match=True,
  tables_2_3_match_latest_summary=True,baseline_table_picture_paragraph_counts_preserved=True,
  reference_truth_sha256=c['s']['truth_sha256'],initial_classified=c['oldresolved'],
  initial_unresolved=c['oldpending'],followup_added=c['added'],remaining_unresolved=c['pending'],
  previous_round_accepted=c['previous_added'],current_round_accepted=c['current_added'],current_round_packets=c['current_ids'],
  current_round_execution_units=c['current_execution'],current_round_reused_units=c['current_relinked'],
  current_round_units_outside_main_A_B=True,current_round_reference_label_changes=0,
  main_A_B_points_and_intervals_unchanged_from_prior_round=True,
  current_round_effect='Agreement-label audit coverage expanded; this is not additional B performance improvement.',
  source_only_in_primary_success=False,followup_blinded=False,original_files_unchanged=True,
  render_verified=False,preview_image_regenerated=False,publication_url_pending=True,
  new_final_zip_created=False,files=[dict(path=str(path.relative_to(O)),sha256=sha(path),bytes=path.stat().st_size) for path in sorted(D.rglob('*')) if path.is_file()])
 dump(O/'문서보완_정합성검증.json',report)
 print(json.dumps({k:report[k] for k in ['text_changes','counts','followup_added','remaining_unresolved','render_verified']},ensure_ascii=False))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');parser.add_argument('--generate-approved',action='store_true',help='Explicit final generation after root signal and cumulative quality/statistics gates.');parser.add_argument('--refresh-generated-draft',action='store_true',help='Refresh only this generated document draft, preserving its prior hash inventory.');args=parser.parse_args()
 if args.prepare:
  for name in ['build_revised_manuscript.py','build_revision_responses.py','render_validation_figure.py','render_revised_fig2.py']:
   ast.parse((H/name).read_text(encoding='utf-8-sig'))
  print('Preparation checked. No statistics read, no document output generated.');return
 if not args.generate_approved:parser.error('Use --prepare; final generation requires root signal and --generate-approved.')
 c=context();p=content(c)
 if (D/f'원고/{STEM}_클린본.hwpx').exists():
  if not args.refresh_generated_draft:raise RuntimeError('Followup manuscript already exists; use explicit --refresh-generated-draft only for draft corrections.')
  histories=O/'문서생성_이력';histories.mkdir(exist_ok=True)
  next_index=len(list(histories.glob('*.json')))+1
  previous_check=read(O/'문서보완_정합성검증.json') if (O/'문서보완_정합성검증.json').exists() else {'status':'incomplete_draft_before_final_verification'}
  dump(histories/f'{next_index:03d}_이전산출물해시.json',dict(time=datetime.now(timezone.utc).isoformat(),files=[dict(path=str(path.relative_to(O)),sha256=sha(path)) for path in sorted(D.rglob('*')) if path.is_file()],previous_check=previous_check))
 old_hashes={str(path):sha(path) for root in [H/'최종통합',H/'후속검증_20261210/통합'] for path in root.rglob('*') if path.is_file()}
 D.mkdir(parents=True,exist_ok=True)
 figures(c);manuscript(c,p);responses(c,p);verify(c,old_hashes)

if __name__=='__main__':main()
