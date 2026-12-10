"""Make marked/clean work copies for completed methodological clarifications.

Study numbers remain the submitted values. Final validation results and rendering
are deliberately not claimed. Never edit the original HWP or original HWPX.
"""
from prepare import *
from lxml import etree as E
from copy import deepcopy
import html,zlib,struct

assert json.loads((HERE/'제출기준본_확정.json').read_text(encoding='utf-8'))['user_confirmed_uploaded_version']
saved=HERE/'원고기준_보관'; source=saved/'MSDIQ_20261106_그림영문화.hwpx'
spec=importlib.util.spec_from_file_location('read_hwp',PROJECT/'.review_tmp/compare_hwp.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
compound=module.CFB(saved/'MSDIQ_20261027.hwp')
hwp_images=[]
for name in compound.paths:
    if name.startswith('BinData/'):
        data=compound.read(name)
        try:data=zlib.decompress(data,-15)
        except zlib.error:pass
        hwp_images.append(hashlib.sha256(data).hexdigest())
paras=json.loads((saved/'MSDIQ_20261027.json').read_text(encoding='utf-8'))
normalize=lambda s:re.sub(r'\s+','',s)
hwp_text=normalize(''.join(x['text'] for x in paras))
hp='http://www.hancom.co.kr/hwpml/2011/paragraph';hh='http://www.hancom.co.kr/hwpml/2011/head';ns={'hp':hp,'hh':hh}
with zipfile.ZipFile(source) as z:
    blobs={n:z.read(n) for n in z.namelist()};infos=z.infolist()
sections={n:E.fromstring(v) for n,v in blobs.items() if re.fullmatch(r'Contents/section\d+\.xml',n)}
fulltext=lambda ss:'\n'.join(t for _,root in sorted(ss.items()) for t in root.xpath('//hp:t//text()',namespaces=ns))
hwpx_text=normalize(fulltext(sections))
header='JKSCI한국컴퓨터정보학회논문지JournalofTheKoreaSocietyofComputerandInformationVol.24No.1,pp.0-0,January2019https://doi.org/10.9708/jksci.2019.24.01.000'
assert hwp_text.count(header)==hwpx_text.count(header)==1
assert hwp_text.replace(header,'')==hwpx_text.replace(header,'')
image_hashes=[hashlib.sha256(v).hexdigest() for n,v in blobs.items() if n.startswith('BinData/')]
assert sorted(hwp_images)==sorted(image_hashes) and len(hwp_images)==4
changes=[]
targets=[
 ('IV.2','R1-01b;R3-02b','도구 고정 후 정밀도',
  '개발·평가는 저장소를 공유한다.',
  '개발·평가에 같은 저장소와 일부 호출 지점이 포함되므로 본 평가는 탐색적 평가로 한정한다.'),
 ('V.2','R1-01c','B에서 N1Trace와',
  '표본 B의 가중 정밀도도 네 도구보다 높게 관측되었다.',
  '표본 B의 가중 정밀도도 네 도구보다 높게 관측되었다. 이 비교에는 도구별 지원 API, 함수 간 탐색 범위와 실행 성공 여부의 차이가 함께 반영되어 있다.'),
]
for loc,comments,prefix,old,new in targets:
    found=[]
    for name,root in sections.items():
        for para in root.findall('.//hp:p',ns):
            txt=''.join(para.xpath('./hp:run/hp:t//text()',namespaces=ns))
            if txt.startswith(prefix):found.append((name,para,txt))
    assert len(found)==1,(prefix,len(found))
    name,para,before=found[0]
    runs=para.findall('hp:run',ns);assert len(runs)==1
    texts=runs[0].findall('hp:t',ns);assert len(texts)==1 and len(texts[0])==0
    assert before.count(old)==1
    after=before.replace(old,new);texts[0].text=after
    # Invalidate the owning paragraph's old line layout after changing its text.
    for cached in para.findall('hp:linesegarray',ns):para.remove(cached)
    changes.append(dict(location=loc,comments=comments,section=name,before=before,after=after,
        original_character_style=runs[0].get('charPrIDRef'),reason='평가 범위와 비교 조건 명시; 수치 변경 없음'))

out=B/'원고작업';out.mkdir(exist_ok=True)
baseline=out/'00_제출기준_편집사본.hwpx'
if baseline.exists():assert sha(baseline)==sha(source)
else:shutil.copy2(source,baseline)
serial=lambda node:E.tostring(node,encoding='UTF-8',xml_declaration=True,standalone=True)
clean_parts={n:serial(root) for n,root in sections.items()}
marked_sections={n:deepcopy(root) for n,root in sections.items()}
head=E.fromstring(blobs['Contents/header.xml']);charprops=head.find('.//hh:charProperties',ns);assert charprops is not None
blue={}
for change in changes:
    old_id=change['original_character_style']
    if old_id not in blue:
        existing=charprops.find(f"hh:charPr[@id='{old_id}']",ns);assert existing is not None
        new_id=str(max(int(c.get('id')) for c in charprops)+1);newstyle=deepcopy(existing)
        newstyle.set('id',new_id);newstyle.set('textColor','#0000FF');charprops.append(newstyle);blue[old_id]=new_id
    for para in marked_sections[change['section']].findall('.//hp:p',ns):
        if ''.join(para.xpath('./hp:run/hp:t//text()',namespaces=ns))==change['after']:
            para.find('hp:run',ns).set('charPrIDRef',blue[old_id])
charprops.set('itemCnt',str(len(charprops)))
marked_parts={n:serial(root) for n,root in marked_sections.items()};marked_parts['Contents/header.xml']=serial(head)
assert fulltext(sections)==fulltext(marked_sections)
names={'clean':'MSDIQ_20261210_재심수정_클린_진행본.hwpx','marked':'MSDIQ_20261210_재심수정_수정표시_진행본.hwpx'}
def write_package(filename,updates):
    with zipfile.ZipFile(out/filename,'w') as z:
        for info in infos:
            content=updates.get(info.filename,blobs[info.filename])
            if info.filename=='Preview/PrvText.txt':content=fulltext(sections).encode('utf-8')
            z.writestr(info,content)
    with zipfile.ZipFile(out/filename) as z:
        assert z.testzip() is None
        for n in z.namelist():
            if n.endswith('.xml'):E.fromstring(z.read(n))
            if n.startswith('BinData/'):assert z.read(n)==blobs[n]
write_package(names['clean'],clean_parts);write_package(names['marked'],marked_parts)
# Every numeric token in changed paragraphs remains exactly the original token.
assert all(re.findall(r'\d+(?:\.\d+)?',c['before'])==re.findall(r'\d+(?:\.\d+)?',c['after']) for c in changes)
report=dict(time=stamp(),submitted_hwp_sha256=sha(saved/'MSDIQ_20261027.hwp'),editing_hwpx_sha256=sha(source),
    normalized_text_equal_except_header_extraction_order=True,image_hashes_all_four_match=True,
    changes=changes,clean_marked_text_identical=True,numeric_tokens_preserved=True,
    originals_unchanged=sha(PROJECT/'MSDIQ_20261027.hwp')==sha(saved/'MSDIQ_20261027.hwp'),
    render_verified=False,final_validation_results_applied=False,
    files={kind:dict(path=str((out/name).relative_to(B)),sha256=sha(out/name)) for kind,name in names.items()})
assert report['originals_unchanged']
dump(HERE/'원고_진행본_검증.json',report)
(out/'읽어주세요.txt').write_text('재심 원고 작업본 — 최종 제출용 아님\n\n제출 기준: 사용자 확인 최상위 MSDIQ_20261027.hwp.\n편집 사본은 제출 HWP와 추출 본문·표 텍스트가 같고 그림 4개의 바이트 해시도 일치한다.\n추출 순서가 다른 머리말 블록은 같은 내용임을 별도로 대조했다.\n\n이번 진행본은 IV.2의 탐색적 평가 범위와 V.2의 비교 조건 두 문단만 보완했다.\n추가 검증 결과·수정 라벨·새 성능 수치는 아직 반영하지 않았다. 기존 숫자는 유지했다.\n수정표시본은 변경된 문단을 파란색으로 표시한다. 클린본과 텍스트는 동일하다.\n\nHWPX ZIP·XML·본문·수치·그림 보존을 확인했다. 현재 한글 편집기/문서 세션이 없어 새 쪽 배치와 PDF 렌더링은 확인하지 못했다.\n최종 결과 통합 후 한글에서 열어 쪽수·줄바꿈·표·그림을 검수하고 PDF를 생성해야 한다.\n기술 참고: https://github.com/yongkyu4803/hwp-document-skill/blob/main/hwpx-document/references/hwpx-package-structure.md\n',encoding='utf-8')
parts=['<!doctype html><meta charset="utf-8"><title>재심 문단 수정 전후</title><style>body{font:16px/1.7 system-ui;max-width:1200px;margin:35px auto;padding:0 20px}table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{padding:18px;border:1px solid #ccc;vertical-align:top}td:nth-child(2){color:#144bb8}h1{font-size:25px}</style><h1>재심 문단 수정 전후 · 진행본</h1><p>추가 검증 수치 반영 전입니다. 숫자와 그림은 제출본을 유지했습니다.</p>']
for c in changes:parts.append(f'<h2>{html.escape(c["location"])} · {html.escape(c["comments"])}</h2><table><tr><th>제출본</th><th>수정 진행본</th></tr><tr><td>{html.escape(c["before"])}</td><td>{html.escape(c["after"])}</td></tr></table>')
(out/'문단_수정전후.html').write_text('\n'.join(parts),encoding='utf-8')
text='원고 작업본 반영 기록 — '+stamp()+'\n제출본 동일성·원고 검증: dashboard/revision/원고_진행본_검증.json\n\n'
for c in changes:text+=f'[{c["location"]} / {c["comments"]}]\n수정 전: {c["before"]}\n수정 후: {c["after"]}\n\n'
text+='추가 검증 수치 미반영. 원고작업/의 진행본이며 제출용 최종본이 아니다. 표시본·클린본 텍스트 일치, 원본과 숫자·그림 보존. 새 PDF/쪽 배치 검수는 남아 있다.\n'
(R/'15_원고작업본_수정기록.txt').write_text(text,encoding='utf-8')
log('제출 기준 대조 후 문단 보완 진행본 2종 생성',{'changes':len(changes),'clean_marked_text_identical':True,'final_validation_results_applied':False,'render_verified':False})
print(json.dumps({k:v for k,v in report.items() if k!='changes'},ensure_ascii=False,indent=2))
