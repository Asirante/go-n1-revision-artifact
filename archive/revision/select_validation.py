"""Freeze selection BEFORE additional label-validation results, using old strata."""
from prepare import *
import random,collections
truth=readcsv(SUP/'data/final_truth.csv');seed=20261210
pos=sorted([r for r in truth if r['how']=='AI 3개 일치' and r['final']=='가능성 높음'],key=lambda r:r['unit_id'])
neg=sorted([r for r in truth if r['how']=='AI 3개 일치' and r['final']=='아님'],key=lambda r:r['unit_id'])
assert (len(pos),len(neg))==(69,355)
selected=pos+random.Random(seed).sample(neg,60);random.Random(seed+1).shuffle(selected)
original=json.loads((R/'기존근거_상세경로.json').read_text(encoding='utf-8'));c3={r['unit_id'] for r in readcsv(R/'C3_기존구조음성_검토목록.csv')}
locks={r['name'].lower():r for r in readcsv(SUP/'provenance/repos.lock','\t')};admin=[];exec_rows=[]
packet_dir=HERE/'가림패킷';packet_dir.mkdir(exist_ok=True)
for i,r in enumerate(selected,1):
 pid=f'RV-{i:03d}';lock=locks[r['repo'].lower()];code=HERE/'고정코드'/lock['name'].replace('/','__')/r['file'];lines=code.read_text(encoding='utf-8').splitlines();lo=int(r['loop_line']);call=int(r['call_line']);start=max(1,lo-25);end=min(len(lines),max(lo,call)+35)
 # Code context only: do not pass old label, stratum, detector flags, or evidence verdicts.
 packet={'packet_id':pid,'repository':r['repo'],'commit':lock['commit'],'file':r['file'],'loop_line':lo,'call_line':call,'module_dir':lock['module_dir'],'build_tags':lock['build_tags'],'code_excerpt':'\n'.join(f'{j}: {lines[j-1]}' for j in range(start,end+1)),'full_source_sha256':sha(code),'instructions':'검증 프로토콜 v1의 C1~C4와 실행 도달 여부를 원 코드·실제 로그로 확인. 호출/간접 경로의 전체 코드는 고정 커밋에서 추가 확인. 실행 실패나 증거 부족을 음성으로 처리하지 말 것.'}
 dump(packet_dir/(pid+'.json'),packet)
 admin.append({'packet_id':pid,'unit_id':r['unit_id'],'case_id':r['case_id'],'repo':r['repo'],'original_consensus_label':r['final'],'sampling_probability':1 if r['final']=='가능성 높음' else 60/355,'in_A':bool(r['a_stratum']),'in_B':r['in_B']=='1','existing_C3_negative':r['unit_id'] in c3,'existing_run_candidates':len(original[r['unit_id']]['runs']),'packet_sha256':sha(packet_dir/(pid+'.json'))})
 exec_rows.append({'packet_id':pid,'status':'미착수','C1':'','C2':'','C3':'','C4':'','verification_label':'','execution_log':'','coverage_evidence':'','source_evidence':'','harness_sha256':'','toolchain':'','model_identifier':'','blindness':'','failure_reason':'','review_notes':''})
selection={'version':'validation-selection-v1','created_at':stamp(),'seed':seed,'method':'all 69 consensus positives + 60/355 simple random sample of consensus negatives; randomized packet ordering with seed+1','unit':'original call unit; shared-loop execution may be reused, outcomes remain per call','population_read_consensus':424,'excluded_repeated_write':56,'positive_selected':69,'negative_selected':60,'selected_total':129,'sample_loops':len({r['case_id'] for r in selected}),'B_positive_selected':sum(r['in_B']=='1' and r['final']=='가능성 높음' for r in selected),'B_negative_selected':sum(r['in_B']=='1' and r['final']=='아님' for r in selected),'frozen_truth_sha256':sha(SUP/'data/final_truth.csv'),'interpretation':'This session knows past labels and results; prepared packets have no old labels/detector flags, but no blinded operator has yet performed validation. Sampling freeze is prospective to additional validation, not retrospective preregistration of the original study.','sample_size_rationale':'Positive census includes all 28 B consensus positives; 60 negatives is an initial workload allocation, not a guaranteed power or target error bound. No success-only replacements or outcome-based extension.'}
if (HERE/'검증표집_고정.json').exists():
 old=json.loads((HERE/'검증표집_고정.json').read_text(encoding='utf-8'));assert old['frozen_truth_sha256']==selection['frozen_truth_sha256']
else:dump(HERE/'검증표집_고정.json',selection)
writecsv(HERE/'검증표본_관리자대조표.csv',admin)
if not (HERE/'검증결과_입력대장.csv').exists():writecsv(HERE/'검증결과_입력대장.csv',exec_rows)
dump(packet_dir/'패킷목록.json',{'packet_ids':[r['packet_id'] for r in exec_rows],'protocol':'검증 프로토콜 v1','contains_previous_labels':False,'contains_detector_outputs':False})
assert all(not any(key in json.loads((packet_dir/(r['packet_id']+'.json')).read_text(encoding='utf-8')) for key in ['final','original_consensus_label','analyzer','stratum','sampling_probability']) for r in admin)
log('추가 검증 대상 사전 선정·가림 패킷 준비',selection);print(json.dumps(selection,ensure_ascii=False))
