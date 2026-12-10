import pathlib,shutil,json
b=pathlib.Path(__file__).resolve().parent;o=b/'RV-107';a=o/'attempt1';a.mkdir(exist_ok=True)
shutil.copy2(o/'harness.go.txt',a/'harness.go.txt')
for p in (b/'answer107').glob('build*'):shutil.copy2(p,a/p.name)
s=(o/'harness.go.txt').read_text().replace('package notification\n','package notification_test\n').replace('import(','import(note "github.com/apache/answer/internal/service/notification";')
s=s.replace('handler:=&ExternalNotificationService{data:d,userNotificationConfigRepo:configs,userRepo:users};','')
s=s.replace('handler.handleInviteAnswerNotification(ctx,','note.RVInvite(ctx,d,configs,users,')
(o/'harness.go.txt').write_text(s);r=b/'copies/apache__answer';(r/'internal/service/notification/rv_107_test.go').write_text(s)
bridge='''package notification
import("context";"github.com/apache/answer/internal/base/data";"github.com/apache/answer/internal/schema";uc "github.com/apache/answer/internal/service/user_common";nc "github.com/apache/answer/internal/service/user_notification_config")
func RVInvite(ctx context.Context,d *data.Data,c nc.UserNotificationConfigRepo,u uc.UserRepo,msg *schema.ExternalNotificationMsg)error{return (&ExternalNotificationService{data:d,userNotificationConfigRepo:c,userRepo:u}).handleInviteAnswerNotification(ctx,msg)}
'''
(r/'internal/service/notification/rv_blind_instrumentation.go').write_text(bridge);(o/'bridge.go.txt').write_text(bridge)
(o/'repair.txt').write_text('Sole repair: same-package test imports real user repository which indirectly imports notification, causing import cycle. Move harness to external notification_test package and add-only typed bridge into original caller. Real repository/config producer and branch unchanged. No original production file modified.\n')
