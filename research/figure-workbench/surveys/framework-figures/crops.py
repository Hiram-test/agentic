from pathlib import Path
import fitz
from PIL import Image,ImageDraw
refs={
 'mae':(1,1,(302,193,551,339)),'blip2':(1,1,(301,209,551,329)),'clip':(2,1,(53,61,545,252)),
 'detr':(7,2,(31,34,386,131)),'nerf':(5,2,(31,34,386,146)),
 'pointnet':(3,2,(50,67,550,238)),'meshgraphnets':(2,1,(104,73,509,295)),
 'graphcast':(3,1,(59,82,540,547)),'vit':(3,1,(105,70,512,265)),
 'dino':(2,2,(305,60,549,227)),'dreamfusion':(5,3,(104,65,510,219)),
 'grounding-dino':(5,3,(131,101,485,364)),'sam2':(5,3,(68,39,547,168)),
 'controlnet':(4,3,(305,60,551,409)),'flamingo':(4,3,(103,54,513,251)),
}
p=Path(__file__).parent
(p/'images').mkdir(exist_ok=True)
for name,(page,figure,box) in refs.items():
 with fitz.open(p/(name+'.pdf')) as doc:
  doc[page-1].get_pixmap(matrix=fitz.Matrix(2.0,2.0),clip=fitz.Rect(box),alpha=False).save(p/'images'/(name+'.png'))
def contact(files,number):
 w,h=530,333
 sheet=Image.new('RGB',(w*3,h*((len(files)+2)//3)),'#EFEFEF')
 d=ImageDraw.Draw(sheet)
 for i,name in enumerate(files):
  x,y=(i%3)*w,(i//3)*h
  im=Image.open(p/'images'/(name+'.png')).convert('RGB')
  im.thumbnail((w-16,h-42))
  sheet.paste(im,(x+6,y+30));d.text((x+8,y+5),name,fill='black',font_size=16)
 sheet.save(p/f'figures-{number}.png')
contact(list(refs)[:9],1)
contact(list(refs)[9:],2)
