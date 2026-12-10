import pathlib,sys
b=pathlib.Path(__file__).resolve().parent/'sources'
groups={
'j':[(22,'routes/settings.go',1075,1110),(22,'routes/utils/project_utils.go',1,75),(22,'services/summary.go',558,595),(46,'cmd/main.go',170,220),(55,'routes/api/heartbeat.go',125,150),(55,'routes/settings.go',740,765)],
'i':[(19,'services/export/Exporter.go',460,560),(52,'internal/pkg/params/query_filters.go',20,45),(52,'internal/handlers/render/user_render.go',20,60),(52,'internal/cache/article_tag_cache.go',15,65),(46,'internal/core/settings.go',20,90),(10,'server/initialize/ensure_tables.go',10,25),(10,'server/main.go',1,55)],
'g':[(13,'server/api/v1/attachment_service.go',414,504),(13,'store/attachment_delete.go',15,130),(19,'services/export/Exporter.go',180,245),(19,'services/export/Exporter.go',285,365),(40,'internal/op/user.go',108,155),(46,'cmd/settings.go',300,375)],
'h':[(7,'pkg/filemanager/fs/dbfs/options.go',1,50),(7,'pkg/filemanager/fs/dbfs/options.go',110,145),(10,'server/initialize/register_init.go',1,40),(16,'internal/reader/processor/reading_time.go',35,105),(28,'drivers/139/driver.go',675,740),(31,'internal/migrations/v17.go',65,105),(58,'internal/migrations/migrations.go',150,205),(55,'services/heartbeat.go',55,85)],
'a':[(4,'internal/server/route.go',1,100),(7,'pkg/filemanager/manager/thumbnail.go',50,90),(22,'routes/settings.go',470,525),(22,'services/alias.go',135,170),(22,'repositories/alias.go',30,90),(25,'server/handler/comments_get/scope_page.go',1,55)],
'b':[(37,'internal/service/answer_common/answer.go',70,110),(37,'internal/repo/answer/answer_repo.go',325,400),(37,'internal/service/content/question_service.go',1320,1395),(46,'cmd/settings.go',85,135),(46,'cmd/init.go',430,455),(61,'cmd/api/schema.go',1,65)],
'c':[(13,'store/db/postgres/attachment_delete.go',1,110),(13,'store/db/postgres/attachment.go',205,250),(13,'server/api/v1/attachment_service.go',540,615),(19,'services/export/Project.go',1,100),(19,'services/export/Exporter.go',1,170),(19,'db/sql/project.go',1,80)],
'd':[(55,'services/heartbeat.go',320,375),(55,'services/summary.go',45,90),(64,'object/ldap_conn.go',300,400),(64,'object/ldap_autosync.go',100,140),(67,'service/proxy.go',135,205),(67,'object/site.go',220,245)],
'e':[(40,'server/handles/user.go',55,165),(40,'internal/model/user.go',220,260),(46,'cmd/init.go',662,715),(52,'internal/pkg/params/params.go',210,245),(52,'internal/handlers/admin/article_handlers.go',20,100),(61,'common/health/health.go',85,145)],
'f':[(1,'internal/controller/user_plugin_controller.go',75,105),(1,'plugin/user_config.go',15,65),(10,'server/service/system/sys_initdb.go',65,150),(25,'server/handler/comments_get/lite_db.go',1,90),(25,'server/handler/comments_get/base.go',30,70),(34,'backend/internal/core/services/service_exports.go',110,185),(34,'backend/internal/core/services/service_exports.go',1260,1395)],
}
for i,f,s,e in groups[sys.argv[1]]:
 p=b/f'C3-{i:03d}'/f
 print('\nFILE',i,f)
 if not p.exists():print('MISSING');continue
 for j,line in enumerate(p.read_text().splitlines(),1):
  if s<=j<=e:print(f'{j}: {line}')
