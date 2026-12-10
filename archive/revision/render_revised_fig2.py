"""Render Figure 2 from an explicitly selected statistics CSV; preserve submitted geometry."""
from pathlib import Path
import csv,html,json,hashlib
import pymupdf as fitz
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--statistics',required=True,type=Path)
parser.add_argument('--out',required=True,type=Path)
args=parser.parse_args()
B=Path(__file__).resolve().parent
source=args.statistics.resolve();O=args.out.resolve()
if not O.is_relative_to(B.parent.parent):raise ValueError('Output must stay within revision workspace.')
O.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader(source.open(encoding='utf-8-sig')))
rr={(r['metric'],r['tool']):r for r in rows if r['domain']=='all' and r['scenario']=='main'}
# Same order as Table 3; all seven tools/variants and both intervals are retained.
items=[('analyzer','N1Trace'),('analyzer_s1','Stage 1 only'),('depth0','Depth 0'),('ext_goperf','goperf'),('ext_n1detect','n1detect'),('ext_goone','goone'),('ext_qcontroller','QC')]
width,height=1000,1320
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="85mm" height="{85*height/width}mm" viewBox="0 0 {width} {height}"><rect width="1000" height="1320" fill="white"/>']
def text(x,y,t,size=38,anchor='start',color='#171717'):
 svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" text-anchor="{anchor}" fill="{color}">{html.escape(t)}</text>')
def line(x1,y1,x2,y2,color='#c9c9c9',width=2,dash=None):
 d=f' stroke-dasharray="{dash}"' if dash else ''
 svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"{d}/>')
plotted=[]
for top,metric,title in [(0,'recall','(a) Weighted recall'),(660,'precision','(b) Weighted precision')]:
 text(10,top+44,title,44)
 left,right=310,974;yfirst=top+112;yaxis=top+574
 for tick in [0,.25,.5,.75,1]:
  x=left+(right-left)*tick;line(x,top+78,x,yaxis,'#dedede',2);text(x,yaxis+49,f'{tick:g}',37,'middle')
 for i,(key,label) in enumerate(items):
  y=yfirst+i*65+(18 if i>=3 else 0)
  if i==0:svg.append(f'<rect x="0" y="{y-28}" width="995" height="56" fill="#edf2f6"/>')
  if i==3:line(10,y-42,989,y-42,'#a8a8a8',2,'6 6')
  r=rr[metric,key];mid=float(r['estimate']) if r['estimate'] else None;lo=float(r['ci95_low']) if r['ci95_low'] else None;hi=float(r['ci95_high']) if r['ci95_high'] else None
  color='#17496a' if i==0 else '#252525';text(10,y+13,label,38,color=color)
  if mid is None:
   text(left+20,y+13,'n/a',38,color=color)
   plotted.append({'metric':metric,'tool':key,'estimate':None,'ci95_low':None,'ci95_high':None})
   continue
  x=left+(right-left)*mid
  if lo is not None and hi is not None:
   l=left+(right-left)*lo;h=left+(right-left)*hi
   line(l,y,h,y,color,4.5);line(l,y-11,l,y+11,color,4);line(h,y-11,h,y+11,color,4)
  else:text(min(x+18,right),y-8,'*',32,color=color)
  if i==0:svg.append(f'<circle cx="{x}" cy="{y}" r="10" fill="{color}"/>')
  else:svg.append(f'<rect x="{x-8}" y="{y-8}" width="16" height="16" fill="{color}"/>')
  plotted.append({'metric':metric,'tool':key,'estimate':mid,'ci95_low':lo,'ci95_high':hi})
 line(left,yaxis,right,yaxis,'#454545',2)
svg.append('</svg>');raw=''.join(svg).encode();(O/'Fig2_재심_재계산.svg').write_bytes(raw)
d=fitz.open(stream=raw,filetype='svg');pdf=fitz.open('pdf',d.convert_to_pdf());pdf.save(O/'Fig2_재심_재계산.pdf');pdf[0].get_pixmap(matrix=fitz.Matrix(600/72,600/72),alpha=False).save(O/'Fig2_재심_재계산.png')
(O/'figure_data.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'plotted':plotted,'svg_viewbox':[width,height],'note':'Plot reads the selected CSV directly. Figure generation does not relabel or resample. Interpretation depends on input provenance.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Rendered {len(plotted)} estimates and {sum(r["ci95_low"] is not None for r in plotted)} intervals. Asterisk marks an unavailable interval; disclose in caption. At 79.7 mm column width: labels 8.59 pt, panel headings 9.94 pt.')
