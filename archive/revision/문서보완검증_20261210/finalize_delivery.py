"""Link the new completed delivery, preserving personal checks and old files."""
from pathlib import Path
import importlib.util,json,csv,hashlib,re,shutil,datetime
N=Path(__file__).resolve().parent;H=N.parent;B=H.parent.parent;R=B/'심사의견_20261210'
O=N/'통합';BASE=B/'재심보완_20261210';DEL=BASE/'06_문서근거_추가보완'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(B).as_posix()

def main():
 assert (DEL/'04_재현자료/패키지_검증.json').exists()
 gate=read(O/'통합완료_검증.json');report=read(O/'최종통합_검증.json');summary=read(O/'원고용_재계산요약.json')
 applied=read(O/'후속적용_원장.json')['applied'];prior=read(N/'quality_review/previous_round_approvals.json')['entries']
 oldids={r['packet_id'] for r in prior};newids={r['packet_id'] for r in applied}-oldids
 assert newids=={'RV-012','RV-020','RV-022','RV-063','RV-088'}
 classified=gate['primary_resolved'];pending=gate['primary_unresolved']
 assert classified==114 and pending==15 and report['label_changes']==25
 raw=list(csv.DictReader((O/'원판정_새근거_대조대장.csv').open(encoding='utf-8-sig',newline='')))
 unknown={r['packet_id'] for r in raw if r['source']=='primary_validation' and not r['candidate_label']}
 assert len(unknown)==pending
 cases={
 'RV-002':('입력·경로 범위','정상 캐시를 유지한 혼합 activity type 도메인과 단일 timeline의 도달 범위 미확정.'),
 'RV-015':('자동 분류로 보류','공식 삭제 테스트에 맞춰 새 환경을 준비했으나 담당 에이전트 자동 분류 중단 후 앱 테스트는 시작하지 않음.'),
 'RV-035':('입력·경로 범위','정상 로컬 저장소 경로로 지정 오류 처리 호출의 실행까지 입증하지 못함.'),
 'RV-050':('입력·경로 범위','기존 한 provider 실행을 전체 provider·설정 조회 경로의 판정으로 확대할 수 없음.'),
 'RV-084':('입력·경로 범위','공식 Slack 공급자 8/9개 필드는 4회 검증했으나 원 평가 빌드 밖의 조건 확장이므로 전체 UserConfig/Translator 범위의 감사 판정을 확정하지 않음.'),
 'RV-098':('외부 구현·서비스','고정 OSS workflow는 no-op. 호환되는 실제 Pro 구현·정상 실행 자료가 필요함.'),
 'RV-103':('입력·경로 범위','원 큐 포화 분기를 정상 수명주기에서 재현하는 입력을 확보하지 못함. 내부 큐를 임의 변경하지 않음.'),
 'RV-119':('자동 분류로 보류','새 썸네일 입력을 준비했으나 담당 에이전트 자동 분류 중단 후 앱 테스트는 시작하지 않음.'),
 'RV-120':('외부 구현·서비스','실제 임베딩 서비스와 호환 플러그인 조건이 필요함. 외부 API 또는 임의 mock으로 대체하지 않음.'),
 'RV-128':('외부 구현·서비스','RV098과 같은 Pro 구현 제약이며 지정 호출은 별도임.')}
 for ident in ['RV-054','RV-076','RV-086','RV-113','RV-117']:
  cases[ident]=('기존 제어 보류','앞선 도구 제어 보류 유지. 이번에 재시도·우회하지 않음.')
 assert set(cases)==unknown
 rows=[{'대상':i,'구분':cases[i][0],'미확정 사유':cases[i][1],'상태':'미확정 유지'} for i in sorted(unknown)]
 casefolder=DEL/'03_검토기록/사례별';casefolder.mkdir(exist_ok=True)
 for row in rows:dump(casefolder/(row['대상']+'_잔여상태.json'),row)
 for ident,path in [('RV-012',N/'homebox_writefreely/RV-012/result.json'),('RV-020',N/'semaphore_goploy/semaphore/result.json'),('RV-022',N/'cloudreve/RV-022.json'),('RV-063',N/'semaphore_goploy/goploy/result.json'),('RV-088',N/'answer/RV-088.json')]:shutil.copy2(path,casefolder/(ident+'_수용결과.json'))
 with (DEL/'03_검토기록/남은_미확정15건.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 name='25_문서근거_추가보완결과와_남은작업.txt'
 p=summary['B_tools']['analyzer'];a=summary['A_weighted']['main']
 lines=['문서 근거 추가 보완 완료 — 2026-12-10','',
 f'총129건 중 {classified}건 분류({classified/129*100:.1f}%), {pending}건 미확정({pending/129*100:.1f}%).',
 '이번에는 남은20건 중5건을 추가 분류했다. 기존 후속9건과 합치면 초기 미확정29건 중14건을 보완했다.',
 '이번5건: RV012·RV020 양성, RV022·RV063·RV088 음성. 각 지정 호출의 원 실행·소스·SQL 귀속을 검토했다.',
 '이는 이번에 새로 만든 독립 전문가 판정이나 AI 모델 합의가 아니다. 이전 결과를 읽은 실행·근거 검토다.',
 '', '수치와 근거',
 f"B N1Trace 가중 재현율 {p['recall']['estimate']:.3f}, 가중 정밀도 {p['precision']['estimate']:.3f}; A 층 가중 정밀도 {a['estimate']:.3f}.",
 '이번 수용5건은 유지하던 원 참조 라벨과 일치하며 B 표본 및 A 양성 경고 지표 대상 밖이다. 주 성능 지표의 개선을 뜻하지 않는다. 감사 미확정 집합과 관련 민감도·불확실성 범위를 갱신했다.',
 '원 참조 대비 라벨 변경25건, 표집·가중치·도구 출력·평가 단위는 보존했다. 초기29고정제외와 RV109 프로토콜 민감도도 유지했다.',
 '과거 출처 스트레스4건 집합은 비교 가능성을 위해 고정했다. 여기에 포함된 RV012는 이번에 실행 근거를 수용했으므로 현재 미확정 사례가 아니다.',
 '', '파일 정리',
 '최신: 재심보완_20261210/06_문서근거_추가보완/',
 '01_원고: 클린본·파란 수정표시본 HWPX, 본문TXT, 수정비교HTML.',
 '02_답변서: 심사위원1·3·5의14개 요구에 대한 답변.',
 '03_검토기록: 수용 근거·검수·사례별 남은 사유·최종 통계.',
 '04_재현자료: 이전 묶음을 포함하는 새 ZIP. CRC·파일 해시·추출 후 통계 재계산 검증.',
 '05_미확정_후속보완 및 원 제출본은 이전 버전으로 보존했다.',
 '', '남은 미확정15건',
 '제어 보류7건(기존5+이번 미실행2), 외부 구현·서비스3건, 입력·경로 범위5건이다. 모두 영구적으로 불가능하다는 의미는 아니다.']
 for row in rows:lines.append(f"- {row['대상']}: {row['미확정 사유']}")
 lines += ['', '제출 전에 별도로 남은 일',
 '1. 재현자료를 실제로 공개하거나 익명 심사 접근 경로를 마련하고 접근·라이선스·익명성을 확인하기. 아직 외부 업로드하지 않았다.',
 '2. 실제 한글에서 최신 HWPX를 열어 쪽수·표/그림·수식·머리말·익명성을 확인하고 최종 PDF를 만들기. 현재 연결된 문서 세션이 없어 실제 한글 렌더링은 검수하지 못했다.',
 '3. 편집부의 기한·파일 형식·첨부 요구를 확인하고 교수님 검토 후 제출하기. 제출·발송은 하지 않았다.',
 'AI 합의 라벨의 순수 추론 오류율 및 모든 미확정 라벨의 정확성은 확정하지 않았다. 답변서에는 수행한 검증과 남은 해석 범위를 함께 명시했다.',
 '', '자동 분류 중단 기록',
 'Homebox·WriteFreely 담당 에이전트 turn이 possible cybersecurity risk로 중단됐다. 정확한 유발 명령은 오류 메시지에 없어 특정하지 않았다. RV012의 이미 완료된6회 기록만 읽기 검토로 수용했고 RV015·119는 앱 테스트 미실시로 남겼다. 중단 후 해당 실행을 재시도하거나 우회하지 않았다.',
 '중단 전에 시작된 Homebox 빌드는 이후 종료0을 확인했지만 앱 실행 성공으로 세지 않았다. 검증 전용 MySQL 컨테이너는 중지했다.']
 text='\n'.join(lines)+'\n'
 (R/name).write_text(text,encoding='utf-8');(DEL/'03_검토기록'/name).write_text(text,encoding='utf-8')
 spec=importlib.util.spec_from_file_location('old_index',H/'후속검증_20261210/update_delivery_index.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.F=N;m.H=H;m.B=B;m.R=R;m.O=O;m.BASE=BASE;m.DEL=DEL
 def progress(now):
  path=R/'실무진행현황.json';d=read(path)
  d.update(updated_at=now,current_task='T11',headline='문서 근거 추가5건 반영 · 원고·답변·재현자료 정리 완료',
   summary='129건 중114건 분류·15건 미확정. 이번5건과 기존9건을 합쳐 초기29건 중14건을 보완했습니다. 최신 파일은 06_문서근거_추가보완입니다.',
   completed='추가5건 품질수용 / 전체지표·민감도 재계산 / 원고2종·답변14개·재현ZIP 검증',
   next='재현자료 접근 경로·익명성 확인 → 실제 한글 출력/PDF 검수 → 교수님 검토·제출',
   pending='미확정15건의 기록된 제약 / 공개URL / 실제 출력·PDF / 공식 제출요건',latest_report=name,
   latest_notice='이번5건 수용·분류114/129·미확정15. 주 성능 지표는 유지되며 감사·민감도 근거를 갱신했습니다. 최신 파일은06폴더입니다.')
  d['facts']=[{'label':'감사 분류 가능','value':'114 / 129'},{'label':'감사 미확정','value':'15 / 129'},{'label':'이번 추가 수용','value':'5 / 20'},{'label':'원 참조 라벨 변경','value':'25개'},{'label':'답변 작성','value':'14 / 14'}]
  for key,num,total in [('classified',114,129),('inconclusive',15,129),('followup_resolved',14,29)]:d['progress_ratios'][key]={'completed':num,'total':total,'percent':round(num/total*100,1)}
  for key,status,detail in [('T05','이번 차수 검토 완료','추가5건 수용, 보조 실행과 미실시·미확정 분리. 잔여15건 사유 기록.'),('T06','완료','원본 보존, 누적14건의 후속 근거 통합. 원 라벨 대비 변경25건.'),('T07','완료','전체 도구·4단계 분석·220행 단순합·입력 보존 대조 완료.'),('T09','로컬 문서 검수 완료','클린·수정표시 HWPX와 본문·표·그림·답변 대조. 실제 한글 출력·PDF 미검수.'),('T10','로컬 묶음 검증 완료','새 ZIP CRC·해시·추출 재계산 검증. 외부 공개 미완료.'),('T11','답변 검토본 완료','14개 요구에 답변 작성. 순수 AI 오류 해석과 공개 접근은 남은 범위 표시.')]:d['tasks'][key]={'status':status,'detail':detail}
  d['stage_position']={'index':11,'total':11,'current':'로컬 수정자료 정리 완료 — 실제 출력·공개·제출 확인은 남음'}
  d['document_followup']={'newly_accepted':sorted(newids),'primary_classified':114,'primary_unresolved':15,'original_label_changes':25,'latest_delivery':rel(DEL),'main_metrics_unchanged_from_previous_round':True}
  dump(path,d)
 m.update_progress=progress;m.main()
 # Replace the older updater's fixed follow-up counts, keeping its response matching and link checks.
 tracker=B/'코멘트별_대응대장.csv';items=list(csv.DictReader(tracker.open(encoding='utf-8-sig',newline='')))
 for r in items:
  r['영향범위_검증']='누적후속14건(이번5건) 반영·전체도구·4단계 민감도·220행 대조·표집/예측 보존'
  r['남은한계_후속과제']='감사 미확정15건·순수AI오류율 해석·공개URL·실제 한글 출력/PDF'
 with tracker.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
 audit=R/'체크리스트_작업상태.json';a=read(audit);a['scope']='70개 항목: 누적 후속14건·분류114/129·미확정15 및 최신06폴더 근거 연결';dump(audit,a)
 app=B/'dashboard/app.js';js=app.read_text(encoding='utf-8');shutil.copy2(app,N/'index_previous/app.js')
 js=js.replace("sourceButton('21_남은작업과_체크리스트_점검.txt','남은 작업만 보기 →')", "sourceButton(progressData().latest_report||'21_남은작업과_체크리스트_점검.txt','남은 작업만 보기 →')")
 app.write_text(js,encoding='utf-8')
 readme=('최신 로컬 수정자료: 06_문서근거_추가보완\n\n이번5건 수용으로114/129건 분류·15건 미확정입니다. 주 성능 지표는 유지하고 검증 근거·민감도·문서·답변을 갱신했습니다.\n'
 '01_원고의 클린본·수정표시본, 02_답변서, 03_검토기록, 04_재현자료를 확인하세요.\n'
 '실제 한글 출력/PDF·익명성·공개 접근 경로·공식 제출요건은 아직 확인이 필요합니다. 이 폴더를 바로 제출 완료본이라고 간주하지 마세요.\n'
 '상세 현황: 03_검토기록/'+name+'\n이전05폴더와 원본은 보존했습니다.\n')
 (DEL/'읽어주세요.txt').write_text(readme,encoding='utf-8')
 for guide,lead in [(BASE/'읽어주세요.txt','최신은 06_문서근거_추가보완/읽어주세요.txt입니다. 아래는 이전 안내입니다.\n\n'),(B.parent/'파일안내.txt','최신 로컬 수정자료: 작성/재심준비_20261209/재심보완_20261210/06_문서근거_추가보완\n114건 분류·15건 미확정. 상세는 해당 읽어주세요.txt를 확인하세요. 아래는 이전 안내입니다.\n\n')]:
  if guide.exists():shutil.copy2(guide,N/'index_previous'/('상위_'+guide.name));guide.write_text(lead+guide.read_text(encoding='utf-8-sig'),encoding='utf-8')
 dump(N/'최종연결_검증.json',{'newly_accepted':sorted(newids),'primary_classified':classified,'primary_unresolved':pending,'response_rows':len(items),'personal_checks_preserved':sha(B/'dashboard/체크상태.json')==a['personal_state_sha256'],'delivery':rel(DEL),'final_report':rel(R/name)})
 print('Final documents, status, remaining-case record and guides linked.')
if __name__=='__main__':main()
