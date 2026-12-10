from pathlib import Path
import csv,html
import pymupdf as fitz
S=Path(__file__).resolve().parent.parent
B=S
rows=list(csv.DictReader((S/'S7_B_표집반영_지표.csv').open(encoding='utf-8-sig')))
rr={(r['metric'],r['tool']):r for r in rows if r['domain']=='all' and r['scenario']=='main'}
# Figure 2 uses exactly the table's weighted estimands and the new two-phase intervals.
items=[('analyzer','N1Trace'),('analyzer_s1','Stage 1 only'),('depth0','Depth 0'),('ext_n1detect','n1detect'),('ext_goone','goone'),('ext_goperf','goperf'),('ext_qcontroller','QC')]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1012" viewBox="0 0 1400 1012"><rect width="1400" height="1012" fill="white"/>']
def txt(x,y,t,size=37,anchor='start',color='#222'):svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" text-anchor="{anchor}" fill="{color}">{html.escape(t)}</text>')
def line(x1,y1,x2,y2,color='#aaa',width=2):svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')
for left,title in [(355,'Weighted recall'),(915,'Weighted precision')]:
 txt(left+215,74,title,38,'middle')
 for tick in (0,.25,.5,.75,1):
  x=left+430*tick;line(x,112,x,831,'#e6e6e6',2);txt(x,881,f'{tick:g}',34,'middle')
 line(left,831,left+430,831,'#777',2)
for i,(key,name) in enumerate(items):
 y=165+i*100;color='#245b85' if i==0 else '#555';txt(16,y+12,name,39,color=color)
 for left,metric in [(355,'recall'),(915,'precision')]:
  r=rr[metric,key];mid=float(r['estimate']);x=left+430*mid;l=left+430*float(r['ci95_low']);h=left+430*float(r['ci95_high'])
  line(l,y,h,y,color,5);line(l,y-10,l,y+10,color,4);line(h,y-10,h,y+10,color,4)
  svg.append(f'<circle cx="{x}" cy="{y}" r="10" fill="{color}"/>');txt(x,y-23,f'{mid:.3f}',31,'middle',color)
txt(355,954,'Sample B; approximate two-phase 95% intervals.',32)
svg.append('</svg>');rawsvg=''.join(svg).encode();(S/'Fig2_표본B_가중지표.svg').write_bytes(rawsvg)
doc=fitz.open(stream=rawsvg,filetype='svg');pdf=fitz.open('pdf',doc.convert_to_pdf());pdf.save(S/'Fig2_표본B_가중지표.pdf');pdf[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(S/'Fig2_표본B_가중지표.png')
