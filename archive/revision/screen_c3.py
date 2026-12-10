from prepare import *
import os,collections
assert ROOT.is_dir()
env=dict(os.environ,GOCACHE=str(HERE/'go-build-cache'),GOTOOLCHAIN='local',GOPROXY='off')
p=subprocess.run(['/home/researcher/.local/go/bin/go','run',str(HERE/'loop_inventory.go'),str(HERE/'고정코드')],capture_output=True,text=True,env=env)
assert p.returncode==0,p.stderr
result=json.loads(p.stdout);dump(HERE/'Go_반복문_구문목록.json',result)
index={(r['file'],str(r['line'])):r for r in result['loops']};truth=readcsv(SUP/'data/final_truth.csv');locks={r['name'].lower():r for r in readcsv(SUP/'provenance/repos.lock','\t')};old={r['unit_id']:r for r in readcsv(R/'C3_기존구조음성_검토목록.csv')};rows=[]
for r in truth:
 slug=locks[r['repo'].lower()]['name'].replace('/','__');loop=index.get((slug+'/'+r['file'],r['loop_line']));hint=[]
 if r['unit_id'] in old:hint.append('기존 C3 음성: '+old[r['unit_id']]['기존근거_분류'])
 if loop and loop.get('literal_elements') is not None:hint.append('반복 대상이 직접 리터럴: 요소 수 '+str(loop['literal_elements']))
 if loop and re.search(r'\b(?:len|limit|max|count|cap|size|page|opts|options|callbacks)\b',loop['header'],re.I):hint.append('상한/출처 관련 이름: 문맥 확인 필요')
 rows.append({'unit_id':r['unit_id'],'case_id':r['case_id'],'repo':r['repo'],'file':r['file'],'loop_line':r['loop_line'],'call_line':r['call_line'],'C1_auto_negative':r['auto_x']=='1','old_final':r['final'],'old_source':r['how'],'AST_loop_found':bool(loop),'loop_header':loop['header'].strip() if loop else '', 'screening_lead':'; '.join(hint),'C3_review_status':'C1 자동 음성 경로 우선 유지; C3 최종분류 영향 없음(기존 C1 전제)' if r['auto_x']=='1' else '연결 코드 검토 대상' if hint else '함수간 상한/출처 검토 필요; 단서 없음이 상한 없음의 증명은 아님','new_label':'변경하지 않음'})
writecsv(HERE/'C3_전체단위_선별대장.csv',rows)
summary={'time':stamp(),'units':len(rows),'sample_loops':len({(r['repo'],r['file'],r['loop_line']) for r in rows}),'AST_matched_units':sum(r['AST_loop_found'] for r in rows),'C1_auto_negative':sum(r['C1_auto_negative'] for r in rows),'C3_further_review':sum(not r['C1_auto_negative'] for r in rows),'old_C3_negative':len(old),'direct_literal_units':sum('직접 리터럴' in r['screening_lead'] for r in rows),'parse_errors':result['errors'],'meaning':'full syntax/coordinate inventory, not completed interprocedural bound proof or relabeling'}
dump(HERE/'C3_전체선별_결과.json',summary);log('C3 전체 평가 단위 구문·위치 선별',summary);print(json.dumps(summary,ensure_ascii=False))
