"""Publish reviewable local copies and truthful dashboard status, not external publication."""
from prepare import *
from zipfile import ZipFile
from lxml import etree as E
from hwpx_revision_package import NS,text
O=HERE/'최종통합';DOC=O/'문서';delivery=B/'재심보완_20261210'

checks=json.loads((O/'원고_생성검증.json').read_text(encoding='utf-8'))
summary=json.loads((O/'원고용_재계산요약.json').read_text(encoding='utf-8'))
statscheck=json.loads((O/'통계_별도단순합검사/독립단순합_단계비교.json').read_text(encoding='utf-8'))
response=json.loads((O/'답변서_검증.json').read_text(encoding='utf-8'))
source=json.loads((HERE/'원고기준_보관/MSDIQ_20261027.json').read_text(encoding='utf-8'))
clean=DOC/'원고/MSDIQ_20261210_재심보완_클린본.hwpx';marked=DOC/'원고/MSDIQ_20261210_재심보완_수정표시본.hwpx'
contents=[]
for p in [clean,marked]:
 with ZipFile(p) as z:
  assert z.testzip() is None
  roots=[E.fromstring(z.read(n)) for n in sorted(z.namelist()) if re.fullmatch(r'Contents/section\d+\.xml',n)]
  contents.append('\n'.join(text(p) for root in roots for p in root.iter('{http://www.hancom.co.kr/hwpml/2011/paragraph}p')))
  for root in roots:
   for table in root.findall('.//hp:tbl',NS)[2:]:
    # Header templates can contain Korean; manuscript data tables are English.
    if any('Metric' in text(p) or 'Detector' in text(p) for p in table.findall('.//hp:p',NS)):
     assert not re.search('[가-힣]',''.join(text(p) for p in table.findall('.//hp:p',NS)))
assert contents[0]==contents[1]
body=contents[0]
for bad in ['0.696로','0.656는','0.827는','0.696는','0.603였다','0.217였다','누락를','정답 결정 방법']:
 assert bad not in body,bad
assert 'Cohen의 κ=0.840' in body and 'Fleiss의 κ는 0.680' in body
assert '0.365 [−0.018, 0.748]' in body or '0.365 [-0.018, 0.748]' in body
assert response['comment_items']==response['response_items']==14
assert sha(SUP/'data/final_truth.csv')=='cfd9a31fc9b1301029baad9dafc651bfcf9493f1395915650df33b1a638d5bab'
assert sha(PROJECT/'MSDIQ_20261027.hwp')=='c9bbb253a02d0887306825c563737d7647866012722c706366261cb5821c71c9'
proof=dict(time=stamp(),clean_marked_text_equal=True,zip_xml_valid=True,
 known_typographic_regressions_resolved=True,agreement_results_cross_reference_restored=True,
 original_manuscript_unchanged=True,original_truth_unchanged=True,
 numerical_independent_sum_report='통계_별도단순합검사/독립단순합_단계비교.json',
 strict_scenario_values_verified=True,comments_covered=14,table_language='English',
 rendered_figures_inspected=['Fig. 2','Fig. 4'],manuscript_page_render_verified=False,
 manuscript_page_count=None,manuscript_pdf_generated=False,publication_url_verified=False,
 template_header_preserved=True,preview_thumbnail_regenerated=False,
 source_body_characters=len(''.join(r['text'] for r in source)),revised_body_characters=len(body),
 manuscript_sha256={'clean':sha(clean),'marked':sha(marked)})
dump(O/'최종_로컬검수.json',proof)
(DOC/'최종검수_확인사항.txt').write_text('재심 보완 로컬 검수 — 2026-12-10\n\n'
 '완료: 새 라벨 통합, 주·미확정 제외·단계별 통계 계산, 별도 단순합 검사, 미확정 외측범위, 14개 요구별 답변, 클린본·파란색 표시본, 그림 2·4 갱신.\n'
 '원 HWP·원 라벨·표집/예측 열은 보존했다. 검수 후 수치와 조사 오류를 확인하고 기존 일치도 결과 참조를 복원했다.\n\n'
 '제출 전 남은 항목\n'
 '1. 한글에서 두 HWPX를 열어 쪽수·표/그림·번호·줄바꿈·색상을 확인하고 새 PDF를 생성한다. 이번에는 한글 렌더링을 실행하지 못했다. 그림 PDF는 논문 전체 PDF가 아니다.\n'
 '2. 재현자료의 실제 공개 또는 익명 심사용 URL을 정하고 접근을 확인한 뒤 IV.6과 심사위원3 답변서에 기입한다. 현재는 로컬 묶음이며 외부 공개하지 않았다.\n'
 '3. 순수 AI 오류율은 기준 해석 차이와 미확정 때문에 확정하지 못했다. 공통 기준 불일치율과 조건부 성능 범위로 답변했다는 점을 최종 판단한다.\n'
 '4. 기존 KSCI 심사 양식의 머리말은 보존했다. 2019 권호/예시 DOI를 확정 논문 서지정보로 사용하지 않는다.\n\n'
 'HWPX 미리보기 썸네일은 이전 양식의 이미지가 남을 수 있으므로 실제 문서를 열어 확인한다. 새 PDF·10쪽 여부·외부 접근성을 확인했다고 표시하지 않았다.\n',encoding='utf-8')
