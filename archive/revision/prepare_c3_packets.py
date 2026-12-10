"""C3 source-review coverage, separate from the frozen validation sample."""
from prepare import *
import random
truth=readcsv(SUP/'data/final_truth.csv')
prior={r['unit_id'] for r in readcsv(HERE/'C3_원판정_우선검토대상.csv')}
validation={r['unit_id'] for r in readcsv(HERE/'검증표본_관리자대조표.csv')}
units={r['unit_id']:r for r in readcsv(HERE/'원자료사본/eval/test/key/units.csv')}
locks={r['name'].lower():r for r in readcsv(HERE/'원자료사본/repos.lock','\t')}
extra=[r for r in truth if r['unit_id'] not in validation and (r['final']=='가능성 높음' or (r['final']=='아님' and r['unit_id'] in prior))]
assert len(extra)==75
random.Random(20261212).shuffle(extra)
folder=HERE/'C3_보완출처검토';packetdir=folder/'packets';packetdir.mkdir(parents=True,exist_ok=True)
manifest=[]
assignment={'created_at':stamp(),'purpose':'Additional C3 source-path evidence; not an added AI-agreement validation sample','rule':'Existing blinded protocol v1 C3 definitions; no label/performance scoring','start':'after assigned batch03 validation and required review corrections','execution_a':[],'execution_b':[],'quality_review':[]}
for i,r in enumerate(extra,1):
    pid=f'C3-{i:03d}';lock=locks[r['repo'].lower()];u=units[r['unit_id']]
    src=HERE/'고정코드'/lock['name'].replace('/','__')/r['file']
    lines=src.read_text(encoding='utf-8').splitlines();n=int(r['loop_line']);a=max(1,n-15);b=min(len(lines),max(n+35,int(r['call_line'])+12))
    packet=dict(packet_id=pid,repository=r['repo'],commit=lock['commit'],module_dir=lock['module_dir'],build_tags=lock['build_tags'],file=r['file'],loop_line=int(r['loop_line']),call_line=int(r['call_line']),column=int(u['col']),kind=u['kind'],callee=u['callee'],expression=u['expr'],source_sha256=sha(src),code_excerpt='\n'.join(f'{j}: {lines[j-1]}' for j in range(a,b+1)))
    p=packetdir/(pid+'.json')
    if p.exists():assert json.loads(p.read_text(encoding='utf-8'))==packet
    else:dump(p,packet)
    worker=['execution_a','execution_b','quality_review'][(i-1)%3];assignment[worker].append(pid)
    manifest.append(dict(packet_id=pid,unit_id=r['unit_id'],original_final=r['final'],original_source=r['how'],packet_sha256=sha(p),assigned_role=worker))
writecsv(folder/'관리자_대조표.csv',manifest)
af=folder/'배정기록.json'
if af.exists():
    old=json.loads(af.read_text(encoding='utf-8'))
    assert all(old[k]==assignment[k] for k in ['execution_a','execution_b','quality_review'])
else:dump(af,assignment)
(folder/'검토지침.txt').write_text('''C3 보완 출처 검토 — 기존 기준 v1 적용, 최종 라벨 제안 금지

목적: 추가 실행 표본과 별도로 공통 C3 기준 적용에 필요한 코드상 출처·강제 상한을 확인한다.
이 자료를 129개 합의 라벨 검증 표본에 추가하거나 AI 오류율 분모로 사용하지 않는다.
허용 자료: 자신의 C3-xxx 패킷, 지정 고정 커밋의 운영 코드, 이 지침, 기존 가림 검증자 지침.
관리자_대조표.csv, 기존 라벨·성능·이전 판정 근거는 읽지 않는다.

코드에 닫힌 고정 목록과 가변 출처에 강제된 B<20 상한을 구분한다. B=20은 작은 상한 제외에 포함하지 않는다.
DB·요청·외부 데이터가 출처이면 기본 증가 가능성을 두고, 임의의 상한을 가정하지 않는다.
설정 목록은 정적 배포 구성 제외 근거인지 가변 데이터인지 구분하고, 설정이라는 이유만으로 수치 상한을 증명했다고 하지 않는다.
특정 호출의 즉시 return/break와 반복문 전체 길이는 다른 근거다. 같은 루프의 다른 호출에 확대하지 않는다.
원 코드의 모든 확인 가능한 운영 생성/전달/변경 경로를 추적한다. 테스트·mock 호출은 운영 상한 근거로 쓰지 않는다.
한 호출처 또는 enum/UNIQUE 개수만으로 전체 상한을 결론 내리지 않는다. 저장소 안 운영 경로와 외부 라이브러리 사용 범위를 구분한다.
C1이 명백한 순수 변환이라면 그 코드 근거를 부가 기록할 수 있지만, 새 실행 검증을 했다고 표현하지 않는다.
구조 분석만 수행한다. 기존 함수 코드를 수정하거나 새로운 DB 테스트를 이 묶음에서 실행하지 않는다.

결과는 자기 역할의 results/C3-xxx.json에 저장한다.
필드: packet_id, C3 (O/X/uncertain), exclusion_kind, proven_bound (수치 또는 null), variable_source,
operating_entrypoints, evidence_files (고정 경로·줄·해시), checked_alternative_paths, assumptions,
C1_structural_observation, limitations, review_type='source_only', final_reference_label=null.
코드 연결이 부족하면 빈약한 상한 주장을 유지하지 말고 부족한 연결을 구체적으로 남긴다.
''',encoding='utf-8')
log('C3 추가 출처 검토75단위 패킷·배정 고정',{'units':75,'in_original_validation_sample':False,'validation_sample_unchanged':129})
print(json.dumps({'packets':75,'assignment_counts':{k:len(assignment[k]) for k in ['execution_a','execution_b','quality_review']}},ensure_ascii=False))

