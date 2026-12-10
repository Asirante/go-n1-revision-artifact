import pathlib,json,hashlib,datetime,collections
b=pathlib.Path(__file__).resolve().parent
rows=json.loads((b/'assigned_summary.json').read_text(encoding='utf-8'))
out=b/'results';out.mkdir(exist_ok=True)
facts={}
def add(i,c,bound,kind,scope,source,entry,alt,assume,obs,limits,refs):
 facts[i]=dict(C3=c,proven_bound=bound,exclusion_kind=kind,bound_scope=scope,variable_source=source,operating_entrypoints=entry,checked_alternative_paths=alt,assumptions=assume,C1_structural_observation=obs,limitations=limits,refs=refs)
def ref(f,a,z=None,p=None):return(f,a,z or a,p)
add(1,'O',None,None,'Open plugin interface; no closed field-count bound proven',
 'The selected plugin supplies []ConfigField through UserConfigFields(); the schema renderer does not limit its length. Action/loading fields conditionally reach the selected Translate call.',
 ['UserPluginController.GetUserPluginConfig -> CallUserConfig -> matching plugin.UserConfigFields -> GetUserPluginConfigResp.SetConfigFields'],
 ['Pinned production search found the UserConfig interface and controller consumer, but no in-repository concrete UserConfigFields implementation that closes the plugin-provided list.','Admin SetConfigFields is a different receiver method and was not used as this target\'s bound.'],
 ['Treat the supported external plugin return value as an open external collection. This is not a claim that a particular installed plugin returns 20 or more fields.'],
 'No C1 classification assigned; this source review establishes the producer interface, not runtime translation behavior.',
 ['The installed plugin implementation is outside the pinned source. A specific plugin may use a fixed schema; no such closed schema is established here.'],
 [ref('internal/controller/user_plugin_controller.go',80,100),ref('plugin/user_config.go',22,38),ref('plugin/plugin.go',45,70)])
add(4,'X',1,'closed_application_configuration','Per selected route-middleware loop in the pinned application',
 'Route.middlewares starts empty; Middleware appends one function. Every production route construction found uses either zero or one Middleware call.',
 ['cmd/server/main.go registers the fixed route handlers; Router dispatches each Route.middlewares at router.go203.'],
 ['Searched all pinned production Middleware invocations and middlewares assignments. Agent has five separate routes with one CheckSign each; Deploy has four separate routes with one middleware each.','Router global middleware collection and its earlier loop are a different collection and target.'],
 ['Closed current application wiring, excluding external programs that import and repeatedly call the exported Route.Middleware API.'],
 'Callbacks differ; no blanket pure-call or DB-read determination is made.',
 ['The exported route construction API itself permits arbitrarily many appended middleware functions. Bound 1 is not a universal library contract.'],
 [ref('internal/server/route.go',9,51),ref('cmd/server/api/agent/handler.go',15,27),ref('cmd/server/api/deploy/handler.go',45,60),ref('cmd/server/main.go',122,135)])
add(7,'X',1,'closed_application_arguments','Per CheckCapability invocation on the pinned production call path',
 'CheckCapability iterates its variadic opts. The sole found production consumer passes exactly one WithRequiredCapabilities option.',
 ['FileManager thumbnail fallback -> m.fs.CheckCapability(ctx, uri, dbfs.WithRequiredCapabilities(NavigatorCapabilityGenerateThumb))'],
 ['Production search covers CheckCapability declarations, interface and consumers; no forwarding opts slice or additional production call was found.','Other dbfs methods also apply options but do not establish this selected call\'s count.'],
 ['Bound applies to visible application wiring, not arbitrary external implementations or callers of the exported filesystem interface.'],
 'For the observed producer, apply dispatches the option closure assigning requiredCapabilities; downstream navigation/database work is outside this selected apply call.',
 ['The variadic API has no intrinsic numeric limit. No execution or thumbnail workflow was performed in this review.'],
 [ref('pkg/filemanager/manager/thumbnail.go',61,86),ref('pkg/filemanager/fs/dbfs/options.go',33,54),ref('pkg/filemanager/fs/dbfs/options.go',126,131)])