(DOC/'재현자료_재계산_사용안내.txt').write_text('재현자료 로컬 묶음의 사용 — 2026-12-10\n\n'
 '이 묶음은 아직 공개되지 않았다. 원 제출 자료는 original_submission/, 수정 라벨·통계·문서는 revised/, 새 근거의 H 상대 경로는 revision/에 보존한다. prior_candidate/는 이전 시점의 역사 자료다.\n\n'
 '통계 재계산: Python 3와 numpy가 필요하다. 묶음을 푼 루트에서 다음 명령을 실행한다.\n'
 'python revision/recompute_revision.py --data revised/data --out recalculated --revised-data\n'
 'python revision/summarize_revised_statistics.py --data revised/data --statistics recalculated --out recalculated/summary.json\n'
 'python revision/build_revision_uncertainty.py --root revised --design revision/검증표집_고정.json --status revision/원자료사본/eval/compare/out/status.tsv --out recalculated/uncertainty.json\n\n'
 '고정 커밋·도구: prior_candidate/와 revision/원자료사본/의 repos.lock, 도구 잠금 파일, 구현과 지침을 확인한다. manifest.json은 파일별 SHA-256이다.\n'
 '앱 실행: revision/공개준비/실행환경_재현안내.txt, 추가_실행지원파일_목록.json의 하네스 삽입 지도와 각 RV 명령/로그를 사용한다. 절대 로컬 경로는 새 환경에 맞게 치환해야 한다. 전체 앱을 한 명령으로 재실행할 수 있다는 보증은 아니다.\n'
 '일부 초기 실행(RV-007/008/009/012)의 당시 하네스 정확한 바이트가 확정되지 않는 한계, 미확정·제어 보류, 고정 표본의 원 라벨 유지 항목은 별도 원장과 스트레스 분석에 남겼다. 제어 보류 경로의 우회 재실행 지침은 포함하지 않는다.\n'
 '새 AI 투표 결과를 기존 모델 결과로 바꾸지 않았다. 검증하지 않은 라벨이 남아 있으므로 revised/data를 완전한 정답으로 취급하지 않는다.\n',encoding='utf-8')

# User-facing copies are outside dashboard/ so the existing live index sees them.
for name,folder in [('원고','01_원고'),('답변서','02_답변서')]:
 out=delivery/folder;out.mkdir(parents=True,exist_ok=True)
 for p in (DOC/name).iterdir():
  if p.is_file():shutil.copy2(p,out/p.name)
out=delivery/'03_검토기록';out.mkdir(exist_ok=True)
for p in list(DOC.glob('*.txt'))+list(DOC.glob('*.csv'))+[O/'최종_로컬검수.json',O/'최종통합_검증.json',O/'최종판정대장.csv',O/'원고용_재계산요약.json',O/'불확실성_조건부외측범위.json',O/'통계_별도단순합검사/독립단순합_단계비교.txt']:
 shutil.copy2(p,out/p.name)
(delivery/'읽어주세요.txt').write_text('재심 보완 검토본 — 2026-12-10\n\n01_원고: 최신 클린 HWPX, 파란색 수정표시 HWPX, 제출본 대비 수정전후 HTML.\n02_답변서: 심사위원 1·3·5의 14개 요구별 답변 및 통합 HTML.\n03_검토기록: 라벨 원장·계산 요약·문장 검수·제출 전 확인사항.\n04_재현자료: 로컬 검토용 ZIP. 외부 공개 전이다.\n\n핵심 변경: 합의 129개·별도 C3 75개 검토, 라벨23개 변경. 원 자료와 도구/표집은 유지. B 가중 재현율0.603·정밀도0.696. 추가 검증 미확정29개 전체 제외 시 goperf 대비 차이의95%구간은0을 포함한다.\n\n아직 제출 확정본이 아니다. 한글의 실제 쪽 배치·새 PDF와 재현자료 접근 URL은 남아 있다. 과거 PDF를 이 원고의 PDF로 사용하지 않는다.\n',encoding='utf-8')
guide=B/'읽어주세요.txt';old=guide.read_text(encoding='utf-8-sig')
archive=B/'이전계획_v1/읽어주세요_최종통합전_20261210.txt'
if not archive.exists():archive.write_text(old,encoding='utf-8')
guide.write_text('최신 검토 파일: 재심보완_20261210/읽어주세요.txt\n실시간 대시보드: http://127.0.0.1:8765/\n\n원고작업/의 진행본과 기존 재현자료_제공후보_20261210.zip은 이전 시점 자료다. 최신 원고·답변서·검토기록은 재심보완_20261210/에 있다.\n외부 공개와 최종 PDF 생성은 아직 하지 않았다.\n',encoding='utf-8')
(R/'19_최종통합_결과와_남은확인.txt').write_text((delivery/'읽어주세요.txt').read_text(encoding='utf-8')+'\n세부 원장: ../재심보완_20261210/03_검토기록/최종판정대장.csv\n검증과 해석: ../재심보완_20261210/03_검토기록/최종검수_확인사항.txt\n',encoding='utf-8')

