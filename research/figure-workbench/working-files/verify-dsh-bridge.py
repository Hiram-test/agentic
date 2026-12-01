from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import re
from lxml import etree as E
from difflib import SequenceMatcher
job=Path('/workspace/scratch/dsh-bridge-review')
a=job/'input/manuscript.docx'
b=job/'output/manuscript-dsh.docx'
n={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{'+n['w']+'}'
def parse(z, f):
    return E.fromstring(z.read(f))
def xp(p, q):
    return p.xpath(q,namespaces=n)
def txt(p):
    return ''.join(xp(p, './/w:t/text()'))
def map_comments(doc):
    return {e.get(W+'id'):i for i,p in enumerate(xp(doc, '//w:body//w:p')) for e in xp(p,'.//w:commentRangeStart|.//w:commentReference')}
def obj_counts(doc):
    return {t:len(xp(doc, '//w:'+t)) for t in ('drawing','pict','tbl','fldSimple','instrText','commentRangeStart','commentRangeEnd','commentReference','ins','del')}
with ZipFile(a) as za, ZipFile(b) as zb:
    print('ZIP integrity:',zb.testzip())
    delta=[f for f in sorted(set(za.namelist())|set(zb.namelist())) if f not in za.namelist() or f not in zb.namelist() or za.read(f)!=zb.read(f)]
    print('Changed parts:',delta)
    da,db=[parse(z,'word/document.xml') for z in (za,zb)]
    pa,pb=[xp(d,'//w:body//w:p') for d in (da,db)]
    ca,cb=map_comments(da),map_comments(db)
    qa={c.get(W+'id'):txt(c) for c in parse(za,'word/comments.xml')}
    pmap=Counter(ca.values())
    print('Paragraph counts:',len(pa),len(pb),'tracked objects:',obj_counts(da),obj_counts(db))
    for attr in ('instrText','fldSimple','pStyle','drawing','pict','tblPr','bookmarkStart','bookmarkEnd'):
        cmp=lambda d: [E.tostring(x,method='c14n') for x in xp(d,'//w:'+attr)]
        print(attr,cmp(da)==cmp(db))
    print('Comment anchor positions unchanged:',ca==cb)
    if len(pa)==len(pb):
        changes=[i for i,(x,y) in enumerate(zip(pa,pb)) if txt(x)!=txt(y)]
        print('Changed paragraphs:',changes,'without comment:',sorted(set(changes)-set(ca.values())))
        print('Changes on check-comment paragraphs:',[int(k)+1 for k,i in ca.items() if '｜核｜' in qa[k] and i in changes])
        for k,i in ca.items():
            if '｜改｜' not in qa[k]:
                continue
            old,new=txt(pa[i]),txt(pb[i])
            print(f'\n#{int(k)+1:02d} paragraph {i} ({pmap[i]} comment anchors) changed={old!=new}:')
            sm=SequenceMatcher(a=old.split(),b=new.split(),autojunk=False)
            for op,aa,ab,ba,bb in sm.get_opcodes():
                if op!='equal':
                    print(op,' '.join(old.split()[aa:ab]),'=>',' '.join(new.split()[ba:bb]))
    abs_text=next(txt(p) for p in pb if txt(p).startswith('ABSTRACT:')).split(':',1)[1].strip()
    print('\nABSTRACT',len(re.findall(r"[\w]+(?:[-’'][\w]+)*",abs_text)),len(re.split(r'(?<=[.!?])\s+(?=[A-Z])',abs_text)))
    print(abs_text)
    print('Field instructions:',xp(db,'//w:instrText/text()'))