add(10,'X',12,'closed_application_registry','Maximum registry length in the pinned application; selected DataInserted branch can visit a subset',
 'Twelve production package-init registrations populate initializers: ensureTables plus eleven source initializers. The registry is sorted and passed to InitData, then cleared after successful initialization.',
 ['server/main imports initialize; initialize/register_init blank-imports source/example and source/system; package init functions call RegisterInit; InitDB selects SqliteInitHandler.InitData.'],
 ['Searched RegisterInit calls and registry assignments in all pinned production Go. No request-driven registration loop was found.','Other database handlers consume the same registry but are not the selected SQLite line75.','The selected line75 is the DataInserted=true branch, distinct from success line83.'],
 ['Current compiled application imports and production init registrations are the scope; external code adding new initializer types is outside this closed wiring.'],
 'InitializerName on these concrete registrations returns names; no runtime C1 finding is claimed.',
 ['The exported RegisterInit API supports extension with distinct names; bound12 is application-specific, not an inherent API maximum.'],
 [ref('server/main.go',3,9),ref('server/initialize/register_init.go',1,10),ref('server/initialize/ensure_tables.go',13,24),ref('server/service/system/sys_initdb.go',71,90),ref('server/service/system/sys_initdb.go',98,145)])
add(13,'O',100,None,'Visible attachment HTTP/RPC operating paths; direct Store/driver calls do not impose this API bound',
 'Distinct memoIDs are derived from selected persisted attachment bindings. BatchDeleteAttachments accepts up to100 names; single deletion and update paths select one attachment.',
 ['BatchDeleteAttachments -> deleteAttachmentsAtomically -> Store.DeleteAttachmentsWithPolicy -> PostgreSQL DeleteAttachmentsWithPolicy -> authorizePostgresAttachmentMutation','DeleteAttachment uses a singleton; PostgreSQL UpdateAttachment uses singleton update.ID and the same authorization helper.'],
 ['Traced both helper callers (delete and update), normalized IDs and ValidateAttachmentMutationTargets deduplication.','The transport batch bound100 is enforced before loading selected attachments; one memo binding per attachment makes memoIDs no larger.','Store normalization validates positive/distinct IDs but adds no numeric cap.'],
 ['Transport upper bound100 does not meet B<20. DB/request provenance remains variable.'],
 'The selected Scan consumes the row returned by the immediately enclosing memo SELECT; no execution/query count is inferred.',
 ['The generic driver helper has no intrinsic cap;100 is scoped to observed API paths. Authorization/transaction ordering is not adjudicated as C4 here.'],
 [ref('server/api/v1/attachment_service.go',30,38),ref('server/api/v1/attachment_service.go',427,502),ref('server/api/v1/attachment_service.go',594,607),ref('store/attachment_delete.go',22,53),ref('store/attachment_delete.go',74,113),ref('store/db/postgres/attachment.go',218,249)])
add(16,'X',4,'closed_local_array','One updateEntryReadingTime invocation; selected nearest loop',
 'watchTimeScenarios is a local inferred-length array containing exactly YouTube, Nebula, Odysee and Bilibili scenarios.',
 ['updateEntryReadingTime creates the local array before ranging over scenario.shouldFetch.'],
 ['The local array has no input append or mutation path before the loop.','A matching scenario breaks after processing and can reduce visits. Entry/feed/user variability does not add scenarios.'],
 [],'The selected predicate is distinct from scenario.fetchFunc and store.GetReadTime later in the branch; no runtime DB finding assigned.',
 ['Bound4 is per entry processing invocation, not the outer number of feed entries.'],[ref('internal/reader/processor/reading_time.go',61,101)])
add(19,'O',None,None,'Project-key list in ScheduleExporter.load; query-local bound recorded separately',
 'ProjectExporter.load obtains persisted projects through GetAllProjects and appends them to ValueMap. ScheduleExporter iterates the loaded project keys. SQL GetAllProjects has LIMIT200, which is not B<20.',
 ['ExporterChain.Load orders dependencies and calls ProjectExporter.load and ScheduleExporter.load; getLoadedKeysInt reads Project ValueMap.'],
 ['Searched production GetAllProjects implementations: the pinned SqlDb implementation limits each fetch to200.','ValueMap/ExporterChain conversion preserves project-key cardinality. Load does not itself clear prior values, so the query-local200 is not asserted as a universal accumulated-state bound.','Fixed exporter type names do not bound the number of project instances.'],
 ['DB rows are the variable source; no need to assume unlimited rows to reject a small-bound exclusion.'],
 'Target is the store schedule-read operation for each project; no new runtime measurements.',
 ['Generic Store/custom exporter implementations and repeated Load state are not given an invented total bound.'],
 [ref('services/export/Project.go',9,17),ref('services/export/Exporter.go',197,234),ref('services/export/Exporter.go',324,354),ref('services/export/Exporter.go',474,502),ref('db/sql/project.go',26,39)])
