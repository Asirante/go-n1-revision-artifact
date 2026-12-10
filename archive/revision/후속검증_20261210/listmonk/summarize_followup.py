"""Summarize preserved original-call execution evidence; never edit study truth."""
from pathlib import Path
import hashlib,json,re,datetime
BASE=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    assert (BASE/'attempt1_status.json').exists(),'Execution has not completed.'
    freeze=json.loads((BASE/'execution_freeze.json').read_text(encoding='utf-8'))
    preservation=json.loads((BASE/'source_preservation.json').read_text(encoding='utf-8'))
    assert preservation['all_original_files_unchanged']
    assert sha(BASE/'plan.json')==freeze['plan_sha256']
    assert sha(BASE/'copies/knadh__listmonk/cmd/followup_validation_test.go')==freeze['harness_sha256']
    results=[]
    for packet,line,filename in [('RV-066',623,'cmd/campaigns.go'),('RV-109',201,'cmd/subscribers.go')]:
        runs=[]
        for n in (1,5,20):
            for rep in (1,2):
                stem=BASE/packet/f'n{n}_r{rep}'
                if not stem.with_suffix('.log').exists():continue
                events=[]
                for text in stem.with_suffix('.log').read_text(encoding='utf-8').splitlines():
                    if text.startswith('{'):
                        try:events.append(json.loads(text))
                        except json.JSONDecodeError:pass
                summary=[e for e in events if e.get('event')=='summary']
                target=[e for e in events if e.get('event')=='sql' and e.get('target') and e.get('read') and e.get('success')]
                distinct={json.dumps(e['args'],sort_keys=True) for e in target}
                blocks=[]
                coverage=stem.with_suffix('.cover')
                if coverage.exists():
                    for raw in coverage.read_text().splitlines()[1:]:
                        m=re.match(r'(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$',raw)
                        if m and m[1].endswith(filename) and int(m[2])<=line<=int(m[3]):
                            blocks.append(dict(start=int(m[2]),end=int(m[3]),count=int(m[4]),raw=raw))
                exact=[b for b in blocks if b['start']==line]
                reached=bool(exact) and all(b['count']>0 for b in exact)
                command=json.loads(stem.with_suffix('.command.json').read_text(encoding='utf-8'))
                cleanup=[e for e in events if e.get('event')=='cleanup']
                accepted=command['exit_code']==0 and len(summary)==1 and reached and bool(cleanup) and all(e['success'] for e in cleanup)
                if summary:
                    assert summary[0]['target_read_queries']==len(target)
                    assert summary[0]['distinct_target_read_args']==len(distinct)
                    assert all(b['count']==len(target) for b in exact)
                runs.append(dict(N=n,repetition=rep,accepted=accepted,summary=summary[0] if summary else None,
                    q=len(target),d=len(distinct),callsite_coverage_blocks=blocks,
                    designated_call_count=exact[0]['count'] if exact else None,
                    fixture=[e for e in events if e.get('event')=='fixture'],
                    non_target_sql_events=sum(e.get('event')=='sql' and not e.get('target') for e in events),
                    command_log=str(stem.with_suffix('.command.json').relative_to(BASE)),
                    log_sha256=sha(stem.with_suffix('.log')),cleanup=cleanup))
        complete=len(runs)==6 and all(r['accepted'] for r in runs)
        growth=[]
        if complete:
            assert len({r['summary']['pid'] for r in runs})==6
            for rep in (1,2):
                r={x['N']:x for x in runs if x['repetition']==rep}
                growth.append(dict(repetition=rep,q=[r[n]['q'] for n in (1,5,20)],d=[r[n]['d'] for n in (1,5,20)],
                    q_growth=r[20]['q']>=20 and r[20]['q']-r[1]['q']>=19 and r[5]['q']-r[1]['q']>=4,
                    d_growth=r[20]['d']>=20 and r[20]['d']-r[1]['d']>=19))
        positive_growth=complete and all(g['q_growth'] and g['d_growth'] for g in growth)
        payload=json.loads((BASE/packet/'packet.json').read_text(encoding='utf-8'))
        source=BASE/'copies/knadh__listmonk'/filename
        assert sha(source)==payload['full_source_sha256']
        record=dict(packet_id=packet,status='execution_complete' if complete else 'unresolved',
            C1=dict(value=True if positive_growth else None,basis='Actual original handler/callee stack + successful SELECT + exact designated-call coverage.'),
            C2=dict(value=True if positive_growth else None,basis='Distinct serialized real DB argument vectors in designated-call SQL.'),
            C3=dict(value=True,proven_bound=None,basis='RV066 request id list; RV109 persisted subscriber rows. No enforced B<20 in inspected supported path. Source scope only; no universal mathematical growth claim.'),
            C4=dict(structural_exclusion=(packet=='RV-109'),prefetch_equivalence_proven=False,
                basis='Original Core.ExportSubscribers captures last row id, uses id>previous and LIMIT, advances id after each batch; App.ExportSubscribers streams CSV and flushes each batch.' if packet=='RV-109' else
                'Original permission checks independently read campaign-list membership for each requested id before a separate analytics query; no writes/state advance observed in designated path. Permission-preserving prefetch implementation is not proven.'),
            proposed_label=('음성' if packet=='RV-109' else '양성') if positive_growth else '미확정',
            proposed_label_basis='C4 pagination/stream exclusion despite growing read SQL' if packet=='RV-109' and positive_growth else 'C1-C3 operational evidence with no observed listed C4 exclusion' if positive_growth else 'Execution evidence incomplete; do not treat as negative',
            not_final_study_label=True,blinded=False,human_expert_review=False,
            prior_results_exposed=True,repair_count=0,runs=runs,growth_checks=growth,
            observations=dict(run_count=len(runs),accepted_runs=sum(r['accepted'] for r in runs),
                q=[r['q'] for r in runs],d=[r['d'] for r in runs],
                designated_call_counts=[r['designated_call_count'] for r in runs]),
            command_log=[r['command_log'] for r in runs]+['build_tests.command.json',
                'build_bootstrap.command.json','bootstrap_create.command.json',
                'bootstrap_install.command.json','bootstrap_drop.command.json'],
            loop_accounting='N data batches plus one terminal empty fetch: designated C=I=N+1, not silently equated to N; exact coverage and SQL counts reported.' if packet=='RV-109' else 'N requested ids; exact designated-call block count independently compared with target SQL q.',
            source_hashes=dict(target=sha(source),expected=payload['full_source_sha256'],harness=freeze['harness_sha256'],
                               source_archive=freeze['archive_sha256'],test_binary=sha(BASE/'harness.test'),
                               all_pristine_files_preserved=True),
            plan_sha256=freeze['plan_sha256'],
            limitations=['After-results followup by an AI agent, not blinded or independent human validation.',
                'Only the supported local fixture path; authentication middleware and live concurrent permission changes outside observation.',
                'Original labels/statistics are untouched; proposed classification requires administrator integration.',
                'N109 iterator count includes terminal empty fetch; the strict I(N)=N checklist needs this explicit accounting exception.' if packet=='RV-109' else 'No proof of semantic equivalence for a proposed bulk permission query.'],
            evidence_files=[str(p.relative_to(BASE)) for p in (BASE/packet).iterdir() if p.is_file()]+[
                'plan.json','execution_freeze.json','pristine_source_hashes.json','source_preservation.json',
                'followup_test.go.txt','bootstrap.go.txt','toolchain_version.txt','execution_evidence_audit.json',
                'build_tests.command.json','build_tests.log','bootstrap_install.command.json','bootstrap_drop.command.json'],
            created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        dump(BASE/packet/'result.json',record)
        results.append(dict(packet_id=packet,status=record['status'],proposed_label=record['proposed_label'],growth=growth))
    dump(BASE/'followup_summary.json',dict(results=results,source_preserved=True,final_study_data_modified=False))
    print(json.dumps(results,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
