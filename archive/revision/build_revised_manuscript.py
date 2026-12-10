"""Write the revision from checked data, with explicit unresolved limitations."""
from prepare import *
from hwpx_revision_package import Revision,text
from collections import Counter

O=HERE/'최종통합';DOC=O/'문서'
def f(x):return 'n/a' if x in ('',None) else f'{float(x):.3f}'
def pct(x):return f'{100*float(x):.1f}%'
def ci(r):return f"{f(r['estimate'])} [{f(r['ci95_low'])}, {f(r['ci95_high'])}]"

def main():
 s=json.loads((O/'원고용_재계산요약.json').read_text(encoding='utf-8'))
 strict=json.loads((O/'민감도_추가검증미확정제외/원고용_재계산요약.json').read_text(encoding='utf-8'))
 u=json.loads((O/'불확실성_조건부외측범위.json').read_text(encoding='utf-8'))
 report=json.loads((O/'최종통합_검증.json').read_text(encoding='utf-8'))
 rows=readcsv(O/'data/final_truth.csv');ledger=readcsv(O/'최종판정대장.csv')
 original=json.loads((HERE/'원고기준_보관/MSDIQ_20261027.json').read_text(encoding='utf-8'))
 rev=Revision(HERE/'원고기준_보관/MSDIQ_20261106_그림영문화.hwpx')
 def edit(index,value,location,comments):rev.paragraph(original[index]['text'][:35],value,location,comments)
 t=s['B_tools'];a=s['A_unweighted'];aw=s['A_weighted']['main'];wf=s['A_write_as_FP'];bw=t['analyzer']
 pos=s['B_label_counts']['가능성 높음'];TP=bw['raw_true_positives']
 rr=f(bw['recall']['estimate']);pp=f(bw['precision']['estimate']);d0=f(t['depth0']['recall']['estimate']);s1=f(t['analyzer_s1']['precision']['estimate'])
 raw_counts=s['A_label_counts'];awrite=s['A_weighted']['write_negative']['estimate']
 newunknown=report['new_pending'];change_count=report['label_changes']
 audit=u['audit_disagreement'];point=audit['weighted_sample_point_envelope'];interval=audit['finite_population_ci95_envelope']
 uncertain=u['scenarios']['including_original_dynamic_unresolved']
 def bounds(metric,tool='analyzer'):return next(r for r in uncertain['B'] if r['metric']==metric and r['tool']==tool and not r['comparator'])
 rb,pb=bounds('recall'),bounds('precision')
 edits=[]
 edit(2,f'N+1 queries issue additional database queries for list items and can increase response time as lists grow. We propose N1Trace, which traces indirect calls in Go and filters candidates using query arguments and loop structure. We conducted an exploratory evaluation of samples from 20 open-source Go web applications. Increasing call depth from 0 to 3 raised weighted recall from {d0} to {rr}; filtering raised weighted precision from {s1} to {pp} without changing recall. Batching reduced query counts in four cases. We additionally examined 129 AI-agreement labels using blinded, AI-assisted execution and source checks. Of these, 85 retained their categories, 15 were reclassified as repeated writes under a common interpretation, and 29 remained unresolved. All tools were rescored with revised reference labels. The results remain conditional on unverified labels and shared development and evaluation repositories.','Abstract','R1-01a;R3-02b;R5-01c')
 edit(5,f'N+1 질의는 목록 항목마다 추가 질의를 실행하여 항목 수에 따라 응답 시간을 늘릴 수 있다. 본 논문은 Go의 간접 호출 경로를 추적하고 질의 인자와 반복 구조로 후보를 걸러 내는 N1Trace를 제안한다. 오픈소스 Go 웹 애플리케이션 20개의 표본을 탐색적으로 평가했다. 호출 깊이를 0에서 3으로 늘리자 가중 재현율이 {d0}에서 {rr}로 증가했고, 필터는 재현율을 유지하면서 가중 정밀도를 {s1}에서 {pp}으로 높였다. 네 사례의 수정으로 질의 수가 감소했다. AI 합의 라벨 129개에는 기존 판정을 가린 AI 보조 실행·출처 검토를 추가했다. 85개는 범주가 같았고, 15개는 공통 해석에 따라 반복 쓰기로 재분류했으며, 29개는 미확정이었다. 수정 참조 라벨로 모든 도구를 재계산했다. 결과는 남아 있는 미검증 라벨과 개발·평가 저장소의 중복에 조건부이다.','요약','R1-01a;R3-02b;R5-01c')
 edit(22,'평가 단위는 반복문 안의 호출 지점이며 Table 1의 C1~C4를 모두 만족하면 읽기 N+1로 판정한다. C2는 질의 인자가 반복 변수에 의존하는지 검사한다. C3은 DB·요청·외부 데이터에 따라 늘어나는 목록을 포함한다. 코드에 닫힌 고정 목록은 제외하고, 가변 목록은 정상 운영 경로에서 강제되는 상한이 20 미만일 때만 제외한다. 실행 입력 N=20은 상한의 증거가 아니며, 상한 20은 제외하지 않는다. 이 수치는 보편적인 성능 경계가 아니라 기존 실행 규칙을 통일한 운영 기준이다. 실제 목록 생성 경로를 확인하지 못하면 미확정으로 남긴다. 반복 대상의 상한과 return·break로 지정 호출이 한 번만 실행되는 구조는 구분한다. C4는 채널·큐 순회, 페이지 반복, 앞 반복 결과나 처리 후 최신 상태에 의존하는 조회를 제외한다. 정적 도구는 판별하지 못한 후보를 유지한다.','II.1','R3-01a')
 rev.cell(2,3,2,'Closed lists; enforced bounds < 20','Table 1 / C3','R3-01a')
 rev.cell(2,4,1,'Does the loop lack known barriers to batch reads?','Table 1 / C4','정의와 그림·본문의 의미 일치')
 edit(92,original[92]['text'].replace('개발·평가는 저장소를 공유한다.','개발·평가에 같은 저장소와 일부 호출 지점이 포함되므로 본 평가는 탐색적 평가로 한정한다.'),'IV.2','R1-01b;R3-02b')
 edit(95,original[95]['text'].replace('본 연구의 합의 라벨에 대한 별도의 독립 검증은 수행하지 않았다.','재심 보완에서는 합의 양성 69개 전수와 음성 355개 중 단순무작위로 뽑은 60개(시드 20261210)를 추가 검토했다. 합의 반복 쓰기 56개는 이 표본에 포함하지 않았다. 기존 라벨과 도구 출력을 가린 별도 에이전트가 실제 앱 코드·DB 드라이버를 이용한 N=1, 5, 20의 각 2회 실행 절차를 적용하고, 다른 에이전트가 귀속·도달·입력·소스 근거를 검토했다. 실패·미도달은 음성으로 처리하지 않았다. 구조상 고정된 호출과 부분 경로의 예외를 별도 기록했다. 최종 통합 관리자는 기존 결과를 알고 있었으며, 이 절차는 사람 전문가의 독립 판정이 아니다.'),'IV.3 / 추가 합의 검증','R1-01a;R3-02a1;R5-01a')
 edit(98,'기존 불일치 표본에서는 C4, C3의 구조적 예외, 읽기-수정-쓰기 근거를 실행 전에 고정하고 이후 정정을 기록했다. 재심에서는 같은 반복에서 읽은 행을 갱신·삭제하거나 같은 키의 존재를 확인해 생성하는 조회를 반복 쓰기로 통일했다. 다른 행의 일반 읽기 경로가 C1~C4를 만족하면 쓰기가 섞여 있어도 양성으로 남겼다. C3 영향 검토는 기존 다른 제외 근거를 유지하는 조건에서 156개를 선별했다. 합의 검증과 겹치는 81개 외에 75개를 고정 커밋의 출처·강제 상한으로 검토했다. 이 75개는 추가 실행 표본이나 합의 오류율 분모에 포함하지 않았다.','IV.3 / 구조 판정','R3-01a;R3-01b')
 edit(101,original[101]['text']+' 추가 검증이 미확정이어도 원 근거를 반박하지 못한 단위는 주 결과에서 원 라벨을 유지했다. 반대로 원 제외 근거가 성립하지 않고 대체 판정도 불가능하면 미확정으로 바꿨다. 추가 검증 미확정 전체를 제외한 결과도 별도로 계산했다.','IV.4','R3-02a2;R5-01c')
 edit(103,original[103]['text'].replace('라벨 오류·규칙 변경의 불확실성은 반영하지 않는다. 미확정 처리·개발 중복 제외 결과는 제5장에 제시한다.','라벨 불확실성은 별도로 분석했다. 합의 읽기 424개에 대한 공통 기준 불일치율은 양성 전수·음성 60/355의 추출 확률을 반영하고, 미확정의 가능한 결과를 포함한 유한모집단 구간으로 제시했다. 성능은 미확정 호출을 양성·음성·반복 쓰기로 달리 두어 보수적인 점추정 범위를 구했다. 이 범위는 신뢰구간이 아니며 미검증 라벨 전체의 오류를 포괄하지 않는다.'),'IV.4 / 불확실성','R3-02a2;R5-01b;R5-01d')
 edit(107,original[107]['text']+' 재심에서는 탐지 구현·출력·표집 가중치를 바꾸지 않고 라벨 사본과 재계산 결과를 분리했다.','IV.6 / 고정 범위','R3-02b')
 edit(109,'기존 실행 규칙은 진입·기록과 귀속을 보완하고(v1.1~v1.2), 테스트·계측·읽기-수정-쓰기 오류와 구조 판정을 정정했다(v1.3). 표본 확대 후 인자 변화 조건으로 기록을 재판정했으며(v1.4), 마지막 개정은 기존 최종 점수 확인 전이었다. 재심의 통합 지침은 일부 새 실행 근거를 본 뒤 작성했으므로 사전등록으로 보지 않는다. 새 근거 판단을 저장한 뒤 원 라벨과 대조했으며, C3 제외 근거가 달라진 사례의 다른 기준은 후속 출처 검토로 확인했다. 상세 이력과 각 단계의 해시를 재현자료에 보존했다.','IV.6 / 변경 이력','R3-02b;R3-02c')
 edit(110,'구현·테스트 작성과 실행, 원고 교정·기록 대조·통계 재계산에는 AI 에이전트를 사용하였다. 연구자는 규칙을 결정·기록했다. 재심은 현재 에이전트의 실행 근거를 이용한 보완이며 과거 세 모델의 재투표나 모델 간 비교가 아니다. 저장소 URL·고정 커밋, 도구 구현, 판정 지침, 원·수정 라벨, 변경 이력, 실행 근거와 재계산 코드를 별도 재현자료 묶음에 보존했다. 심사자가 접근할 공개 위치는 제출 전에 확정해야 한다.','IV.6 / 자료 접근','R3-02c')
 edit(113,f"Table 2의 A 정밀도는 읽기 경고 중 반복 쓰기·미확정을 제외한 {a['n']}건을 분모로 한다. 반복 쓰기를 오탐으로 포함하면 {wf['n']}건이며 점추정치를 병기했다. 층 가중 값은 저장소별 추출 비율을 반영한다. B는 반복문·추가 확인 표집을 반영한다. 필터 오제외율은 제외 표본 A 20건의 양성 비율이며 Wilson 구간은 표집을 반영하지 않은 참고값이다.",'V.1 / 분모','R3-01c;R5-01c')
 rev.cell(4,1,1,ci(a)+'\n\n'+f(wf['estimate'])+f" ({wf['k']}/{wf['n']})",'Table 2 / A','R5-01c')
 rev.cell(4,2,1,ci(bw['recall']),'Table 2 / B','R5-01c')
 rev.cell(4,3,1,ci(aw)+'\n\n'+f(awrite),'Table 2 / weighted A','R5-01c')
 rev.cell(4,4,1,ci(s['false_exclusion']),'Table 2 / false exclusions','R5-01c')
 edit(125,f"A의 탐지 40건은 양성 {raw_counts.get('가능성 높음',0)}, 음성 {raw_counts.get('아님',0)}, 반복 쓰기 {raw_counts.get('반복 쓰기',0)}, 미확정 {raw_counts.get('',0)}이다. 비가중 정밀도 {f(a['estimate'])}은 선정 경고의 관측값이고, 층 가중 정밀도 {f(aw['estimate'])}은 개발 세트 밖 ‘가능성 높음’ 읽기 후보의 추정값이다. B의 가중 정밀도 {pp}은 반복문 표본의 도구 비교값이다. B 양성 {pos}개 중 {TP}개를 탐지하여 비가중 재현율은 {f(TP/pos)}, 가중 값은 {rr}이었다. 재심 변경을 반영한 값이며, 미확정으로 원 라벨을 유지한 단위도 포함한다.",'V.1 / 수정 결과','R3-01c;R5-01c')
 edit(126,f"주 결과에서는 기존 동적 미확정 {report['original_dynamic_pending']}개와 재심에서 새로 미확정으로 변경한 {newunknown}개를 비율 계산에서 제외했다. 추가 검증 미확정 29개를 모두 제외하면 B의 가중 재현율·정밀도는 {f(strict['B_tools']['analyzer']['recall']['estimate'])}·{f(strict['B_tools']['analyzer']['precision']['estimate'])}이다. 기존 동적 미확정까지 포함해 미확정 집합의 분류를 달리하면 재현율의 보수 범위는 {f(rb['lower'])}~{f(rb['upper'])}, 정밀도는 {f(pb['lower'])}~{f(pb['upper'])}이다. 호출별 분류를 독립적으로 허용한 외측범위이며, 같은 반복문의 제약을 모두 반영한 달성 가능한 극값이나 95% 신뢰구간을 뜻하지 않는다.",'V.1 / 미확정 영향','R3-02a2;R5-01d')
 tools=['analyzer','analyzer_s1','depth0','ext_goperf','ext_n1detect','ext_goone','ext_qcontroller']
 for row,tool in enumerate(tools,1):
  v=t[tool]
  rev.cell(5,row,1,f(v['recall']['estimate'])+f" ({v['raw_true_positives']})",f'Table 3 / {tool} recall','R5-01c;R5-01d')
  rev.cell(5,row,2,f(v['precision']['estimate'])+f" ({v['raw_read_detections']})",f'Table 3 / {tool} precision','R5-01c;R5-01d')
  if tool.startswith('ext_'):rev.cell(5,row,3,f(v['recall_difference']['estimate']),f'Table 3 / {tool} difference','R5-01d')
 edit(164,f'N1Trace의 최대 호출 깊이만 0에서 3으로 바꾸면 B의 가중 재현율은 {d0}에서 {rr}로 증가했다(Fig. 2). 깊이 0은 양성 {pos}개 중 {t["depth0"]["raw_true_positives"]}개를 탐지했다. 이 표본에서 함수 간 분석이 탐지 범위를 넓혔다. 깊이 3의 필터 적용 전후 재현율은 같고 가중 정밀도는 {s1}에서 {pp}으로 증가했다.','V.2 / 설계 요소','R5-01d')
 edit(165,'Fig. 2. Weighted recall (a) and precision (b) using revised reference labels. Bars show approximate 95% intervals; * indicates an unavailable logit interval at a boundary estimate.','Fig. 2 caption','R5-01c;R5-01d')
 edit(83,original[83]['text'].replace('반복마다 달라짐(V)','반복 변수 의존(V)'),'III.4 / C2','정적 의존성과 실행 값 차이 구분')
 edit(213,'향후 남은 미확정·미검증 참조 라벨을 확인하고 새 저장소의 블라인드 평가를 수행할 계획이다. 깊이·저장된 콜백·고정 목록·작은 반복 상한 분석을 개선하고 bun 등의 API를 지원한다.','VI / 후속 연구','완료된 보완과 남은 과제 구분')
 # Remaining result/limitation paragraphs are generated below after direct
 # inspection of the paired comparisons and uncertainty outputs.
 tail=json.loads((O/'원고_해석문단.json').read_text(encoding='utf-8'))
 for e in tail['paragraphs']:edit(e['index'],e['text'],e['location'],e['comments'])
 rev.image('BinData/image2.png',DOC/'그림/Fig2_재심_재계산.png','Fig. 2','공통 수정 라벨로 재계산')
 rev.image('BinData/image4.png',DOC/'그림/Fig4_validation_outcomes.png','Fig. 4','선정 129개와 미확정 29개를 모두 표시')
 result=rev.save(DOC/'원고','MSDIQ_20261210_재심보완')
 body='\n'.join(text(p) for _,r in sorted(rev.sections.items()) for p in r.iter('{http://www.hancom.co.kr/hwpml/2011/paragraph}p'))
 (DOC/'원고/MSDIQ_20261210_재심보완_본문.txt').write_text(body,encoding='utf-8')
 assert sha(PROJECT/'MSDIQ_20261027.hwp')=='c9bbb253a02d0887306825c563737d7647866012722c706366261cb5821c71c9'
 dump(O/'원고_생성검증.json',dict(time=stamp(),source_unchanged=True,changes=len(result['text_changes']),
  images_changed=2,clean_marked_text_identical=True,zip_xml_valid=True,render_verified=False,
  reference_truth_sha256=s['truth_sha256'],publication_url_pending=True))
 print('Manuscripts created:',len(result['text_changes']),'text edits; PDF rendering pending.')

if __name__=='__main__':main()