add(22,'X',1,'operating_source_cardinality','Distinct affected users in one visible production DeleteMulti operation',
 'DeleteMulti builds a set of aliases.UserID. Its operating caller selects aliases by one authenticated principal ID through GetByUserAndKeyAndType; an empty ID returns an empty list.',
 ['SettingsHandler.actionDeleteAlias -> AliasService.GetByUserAndKeyAndType -> AliasRepository same-user WHERE -> AliasService.DeleteMulti -> affectedUsers loop'],
 ['Pinned production DeleteMulti search found this settings caller and service/interface declarations; no multi-user operational batch caller was found.','The alias count can grow, but all selected rows have the same UserID; distinct affectedUsers is <=1.','Delete(single alias) is a separate method and not relied on as the batch bound.'],
 ['Normal repository query honors the explicit nonempty user filter; no synthetic cross-user service argument.'],
 'MayInitializeUser initializes/reads real cache state; no source-only claim that it always queries or never queries.',
 ['DeleteMulti is an exported service method accepting arbitrary alias slices; direct external mixed-user calls are not bounded by1.'],
 [ref('routes/settings.go',505,523),ref('services/alias.go',142,168),ref('services/alias.go',85,110),ref('repositories/alias.go',54,68)])
add(25,'X',2,'closed_application_arguments','One liteDbImpl.Scopes invocation at its nearest loop',
 'All found production calls pass explicit fixed arguments. PageScopeQuery passes two scope functions; the other liteDB calls pass one.',
 ['GetQueryScopes -> Common/Search/Page/User/Site scope closures; PageScopeQuery calls d.Scopes(CommentsWithinSite, CommentsWithinPage).'],
 ['Searched all production .Scopes sites and separated GORM.Scopes from this private liteDB receiver.','ConvertGormScopes returns wrappers invoking fn directly; it does not expand a variable funcs list into the selected Scopes method.','Nested calls are distinct invocations; the outer request can perform several Scopes invocations.'],
 ['The unexported liteDB type and current package callers define the operating scope.'],
 'Callback behavior is not universally pure: scope closures can consult supplied DAO callbacks. No C1 classification assigned.',
 ['Bound2 applies to the selected nearest loop per call, not all nested scope processing per request.'],
 [ref('server/handler/comments_get/lite_db.go',9,37),ref('server/handler/comments_get/base.go',42,67),ref('server/handler/comments_get/scope_page.go',24,41),ref('server/handler/comments_get/expose.go',20,40),ref('server/handler/comments_get/scope_site.go',30,48),ref('server/handler/comments_get/scope_user.go',40,60),ref('server/handler/comments_get/scoper.go',1,25)])
add(28,'X',1,'selected_call_early_exit','Selected Remove call727 count per Put invocation; NOT range length',
 'files is a remote directory listing and can vary. Once a matching filename reaches Remove727, an error returns immediately and success breaks the loop.',
 ['Yun139.Put, MetaPersonal/MetaFamily conflict handling -> List -> matching filename -> Rename -> Remove727.'],
 ['The earlier other-storage conflict loop calls Remove689, a different selected identity.','Iterations before the match can be many; the Remove727 branch exits on both error and success.'],
 [],'Remove is a remote storage operation; no SQL or runtime result claimed.',
 ['proven_bound1 is a target-call bound only; no fixed list-length claim and no extension to unrelated calls in the loop.'],[ref('drivers/139/driver.go',709,733)])
for i in [31,43,49,70]:
 add(i,'X',3,'closed_local_literal','One v17 migration invocation; selected config loop',
  'defaultConfigTable is freshly constructed with exactly three Config entries128,129,130 and is not extended before iteration.',
  ['Migration v17 addUndeletePermission constructs the three defaults and ranges over them.'],
  ['Existing-row Update and absent-row Insert branches are alternatives; errors can shorten iteration.','Earlier migration privilege/configuration loops are separate and do not change this local list.'],[],
  ('Get at line82 is a database read API.' if i==43 else 'Selected Engine.Context configures the session; the sibling Get/Update/Insert is a distinct call identity. No runtime C1 validation.'),
  ['Count3 is per local config loop, not the entire migration registry or all DB operations.'],[ref('internal/migrations/v17.go',76,99)])
