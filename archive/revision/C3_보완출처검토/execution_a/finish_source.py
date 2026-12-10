import pathlib,subprocess,sys
b=pathlib.Path(__file__).resolve().parent
patterns={10:r'RegisterInit\(|initializers\s*=|InitData\(',13:r'deleteAttachmentsAtomically\(|BatchDeleteAttachments|ValidateAttachmentMutationTargets\(',19:r'GetAllProjects\(|getLoadedKeysInt\(|func .*getLoadedKeys\(',40:r'func (CreateUser|UpdateUser)|\.Role\s*=',46:r'initSMTPMessengers\(|initSettings\(|UpdateSettings\(|handleSettingsRestart|func.*reload',52:r'func NewPagedSqlCnd|func BuildUserInfoDefaultIfNull|func.*articleTagCache.*Get',55:r'notifyBatch\(|func.*InsertBatch|EventHeartbeatCreate',61:r'registerSchemaCheck\(|health.Register\(|extra\s*='}
fetch={7:['pkg/filemanager/fs/dbfs/options.go'],10:['server/initialize/register_init.go'],19:['services/export/ValueMap.go','services/export/Export.go','db/bolt/project.go'],40:['internal/op/user.go'],52:['internal/pkg/params/query_filters.go']}
for i in map(int,sys.argv[1:]):
 if i in patterns:subprocess.run(['python3',str(b/'search_source.py'),f'C3-{i:03d}',patterns[i]],check=True)
 if i in fetch:subprocess.run(['python3',str(b/'read_source.py'),f'C3-{i:03d}',*fetch[i]],check=True)
