from argparse import ArgumentParser
import io
import os
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

import fitz
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

parser = ArgumentParser(description='Build the V4 schematic supplement and the expanded V4 PDF.')
parser.add_argument('--base-pdf', type=Path, required=True, help='restored original V4 PDF')
args = parser.parse_args()
base_path = args.base_pdf.resolve(strict=True)
os.chdir(Path(__file__).resolve().parent)

cases = json.loads(Path('cases.json').read_text())
rules = json.loads(Path('rules.json').read_text())
output = Path('deliverables')
output.mkdir(exist_ok=True)
supplement = output / 'figure-knowledge-base-v4-schematics.pdf'

font = 'STSong-Light'
pdfmetrics.registerFont(UnicodeCIDFont(font))
W, H = 540, 720
M = 36
blue = HexColor('#224c6e')
ink = HexColor('#1c2630')
muted = HexColor('#4e616f')
line = HexColor('#e3e9ed')
canvas = Canvas(str(supplement), pagesize=(W, H), pageCompression=1)
canvas.setTitle('科研 Framework 作图知识库 V4：主图小示意')
canvas.setSubject('跨领域论文框架图的对象画法与验收规则')
y = 0

def start(eyebrow, title, subtitle):
    global y
    y = 38
    para(eyebrow, 10, 15, blue)
    y += 8
    para(title, 23, 33, ink)
    y += 6
    para(subtitle, 10.5, 16, muted)
    y += 12

def para(txt, size=11, leading=16, color=ink, markup=False):
    global y
    p = Paragraph(txt if markup else escape(txt),
        ParagraphStyle('cjk', fontName=font, fontSize=size, leading=leading,
                       textColor=color, wordWrap='CJK'))
    _, height = p.wrap(W - 2*M, H)
    p.drawOn(canvas, M, H-y-height)
    y += height

def source_link(url, license=None):
    linktext = f'<link href="{escape(url)}" color="#224c6e">查看论文原图 ↗</link>'
    if license:
        licurl = f'https://creativecommons.org/licenses/by/{license}/'
        linktext += f'　｜　<link href="{licurl}" color="#224c6e">CC BY {license}</link> · 裁取原图图窗'
    para(linktext, 10, 15, muted, markup=True)

def finish():
    assert y < 667, (canvas.getPageNumber(), y)
    canvas.setStrokeColor(line)
    canvas.line(M, 36, W-M, 36)
    canvas.setFillColor(muted)
    canvas.setFont(font, 9)
    canvas.drawString(M, 21, '科研 Framework 作图知识库 V4 · 主图小示意')
    canvas.drawRightString(W-M, 21, str(81+canvas.getPageNumber()))
    canvas.showPage()

def embed(case, max_height=320):
    global y
    if 'pdf_page' in case:
        with fitz.open('sources/'+case['source']+'.pdf') as doc:
            pix = doc[case['pdf_page']-1].get_pixmap(
                matrix=fitz.Matrix(2.7, 2.7), clip=fitz.Rect(case['rect']), alpha=False)
            image = Image.frombytes('RGB', (pix.width,pix.height), pix.samples)
    else:
        image = Image.open('sources/'+case['source']+'.png').convert('RGB')
        x0,y0,x1,y1 = case['crop']
        width,height = image.size
        image = image.crop((round(x0*width),round(y0*height),round(x1*width),round(y1*height)))
    image.thumbnail((1450,1250), Image.Resampling.LANCZOS)
    ratio = min((W-2*M-16)/image.width, max_height/image.height)
    draw_width, draw_height = image.width*ratio, image.height*ratio
    buf = io.BytesIO()
    image.save(buf, format='JPEG', quality=92, subsampling=0)
    buf.seek(0)
    canvas.drawImage(ImageReader(buf), (W-draw_width)/2, H-y-draw_height, draw_width, draw_height)
    y += draw_height + 14

canvas.bookmarkPage('overview')
canvas.addOutlineEntry('04 主图小示意', 'overview')
start('04  主图小示意｜可复用画法','先选表达方式，再画对象',
      '库外目检 20 篇，精选 12 篇作为视觉案例。案例按对象承担的信息分类，可用于框架主图的素材设计和交付审查。')
for title, body, ids in rules:
    para(title+'　'+ids, 12.4, 18, blue)
    para(body, 10.5, 15.5)
    y += 7
finish()
for case in cases[:6]:
    canvas.bookmarkPage(case['id'])
    canvas.addOutlineEntry(case['id']+' '+case['title'], case['id'], level=1)
    start('04  主图小示意｜'+case['id'],case['title'],case['venue'])
    embed(case)
    para('适用对象　'+case['object'], 10, 15, muted)
    y += 7
    para(case['use'], 11.5, 18)
    y += 9
    para('检查　'+case['check'], 11, 17, blue)
    y += 10
    source_link(case['url'],case['license'])
    finish()

for group in (cases[6:9],cases[9:12]):
    index_id = group[0]['id']
    canvas.bookmarkPage(index_id)
    canvas.addOutlineEntry(index_id+'–'+group[-1]['id']+' 原图索引', index_id, level=1)
    start('04  主图小示意｜原图索引','更多库外选例',
          '按对象和表达目的查找。下列链接指向论文原图或含指定图的原论文页。')
    for case in group:
        para(case['id']+'　'+case['title'], 14, 21, blue)
        para(case['venue']+'　｜　'+case['object'], 10, 16, muted)
        y += 4
        para(case['use'])
        source_link(case['url'])
        y += 19
    finish()
canvas.save()

md = [
    '# V4 补充 · 框架主图的小示意',
    '',
    '从 V4 之外逐图查看 20 篇原始论文，收录 12 个可迁移的画法。六幅开放许可原图局部见 [补充 PDF](figure-knowledge-base-v4-schematics.pdf)。可用本页按对象和表达目的检索，再点开相应的论文原图。页码以合并后的 V4 为准。',
    '',
    '## 可复用规则（第 82 页）',
    ''
]
for title, body, ids in rules:
    md.append(f'- **{title}。** {body} 参见 {ids}。')
md.extend(['','## 论文案例',''])
for index, case in enumerate(cases):
    page = index+83 if index < 6 else 89 + (index-6)//3
    md.extend([
        f"### {case['id']} {case['title']}（第 {page} 页）", '',
        f"{case['venue']}。适用对象为{case['object']}。{case['use']}",
    ])
    if 'check' in case:
        md.append(f"{case['check']}")
    source = f"[论文原图]({case['url']})"
    if 'license' in case:
        source += f" · PDF 裁图依据 [CC BY {case['license']}](https://creativecommons.org/licenses/by/{case['license']}/)。"
    md.extend([source,''])
(output/'SCHEMATIC-REFERENCES.md').write_text('\n'.join(md), encoding='utf-8')

combined = output/'figure-knowledge-base-v4-expanded.pdf'
shutil.copyfile(base_path,combined)
with fitz.open(combined) as doc, fitz.open(supplement) as add:
    original_toc = doc.get_toc()
    doc.insert_pdf(add)
    doc.set_toc(original_toc + [[level, title, doc.page_count-add.page_count+page] for level, title, page in add.get_toc()])
    doc.saveIncr()