add(34,'X',2,'closed_schema_metadata','Per remapImportRow selected fkCols loop; not number of archive rows',
 'spec comes from the private exportTables schema list. Each fkCols map has zero or one entry except tag_entities with exactly two; no production mutation path was found.',
 ['ExportService.replayImportRows -> range exportTables -> range imported rows -> remapImportRow(row,spec,...,remapFK,...)'],
 ['Searched exportTables/fkCols/remapImportRow declarations, consumers and assignments across production code.','Archive values vary but do not create new spec.fkCols entries.','Deferred remapFK1343 is a different loop/call.'],[],
 'The concrete remapFK closure1278-1292 checks nil, converts a JSON-decoded scalar to text and looks up idMap; it does not execute SQL. Surrounding import SQL is separate.',
 ['An import may process arbitrarily many rows. Bound2 applies only to the nearest FK-column loop for one row.'],
 [ref('backend/internal/core/services/service_exports.go',110,185),ref('backend/internal/core/services/service_exports.go',1275,1337),ref('backend/internal/core/services/service_exports.go',1359,1389)])
add(37,'X',5,'enforced_small_query_bound','Length of answerlist entering selected loop1375',
 'SearchUserTopList creates a fresh AnswerSearch with PageSize5. AnswerCommon.Search delegates to answerRepo.SearchList, whose LIMIT(search.PageSize,offset) precedes FindAndCount. One AnswerInfo is appended per returned row.',
 ['QuestionService.SearchUserTopList -> AnswerCommon.Search -> answerRepo.SearchList -> answerList -> answerlist -> copier.Copy1377'],
 ['Default PageSize replacement only applies when zero; the supplied5 remains unchanged.','Selected loop is the answer list; separate question loop1368 is not used as the proof.','The service constructs the search internally; callers cannot supply a larger PageSize through this method.'],
 ['Normal supported xorm query LIMIT semantics.'],
 'Selected copier.Copy copies response structs; this review does not execute or dynamically trace the dependency.',
 ['Bound5 is the response item list for this service method; the underlying answer table can grow.'],
 [ref('internal/service/content/question_service.go',1320,1384),ref('internal/service/answer_common/answer.go',88,94),ref('internal/repo/answer/answer_repo.go',333,387)])
add(40,'O',None,None,'Roles in the persisted User model',
 'GetAllBasePathsFromRoles iterates u.Role. CreateUser/UpdateUser bind model.User from requests, permit ordinary custom roles, and persist the model without a count cap in the traced path.',
 ['User permission/base-path checks -> GetAllBasePathsFromRoles; FetchRole is installed by internal/op as GetRole.','CreateUser and UpdateUser handlers -> op -> internal/db model persistence.'],
 ['Builtin admin/guest restrictions and default role insertion do not cap custom role-array length.','Deduplicating output permission paths does not reduce the number of role lookup attempts.','The exported FetchRole callback is initialized by production op code; role cache behavior is separate from list length.'],[],
 'Selected callback is role retrieval in production; cache/miss DB behavior is not dynamically measured.',
 ['No universal numeric bound is proven; authorization and C2/C4 are outside this source-only C3 decision.'],
 [ref('internal/model/user.go',222,249),ref('server/handles/user.go',34,54),ref('server/handles/user.go',57,113),ref('internal/op/user.go',113,144),ref('internal/op/role.go',15,45),ref('internal/db/user.go',60,80)])
add(46,'O',None,None,'Mutable SMTP configuration read on application start/reload',
 'initSMTPMessengers ranges ko.Slices("smtp"). initSettings loads DB settings into ko. Administrative UpdateSettings binds a variable SMTP array, stores it, then schedules/requires a reload.',
 ['main initialization/reload -> initSettings -> initSMTPMessengers','App.UpdateSettings / UpdateSettingsByKey -> Core settings persistence -> handleSettingsRestart -> chReload'],
 ['Name uniqueness/enabled checks do not enforce a count maximum.','Enabled and nonempty-name guards determine selected email.New692 calls; combined email.New701 is a separate call.','Configuration file/environment inputs coexist with the mutable DB settings path; the presence of a deployment configuration source does not close the operational source.'],
 ['The parent confirmed the common rule: runtime-admin-editable DB settings are not excluded merely as static deployment configuration.'],
 'email.New is messenger construction; no C1 SQL/runtime classification performed.',
 ['No observed deployment size is assumed. Source-only review does not connect to SMTP servers or exercise reload.'],
 [ref('cmd/init.go',433,455),ref('cmd/init.go',667,714),ref('cmd/main.go',175,216),ref('cmd/settings.go',88,135),ref('cmd/settings.go',313,363),ref('internal/core/settings.go',34,59)])
