import json,pathlib
b=pathlib.Path(__file__).resolve().parent
p=b/'packet_reviews.json'
r=json.loads(p.read_text())
r['packets']=[x for x in r['packets'] if x['packet_id'] in ['RV-001','RV-005','RV-008']]
def add(pid,decision,kind,why,observations,refs,limits,required=None):
 r['packets'].append({'packet_id':pid,'decision':decision,'evidence_type':kind,'justification':why,'observations':observations,'references':refs+['quality_review/independent_observations.json','quality_review/copy_integrity.json'],'limitations':limits,'required_next_steps':required or []})
add('RV-002','accepted_evidence','actual_app_execution_single_activity_type',
 'Real timeline service, SQLite/xorm repositories and real in-memory cache run six times. Target activity.go:133 coverage is N. Config ID3 is fetched once, subsequent target calls use cache; hidden vote entries are filtered only after designated call. This is valid narrow execution evidence, not sufficient evidence for a universal negative or all variable-type workloads.',
 {'N':[1,5,20],'repetitions':2,'target_calls':[1,5,20],'target_reads':[1,1,1],'distinct_argument_vectors':[1,1,1]},
 ['executor_a/RV-002/plan.json','executor_a/RV-002/harness.go.txt','executor_a/RV-002/n20_r1.log','executor_a/RV-002/n20_r2.cover'],
 ['All activities share valid activity type3. C2 distinct-argument scaling remains unresolved; no closed production cardinality bound proved.','Initial fixture ID format repair must remain recorded; no further repair inference.'],
 ['Retain proposed study classification unresolved unless additional valid independent evidence resolves variable activity-type behavior.'])
add('RV-003','unresolved','structure_only_with_direct_helper_execution',
 'Pinned fs.WithEntity only returns a field-setting option closure. Six direct helper/Apply tests pass, but the harness reconstructs a loop and never executes archive.go:625. This supports helper behavior only; it cannot prove designated original workflow reach.',
 {'direct_helper_runs':6,'original_callsite_reached':False,'original_callsite_coverage':[]},
 ['executor_a/RV-003/plan.json','executor_a/RV-003/harness.go.txt','executor_a/RV-003/n20_r2.log','quality_review/independent_callee_extracts.json'],
 ['No original archive workflow execution; no target I(N) or SQL observation window in that workflow.'],
 ['Keep structure_only; require a valid original archive-task fixture to claim original execution completion.'])
add('RV-004','accepted_evidence','actual_bounded_initialization_execution',
 'Unmodified controller.init executes the literal 17-channel list, skips Azure and reaches exact line89 block16 times in each of two independent processes. GetCompatibleChannelMeta is a closed switch over in-memory model lists. N20 was not fabricated by mutating the fixed list.',
 {'literal_source_size':17,'target_calls_per_process':16,'independent_processes':2,'target_read_SQL_by_closed_source':0},
 ['executor_a/RV-004/plan.json','executor_a/RV-004/harness.go.txt','executor_a/RV-004/n17_r1.cover','executor_a/RV-004/n17_r2.cover','quality_review/independent_callee_extracts.json'],
 ['This is fixed-source initialization, not N1/5/20 scaling. No separate DB-server trace was collected; zero target SQL is supported by closed callee source plus actual reach.'])
add('RV-006','accepted_evidence','actual_app_handler_execution',
 'Real admin handler and default-tag MySQL path run on the new localhost MySQL8.4 container, using a fresh per-process DB and actual schema/migrations. N valid collections are created through CreateCollection, Federation is enabled. Coverage and driver stacks show exact GetAPFollowers call/read N times; other handler reads are excluded.',
 {'N':[1,5,20],'repetitions':2,'target_calls':[1,5,20],'target_reads':[1,5,20],'distinct_argument_vectors':[1,5,20]},
 ['executor_a/RV-006/plan.json','executor_a/RV-006/harness.go.txt','executor_a/RV-006/n20_r2.log','executor_a/RV-006/n20_r2.cover','environment/격리DB_환경기록.json'],
 ['MaxBlogs=0 is a supported unlimited configuration; does not imply all deployments have no cap.','Minimal test rendering template replaces the downstream view asset only; middleware/session authentication is not an end-to-end tested path.','No follower rows needed for the valid read path; results do not establish all federation behaviors.'])
