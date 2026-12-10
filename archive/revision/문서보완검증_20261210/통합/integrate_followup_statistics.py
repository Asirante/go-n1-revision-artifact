"""Gate followup label/statistic integration on hashed quality approvals.

All writes are confined to this new integration folder. Existing original and
revision truth remain read-only. Source-only followups never resolve audit units.
"""
from pathlib import Path
from collections import Counter
import argparse,csv,hashlib,json,math,os,re,shutil,subprocess,sys

DEST=Path(__file__).resolve().parent
F=DEST.parent
H=F.parent
OLD=H/'최종통합'
SUP=H.parent.parent.parent/'투고준비_20261101/04_재현자료_보관용/보충자료'
PRIMARY_PACKETS={'RV-011','RV-041','RV-044','RV-046','RV-066','RV-109'}
EXCLUDED_CURRENT_PACKETS={'RV-015','RV-119','RV-084','RV-054','RV-076','RV-086','RV-113','RV-117'}
LABELS={'양성':'가능성 높음','가능성 높음':'가능성 높음','음성':'아님','아님':'아님',
        '반복쓰기':'반복 쓰기','반복 쓰기':'반복 쓰기'}
sys.dont_write_bytecode=True
sys.path.insert(0,str(H))
import summarize_revised_statistics as summary_util
import build_revision_uncertainty as uncertainty_util
from build_stage_statistical_audit import independently_sum

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def write_csv(path,rows):
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w',encoding='utf-8-sig',newline='') as handle:
        w=csv.DictWriter(handle,fieldnames=fields);w.writeheader();w.writerows(rows)
def require(condition,message):
    if not condition:raise ValueError(message)
def current_snapshot():
    paths={f'previous_data/{p.name}':p for p in (OLD/'data').iterdir() if p.is_file()}
    paths.update(original_truth=SUP/'data/final_truth.csv',
                 previous_ledger=OLD/'최종판정대장.csv',
                 previous_comparison=OLD/'원판정_새근거_대조대장.csv',
                 frozen_design=H/'검증표집_고정.json')
    return {name:dict(path=str(p.resolve()),sha256=sha(p)) for name,p in paths.items()}
def copy_data(source,target,truth):
    target.mkdir(parents=True,exist_ok=True)
    for p in source.iterdir():
        if p.is_file() and p.name!='final_truth.csv':shutil.copy2(p,target/p.name)
    write_csv(target/'final_truth.csv',truth)
def validate_preserved(original,rows):
    a={r['unit_id']:r for r in original};b={r['unit_id']:r for r in rows}
    require(len(a)==len(original)==len(rows)==len(b) and set(a)==set(b),'Unit frame changed.')
    require(all(list(r)==list(original[0]) for r in rows),'Truth columns changed.')
    require(all(r[k]==a[u][k] for u,r in b.items() for k in r if k not in ('final','how')),
            'Sampling, prediction, original AI or other protected column changed.')
def validate_reused_execution(result):
    require(result.get('original_callsite_reached_in_retained_execution') is True and
            result.get('new_independent_experiment_count')==0 and
            result.get('new_application_executions')==0 and
            result.get('count_as_new_execution_success') is False,
            'Reused evidence must explicitly preserve zero new independent executions.')
    packet=json.loads((H/'가림패킷'/f"{result['packet_id']}.json").read_text(encoding='utf-8'))
    runs=result['runs'];require(len(runs)==6 and {(r['N'],r['repetition']) for r in runs}==
        {(n,rep) for n in (1,5,20) for rep in (1,2)},'Reused evidence lacks all six retained runs.')
    checked=[]
    def verify(item):
        path=(H/Path(item['file_relative_to_H'].replace('\\','/'))).resolve()
        require(path.is_relative_to(H.resolve()) and path.is_file() and sha(path)==item['sha256'],
                'Retained evidence hash mismatch: '+item['file_relative_to_H'])
        checked.append(dict(path=str(path),sha256=item['sha256']))
        return path
    for run in runs:
        require(run.get('pass') is True,'Retained application run did not pass.')
        paths=[verify(e) for e in run['evidence']]
        coverage=[p for p in paths if p.suffix=='.cover']
        raw=run['callsite_coverage'];match=re.match(r'(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$',raw)
        require(len(coverage)==1 and raw in coverage[0].read_text(encoding='utf-8').splitlines() and
                match is not None and match[1].endswith(packet['file']) and
                int(match[2])<=packet['call_line']<=int(match[3]) and int(match[4])==run['N'],
                'Retained coverage does not prove the designated original callsite count.')
    verify(result['source_review'])
    for item in result['evidence']:verify(item)
    sources=result['source_evidence'];require(bool(sources),'No pinned source evidence for reuse.')
    for item in sources:
        path=(F/'source_review'/Path(item['local_copy'].replace('\\','/'))).resolve()
        require(path.is_relative_to((F/'source_review').resolve()) and path.is_file() and
                sha(path)==item['sha256'] and item['commit']==packet['commit'],
                'Reused pinned source hash/commit mismatch.')
        checked.append(dict(path=str(path),sha256=item['sha256']))
    require(any(s['path']==packet['file'] and s['sha256']==packet['full_source_sha256'] for s in sources),
            'Reused designated source differs from frozen packet.')
    return dict(retained_run_count=6,source_packet=result['source_packet'],
                all_evidence_hashes_verified=True,original_callsite_coverage_verified=True,
                new_independent_experiments=0,evidence_hashes=checked)