for i in [52,73]:
 add(i,'O',None,None,'Article list returned by request-configurable pagination',
  'ArticleList builds a paged query from request page/limit. GetPaging defaults limit to20 and resets nonpositive values to20, but has no upper clamp. The result rows feed articleBuildArticles.',
  ['Admin ArticleList -> params.NewPagedSqlCnd/GetPaging -> ArticleService.FindPageByCnd -> ArticleRepository.FindPageByCnd -> articleBuildArticles'],
  ['Production search found the private builder consumer ArticleList.','Default20 is neither a proven maximum nor B<20. ID/title/user/status filters can reduce rows but do not force a small list.','Cache capacity and tag/user uniqueness do not bound the article list.'],[],
  ('BuildUserInfoDefaultIfNull calls UserCache.Get before rendering; no pure-render assumption.' if i==52 else 'ArticleTagCache.Get uses a loading cache whose loader calls ArticleTagRepository.FindByArticleId. Cache hits and misses are distinct; no dynamic q claim.'),
  ['Source establishes request/DB variability, not a runtime count or final N+1 label.'],
  [ref('internal/handlers/admin/article_handlers.go',26,48),ref('internal/handlers/admin/article_handlers.go',67,95),ref('internal/pkg/params/params.go',219,229,52),ref('internal/pkg/params/query_filters.go',33,38,52),ref('internal/services/article_service.go',1,85,52),ref('internal/repositories/article_repository.go',40,75,52),ref('internal/handlers/render/user_render.go',23,33,52) if i==52 else ref('internal/cache/article_tag_cache.go',20,50,52)])
add(55,'O',None,None,'Lifetime event subscription over externally supplied heartbeat data',
 'SummaryService subscribes to EventHeartbeatCreate and ranges the receiver. HeartbeatService.InsertBatch persists filtered input then publishes each heartbeat through notifyBatch; HTTP ingestion and settings import feed it.',
 ['routes/api heartbeat ingestion and settings import -> HeartbeatService.InsertBatch -> notifyBatch -> SummaryService subscription -> conditional GetLatestBySingleUser'],
 ['Cold/earlier-heartbeat cache condition can suppress calls but is not a fixed event-count bound.','Deduplication is per inserted batch; later batches/events still extend the subscription stream.','Channel capacity, TTL and number of cached keys do not impose a lifetime iteration limit.'],[],
 'Selected function is latest summary retrieval; no new SQL count or runtime cache experiment.',
 ['A stream loop is kept separate from finite batch cardinality. C4 applicability is not decided by this C3 result.'],
 [ref('services/summary.go',56,75),ref('services/heartbeat.go',58,80),ref('services/heartbeat.go',358,365),ref('routes/api/heartbeat.go',125,150),ref('routes/settings.go',740,765)])
add(58,'X',1,'selected_call_early_return','Selected err.Error182 count per Migrate invocation; not migration-loop length',
 'The while loop traverses migration versions. Selected err.Error is only evaluated in the migration failure branch, immediately followed by return err.',
 ['Migrate -> current version/expected version loop -> migrationFunc.Migrate failure -> err.Error182 -> return183'],
 ['Successful migrations can continue; they never reach selected182.','Cache-flush error187 can continue and is a different call identity. Version-update error192 is also distinct.'],[],
 'Error formatting is visible, but the dynamic error implementation was not executed or universally classified.',
 ['Bound1 must not be treated as a bound on raw migration iterations or transferred to another call in the loop.'],[ref('internal/migrations/migrations.go',161,196)])
