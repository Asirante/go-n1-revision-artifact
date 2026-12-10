"""Apply explicit text/image edits and create matching clean/blue-marked HWPX copies.

Package checks are not a substitute for Hancom page rendering.
"""
from pathlib import Path
from zipfile import ZipFile
from copy import deepcopy
from lxml import etree as E
import re,hashlib,json,html,base64

HP='http://www.hancom.co.kr/hwpml/2011/paragraph'
HH='http://www.hancom.co.kr/hwpml/2011/head'
NS={'hp':HP,'hh':HH}
def text(p):
 parts=[]
 for t in p.xpath('./hp:run/hp:t',namespaces=NS):
  parts.append(t.text or '')
  for child in t:
   if child.tag==f'{{{HP}}}lineBreak':parts.append('\n')
   parts.append(''.join(child.itertext()))
   parts.append(child.tail or '')
 return ''.join(parts)
def serialized(r):return E.tostring(r,encoding='UTF-8',xml_declaration=True,standalone=True)

class Revision:
 def __init__(self,source):
  self.source=Path(source)
  with ZipFile(source) as z:self.parts={n:z.read(n) for n in z.namelist()};self.infos=z.infolist()
  self.sections={n:E.fromstring(v) for n,v in self.parts.items() if re.fullmatch(r'Contents/section\d+\.xml',n)}
  self.edits={};self.images={}
 def _set(self,section,p,value,location,comments):
  before=text(p);runs=p.findall('hp:run',NS)
  assert len(runs)==1,(location,'Multiple styled runs need explicit handling')
  texts=runs[0].findall('hp:t',NS);assert len(texts)==1,(location,'Expected one text container')
  t=texts[0]
  assert all(child.tag==f'{{{HP}}}lineBreak' for child in t),location
  idx=list(self.sections[section].iter(f'{{{HP}}}p')).index(p);key=(section,idx)
  prior=self.edits.get(key)
  self.edits[key]=dict(section=section,paragraph_index=idx,location=location,comments=comments,
    before=prior['before'] if prior else before,after=value,original_style=runs[0].get('charPrIDRef'))
  for child in list(t):t.remove(child)
  lines=value.split('\n');t.text=lines[0]
  for line in lines[1:]:E.SubElement(t,f'{{{HP}}}lineBreak').tail=line
  for cache in p.findall('hp:linesegarray',NS):p.remove(cache)
 def paragraph(self,prefix,value,location,comments):
  found=[(n,p) for n,r in self.sections.items() for p in r.iter(f'{{{HP}}}p') if text(p).startswith(prefix)]
  assert len(found)==1,(prefix,len(found))
  n,p=found[0];self._set(n,p,value,location,comments)
 def cell(self,table,row,col,value,location,comments,section='Contents/section1.xml'):
  t=self.sections[section].findall('.//hp:tbl',NS)[table]
  c=t.findall('hp:tr',NS)[row].findall('hp:tc',NS)[col]
  ps=c.findall('.//hp:p',NS);assert len(ps)==1,(location,len(ps))
  self._set(section,ps[0],value,location,comments)
 def image(self,member,file,location,comments):
  assert member in self.parts and member.startswith('BinData/')
  data=Path(file).read_bytes();assert data.startswith(b'\x89PNG\r\n\x1a\n')
  self.images[member]=dict(data=data,location=location,comments=comments,source=str(file),
   old_sha256=hashlib.sha256(self.parts[member]).hexdigest(),new_sha256=hashlib.sha256(data).hexdigest())
 def save(self,out,stem):
  out=Path(out);out.mkdir(parents=True,exist_ok=True)
  clean={n:serialized(r) for n,r in self.sections.items()}
  marked={n:deepcopy(r) for n,r in self.sections.items()}
  head=E.fromstring(self.parts['Contents/header.xml']);styles=head.find('.//hh:charProperties',NS)
  blue={}
  for edit in self.edits.values():
   ident=edit['original_style']
   if ident not in blue:
    original=styles.find(f"hh:charPr[@id='{ident}']",NS);assert original is not None
    copy=deepcopy(original);newid=str(max(int(r.get('id')) for r in styles)+1)
    copy.set('id',newid);copy.set('textColor','#0000FF');styles.append(copy);blue[ident]=newid
   p=list(marked[edit['section']].iter(f'{{{HP}}}p'))[edit['paragraph_index']]
   p.find('hp:run',NS).set('charPrIDRef',blue[ident])
  styles.set('itemCnt',str(len(styles)))
  marked_parts={n:serialized(r) for n,r in marked.items()};marked_parts['Contents/header.xml']=serialized(head)
  full=lambda roots:'\n'.join(''.join(p.xpath('./hp:run/hp:t//text()',namespaces=NS)) for _,r in sorted(roots.items()) for p in r.iter(f'{{{HP}}}p'))
  assert full(self.sections)==full(marked)
  outputs={}
  for name,updates in [('클린본',clean),('수정표시본',marked_parts)]:
   target=out/(stem+'_'+name+'.hwpx')
   with ZipFile(target,'w') as z:
    for info in self.infos:
     data=updates.get(info.filename,self.parts[info.filename])
     if info.filename in self.images:data=self.images[info.filename]['data']
     if info.filename=='Preview/PrvText.txt':data=full(self.sections).encode('utf-8')
     z.writestr(info,data)
   with ZipFile(target) as z:
    assert z.testzip() is None
    for filename in z.namelist():
     if filename.endswith('.xml'):E.fromstring(z.read(filename))
     if filename.startswith('BinData/') and filename not in self.images:assert z.read(filename)==self.parts[filename]
   outputs[name]=dict(path=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest())
  edits=list(self.edits.values());images={k:{a:b for a,b in v.items() if a!='data'} for k,v in self.images.items()}
  report=dict(source=str(self.source),source_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
   text_changes=edits,image_changes=images,outputs=outputs,clean_marked_text_identical=True,
   zip_xml_validated=True,render_verified=False,preview_image_regenerated=False)
  (out/(stem+'_수정기록.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  doc=['<!doctype html><meta charset="utf-8"><title>수정 전후 비교</title><style>body{font:16px/1.65 system-ui;max-width:1200px;margin:30px auto;padding:20px}table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border:1px solid #ccc;padding:14px;vertical-align:top;white-space:pre-wrap}td:last-child{color:#174db6}</style><h1>원고 수정 전후</h1><p>수정표시본의 변경 문단은 파란색입니다. 클린본과 본문 내용은 같습니다. 쪽 배치·최종 PDF 검수는 별도 확인이 필요합니다.</p>']
  for e in edits:doc.append('<h2>'+html.escape(e['location'])+'</h2><table><tr><th>제출본</th><th>수정본</th></tr><tr><td>'+html.escape(e['before'])+'</td><td>'+html.escape(e['after'])+'</td></tr></table>')
  for member,v in self.images.items():
   old=base64.b64encode(self.parts[member]).decode('ascii');new=base64.b64encode(v['data']).decode('ascii')
   doc.append('<h2>'+html.escape(v['location'])+'</h2><table><tr><th>제출본 그림</th><th>수정본 그림</th></tr><tr><td><img style="max-width:100%" src="data:image/png;base64,'+old+'"></td><td><img style="max-width:100%" src="data:image/png;base64,'+new+'"></td></tr></table>')
  (out/(stem+'_수정전후.html')).write_text('\n'.join(doc),encoding='utf-8')
  return report
