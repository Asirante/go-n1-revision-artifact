"""Plot every selected audit unit, including inconclusive outcomes."""
from prepare import *
from collections import Counter
import pymupdf as fitz
import html

rows=[r for r in readcsv(HERE/'최종통합/원판정_새근거_대조대장.csv') if r['source']=='primary_validation']
assert len(rows)==129
groups=[('Original positive (n=69)','가능성 높음'),('Original negative (n=60)','아님')]
cats=[('Positive','가능성 높음','#1676a5',''),('Negative','아님','#70aa8e',''),
      ('Repeated write','반복 쓰기','#d98938','//'),('Unresolved','','#c5c9ce','..')]
counts=[Counter(r['candidate_label'] for r in rows if r['original_label']==lab) for _,lab in groups]
assert [sum(c.values()) for c in counts]==[69,60]
# SVG positions are proportional to the raw counts. PyMuPDF renders the
# standalone vector figure and its manuscript PNG without external fonts.
out=HERE/'최종통합/문서/그림';out.mkdir(parents=True,exist_ok=True)
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="526" viewBox="0 0 850 526"><rect width="850" height="526" fill="white"/><g font-family="Arial, sans-serif" font-size="28" fill="#202630">']
x0=320;scale=7.1
for y,(title,lab),c in zip([110,250],groups,counts):
 parts.append(f'<text x="15" y="{y-13}" font-size="27">{html.escape(title.split(" (")[0])}</text><text x="15" y="{y+24}" font-size="25">(n={sum(c.values())})</text>')
 left=x0
 for name,cat,color,hatch in cats:
  n=c[cat]
  if not n:continue
  width=n*scale
  parts.append(f'<rect x="{left}" y="{y-30}" width="{width}" height="60" fill="{color}" stroke="white" stroke-width="2"/>')
  if n>=4:parts.append(f'<text x="{left+width/2}" y="{y+10}" text-anchor="middle" fill="{"white" if cat=="가능성 높음" else "#171717"}">{n}</text>')
  else:parts.append(f'<path d="M{left+width/2},{y-30} v-27" stroke="#333"/><text x="{left+width/2}" y="{y-66}" text-anchor="middle">{n}</text>')
  left+=width
parts.append(f'<path d="M{x0},305 H{int(x0+70*scale)}" stroke="#666"/>')
for n in [0,20,40,60]:
 x=x0+n*scale;parts.append(f'<path d="M{x},305 v7" stroke="#666"/><text x="{x}" y="345" text-anchor="middle" font-size="25">{n}</text>')
parts.append('<text x="565" y="385" text-anchor="middle" font-size="27">Number of selected units</text>')
for (name,cat,color,hatch),(x,y) in zip(cats,[(80,440),(410,440),(80,490),(410,490)]):
 parts.append(f'<rect x="{x}" y="{y-24}" width="27" height="27" fill="{color}"/><text x="{x+41}" y="{y}" font-size="27">{name}</text>')
parts.append('</g></svg>')
svg=''.join(parts);(out/'Fig4_validation_outcomes.svg').write_text(svg,encoding='utf-8')
doc=fitz.open(stream=svg.encode(),filetype='svg');pdf=doc.convert_to_pdf();pdfdoc=fitz.open(stream=pdf,filetype='pdf')
pdfdoc.save(out/'Fig4_validation_outcomes.pdf')
pdfdoc[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(out/'Fig4_validation_outcomes.png')
dump(out/'Fig4_data.json',dict(primary_selected=129,groups=[dict(original=lab,counts=dict(c)) for (_,lab),c in zip(groups,counts)],
  inconclusive_included=True,source_sha256=sha(HERE/'최종통합/원판정_새근거_대조대장.csv'),
  limitation='Descriptive counts. The negative sample has a different inclusion probability; bar lengths are not population error rates.'))
print(out/'Fig4_validation_outcomes.png')