add(61,'X',1,'closed_application_registry','extra health checks in the pinned application',
 'The only production Register invocation adds schemaCheckName="schema". Register rejects duplicate names before appending; registered returns a copy of extra.',
 ['cmd/api/server.go calls registerSchemaCheck -> health.Register("schema",schemaCheck); health.Ready ranges registered checks.'],
 ['Pinned production searches for health.Register, registration wrapper and extra assignments found no additional registered check producer.','Repeated wrapper calls cannot grow the list because the fixed duplicate name panics.','The two built-in checks in Ready128-130 are outside selected loop132.'],
 ['Scope is the current application wiring; exported Register is available to external applications and can register more distinct names.'],
 'safely invokes the callback and recovers panics; schemaCheck can query database state, so no blanket pure-call assumption.',
 ['One check does not bound the number of databases inspected inside that callback.'],
 [ref('common/health/health.go',88,135),ref('cmd/api/schema.go',17,35),ref('cmd/api/schema.go',48,65),ref('cmd/api/server.go',80,92)])
add(64,'O',None,None,'LDAP directory group and organizational-unit search results',
 'autoSync fetches GetLdapGroups and forwards the returned collection to SyncLdapGroups. GetLdapGroups appends group and OU entries from external LDAP results with no small total cap.',
 ['LDAP autoSync with EnableGroups -> conn.GetLdapGroups -> SyncLdapGroups -> range ldapGroups -> processGroup'],
 ['Group search and OU search both use sizeLimit0 and SearchWithPaging100;100 is page size, not a B<20 total bound.','The fixed objectClass filter list is not the result list.','processGroup recursion/parent handling is separate from the designated top-level loop cardinality.'],[],
 'processGroup contains synchronization logic; no source-only runtime DB count assigned.',
 ['Actual directory server policies may impose deployment limits; none is assumed as a code-proven bound.'],
 [ref('object/ldap_conn.go',300,400),ref('object/ldap_conn.go',660,782),ref('object/ldap_autosync.go',114,135)])
add(67,'X',1,'selected_call_early_return','Selected responseOk187 count per handleRequest; not challenge-map length',
 'The map comes from variable site.Challenges. A matching ACME token invokes responseOk187 and unconditionally returns188.',
 ['handleRequest -> site.GetChallengeMap -> ACME challenge loop -> selected responseOk -> return'],
 ['Nonmatching tokens may cause many loop iterations.','The later MP_verify responseOk200 is a distinct loop/call.','The map construction from site.Challenges provides no fixed length, and no map-length bound is claimed.'],[],
 'Selected call emits an HTTP response; no dynamic DB attribution performed.',
 ['The1 bound is specific to this call and request, not the entire source list or service lifetime.'],
 [ref('service/proxy.go',148,204),ref('object/site.go',224,231)])

# Source-review corrections: distinguish actual list cardinality from selected-call exits.
facts[1].update(C3='uncertain',bound_scope='Concrete operational plugin producer not established',
 variable_source='Only the external UserConfigFields() []ConfigField producer interface and its controller consumer are established. No concrete implementation or installed-plugin registration was found in pinned production code.',
 assumptions=['If an external implementation returns a variable field collection, C3 would use that source; if it defines a closed fixed schema, that schema must be inspected. Neither concrete producer is established here.'],
 limitations=['Open interface alone does not establish the size behavior or normal reachability of an actual deployed plugin producer. No closed-list bound and no runtime execution claim.'])
facts[22].update(variable_source='DeleteMulti builds a set of aliases.UserID. Its operating caller obtains aliases through GetByUserAndKeyAndType -> getFiltered over the cache indexed by the authenticated user ID. InitializeUser populates that cache from repository.GetByUser with an explicit user filter; updateCache stores each alias under its own UserID.',
 operating_entrypoints=['SettingsHandler.actionDeleteAlias -> AliasService.GetByUserAndKeyAndType -> getFiltered(userID) -> userAliases[userID] -> DeleteMulti -> affectedUsers loop','Cache miss initialization: MayInitializeUser -> InitializeUser -> repository.GetByUser(userID); cache additions use reason.UserID as the key.'],
 assumptions=['Normal persisted/cache alias ownership is preserved; returned alias pointers are not externally mutated to a different UserID.'],
 refs=[ref('routes/settings.go',505,523),ref('services/alias.go',30,75),ref('services/alias.go',142,168),ref('services/alias.go',174,211),ref('repositories/alias.go',25,36)])
