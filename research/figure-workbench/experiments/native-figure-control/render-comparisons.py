from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess

root=Path(__file__).resolve().parent
old=Path('/workspace/scratch/dsh-two-bridge-figures.Vk9ajj')
font=ImageFont.truetype(subprocess.check_output(['fc-match','-f','%{file}','DejaVu Sans:style=Bold'], text=True),23)
for case, title in [('damage','Bridge Defect Localization'),('wind','Bridge Wind Response Identification')]:
    rows=[('Stock Codex CLI',root/'previews'/f'cli-{case}.png'),('Stock DSH',root/f'dsh-{case}'/'framework.png')]
    if case=='damage':
        rows.append(('Fresh sub-agent',root/'sub-damage'/'component-defect-framework.png'))
    rows.append(('DSH with the review workflow',old/case/'run'/'draft-01'/'figure.png'))
    pictures=[]
    for label,path in rows:
        with Image.open(path) as source:
            img=source.convert('RGB').resize((1200,round(source.height*1200/source.width)),Image.Resampling.LANCZOS)
        pictures.append((label,img))
    panel=Image.new('RGB',(1248,28+sum(image.height+77 for _,image in pictures)),'white')
    draw=ImageDraw.Draw(panel)
    y=24
    for label,image in pictures:
        draw.text((24,y),label,font=font,fill='#222222')
        panel.paste(image,(24,y+35))
        y+=image.height+63
        draw.line((24,y-9,1224,y-9),fill='#dddddd')
    panel.save(root/'previews'/f'{title} Comparison.png',optimize=True)
