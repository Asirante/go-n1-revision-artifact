import pathlib,re,collections
b=pathlib.Path(__file__).resolve().parent
for pkt in [33,34,40]:
 for n in [1,5,20]:
  txt=(b/f'RV-{pkt:03d}/n{n}_r1.log').read_text();chunks=re.split(r'(?=    rv_blind_test.go:\d+: (?:XORM|SQL ))',txt)[1:];print(pkt,n,'queries',len(chunks))
  counts=collections.Counter()
  for c in chunks:
   head=c.splitlines()[0];target=(pkt==33 and '.buildCondition(' in c or pkt==34 and '/scim.getGroupMember(' in c or pkt==40 and ').compressFileToArchive(' in c)
   if target:
    table=re.search(r'FROM [`]?([a-z_]+)',head);args=re.search(r'args=\[(.*?)\]',head) or re.search(r' \[(.*?)\] - ',head);counts[(table[1] if table else head[:60],args[1] if args else '??')]+=1
  print(counts)
