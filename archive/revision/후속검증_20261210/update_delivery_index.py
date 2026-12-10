from pathlib import Path
import csv,json,re,hashlib,shutil
from datetime import datetime,timezone,timedelta
F=Path(__file__).resolve().parent;H=F.parent;B=H.parent.parent;R=B/'심사의견_20261210';O=F/'통합'
BASE=B/'재심보완_20261210';DEL=BASE/'05_미확정_후속보완'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(B).as_posix()
def main():
 assert (DEL/'04_재현자료/패키지_검증.json').exists()
 state=B/'dashboard/체크상태.json';state_hash=sha(state)
 backup=F/'index_previous';backup.mkdir(exist_ok=False)
 tracker=B/'코멘트별_대응대장.csv';rows=list(csv.DictReader(tracker.open(encoding='utf-8-sig',newline='')))
 shutil.copy2(tracker,backup/tracker.name)
 clean=next((DEL/'01_원고').glob('*클린본.hwpx'));marked=next((DEL/'01_원고').glob('*수정표시본.hwpx'))
 responses={}
 for p in (DEL/'02_답변서').glob('심사위원*_답변서*.txt'):
  for m in re.finditer(r'\[(R\d-[^\]]+)\] ([^\n]+)\n심사의견:\n(.*?)\n\n답변:\n(.*?)\n\n수정 위치: ([^\n]+)\n내부 처리 상태: ([^\n]+)',p.read_text(encoding='utf-8'),re.S):
   responses[m[1]]={'title':m[2],'quote':m[3],'answer':m[4],'location':m[5],'status':m[6],'file':p}
 assert set(responses)=={r['의견_ID'] for r in rows} and len(rows)==14
 now=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
 for row in rows:
  a=responses[row['의견_ID']];assert a['status']!='보완자료 준비'
  row.update({'답변_본문':a['answer'],'판단_사유':a['answer'],'작업상태':a['status'],'답변서_파일':rel(a['file']),'수정후_클린본위치':rel(clean),'수정후_표시본위치':rel(marked),'원고_수정위치':a['location'],'최종확인일':'2026-12-10','영향범위_검증':'후속9건 반영·전체도구 재계산·4종 민감도 및 입력/예측 보존 검사 완료','원고_역대조':'후속 원고·표·그림·답변 대조; 실제 한글 쪽배치/PDF 미검수','근거_검증자료':';'.join([rel(O/'최종판정대장.csv'),rel(O/'통합완료_검증.json'),rel(O/'원고용_재계산요약.json')]),'남은한계_후속과제':'감사 미확정20건 및 미검증 라벨·순수AI오류율 해석·공개URL·한글 최종 출력'})
 with tracker.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 checklist=R/'체크리스트_작업상태.json';shutil.copy2(checklist,backup/checklist.name);a=read(checklist)
 for entry in a['entries']:
  entry['note']=entry['note'].replace('204개 원장과 23개 변경','204개 원장과 25개 변경')
  links=[]
  for old in entry['evidence']:
   n=Path(old).name
   if n.endswith('_클린본.hwpx'):new=clean
   elif n.endswith('_수정표시본.hwpx'):new=marked
   elif n.endswith('_수정기록.json'):new=next((DEL/'01_원고').glob('*수정기록.json'))
   elif n=='묶음_통계재현_확인.json':new=DEL/'04_재현자료/패키지_검증.json'
   elif (O/n).is_file():new=O/n
   elif n=='답변서_통합검토.html':new=DEL/'02_답변서/답변서_통합검토.html'
   else:new=B/old
   assert new.is_file(),new
   links.append(rel(new))
  entry['evidence']=links
 a['updated_at']=now;a['scope']='70개 항목의 근거 점검; 후속9건·109분류/20미확정 및 최신 산출물 반영';assert a['personal_state_sha256']==state_hash;dump(checklist,a)
 update_progress(now)
 assert sha(state)==state_hash
 dump(F/'대시보드_최신연결_검증.json',{'responses':14,'ready':sum(r['작업상태']=='답변·근거 작성 완료' for r in rows),'all_links_exist':True,'personal_checks_unchanged':True,'personal_state_sha256':state_hash,'new_delivery':rel(DEL)})
 print('Updated live answers/checklist/progress; personal checks unchanged.')
def update_progress(now):
 p=R/'실무진행현황.json';d=read(p)
 d.update(updated_at=now,current_task='T11',headline='후속 보완·재계산·원고·14개 답변 갱신 완료',summary='총129건 중109건 분류·20건 미확정입니다. 새 실행7·기존 실행 재연결2를 반영한 최신 원고·답변·재현자료는 05_미확정_후속보완에 있습니다.',completed='후속9건 품질검토 / 재계산 / 원고2종 / 답변14개 / ZIP추출 재현',next='공개·익명 심사용 자료 접근 경로 → 한글 최종 출력/PDF → 교수님 검토·제출',pending='공개URL / 공식 제출안내 / 한글 출력·쪽수·최종PDF·익명성 확인')
 d['facts']=[{'label':'감사 분류 가능','value':'109 / 129'},{'label':'감사 미확정','value':'20 / 129'},{'label':'후속 근거 수용','value':'새 실행7 + 재연결2'},{'label':'원 참조 라벨 변경','value':'25개'},{'label':'답변 작성','value':'14 / 14'}]
 for key,status,detail in [('T06','완료','후속9건을 새 버전에 반영. 원 라벨 대비 변경25. 이전 사본 보존.'),('T07','완료','주결과·잔여20제외·원29고정제외·RV109프로토콜 민감도 및 불확실성 범위 검증.'),('T09','로컬 검수 완료','최신 클린·파랑 HWPX, 표·그림·답변 정합성 검수. 실제 한글/PDF 미검수.'),('T10','로컬 묶음 검증 완료','기존 ZIP 보존, 새 ZIP CRC·해시·추출 재계산 일치. 외부 공개 미완료.')]:d['tasks'][key]={'status':status,'detail':detail}
 dump(p,d)
if __name__=='__main__':main()