facts[22]['checked_alternative_paths'].append('The repository GetByUserAndKeyAndType method exists but is not called by the service path; it is not used as the direct linkage proof. All production userAliases writes are InitializeUser and updateCache in this file.')
facts[22]['checked_alternative_paths'].append('Other found cache consumers (settings view, project-list expansion, summary reverse resolver) read alias fields and do not reassign UserID in the inspected paths.')
facts[22]['refs'] += [ref('routes/settings.go',1078,1114),ref('routes/utils/project_utils.go',15,39),ref('services/summary.go',568,610)]
for i in [31,43,49,70]:
 facts[i]['operating_entrypoints']=['Migration registry v1.2.0 -> addRecoverPermission -> local defaultConfigTable loop.']
 facts[i]['refs'] += [ref('internal/migrations/v17.go',32,38),ref('internal/migrations/migrations.go',76,113,58)]
for i in [28,67]:
 facts[i].update(C3='O',proven_bound=None,exclusion_kind=None,bound_scope='Nearest loop iterable; selected-call bound is recorded separately',target_call_bound=1)
 facts[i]['limitations']=[x.replace('proven_bound1','target_call_bound1').replace('The1 bound','The target_call_bound1') for x in facts[i]['limitations']]
 facts[i]['checked_alternative_paths'].append('Immediate exit proves at most one selected call, not a fixed/small iterable; C3 therefore follows the variable source.')
facts[58].update(C3='X',proven_bound=36,exclusion_kind='closed_application_migration_registry',bound_scope='Closed migration list; normal version progression ranges a subset of36 entries',target_call_bound=1,
 variable_source='migrations is a package-local literal of36 NewMigration entries. ExpectedVersion uses its length; the loop advances currentDBVersion until that bound. A persisted current version or upgrade selector determines a subset, not newly supplied migration entries.',
 assumptions=['Normal currentDBVersion is a valid migration index or later version; arbitrary corrupted negative versions are not used to infer operational bounds.'],
 limitations=['Closed-list exclusion is separate from the B<20 rule:36 is not a small bound. target_call_bound1 follows the selected error branch return and is not the raw-loop bound. GetMigrations exposes elements to callers, but cannot change the original slice length; no production registry replacement/append was found.'],
 refs=[ref('internal/migrations/migrations.go',76,118),ref('internal/migrations/migrations.go',140,144),ref('internal/migrations/migrations.go',161,196)])

def evidence(row,t):
 f,a,z,p=t;pid=f'C3-{p:03d}' if p else row['packet_id'];path=b/'sources'/pid/f
 raw=path.read_bytes();lines=raw.decode().splitlines();z=min(z,len(lines));assert 1<=a<=z<=len(lines),(pid,f,a,z,len(lines))
 return dict(repository=row['repository'],commit=row['commit'],path=f,line_start=a,line_end=z,sha256=hashlib.sha256(raw).hexdigest(),snapshot=str(path.relative_to(b)).replace('\\','/'))
for row in rows:
 i=int(row['packet_id'][3:]);d=facts[i].copy();refs=d.pop('refs');target=ref(row['file'],row['loop_line'],row['call_line'])
 d.update(packet_id=row['packet_id'],repository=row['repository'],commit=row['commit'],target={k:row[k] for k in ['file','loop_line','call_line','callee','expression']},evidence_files=[evidence(row,x) for x in [target,*refs]],review_type='source_only',final_reference_label=None,execution_performed=False,model_identity='unknown',created_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
 d['search_evidence']=[str(p.relative_to(b)).replace('\\','/') for p in sorted((b/row['packet_id']).glob('search_*.json')) if all(x not in json.loads(p.read_text())['output'] for x in ['mocks/','/mock/'])]
 d['limitations'].append('C3 supplement only: not a new execution sample, not an AI-error-rate denominator addition, and not a final N+1/reference label.')
 if i==10:
  for p in sorted((b/'sources'/row['packet_id']/'server/source').rglob('*.go')):
   d['evidence_files'].append(evidence(row,ref(str(p.relative_to(b/'sources'/row['packet_id'])).replace('\\','/'),12,30)))
 if i==19:d['observed_scoped_bounds']=[dict(bound=200,scope='one SqlDb.GetAllProjects fetch; not proven for arbitrary accumulated ExporterChain state')]
 (out/(row['packet_id']+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(collections.Counter(x['C3'] for x in facts.values())))