def approval_entries(path,allowed_extra):
    if not path.is_file():raise FileNotFoundError('실행 대기: 품질승인 파일이 없습니다: '+str(path))
    document=json.loads(path.read_text(encoding='utf-8-sig'))
    rows=document['entries'];require(isinstance(rows,list),'Approval entries must be a list.')
    rows=[dict(r) for r in rows]
    require(len({r['packet_id'] for r in rows})==len(rows),'Duplicate approval packet.')
    for row in rows:
        if row['packet_id']!='RV-109':continue
        exception_path=F/'quality_review/RV-109_관리자_예외판단.json'
        if not exception_path.exists():
            require(row.get('accepted') is not True,'RV-109 requires explicit administrator exception evidence.')
            continue
        exception=json.loads(exception_path.read_text(encoding='utf-8-sig'))
        require(exception.get('packet_id')=='RV-109' and
                exception.get('result_sha256')==row['result_sha256'] and
                exception.get('decision')=='accept_limited_execution_and_C4_evidence' and
                exception.get('strict_I_protocol_success') is False,
                'RV-109 administrator exception is incompatible with approved result.')
        row.update(accepted=True,original_quality_accepted=row.get('accepted'),
                   strict_protocol_success=False,generic_I_protocol_success=False,
                   acceptance_scope='post_result_administrator_exception_for_execution_and_C4_only',
                   administrator_exception_file=str(exception_path),
                   administrator_exception_sha256=sha(exception_path),
                   administrator_exception=exception)
    accepted=[r for r in rows if r.get('accepted') is True]
    require(not ({r['packet_id'] for r in accepted}&EXCLUDED_CURRENT_PACKETS),
            'Deferred, source-only or excluded supplemental-scope cases must not enter cumulative acceptance.')
    extras={r['packet_id'] for r in accepted}-PRIMARY_PACKETS-set(allowed_extra)
    require(not extras,'Root confirmation required for additional accepted packets: '+','.join(sorted(extras)))
    applied=[];not_applied=[]
    for row in accepted:
        result_path=(F/row['result_file']).resolve()
        require(result_path.is_relative_to(F.resolve()),'Approved evidence must stay under followup folder.')
        require(result_path.is_file() and sha(result_path)==row['result_sha256'],
                'Approved result missing or hash changed: '+row['packet_id'])
        result=json.loads(result_path.read_text(encoding='utf-8-sig'))
        require(result['packet_id']==row['packet_id'],'Approved packet/result mismatch.')
        status=result.get('status')
        reuse_statuses=('existing_execution_evidence_reused','existing_execution_plus_source_evidence_accepted')
        proposal_status='execution_evidence_complete_proposed'
        if status==proposal_status:
            quality_path=(F/row.get('quality_review_file','')).resolve()
            require(quality_path.is_relative_to(F.resolve()) and quality_path.is_file() and
                    sha(quality_path)==row.get('quality_review_sha256'),
                    'Proposed execution needs a separate immutable quality-review artifact.')
            quality=json.loads(quality_path.read_text(encoding='utf-8-sig'))
            require(quality.get('accepted') is True and quality.get('packet_id')==row['packet_id'] and
                    quality.get('result_sha256')==row['result_sha256'] and
                    quality.get('result_file')==row['result_file'],
                    'Quality review does not approve this exact proposed execution result.')
        if status not in ('execution_complete',proposal_status)+reuse_statuses:
            not_applied.append(dict(packet_id=row['packet_id'],reason='Source-only or incomplete execution remains audit-unresolved.'))
            continue
        reuse_check=validate_reused_execution(result) if status in reuse_statuses else None
        label=LABELS.get(row.get('recommended_label',result.get('proposed_label')))
        require(label is not None,'Approved execution has no definite proposed label: '+row['packet_id'])
        applied.append(dict(row,label=label,result_path=str(result_path),
                            executor_proposed_label=result.get('proposed_label'),
                            evidence_kind='existing_execution_reuse' if reuse_check else 'new_followup_execution',
                            reuse_verification=reuse_check,
                            criterion=result.get('proposed_label_basis',row.get('reason','')),
                            result_protocol_success=result.get('strict_protocol_success'),
                            result_execution_scope_exception=result.get('execution_scope_exception'),
                            result_limitations=result.get('limitations',[])))
    require(bool(applied),'No approved execution or verified execution reuse is available; no performance calculation.')
    return applied,not_applied
