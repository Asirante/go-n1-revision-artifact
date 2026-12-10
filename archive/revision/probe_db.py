import socket,json,subprocess
from pathlib import Path
route=subprocess.run(['ip','route','show','default'],capture_output=True,text=True).stdout
gateway=route.split()[2]
rows=[]
for host in ['127.0.0.1',gateway,'host.docker.internal']:
 for port in [58432,58306]:
  s=socket.socket();s.settimeout(2)
  try:code=s.connect_ex((host,port));rows.append({'host':host,'port':port,'connect_code':code})
  except OSError as e:rows.append({'host':host,'port':port,'error':str(e)})
  finally:s.close()
p=Path(__file__).resolve().parent/'격리DB_연결확인.json';p.write_text(json.dumps(rows,indent=2),encoding='utf-8');print(json.dumps(rows))