add('RV-007','accepted_evidence','actual_transaction_execution_result_method_target',
 'Real MySQL ApplyMemoMutation runs serializable transactions on valid author-owned bound attachments. Result wrapper delegates to actual mysql driver result; all six runs show N RowsAffected events with original memo_attachment.go:114 stack, each returning1. Surrounding SELECT/DELETE statements are kept outside target attribution.',
 {'N':[1,5,20],'repetitions':2,'target_calls':[1,5,20],'target_read_queries':[0,0,0]},
 ['executor_b/RV-007/plan.json','executor_b/copies/usememos__memos/store/db/mysql/blind_rv007_test.go','executor_b/RV-007/n20_r2.log','executor_b/RV-007/n20_r2.cover','environment/격리DB_환경기록.json'],
 ['Accepted unit is RowsAffected, not the surrounding read/delete mutation.','Direct DB method fixture has matching creator/content and default actor=MemoCreatorID; transport policy middleware is not tested.'])
add('RV-009','accepted_evidence','actual_transaction_helper_callsite_execution',
 'Actual PostgreSQL authorizePostgresAttachmentMutation runs with N valid author-owned public memos and matching expected content. Target line93 coverage and store.NullInt32Pointer coverage establish original callsite plus callee reach. Conversion has no SQL in pinned source; N preceding SELECTs are excluded.',
 {'N':[1,5,20],'repetitions':2,'target_calls':[1,5,20],'target_read_queries':[0,0,0],'surrounding_reads':[1,5,20]},
 ['executor_b/RV-009/plan.json','executor_b/copies/usememos__memos/store/db/postgres/blind_rv009_test.go','executor_b/RV-009/n20_r2.log','executor_b/RV-009/n20_r2.cover','environment/격리DB_환경기록.json','quality_review/independent_callee_extracts.json'],
 ['No-space branch is exercised. Pointer conversion for a valid nonnull input is structurally reviewed, not exercised by this fixture.','Direct enclosing authorization helper is executed; no claim of full attachment deletion API execution.'])
add('RV-010','accepted_evidence','actual_authenticated_handler_execution',
 'After one preserved idcodec initialization repair, real TopicList with a named active owner-role fixture and actual SQLite/GORM runs six times. Each topic has a valid distinct vote and two options. Exact target line92 coverage is N; stacks attribute only BuildVote reads: user vote-record lookup plus option lookup. Actual limit=N respects paging input.',
 {'N':[1,5,20],'repetitions':2,'target_calls':[1,5,20],'target_reads':[2,10,40],'distinct_argument_vectors':[2,10,40]},
 ['executor_b/RV-010/plan.json','executor_b/RV-010/repair.json','executor_b/RV-010/attempt1/n1_r1.log','executor_b/copies/mlogclub__bbs-go/internal/handlers/admin/blind_rv010_test.go','executor_b/RV-010/n20_r2.log','executor_b/RV-010/n20_r2.cover'],
 ['Handler gets current-user context directly; authorization middleware is outside observed execution.','Missing existing vote-record is normal application absence, not a failed query; this exercises authenticated nonvoter branch.','No universal pagination bound is inferred from N20 execution.'])
