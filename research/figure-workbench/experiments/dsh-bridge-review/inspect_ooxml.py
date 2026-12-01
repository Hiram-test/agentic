from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
with ZipFile('input/manuscript.docx') as z:
    parts=z.namelist(); d=E.fromstring(z.read('word/document.xml')); c=E.fromstring(z.read('word/comments.xml'))
ps=list(d.iter(W+'p'))
active={}; spans={}; lines=[]
for i,p in enumerate(ps):
    text=[]; events=[]; off=0
    for e in p.iter():
        tag=e.tag.removeprefix(W) if isinstance(e.tag,str) else ''
        if tag in ('commentRangeStart','commentRangeEnd','commentReference'):
            id=e.get(W+'id'); events.append(f'{tag}:{id}@{off}')
            if tag=='commentRangeStart': active[id]=(i,off,[])
            if tag=='commentRangeEnd':
                a,b,ss=active.pop(id); spans[id]=(a,b,i,off,''.join(ss))
        elif tag in ('t','tab','br','cr'):
            s=(e.text or '') if tag=='t' else ('\t' if tag=='tab' else '\n'); text.append(s); off+=len(s)
            for a,b,ss in active.values(): ss.append(s)
        elif tag in ('instrText','fldSimple','fldChar','drawing','pict'):
            events.append(f'{tag}@{off}:{e.text or e.get(W+"instr") or e.get(W+"fldCharType") or ""}')
    for a,b,ss in active.values(): ss.append('\n')
    style=p.find(f'{W}pPr/{W}pStyle'); style=style.get(W+'val') if style is not None else ''
    lines.append(f'{i:03} {style} {"".join(text)}'+(f'\n    [{"; ".join(events)}]' if events else ''))
Path('body-inspection.txt').write_text('\n'.join(lines),encoding='utf-8')
lines=[repr(parts)]
for e in c:
    id=e.get(W+'id'); txt='\n'.join(''.join(t.text or '' for t in p.iter(W+'t')) for p in e.iter(W+'p'))
    lines.append(f'{id} {txt}\n  {spans.get(id)!r}')
Path('comment-inspection.txt').write_text('\n'.join(lines),encoding='utf-8')
