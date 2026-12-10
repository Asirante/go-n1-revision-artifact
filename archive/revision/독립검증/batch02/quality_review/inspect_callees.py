import pathlib,re,json
OUT=pathlib.Path(__file__).resolve().parent
ROOT=pathlib.Path('/home/researcher/projects/go-n1/repos')
specs={
 'RV-014':('usememos__memos/store',['GetAttachment']),
 'RV-015':('sysadminsmedia__homebox/backend/internal/data/repo',['Delete']),
 'RV-016':('flipped-aurora__gin-vue-admin/server/service/system',['createMenusRecursively']),
 'RV-017':('AlistGo__alist/pkg',['GetMD5EncodeStr']),
 'RV-018':('apache__answer/internal/service/activity',['formatActivity']),
 'RV-020':('semaphoreui__semaphore/db/sql',['GetIntegrationAliases']),
 'RV-021':('AlistGo__alist/drivers/wukong',['hasMore']),
 'RV-022':('cloudreve__Cloudreve/pkg/filemanager/fs/dbfs',['WithRequiredCapabilities']),
 'RV-024':('cloudreve__Cloudreve/pkg',['Index']),
 'RV-025':('mlogclub__bbs-go/internal/handlers/render',['BuildCategory']),
 'RV-027':('casdoor__casdoor/object',['appendUniqueString']),
 'RV-028':('apache__answer/internal/service/activity',['getTimelineActivityComment']),
 'RV-029':('ArtalkJS__Artalk/internal/dao',['FindCreateNotify']),
 'RV-033':('casdoor__casdoor/ldap',['buildCondition']),
 'RV-034':('casdoor__casdoor/scim',['getGroupMember']),
 'RV-036':('usememos__memos/store/db/mysql',['mysqlSpaceMemberActive']),
 'RV-037':('ArtalkJS__Artalk/internal/artransfer',['findCreatePage']),
 'RV-038':('writefreely__writefreely',['GetCollectionLastPostTime']),
 'RV-039':('ArtalkJS__Artalk/internal/artransfer',['findCreateUser']),
 'RV-040':('cloudreve__Cloudreve/pkg/filemanager/manager',['compressFileToArchive']),
 'RV-041':('zhenorzz__goploy/model',['GetBindServerListByProjectID']),
 'RV-042':('semaphoreui__semaphore/db/sql',['getSecretSyncPaths']),
 'RV-045':('usememos__memos/store/db/mysql',['mysqlSpaceExists']),
 'RV-046':('sysadminsmedia__homebox/backend/internal/core/services',['entityServiceTracer']),
 'RV-047':('muety__wakapi/models',['TotalTimeBy']),
 'RV-048':('semaphoreui__semaphore/db/sql',['GetTemplateVaults']),
}
records=[]
for pid,(root,names) in specs.items():
 for path in (ROOT/root).rglob('*.go'):
  if path.name.endswith('_test.go') or set(path.parts)&{'eval','dyn','tests','testdata'}:continue
  lines=path.read_text().splitlines()
  for i,l in enumerate(lines):
   if any(re.match(r'^func (?:\([^)]*\) )?'+re.escape(name)+r'\(',l) for name in names):
    # For Delete, inspect only attachment repository's method.
    if pid=='RV-015' and 'AttachmentRepo' not in l:continue
    end=next((j for j in range(i+1,len(lines)) if lines[j].startswith('func ')),len(lines))
    entry={'packet_id':pid,'path':str(path.relative_to(ROOT)),'definition_line':i+1,'source':'\n'.join(f'{j+1}: {lines[j]}' for j in range(i,end))}
    records.append(entry)
    print(pid,str(path.relative_to(ROOT)))
    print('\n'.join(f'{j+1}: {lines[j]}' for j in range(i,min(end,i+60))))
(OUT/'independent_callee_extracts.json').write_text(json.dumps(records,indent=2))
