from pathlib import Path
import json,hashlib
from datetime import datetime,timezone,timedelta
F=Path(__file__).resolve().parent;H=F.parent;R=H.parent.parent/'심사의견_20261210'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
plan=read(F/'후속검증_계획고정.json')
special={
 'RV-002':'같은 활동 유형의 캐시 관측은 다른 유효 유형의 읽기 인자 변화를 입증하지 못한다. GetConfigByID는 캐시 실패 시 ID로 DB를 읽는다. 정상 활동 생성 경로와 여러 유형의 유효 입력을 함께 구성해야 한다.',
 'RV-050':'제공 entity/policy 경로 외 저장소 설정 제공자·클라우드 생성자까지 확인되지 않았다. 관측한 SQL0을 전체 호출의 음성으로 확대하지 않는다.',
 'RV-084':'Translator.Fn은 사용자 지정 함수이며 구체 UserConfig 구현이 없다. 원 플러그인·설정이 있어야 대상 경로를 확인할 수 있다.',
 'RV-098':'고정 OSS 빌드의 workflow 생성 구현이 no-op이다. 지원하는 실제 구현·배포 구성 없이 WorkflowRunID를 임의 생성하여 검증하지 않는다.',
 'RV-120':'고정 앱에 실제 vector search 플러그인 생성자가 활성화되지 않아 원 결과 반복문에 도달하지 못한다. 실제 지원 플러그인과 로컬 입력이 필요하다.',
 'RV-127':'신규 memo 외 parent·space·attachment·replace 경로가 남는다. 이전 parent 조회와 생성 후 현재 memo 조회의 의미가 달라 쓰기 포함만으로 전체 호출을 반복 쓰기로 단정하지 않는다.',
 'RV-128':'RV-098과 같은 고정 OSS workflow 구현 부재. 실제 지원 구현을 확보해야 한다.',
}
rows=[]
for e in plan['entries']:
 id=e['packet_id']; candidates=[F/'goploy'/(id+'.json'),F/'semaphore'/(id+'.json'),F/'memos'/(id+'.json'),F/'homebox'/id/'result.json',F/'listmonk'/id/'result.json']
 file=next((p for p in candidates if p.exists()),None)
 if file:
  d=read(file);status='실행 근거 확보·품질 검토 대상' if d.get('status')=='execution_complete' else ('소스 보조근거 확보·실행 미확정 유지' if d.get('status')=='structure_only' else '후속 확인 후 미확정 유지')
  note=d.get('reason') or d.get('criterion_basis') or str(d.get('limitations',''))
 elif (F/'source_review'/(id+'.json')).exists():
  file=F/'source_review'/(id+'.json');d=read(file);status='소스 보조근거 확보·실행 미확정 유지';note='원 호출과 구체 구현을 연결한 소스 근거. 추가 실행 성공·사람 전문가 검증으로 계산하지 않는다.'
 elif e['category']=='실행 제한 보류':status='기존 실행 제한 유지';note='새 실행·우회 없이 이전 근거와 보류 상태를 보존했다. 미검증을 음성으로 계산하지 않는다.'
 else:status='보완 조건 확인·미확정 유지';note=special.get(id,e['previous_reason'])
 rows.append({'packet_id':id,'category':e['category'],'followup_status':status,'note':note,'evidence':str(file.relative_to(H)) if file else e['previous_result']})
now=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
summary={'updated_at':now,'scope':29,'new_execution_candidates':sum(r['followup_status'].startswith('실행 근거') for r in rows),'source_auxiliary':sum(r['followup_status'].startswith('소스') for r in rows),'quality_approved_count':None,'entries':rows,'old_results_preserved':True,'blinded':False,'human_expert_review':False,'manuscript_integration':'품질 검토·재계산 후 새 버전에 반영 예정'}
if (F/'quality_review/approvals.json').exists():summary['quality_approved_count']=sum(e.get('accepted',False) for e in read(F/'quality_review/approvals.json')['entries'])
dump(F/'후속검증_진행현황.json',summary)
progress=read(R/'실무진행현황.json');progress['updated_at']=now
progress['facts']=[r for r in progress['facts'] if r['label']!='미확정 후속 보완']+[{'label':'후속 실행 근거 후보','value':str(summary['new_execution_candidates'])+' / 29 (품질 승인 전)'}]
progress['summary']=f"기존 결과를 보존한 후속 보완에서 실행 근거 후보 {summary['new_execution_candidates']}건과 소스 보조근거 {summary['source_auxiliary']}건을 확보했습니다. 소스 보조근거를 실행 검증 성공으로 계산하지 않으며 통계·원고 반영은 별도 진행합니다."
dump(R/'실무진행현황.json',progress)
text=['미확정 29건 후속 보완 진행상황',now,'','기존 결과 보존 / 결과 열람 후속 검증 / 사람 전문가 검증 아님','실행 근거 후보는 품질 승인 후 반영하며 소스 보조검토와 구분합니다.','']
for row in rows:text += [f"{row['packet_id']} | {row['followup_status']}",row['note'],'근거: '+row['evidence'],'']
(R/'22_미확정_후속보완.txt').write_text('\n'.join(text),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='entries'},ensure_ascii=False))