def calculate_stage(name,folder,truth):
    copy_data(OLD/'data',folder/'data',truth)
    stats=folder/'통계';stats.mkdir(exist_ok=True)
    command=[sys.executable,'-B',str(H/'recompute_revision.py'),'--data',str(folder/'data'),
             '--out',str(stats),'--revised-data']
    run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',
                       env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    dump(folder/'통계계산_실행.json',dict(command=command,exit_code=run.returncode,
                                      stdout=run.stdout,stderr=run.stderr))
    require(run.returncode==0,'Statistics failed: '+name+' '+run.stderr)
    summary=summary_util.summarize(folder/'data',stats)
    dump(folder/'원고용_재계산요약.json',summary)
    independent=independently_sum(folder/'data',stats)
    dump(folder/'독립단순합_검사.json',independent)
    dump(folder/'전체220행_독립단순합_검사.json',audit_all_220_points(folder/'data',stats))
    return summary,independent

def audit_all_220_points(data,stats):
    """Direct saved-weight sums, independent of loop/matrix implementation; no new CI formula."""
    truth=read(data/'final_truth.csv');b=[r for r in truth if r['in_B']=='1']
    dev=read(data/'reviewed_v3.csv')
    callkeys={(r['repo'].lower(),r['file'],int(r['loop_line']),int(r['line'])) for r in dev}
    loopkeys={k[:3] for k in callkeys}
    pos,neg,write='가능성 높음','아님','반복 쓰기'
    scenarios={'main','pending_negative','pending_positive','write_negative'}
    def label(r,scenario):
        if r['how'].startswith(('동적 미확정','재심 미확정')):
            return pos if scenario=='pending_positive' else neg if scenario=='pending_negative' else ''
        return neg if scenario=='write_negative' and r['final']==write else r['final']
    def check(actual,saved):
        expected=None if saved=='' else float(saved)
        require((actual is None and expected is None) or
                (actual is not None and expected is not None and math.isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-10)),
                'Independent full-table point sum mismatch: '+str((actual,saved)))
    saved_b=read(stats/'S7_B_표집반영_지표.csv');saved_a=read(stats/'S7_A_층화_정밀도.csv')
    require(len(saved_b)==216 and len(saved_a)==4,'Expected 216 B rows + 4 A rows.')
    keys={(r['domain'],r['scenario'],r['metric'],r['tool']) for r in saved_b}
    require(len(keys)==216 and {r['scenario'] for r in saved_a}==scenarios,'Duplicate or missing statistic keys.')
    for r in saved_b:
        x=[];y=[]
        for row in b:
            key=(row['repo'].lower(),row['file'],int(row['loop_line']),int(row['call_line']))
            if r['domain']=='exclude_same_call' and key in callkeys:continue
            if r['domain']=='exclude_same_loop' and key[:3] in loopkeys:continue
            lab=label(row,r['scenario']);w=float(row['weight']);pred=int(row[r['tool']])
            if r['metric']=='recall_difference':
                if lab==pos:x.append(w*(int(row['analyzer'])-pred));y.append(w)
            else:
                if lab==pos and pred:x.append(w)
                if (r['metric']=='recall' and lab==pos) or (r['metric']=='precision' and lab in (pos,neg) and pred):y.append(w)
        num,den=math.fsum(x),math.fsum(y);point=num/den if den else None
        check(num,r['numerator_B_scale']);check(den,r['denominator_B_scale']);check(point,r['estimate'])
        if r['metric']!='recall_difference' and (point is None or point in (0,1)):
            require(r['ci95_low']==r['ci95_high']=='','Undefined/boundary revised ratio CI must stay undefined.')
    a=[r for r in truth if r['a_stratum']=='likely'];allocation=Counter(r['repo'] for r in a)
    sizes=json.loads((data/'sample_meta.json').read_text(encoding='utf-8-sig'))['A']['strata_sizes']['likely']
    for r in saved_a:
        num=math.fsum(sizes[row['repo']]/allocation[row['repo']] for row in a if label(row,r['scenario'])==pos)
        den=math.fsum(sizes[row['repo']]/allocation[row['repo']] for row in a if label(row,r['scenario']) in (pos,neg))
        check(num,r['numerator']);check(den,r['denominator']);check(num/den if den else None,r['estimate'])
    matrix=json.loads((stats/'S7_통계검증.json').read_text(encoding='utf-8-sig'))
    require(matrix['matrix_formula_max_error']<1e-8,'Saved paired/two-phase matrix check failed.')
    return dict(B_rows_checked=216,A_rows_checked=4,total_rows_checked=220,
                every_saved_weight_numerator_denominator_and_point_matches=True,
                revised_boundary_CIs_remain_undefined=True,matrix_formula_max_error=matrix['matrix_formula_max_error'],
                CI_scope='Variance/paired intervals checked by existing S7 independent matrix identity; this additional check independently sums points and denominators only.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true',help='Requires hashed accepted quality approvals.')
    parser.add_argument('--approval',type=Path,default=F/'quality_review/approvals.json')
    parser.add_argument('--allow-additional',action='append',default=[],help='Only after explicit root confirmation.')
    parser.add_argument('--expected-approval-sha256',help='Final administrator-frozen approval digest.')
    args=parser.parse_args()
    before=current_snapshot()
    design=json.loads((H/'검증표집_고정.json').read_text(encoding='utf-8'))
    require(before['original_truth']['sha256']==design['frozen_truth_sha256'],'Original truth hash differs from frozen design.')
    snapshot=DEST/'입력스냅샷.json'
    if snapshot.exists():require(json.loads(snapshot.read_text(encoding='utf-8'))==before,'Prior inputs changed since preparation.')
    else:dump(snapshot,before)
    previous=read(OLD/'data/final_truth.csv')
    comparison=read(OLD/'원판정_새근거_대조대장.csv')
    ledger=read(OLD/'최종판정대장.csv')
    by_id={r['unit_id']:r for r in previous}
    cmp_by_packet={r['packet_id']:r for r in comparison if r['source']=='primary_validation'}
    ledger_by_packet={r['packet_id']:r for r in ledger if r['source']=='primary_validation'}
    require(set(cmp_by_packet)==set(ledger_by_packet) and len(cmp_by_packet)==design['selected_total'],
            'Frozen primary sample linkage is incomplete.')
    require(all(r['final_label']==by_id[r['unit_id']]['final'] for r in ledger),
            'Previous ledger/truth labels differ.')
    original_unknown={r['unit_id'] for r in cmp_by_packet.values() if not r['candidate_label']}
    if not args.execute:
        require(not (DEST/'통합완료_검증.json').exists(),'Integration already completed; preparation will not overwrite it.')
        (DEST/'data').mkdir(exist_ok=True)
        for path in (OLD/'data').iterdir():
            if path.is_file():shutil.copy2(path,DEST/'data'/path.name)
        dump(DEST/'계산준비_검증.json',dict(input_hashes_frozen=True,original_and_previous_truth_unchanged=True,
            all_primary_units_linked=len(cmp_by_packet),original_pending_units=len(original_unknown),
            statistics_calculated=False,awaiting_quality_approval=str(args.approval),
            source_only_policy='Keep audit candidates unresolved; only complete approved executions may update them.'))
        print('Prepared unchanged input copy; statistics are blocked until --execute and valid approvals.')
        return
    require(not (DEST/'통합완료_검증.json').exists(),'Completed integration exists; use a separately authorized new version.')
    require(bool(args.expected_approval_sha256),'Cumulative execution requires root-frozen approval SHA-256.')
    if args.expected_approval_sha256:
        require(args.approval.is_file() and sha(args.approval)==args.expected_approval_sha256,
                'Quality approval differs from the administrator-frozen SHA-256.')
    applied,skipped=approval_entries(args.approval,args.allow_additional)
    round_preparation=json.loads((DEST/'차수_준비메타.json').read_text(encoding='utf-8'))
    prior_ids={r['packet_id'] for r in round_preparation['old_accepted']}
    applied_ids={r['packet_id'] for r in applied}
    require(prior_ids<=applied_ids,'Previously approved nine cases must be preserved in cumulative analysis.')
    prior_truth=round_preparation['preserved_prior_truth']
    require(sha(H/prior_truth['path'])==prior_truth['sha256'],'Prior followup truth changed.')
    current_ids=applied_ids-prior_ids
    round_counts=dict(prior_round_accepted_units=len(prior_ids),current_round_accepted_units=len(current_ids),
        cumulative_accepted_units=len(applied),
        prior_round_new_execution_units=sum(r['packet_id'] in prior_ids and r['evidence_kind']=='new_followup_execution' for r in applied),
        prior_round_existing_execution_reuse_units=sum(r['packet_id'] in prior_ids and r['evidence_kind']=='existing_execution_reuse' for r in applied),
        current_round_new_execution_units=sum(r['packet_id'] in current_ids and r['evidence_kind']=='new_followup_execution' for r in applied),
        cumulative_new_execution_units=sum(r['evidence_kind']=='new_followup_execution' for r in applied),
        cumulative_existing_execution_reuse_units=sum(r['evidence_kind']=='existing_execution_reuse' for r in applied),
        current_round_accepted_packets=sorted(current_ids),prior_round_accepted_packets=sorted(prior_ids),
        execution_unit_count_is_not_process_count=True,excluded_current_packets=sorted(EXCLUDED_CURRENT_PACKETS))
    new_execution_count=sum(r['evidence_kind']=='new_followup_execution' for r in applied)
    reuse_count=sum(r['evidence_kind']=='existing_execution_reuse' for r in applied)
    approval_digest=sha(args.approval)
    revised=[dict(r) for r in previous];rev_by_id={r['unit_id']:r for r in revised}
    integration_changes=[]
    for item in applied:
        packet=item['packet_id'];require(packet in cmp_by_packet,'Approved packet not in original primary sample.')
        cmp=cmp_by_packet[packet];leg=ledger_by_packet[packet];unit=cmp['unit_id']
        require(unit in original_unknown,'Followup can only resolve a previously pending primary unit.')
        require(leg['unit_id']==unit,'Packet/unit mismatch between previous ledgers.')
        old=dict(rev_by_id[unit]);is_reuse=item['evidence_kind']=='existing_execution_reuse'
        evidence_name='후속 기존 실행 근거 재연결' if is_reuse else '후속 실행 검증'
        how=evidence_name+'(과거결과 열람·AI보조): '+packet
        rev_by_id[unit]['final']=item['label'];rev_by_id[unit]['how']=how
        cmp.update(candidate_label=item['label'],final_label=item['label'],
                   final_integration_approved='true',followup_result_file=item['result_file'],
                   followup_result_sha256=item['result_sha256'],followup_quality_accepted='true',
                   final_change_category='후속 실행 확인·원판정 유지' if cmp['original_label']==item['label'] else '후속 실행 확인·공통 운영기준 불일치')
        leg.update(final_label=item['label'],final_how=how,verification_status=evidence_name+'·품질검토 승인',
                   primary_candidate_unresolved='0',followup_result_file=item['result_file'],
                   followup_result_sha256=item['result_sha256'],followup_quality_accepted='true',
                   label_changed=str(leg['original_label']!=item['label']).lower(),
                   followup_criterion=item['criterion'],
                   followup_strict_protocol_success=json.dumps(item.get('strict_protocol_success',item.get('result_protocol_success'))),
                   followup_quality_metadata=json.dumps({k:v for k,v in item.items()
                       if k not in ('label','result_path','criterion')},ensure_ascii=False),
                   change_cause=evidence_name+'와 공통 운영기준 적용; 독립 전문가 판정 아님')
        integration_changes.append(dict(packet_id=packet,unit_id=unit,previous_final=old['final'],
            followup_final=item['label'],label_changed=old['final']!=item['label'],
            previous_how=old['how'],followup_how=how,result_sha256=item['result_sha256'],
            quality_approval_and_scope={k:v for k,v in item.items() if k not in ('label','result_path','criterion')}))
    remaining={r['unit_id'] for r in cmp_by_packet.values() if not r['candidate_label']}
    require(len(remaining)+len(applied)==len(original_unknown),'Resolution accounting failed.')
    validate_preserved(previous,revised)
    write_csv(DEST/'원판정_새근거_대조대장.csv',comparison)
    write_csv(DEST/'최종판정대장.csv',ledger)
    dump(DEST/'후속적용_원장.json',dict(approval_file=str(args.approval),approval_sha256=approval_digest,
         applied=integration_changes,source_only_or_incomplete_not_applied=skipped,
          round_counts=round_counts,
         original_unresolved_unit_ids=sorted(original_unknown),remaining_unresolved_unit_ids=sorted(remaining)))
    stages={'main':(DEST,revised)}
    for key,units in [('strict_remaining_unresolved',remaining),('anchored_original_unresolved',original_unknown)]:
        rows=[dict(r) for r in revised]
        for row in rows:
            if row['unit_id'] in units:
                row['final']='';row['how']='재심 미확정: '+key
        validate_preserved(previous,rows)
        folder_name='민감도_추가검증미확정제외' if key=='strict_remaining_unresolved' else '민감도_원미확정집합고정제외'
        stages[key]=(DEST/folder_name,rows)
    protocol_context=None
    if any(item['packet_id']=='RV-109' for item in applied):
        protocol_root=DEST/'민감도_RV109_프로토콜제외';protocol_root.mkdir(exist_ok=True)
        unit109=cmp_by_packet['RV-109']['unit_id']
        protocol_main=[dict(r) for r in revised]
        for row in protocol_main:
            if row['unit_id']==unit109:
                row['final']=by_id[unit109]['final'];row['how']=by_id[unit109]['how']
        require(rev_by_id[unit109]['final']==by_id[unit109]['final'],
                'RV-109 no-point-change assumption fails; explicit review is required.')
        protocol_cmp=[dict(r) for r in comparison]
        protocol_ledger=[dict(r) for r in ledger]
        for row in protocol_cmp:
            if row['packet_id']=='RV-109' and row['source']=='primary_validation':
                row.update(candidate_label='',final_label=by_id[unit109]['final'],
                           followup_quality_accepted='false_for_strict_protocol_sensitivity',
                           final_change_category='generic I protocol sensitivity: remains unresolved')
        for row in protocol_ledger:
            if row['packet_id']=='RV-109' and row['source']=='primary_validation':
                row.update(final_label=by_id[unit109]['final'],final_how=by_id[unit109]['how'],
                           primary_candidate_unresolved='1',verification_status='I 프로토콜 보수 분석·미해결·원 참조 유지',
                           followup_quality_accepted='false_for_strict_protocol_sensitivity')
        write_csv(protocol_root/'원판정_새근거_대조대장.csv',protocol_cmp)
        write_csv(protocol_root/'최종판정대장.csv',protocol_ledger)
        copy_data(OLD/'data',protocol_root/'data',protocol_main)
        protocol_unknown=remaining|{unit109}
        protocol_strict=[dict(r) for r in protocol_main]
        for row in protocol_strict:
            if row['unit_id'] in protocol_unknown:
                row['final']='';row['how']='재심 미확정: RV109 strict protocol sensitivity'
        validate_preserved(previous,protocol_main);validate_preserved(previous,protocol_strict)
        stages['protocol_exclude_RV109_remaining_unresolved']=(protocol_root/'민감도_추가검증미확정제외',protocol_strict)
        protocol_context=dict(root=protocol_root,unresolved=protocol_unknown)
    summaries={};independent={};table=[];atable=[]
    for name,(folder,rows) in stages.items():
        folder.mkdir(exist_ok=True)
        summaries[name],independent[name]=calculate_stage(name,folder,rows)
        for tool,values in summaries[name]['B_tools'].items():
            p,r=values['precision'],values['recall'];d=values.get('recall_difference',{})
            table.append(dict(stage=name,tool=tool,raw_TP=values['raw_true_positives'],
                raw_FP=values['raw_read_detections']-values['raw_true_positives'],
                raw_FN=values['raw_false_negatives'],raw_read_detections=values['raw_read_detections'],
                weighted_TP=p['numerator_B_scale'],weighted_read_detection=p['denominator_B_scale'],
                weighted_positive=r['denominator_B_scale'],precision=p['estimate'],
                precision_ci95_low=p['ci95_low'],precision_ci95_high=p['ci95_high'],
                recall=r['estimate'],recall_ci95_low=r['ci95_low'],recall_ci95_high=r['ci95_high'],
                analyzer_minus_tool_recall=d.get('estimate',''),difference_ci95_low=d.get('ci95_low',''),
                difference_ci95_high=d.get('ci95_high','')))
        atable.append(dict(stage=name,**summaries[name]['A_weighted']['main'],
                           raw_TP=summaries[name]['A_unweighted']['k'],raw_read_denominator=summaries[name]['A_unweighted']['n']))
    write_csv(DEST/'전체도구_주지표_쌍체구간.csv',table)
    write_csv(DEST/'A_단계별_정밀도.csv',atable)
    previous_strict=independently_sum(OLD/'민감도_추가검증미확정제외/data',OLD/'민감도_추가검증미확정제외/통계')
    require(independent['anchored_original_unresolved']==previous_strict,
            'Anchored original-pending sensitivity differs from previous fixed-pending analysis.')
    bounds=uncertainty_util.build(DEST,H/'검증표집_고정.json',H/'원자료사본/eval/compare/out/status.tsv')
    bounds['provenance_stress_policy'].update(
        historical_frozen_set_preserved=True,current_round_resolved_member='RV-012',
        limitation='초기 과거 실행의 하네스 출처 한계를 대상으로 정했던 RV007/008/009/012 고정 스트레스 집합을 비교 가능성 때문에 유지한다. RV012는 이번 해시 고정 실행 근거로 해결되었으며 현재 미확정이나 현재 근거 부족으로 분류하지 않는다.')
    bounds['followup_quality_approval_sha256']=approval_digest
    bounds['followup_audit_policy']='Only approved actual followup execution or hash-verified original-call evidence reuse resolves primary audit candidates; reuse is not a new independent experiment; source-only cases remain unresolved; all 129 selections and stratum weights retained.'
    dump(DEST/'불확실성_조건부외측범위.json',bounds)
    if protocol_context is not None:
        protocol_root=protocol_context['root']
        protocol_main_points=independently_sum(protocol_root/'data',DEST/'통계')
        require(protocol_main_points==independent['main'],'RV109 strict protocol restoration changed main points.')
        protocol_bounds=uncertainty_util.build(protocol_root,H/'검증표집_고정.json',H/'원자료사본/eval/compare/out/status.tsv')
        protocol_bounds['provenance_stress_policy']=dict(bounds['provenance_stress_policy'])
        protocol_bounds['protocol_sensitivity']='RV-109 removed from accepted set and restored to unresolved audit set; its original NEG main label is retained.'
        dump(protocol_root/'불확실성_조건부외측범위.json',protocol_bounds)
        protocol_difference=dict(packet_id='RV-109',main_point_estimates_unchanged=True,
            accepted_set_primary_resolved=len(cmp_by_packet)-len(remaining),
            protocol_strict_primary_resolved=len(cmp_by_packet)-len(protocol_context['unresolved']),
            accepted_set_primary_unresolved=len(remaining),
            protocol_strict_primary_unresolved=len(protocol_context['unresolved']),
            selected_primary_frame=len(cmp_by_packet),
            accepted_set_audit=bounds['audit_disagreement'],
            protocol_strict_audit=protocol_bounds['audit_disagreement'],
            strict_remaining_metrics=independent['strict_remaining_unresolved'],
            strict_protocol_remaining_metrics=independent['protocol_exclude_RV109_remaining_unresolved'],
            limitation='The main acceptance is a disclosed post-result administrator exception for execution+C4 evidence, not success under generic I=N/kN. This sensitivity retains the same original selection frame and weights.')
        dump(DEST/'RV109_프로토콜민감도_차이.json',protocol_difference)
    original_truth=read(SUP/'data/final_truth.csv')
    original_by_unit={r['unit_id']:r for r in original_truth}
    transitions=Counter((original_by_unit[r['unit_id']]['final'],r['final']) for r in revised
                        if original_by_unit[r['unit_id']]['final']!=r['final'])
    primary_transitions=Counter((r['original_label'],r['candidate_label']) for r in cmp_by_packet.values())
    compatibility_report=dict(
        source_truth_sha256=before['original_truth']['sha256'],
        previous_revised_truth_sha256=before['previous_data/final_truth.csv']['sha256'],
        revised_truth_sha256=sha(DEST/'data/final_truth.csv'),
        source_truth_unchanged=True,previous_revised_truth_unchanged=True,
        reviewed_units=len(ledger),label_changes=sum(transitions.values()),
        change_transitions={a+' → '+(b or '미확정'):n for (a,b),n in transitions.items()},
        verification_status_counts=dict(Counter(r['verification_status'] for r in ledger)),
        primary_unresolved_count=len(remaining),primary_resolved_count=len(cmp_by_packet)-len(remaining),
        primary_common_rule_transitions=[dict(original_label=a,candidate_label=b,count=n)
                                         for (a,b),n in primary_transitions.items()],
        preserved_originals_when_validation_inconclusive=sum(bool(rev_by_id[u]['final']) for u in remaining),
        original_dynamic_pending=sum(r['how'].startswith('동적 미확정') for r in revised),
        new_pending=sum(r['how'].startswith('재심 미확정') for r in revised),
        all_sampling_prediction_and_original_AI_columns_preserved=True,
        independent_expert_review=False,administrator_blinded=False,
        approved_followup_units=len(applied),approved_followup_executions=new_execution_count,
        approved_existing_execution_reuse_units=reuse_count,quality_approval_sha256=approval_digest,
        new_independent_experiments_not_inferred_from_unit_count=True,
        strict_protocol_success_is_distinct_from_evidence_acceptance=True,
        protocol_status_by_packet={r['packet_id']:r.get('strict_protocol_success',r.get('result_protocol_success')) for r in applied},
        source_only_followups_resolve_primary=False,
        round_counts=round_counts,legacy_approved_followup_counts_are_cumulative=True,
        limitations=['기존 주 통합을 보존한 과거결과 열람 후속 검증·통합이다.',
            '공통 운영기준 불일치를 확정 AI 오류율로 해석하지 않는다.',
            '출처만 검토한 사례는 primary 성공·일치로 추가하지 않고 미해결로 유지한다.',
            '잔여 미해결 제외는 비무작위 민감도 분석이며 원 미해결집합 고정 제외를 별도로 제공한다.'])
    dump(DEST/'최종통합_검증.json',compatibility_report)
    verification=dict(approved_followup_units=len(applied),approved_new_execution_units=new_execution_count,
        approved_existing_execution_reuse_units=reuse_count,primary_selected=len(cmp_by_packet),
        primary_resolved=sum(bool(r['candidate_label']) for r in cmp_by_packet.values()),
        primary_unresolved=len(remaining),original_anchor_unresolved=len(original_unknown),
        old_reference_truth_sha256=before['previous_data/final_truth.csv']['sha256'],
        original_truth_sha256=before['original_truth']['sha256'],followup_truth_sha256=sha(DEST/'data/final_truth.csv'),
        all_sampling_prediction_AI_and_nonlabel_columns_preserved=True,
        independent_point_sums_match_all_stage_statistics=True,computed_stage_count=len(stages),
        RV109_protocol_sensitivity_generated=protocol_context is not None,
        anchored_sensitivity_matches_previous_strict_points_and_intervals=True,
        original_and_previous_input_hashes_unchanged=(current_snapshot()==before),
        quality_approval_hash_unchanged=(sha(args.approval)==approval_digest),
        source_only_counted_as_execution=False,AI_error_rate_claimed=False,
        quality_scope_metadata_preserved=True,strict_protocol_success_claimed_from_acceptance_alone=False,
        round_counts=round_counts,all_220_saved_statistic_rows_independently_summed_each_stage=True,
        previous_followup_truth_unchanged=sha(H/prior_truth['path'])==prior_truth['sha256'],
        audit_disagreement=bounds['audit_disagreement'],
        interpretation_flags={name:s['interpretation_flags'] for name,s in summaries.items()},
        limitations=['After-results AI followup; no blinded human expert validation.',
          'Main retains unverified original labels; strict exclusion is nonrandom and not unbiased correction.',
          'Anchored sensitivity excludes the same original pending set even if followup resolved some.',
          'Disagreement under common operational criteria is not a confirmed original AI-error rate.',
          'Outer point bounds and sampling confidence intervals are different quantities.'])
    require(verification['original_and_previous_input_hashes_unchanged'],'Protected inputs changed.')
    require(verification['quality_approval_hash_unchanged'],'Approval changed during integration.')
    require(verification['previous_followup_truth_unchanged'],'Previous followup truth changed during integration.')
    for item in applied:
        require(sha(Path(item['result_path']))==item['result_sha256'],'Approved result changed during integration.')
        if item.get('quality_review_file'):
            require(sha(F/item['quality_review_file'])==item['quality_review_sha256'],'Quality review changed during integration.')
        if item.get('administrator_exception_file'):
            require(sha(Path(item['administrator_exception_file']))==item['administrator_exception_sha256'],
                    'Administrator exception changed during integration.')
    for name,(folder,_) in stages.items():
        for p in (OLD/'data').iterdir():
            if p.is_file() and p.name!='final_truth.csv':require(sha(folder/'data'/p.name)==sha(p),'Design input changed: '+name+'/'+p.name)
    dump(DEST/'통합완료_검증.json',verification)
    dump(DEST/'차수별_통합검증.json',dict(round_counts=round_counts,
        prior_followup_truth=prior_truth,previous_followup_truth_unchanged=True,
        application_execution_counts_source='../quality_review/current_round_execution_inventory.json',
        stats_calculated_after_root_frozen_approval=True,approval_sha256=approval_digest))
    print(json.dumps(dict(output=str(DEST),approved_followup_units=len(applied),
        approved_new_execution_units=new_execution_count,approved_existing_execution_reuse_units=reuse_count,
        primary_resolved=verification['primary_resolved'],primary_unresolved=len(remaining),
        preserved_inputs=True,all_independent_point_checks_passed=True),ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,KeyError) as error:
        print(str(error),file=sys.stderr);sys.exit(2)
