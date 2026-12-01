from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from hashlib import sha256
import re

ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
w = '{'+ns['w']+'}'
D='word/document.xml'
source=Path('input/manuscript.docx')
output=Path('output/manuscript-dsh.docx')

def check(v):
    return E.tostring(v, with_tail=False)

def body_text(p):
    return ''.join(p.xpath('.//w:t/text()', namespaces=ns))

def anchors(p):
    events=[]; now=0; active=None; outside={}; insides={}
    for j,x in enumerate(p):
        start=now
        if x.tag==w+'commentRangeStart':
            assert active is None
            active=int(x.get(w+'id'))+1
            insides[active] = {}
            events.append(('start',active,j,start))
        elif x.tag==w+'commentRangeEnd':
            assert active==int(x.get(w+'id'))+1
            events.append(('end',active,j,start)); active=None
        else:
            (outside if active is None else insides[active])[j]=x
            now+=len(body_text(x))
            for ref in x.iter(w+'commentReference'):
                events.append(('ref',int(ref.get(w+'id'))+1,j,now))
    assert active is None
    return events,outside,insides

expected_sha={'manuscript.docx':'f44de52bf5d91a564b9efddd67d5bfa0e4d233bc972346064c72e3751f93d19c','writing-skill-v5.txt':'91c8e113677d33276c6b282789784eeccf39a13a1aca29caf37c86503ff1504a','exemplar-notes.txt':'8d05098c8c462e5a3ad4fbb1d03bc0af16157becaa3defdbe0490dee9c54b4f4'}
assert all(sha256((source.parent/p).read_bytes()).hexdigest()==h for p,h in expected_sha.items())
with ZipFile(source) as a, ZipFile(output) as b:
    assert a.testzip() is None and b.testzip() is None
    assert a.namelist()==b.namelist() and a.comment==b.comment
    changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
    assert changed==[D]
    print(f'ZIP CRC OK; {len(a.namelist())} parts total; only {D} changed.')
    before=E.fromstring(a.read(D)); after=E.fromstring(b.read(D)); comments=E.fromstring(b.read('word/comments.xml'))
allowed={}
for e in comments:
    n,op,_=body_text(e).split('｜',2); n=int(n); assert int(e.get(w+'id'))==n-1
    allowed[n]=op
assert len(allowed)==27 and Counter(allowed.values())=={'改':22,'核':5}
normal=' '.join
oldp=before.xpath('./w:body/w:p',namespaces=ns); newp=after.xpath('./w:body/w:p',namespaces=ns)
assert len(oldp)==len(newp)==90
seen=Counter(); changes=[]; lines=[]
for i,(p,q) in enumerate(zip(oldp,newp)):
    ev1,out1,in1=anchors(p); ev2,out2,in2=anchors(q)
    assert [e[:3] for e in ev1]==[e[:3] for e in ev2]
    assert out1.keys()==out2.keys() and all(check(out1[j])==check(out2[j]) for j in out1)
    assert in1.keys()==in2.keys()
    if check(p)!=check(q): changes.append(i)
    for n in in1:
        events1=[e for e in ev1 if e[1]==n]; events2=[e for e in ev2 if e[1]==n]; seen[n]+=1
        assert [e[0] for e in events1]==['start','end','ref']
        t1=''.join(body_text(e) for e in in1[n].values()); t2=''.join(body_text(e) for e in in2[n].values())
        assert events1[0][3]==events2[0][3]
        assert events1[1][3]-events1[0][3]==len(t1) and events2[1][3]-events2[0][3]==len(t2)
        assert events2[1][3]==events2[2][3]
        if allowed[n]=='核':
            assert t1==t2 and events1==events2 and check(p)==check(q)
        else:
            assert t1!=t2
        assert bool(t2)==(n not in (15,18))
        lines.append(f'{n:02d}  P{i+1:02d}  {events1[0][3]}–{events1[1][3]} → {events2[0][3]}–{events2[1][3]}\n  {t1}\n  {t2}')
assert seen==Counter({n:1 for n in range(1,28)})
assert len(changes)==22
orig_nodes=list(before.iter()); edited_nodes=list(after.iter())
assert len(orig_nodes)==len(edited_nodes)
num_t=0
for x,y in zip(orig_nodes,edited_nodes):
    assert x.tag==y.tag and x.tail==y.tail and x.nsmap==y.nsmap and len(x)==len(y)
    if x.tag==w+'t' and x.text!=y.text:
        num_t+=1
        assert dict(x.attrib)==dict(y.attrib)
    else:
        assert x.text==y.text and dict(x.attrib)==dict(y.attrib)
assert all(check(x)==check(y) for x,y in zip(oldp[55:],newp[55:]))
style=lambda p:p.find(f'{w}pPr/{w}pStyle').get(w+'val')
assert all(style(p)=='Referencetext' for p in newp[56:])
citations=lambda ps:re.findall(r'\([A-Za-zÀ-ÿ][^()\n]*?(?:19|20)\d{2}[a-z]?\)|\b[A-Z][\wÀ-ÿ-]+(?: et al\.| & [A-Z][\wÀ-ÿ-]+) \((?:19|20)\d{2}[a-z]?\)', '\n'.join(map(body_text,ps)))
assert citations(oldp[:55])==citations(newp[:55])
figtags=('fldSimple','instrText','fldChar','drawing','bookmarkStart','bookmarkEnd','tbl','sectPr')
for tag in figtags:
    xs=list(before.iter(w+tag)); ys=list(after.iter(w+tag))
    assert list(map(check,xs))==list(map(check,ys))
    print(f'{tag}: {len(xs)} unchanged')
fields=[e.get(w+'instr').strip() for e in after.iter(w+'fldSimple')]
assert fields==['REF KeynoteFigureOne \\h','SEQ Figure \\* ARABIC']
assert [body_text(e) for e in after.iter(w+'fldSimple')]==['1','1']
abstract=body_text(newp[3]); assert abstract.startswith('ABSTRACT: ')
abstract=abstract.removeprefix('ABSTRACT: ')
sents=re.split(r'(?<=[.?!])\s+',abstract)
assert len(sents)==8 and all(re.search('[.?!]$',s) for s in sents)
counts=[len(re.findall(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*",s)) for s in sents]
split_hyphens=len(re.findall(r'[A-Za-z]+',abstract))
assert sum(counts)<=150 and split_hyphens<=150
print(f'Abstract: {len(sents)} sentences, {sum(counts)} words ({split_hyphens} splitting hyphens), by sentence {counts}')
print(f'{len(changes)} changed paragraphs / {num_t} changed w:t nodes, same structure and attributes; 27 triples intact (2 zero-width deletions); 5 review-only paragraphs and 34 references exact; author-year citation order unchanged.')
Path('verified-anchor-diff.txt').write_text('\n\n'.join(lines),encoding='utf-8')
