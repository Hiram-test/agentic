from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen, Request
import fitz,re,subprocess
from PIL import Image,ImageDraw

p=Path(__file__).parent
refs={
 'mae':('2111.06377',1),'blip2':('2301.12597',1),'clip':('2103.00020',1),
 'detr':('2005.12872',2),'nerf':('2003.08934',2),'pointnet':('1612.00593',2),
 'meshgraphnets':('2010.03409',2),'graphcast':('2212.12794',1),
 'vit':('2010.11929',1),'dino':('2104.14294',2),'dreamfusion':('2209.14988',2),
 'grounding-dino':('2303.05499',2),'sam2':('2408.00714',3),'controlnet':('2302.05543',2),
 'flamingo':('2204.14198',2),'alphafold3':('2404.04796',1),
}
def get(task):
 name,(paper,figure)=task
 f=p/(name+'.pdf')
 url='https://arxiv.org/pdf/'+paper
 proc=subprocess.run(['curl','-fLsS','--max-time','30',url,'-o',str(f)],capture_output=True,text=True)
 if proc.returncode:
  return name,str(proc.stderr)
 try:
  with fitz.open(f) as doc:
   target=[]
   for pn,page in enumerate(doc):
    if pn>14: break
    for block in page.get_text('blocks'):
     text=' '.join(block[4].strip().split())
     if re.match(rf'^(?:Figure|Fig\.)\s+{figure}(?:\s*[:.\u2014]|\s+[A-Z])',text):
      target.append((pn,block[:4],text[:210]))
   return name,target[:4]
 except Exception as e: return name,str(e)
with ThreadPoolExecutor(max_workers=10) as pool:
 out=dict(pool.map(get,refs.items()))
import json
(p/'located.json').write_text(json.dumps(out,indent=2))
for k,l in out.items(): print(k,l)
pages=[]
for name, hits in out.items():
 for pn,box,caption in (hits[:1] if isinstance(hits,list) else []):
  with fitz.open(p/(name+'.pdf')) as doc:
   pg=doc[pn]; pix=pg.get_pixmap(matrix=fitz.Matrix(.60,.60),alpha=False)
   im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
   draw=ImageDraw.Draw(im)
   draw.rectangle(tuple(v*.60 for v in box),outline='red',width=1)
   pages.append((name,im))
for index in range(0,len(pages),8):
 batch=pages[index:index+8]
 w,h=360,505
 sheet=Image.new('RGB',(w*4,h*2),'#eeeeee')
 dr=ImageDraw.Draw(sheet)
 for i,(n,im) in enumerate(batch):
  x,y=(i%4)*w,(i//4)*h
  im.thumbnail((w-10,h-25))
  sheet.paste(im,(x+4,y+24));dr.text((x+5,y+3),n,fill='black')
 sheet.save(p/f'pages-{index//8}.jpg')