add('RV-011','unresolved','blocked_before_designated_call',
 'First runtime failed on SQLite dialect selection. One preserved repair changed setup to entsql.OpenDB. Second runtime panicked in ent.Client.Sql concrete driver assertion during pre-loop Tree before line294. No designated CheckRef reach or execution measurements exist.',
 {'successful_designated_call_runs':0,'repair_count':1,'second_failure_before_target':True},
 ['executor_b/RV-011/plan.json','executor_b/RV-011/attempt1/n1_r1.log','executor_b/RV-011/repair.json','executor_b/RV-011/n1_r1.log','executor_b/copies/sysadminsmedia__homebox/backend/internal/core/services/blind_rv011_test.go','quality_review/independent_callee_extracts.json'],
 ['Static CheckRef existence query is not execution completion. The requested one-repair budget is exhausted.'],
 ['Retain unresolved. A future separately authorized attempt needs instrumentation compatible with concrete Ent SQL driver assumptions.'])
add('RV-012','unresolved','auxiliary_alternate_configuration_execution',
 'Six alternate-harness runs reach original addPost callsite and EmailSubsEnabled with q=d=N using valid per-post destination aliases. However empty requested build tags select database-no-sqlite.go; harness directly constructs a SQLite datastore bypassing supported production DB initialization, and test-only go.mod replaces required sqlite3 v1.14.28 with cached v1.14.32. These traces are not accepted as pinned supported-production execution completion.',
 {'auxiliary_N':[1,5,20],'auxiliary_repetitions':2,'auxiliary_target_reads':[1,5,20],'auxiliary_distinct_argument_vectors':[1,5,20],'supported_pinned_configuration_complete':False},
 ['executor_b/RV-012/plan.json','executor_b/RV-012/plan_amendment.json','executor_b/RV-012/repair.json','executor_b/RV-012/go.mod.original','executor_b/copies/writefreely__writefreely/blind_rv012_test.go','executor_b/RV-012/n20_r2.log','executor_b/RV-012/n20_r2.cover'],
 ['Preserve auxiliary observations without promoting them to protocol execution completion.','No negative conclusion follows from configuration mismatch; actual supported default build requires MySQL path.'],
 ['Retain unresolved; a future separately authorized supported-default-build MySQL fixture can resolve the configuration gap.'])
r['packets'].sort(key=lambda x:x['packet_id'])
for row in r['packets']:
    group='executor_a' if int(row['packet_id'][3:])<=6 else 'executor_b'
    row['references'].append(f'{group}/{row["packet_id"]}/result.json')
    row['references']=list(dict.fromkeys(row['references']))
    row['final_result_consistency_review']='Reviewed executor result.json after runtime/source audit; consistent with the narrow evidence and unresolved limitations. No required correction.'
    row['verification_basis']=row['evidence_type']
    row['protocol_compliance']='Evidence accepted only within stated branch and limitations; final study classification remains separate.'
    if row['packet_id']=='RV-002': row['protocol_compliance']='Original callsite execution accepted; distinct-type positive-growth conditions remain unresolved.'
    if row['packet_id']=='RV-003': row['protocol_compliance']='Original callsite not executed; structure_only supplemental evidence, not execution completion.'
    if row['packet_id']=='RV-004': row['protocol_compliance']='Source-defined fixed-list exception; actual bounded initialization reached, no synthetic N1/5/20 experiment.'
    if row['packet_id'] in ['RV-011','RV-012']: row['protocol_compliance']='Not accepted as prescribed supported-configuration target execution completion; see blockers.'
r['remaining_packets']=[]
r['global_limits']=['Evidence acceptance is not final study-label adjudication.','C3 growth and C4 semantic batching conditions must remain separately stated; observed N20 alone establishes neither a universal upper bound nor semantics preservation.','All source integrity checks compare production Go only; RV012 dependency manifest departure is explicitly excluded from exact-environment acceptance.','No old labels, study outputs or administrator mappings read. Syntax-only ambiguity clarification and new environment logs were authorized.','Exact model snapshot unknown.']
p.write_text(json.dumps(r,indent=2,ensure_ascii=False))
print('Saved 12 packet evidence decisions; no final study labels assigned.')
