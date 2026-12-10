"""Refresh live progress when agent result/review files change; no scoring."""
from pathlib import Path
import subprocess,sys,json,time,os
H=Path(__file__).resolve().parent
stop=H/'검증집계_감시중지.flag'
(H/'검증집계_감시프로세스.json').write_text(json.dumps({'pid':os.getpid(),'script':str(Path(__file__).resolve()),'stop_file':str(stop)},ensure_ascii=False,indent=2),encoding='utf-8')
def fingerprint():
    paths=[]
    for pattern in ['batch*/배정기록.json','batch*/quality_review/packet_reviews.json','batch*/executor_*/RV-*/result.json','batch*/executor_*/RV-*/plan.json']:
        paths+=list((H/'독립검증').glob(pattern))
    paths+=list((H/'C3_보완출처검토').glob('*/results/C3-*.json'))
    return tuple((str(p),p.stat().st_mtime_ns,p.stat().st_size) for p in sorted(paths))
last=None
print('Watching new validation artifacts; no original-label scoring.',flush=True)
while not stop.exists():
    try:
        current=fingerprint()
        if current!=last:
            p=subprocess.run([sys.executable,str(H/'collect_validation.py')],capture_output=True,text=True,encoding='utf-8',errors='replace')
            if p.returncode==0:
                last=current
                d=json.loads((H/'가림검증_진행집계.json').read_text(encoding='utf-8'))
                print(f"results={d['results_written']}, reviewed={d['final_result_quality_reviewed']}, sample=129",flush=True)
                if d['final_result_quality_reviewed']==129 and d.get('progress_ratios',{}).get('supplemental_c3_written',{}).get('completed')==75:break
            else:
                with (H/'검증집계_감시.log').open('a',encoding='utf-8') as f:f.write(p.stderr+'\n')
    except (OSError,ValueError) as e:
        with (H/'검증집계_감시.log').open('a',encoding='utf-8') as f:f.write(repr(e)+'\n')
    time.sleep(20)
print('Validation progress watcher stopped.',flush=True)
