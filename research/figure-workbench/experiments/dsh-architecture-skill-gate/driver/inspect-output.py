from itertools import combinations
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import fitz
from lxml import etree

P='http://schemas.openxmlformats.org/presentationml/2006/main'
ns={'p':P}

def inspect(directory):
    with ZipFile(directory/'figure.pptx') as archive:
        slides=[name for name in archive.namelist() if name.startswith('ppt/slides/slide') and name.endswith('.xml')]
        assert len(slides)==1
        slide=etree.fromstring(archive.read(slides[0]))
    with fitz.open(directory/'figure.pdf') as document:
        assert len(document)==1
        page=document[0]
        lines=[(fitz.Rect(line['bbox']), ''.join(s['text'] for s in line['spans']))
               for block in page.get_text('dict')['blocks'] for line in block.get('lines',[])]
        overlaps=[]
        for (one, a),(two,b) in combinations(lines,2):
            intersect=one & two
            if not intersect.is_empty and min(intersect.width,intersect.height) > 0.85:
                overlaps.append({'a':a,'b':b,'overlap_mm':[round(v*25.4/72,2) for v in (intersect.width,intersect.height)]})
        return {
            'page_mm':[round(v*25.4/72,2) for v in (page.rect.width,page.rect.height)],
            'native_shapes':len(slide.xpath('.//p:sp | .//p:cxnSp',namespaces=ns)),
            'native_groups':len(slide.xpath('.//p:grpSp',namespaces=ns)),
            'pictures':len(slide.xpath('.//p:pic',namespaces=ns)),
            'potential_text_overlap':overlaps,
        }

if __name__=='__main__':
    print(json.dumps(inspect(Path(sys.argv[1])),ensure_ascii=False,indent=2))