progress=json.loads((R/'실무진행현황.json').read_text(encoding='utf-8'))
progress.update(updated_at=stamp(),current_task='T11',headline='라벨 통합·재계산·원고·14개 답변 준비 완료',
 summary='129개 합의 검증과 75개 C3 검토를 통합해 라벨23개를 변경했습니다. 새 원고·답변서의 로컬 검수를 마쳤으며 공개 URL과 한글 최종 출력은 남아 있습니다.',
 completed='라벨 통합 / 모든 도구 재계산 / 미확정 영향 / 클린·표시 원고 / 14개 답변',
 next='재현자료 로컬 묶음 검증 → 실제 공개 위치·접근 확인 및 한글 PDF 검수',
 pending='공개 URL / PDF 쪽 배치 / 순수 AI 오류율의 해석 한계',new_labels_finalized=204,
 official_requirements_complete=0,local_response_evidence_ready=12,qualified_partial=1,publication_pending=1)
for k in ['T01','T02','T03','T04','T05','T06','T07','T08']:
 progress['tasks'][k]['status']='완료'
progress['tasks']['T02']['detail']='공통 C3 기준 기록 및 적용 완료. 고정 목록·강제 상한·호출 최대1회 구분, 미확정은 보존.'
progress['tasks']['T03']['detail']='합의129개, 조건부 C3영향156개(겹침81+별도75) 검토. 총 검토합집합204개; 오류율 분모는129개.'
progress['tasks']['T04']['detail']='가림 패킷·검증 절차·재시도/제어 보류 기록 완료. 실패를 음성으로 처리하지 않음.'
progress['tasks']['T06']['detail']='204개 원장 확정; 라벨23개 변경. primary29개 미확정 중28개 원라벨 유지, 보완C3와합쳐7개 새 미확정.'
progress['tasks']['T07']['detail']='주·미확정제외·단계비교 재계산 및 독립 단순합 통과. 미확정 외측범위3종 완료.'
progress['tasks']['T08']['detail']='지원API·실패처리 설명 및 수정 라벨의 성공저장소 영역 재계산 완료.'
progress['tasks']['T09']={'status':'로컬 검수 완료','detail':'HWPX 클린/파란색 표시본 및 전후 비교 생성·문장검수 완료. 한글 쪽배치·최종PDF 미검수.'}
progress['tasks']['T10']={'status':'묶음 최종 검증 중','detail':'로컬 재현자료 준비. 공개URL·심사자접근 확인은 아직 미완료.'}
progress['tasks']['T11']={'status':'답변 검토본 완료','detail':'14/14 요구에 답변 작성. 순수AI오류율 해석은 부분보완, 공개접근 항목은 대기.'}
progress['facts']=[{'label':'합의 검증 기록','value':'129 / 129'},{'label':'C3 출처 검토','value':'75 / 75'},{'label':'통합 원장','value':'204 / 204'},{'label':'참조 라벨 변경','value':'23개'},{'label':'답변 작성','value':'14 / 14'}]
progress['progress_ratios'].update(integration={'completed':204,'total':204,'percent':100.0},responses={'completed':14,'total':14,'percent':100.0})
progress['stage_position'].update(current='T11',index=11,note='11개 실무 단계 중 문서·제출검수 단계. 단계 위치는 전체 완료율이 아님; 공개URL·실제PDF검수 남음.')
dump(R/'실무진행현황.json',progress)
log('최신 원고·답변서 로컬 정리 및 검수',proof)
print(json.dumps(dict(delivery=str(delivery),text_changes=checks['changes'],responses=14,render_verified=False,published=False),ensure_ascii=False))
