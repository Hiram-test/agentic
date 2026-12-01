from pathlib import Path
from zipfile import ZipFile
from PIL import Image
from lxml import etree
import io
import json
import re
import subprocess

root=Path(__file__).resolve().parent.parent
first=root/'dsh-first'
second=root/'dsh-second'
evidence=second/'evidence'
evidence.mkdir()
image_rows=[]
with ZipFile(second/'manuscript.docx') as docx:
    document=etree.fromstring(docx.read('word/document.xml'))
    rels=etree.fromstring(docx.read('word/_rels/document.xml.rels'))
    targets={el.get('Id'):el.get('Target') for el in rels if el.get('Type','').endswith('/image')}
    for ix, el in enumerate(document.xpath('//*[local-name()="blip" or local-name()="imagedata"]'),1):
        rel=next((v for k,v in el.attrib.items() if k.endswith(('}embed','}id','}link'))),None)
        target=targets.get(rel)
        if not target or not target.startswith('media/'):
            image_rows.append({'index':ix,'source':target,'local_media':False})
            continue
        with Image.open(io.BytesIO(docx.read('word/'+target))) as embedded:
            image=embedded.convert('RGB')
            out=evidence/f'embedded-{ix}.png'
            image.save(out)
            image_rows.append({'index':ix,'source':target,'preview':out.name,'size':image.size,'channel_ranges':image.getextrema()})
render=subprocess.run(['soffice',f'-env:UserInstallation={evidence.as_uri()}/office-profile','--headless','--convert-to','pdf','--outdir',str(evidence),str(second/'manuscript.docx')],capture_output=True,text=True,timeout=50)
pdf=evidence/'manuscript.pdf'
pages=[]
if pdf.is_file():
    txt=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
    for page, content in enumerate(txt.split('\f'),1):
        if re.search(r'^\s*(?:Fig(?:ure)?\.?\s*\d+[.:]|图\s*\d+[.：])',content,re.M|re.I):
            subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-r','125','-png',str(pdf),str(evidence/'page')],check=True,timeout=30)
            pages.append(page)
(evidence/'inventory.json').write_text(json.dumps({'embedded_images':image_rows,'rendered_caption_pages':pages,'pdf_created':pdf.is_file()},ensure_ascii=False,indent=2))
print('DSH inventory:',len(image_rows),'image references;',len(pages),'caption pages rendered',flush=True)
subprocess.run(['python',str(first/'run.py')],check=True,timeout=165)
(evidence/'first-review.txt').write_bytes((first/'review.txt').read_bytes())
subprocess.run(['python',str(second/'run.py')],check=True,timeout=165)
