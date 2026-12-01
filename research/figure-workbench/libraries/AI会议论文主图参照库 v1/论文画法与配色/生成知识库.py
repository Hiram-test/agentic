from collections import Counter, defaultdict
from pathlib import Path
import colorsys
import csv
import json

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from pptx.oxml.xmlchemy import OxmlElement

from 框架图数据 import FIGURES, OBJECTS

ROOT=Path(__file__).parent
RAW=ROOT/'原图'
# Normalized regions and hue intervals for marks on compressed papers' figures.
SAMPLE = {
 'BIM':[
    ('几何工作流蓝线',(.006,.19,.239,.33),(.52,.67)),
    ('融合工作流绿线',(.265,.19,.735,.285),(.22,.47)),
    ('运维工作流橙线',(.77,.19,.997,.26),(.015,.14))],
 'SYN':[
    ('第二模块蓝紫轮廓',(.145,.43,.99,.52),(.57,.78)),
    ('验证面板蓝紫字或线',(.38,.08,.975,.31),(.53,.77))],
 'VQA':[
    ('视觉编码区域蓝色块',(.16,.57,.45,.93),(.54,.72)),
    ('融合编码区域橙色块',(.20,.03,.56,.45),(.015,.15)),
    ('多模态解码区域绿块',(.61,.10,.95,.58),(.21,.49))],
 'RSER':[
    ('天气预报区标题底',(.48,.005,.98,.072),(.78,.98)),
    ('流程卡片浅青底',(.20,.10,.40,.36),(.43,.57)),
    ('流程节点深蓝标签底',(.22,.26,.39,.32),(.56,.68))],
}

# Select outline colors present in precisely identified original image regions.
POINTED = {
 'SAM': [
    ('模型分区描边',(680,62,1245,390),'#FFE699'),
    ('掩膜解码器描边',(700,76,1244,162),'#F5A748'),
    ('提示编码器描边',(725,325,865,381),'#C091D4'),
    ('图像编码器描边',(931,175,1197,385),'#8EBA76')],
 'LDM': [
    ('像素域描边',(22,12,174,354),'#B7534F'),
    ('潜空间描边',(167,18,788,375),'#81B265'),
    ('编解码器描边',(103,22,159,134),'#6C8DBE')],
 'SYN': [
    ('桥体模型源图中灰',(650,300,1220,785),'#797873'),
    ('桥体模型源图深灰',(1250,430,1880,810),'#535353'),
    ('桥体模型源图较浅中灰',(650,300,1220,785),'#7F7E7A')],
}
def hexcolor(pixel): return '#%02X%02X%02X'%pixel

def sample(image, box, hue=None):
    crop=image.crop(box)
    values=crop.get_flattened_data()
    if hue:
        kept=[]
        for pixel,n in Counter(values).items():
            h,s,v=colorsys.rgb_to_hsv(*(c/255 for c in pixel))
            if hue[0]<=h<=hue[1] and s>=.13 and .13<v:
                kept.append((n,pixel))
        if not kept:
            raise ValueError(f'No colors for {box} {hue}')
        return max(kept)[1]
    return Counter(values).most_common(1)[0][0]

records=[]
for key,file,title,venue,figure,url,exact in FIGURES:
    im=Image.open(RAW/(file+'.png')).convert('RGB')
    colors=[]
    for role,box in exact:
        colors.append(dict(role=role,hex=hexcolor(sample(im,box)),pixel_box=box,method='RGB mode'))
    for role,normalized,hue in SAMPLE.get(key,[]):
        x0,y0,x1,y1=normalized
        box=(round(x0*im.width),round(y0*im.height),round(x1*im.width),round(y1*im.height))
        colors.append(dict(role=role,hex=hexcolor(sample(im,box,hue)),pixel_box=box,
                           method='RGB mode in source region and hue band',hue=hue))
    for role,box,hex_value in POINTED.get(key,[]):
        target = tuple(bytes.fromhex(hex_value[1:]))
        region=im.crop(box)
        index=region.get_flattened_data().index(target)
        x,y=box[0]+index%region.width,box[1]+index//region.width
        colors.append(dict(role=role,hex=hex_value,pixel_box=(x,y,x+1,y+1),method='Exact RGB pixel in marked original region'))
    if not colors:
        raise ValueError(f'No samples for {key}')
    records.append(dict(id=key,title=title,venue=venue,figure=figure,url=url,
                        image='原图/'+file+'.png',size=im.size,palette=colors))

byid={r['id']:r for r in records}
objects=[dict(zip(('object','form','source','location','function','use_in_our_figures'),row)) for row in OBJECTS]
(ROOT/'框架图知识库.json').write_text(json.dumps({'scope':'Framework main figures','figures':records,
                                              'object_index':objects},ensure_ascii=False,indent=2)+'\n')
with (ROOT/'对象画法索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=[*objects[0],'paper','url'])
    writer.writeheader()
    writer.writerows({**r,'paper':byid[r['source']]['title'],'url':byid[r['source']]['url']} for r in objects)
with (ROOT/'论文原图采色.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(('source','figure','role','hex','x0','y0','x1','y1','method','url'))
    for row in records:
        for c in row['palette']:
            writer.writerow((row['id'],row['figure'],c['role'],c['hex'],*c['pixel_box'],c['method'],row['url']))

guide = [
 '# 论文主图知识库 · Framework',
 '',
 '仅收方法框架、系统总览以及承担主要论述任务的框架式主图。实验装置和独立结果对照属于另外的用途，后续分别采样。'
 '本分库按对象反查，比较的是已观察的主图样本。表中画法是带来源的用法记录，未估计论文总体使用频率。',
 '',
 '[对象画法索引 CSV](对象画法索引.csv) · [原图采色 CSV](论文原图采色.csv) · [结构化 JSON](框架图知识库.json) · [图谱 PDF](Framework%20主图图谱.pdf) · [可编辑提取件 PPTX](可编辑素材/Framework%20可编辑提取件.pptx)',
 '',
 '## 何时需要自绘',
 '',
 '1. **只要读者认出名字，就用文字。** 裂缝定位、校核、编码器或特定风速变量可以用词、数学符号、分组位置和实际端口。优先检查删去图标后是否损失信息。',
 '2. **只有形状、位置或结构承担关系时才自绘。** 典型任务是读出构件如何装配、哪个点对应哪个位置、模态如何汇合、特征是否改变维度。画到刚够说明该关系的层级。',
 '3. **实际结果、外观和现场对应采用证据材料。** 输入图、实际掩膜、BIM 输出、点云或现场照片按同对象配对。开发中的机制示意可用自绘配对并清楚注明。',
 '4. **展示风时先定含义。** 只要交代输入名称，写 Wind speed、Wind direction 或 Weather data。天气图标用于识别一组气象信息。风机剪影指风电设施或发电数据。表达方向的线箭头要有参照轴或受作用对象。'
 '当前 Framework 样本看到了类别图标，却没有足够样本判断“风图标”出现频率。',
 '5. **保持来源的画法成套。** 颜色、形状、箭头和文字层级随纸面用途取样。SAM 与 LDM 各自的浅色有不同角色，同名对象可用不同颜色。',
 '',
 '## 对象反查',
 '',
 '| 对象 | 主图中观察到的形状 | 原图位置 | 它表达什么 | 转用条件 |',
 '|---|---|---|---|---|',
]
for row in objects:
    ref=byid[row['source']]
    guide.append(f'| {row["object"]} | {row["form"]} | [{row["source"]} {row["location"]}]({ref["image"]}) | {row["function"]} | {row["use_in_our_figures"]} |')
guide += ['', '## 原图与采色', '',
          '色值是在已存原图的指定像素区域采样，可在 CSV 中重算。JPEG、源 PDF 渲染和抗锯齿可能使读数与原绘图色值略有差别。热图、照片和模型状态本身的颜色应按原图语义保留。']
for ref in records:
    colors='；'.join(f'{c["role"]} {c["hex"]}' for c in ref['palette'])
    guide += ['', f'### {ref["id"]} · {ref["title"]}', '',
              f'{ref["venue"]} · {ref["figure"]}。{colors}。'
              f' [知识库原图]({ref["image"]}) · [正式论文]({ref["url"]})']
guide += ['', '参考原图供学习与对照。可编辑提取件按可复用画法重新绘制。涉及第三方图像、数据或实际项目时，保留出处并按适用授权使用。','']
(ROOT/'README.md').write_text('\n'.join(guide))

# Render a reference atlas: the original images remain the visual center.
atlas=Presentation()
atlas.slide_width=Inches(13.33)
atlas.slide_height=Inches(7.5)
editable=Presentation()
editable.slide_width=Inches(13.33)
editable.slide_height=Inches(7.5)

def color(h): return RGBColor.from_string(h.lstrip('#'))

def label(slide,x,y,w,h,value,size,fg='#252525',face='Noto Sans CJK SC',bold=False,center=False):
    shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.word_wrap=True
    tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    p=tf.paragraphs[0]; p.alignment=PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
    run=p.add_run(); run.text=value
    run.font.name=face; run.font.size=Pt(size); run.font.bold=bold; run.font.color.rgb=color(fg)
    return shape

def rect(slide,x,y,w,h,fill,border=None,rounded=False):
    sh=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                             Inches(x),Inches(y),Inches(w),Inches(h))
    for effect in sh._element.xpath('./p:style/a:effectRef'):
        effect.set('idx','0')
    sh.fill.solid(); sh.fill.fore_color.rgb=color(fill)
    if border: sh.line.color.rgb=color(border); sh.line.width=Pt(.75)
    else: sh.line.fill.background()
    return sh

def picture(slide,file,x,y,w,h):
    with Image.open(file) as im: ratio=im.width/im.height
    ww,hh=min(w,h*ratio),min(h,w/ratio)
    return slide.shapes.add_picture(str(file), Inches(x+(w-ww)/2), Inches(y+(h-hh)/2), Inches(ww), Inches(hh))

def page(deck,title,subtitle):
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    label(slide,.56,.28,12.16,.48,title,23,bold=True)
    label(slide,.57,.91,12.14,.36,subtitle,10.5,fg='#444444')
    return slide

cover=page(atlas,'论文主图知识库  /  Framework','先按图的任务选参照，再按对象选文字、形状或原图。')
lines=[
 ('系统与方法框架','本分库：流程、输入输出、分支和回路。图里的对象按角色选择画法。'),
 ('模型内部结构','适合单独展开层、通道、算子与精确拓扑。'),
 ('实验对象与装置','侧重现场构造、试验边界、传感器或来流位置。'),
 ('独立结果对照','侧重样本配对、结果可核验及定量证据。'),
]
for i,(heading,body) in enumerate(lines):
    y=1.66+1.15*i
    label(cover,.66,y,3.5,.37,heading,17,bold=True)
    label(cover,4.25,y,8.25,.55,body,14)
    rect(cover,.66,y+.78,11.98,.014,'#DADADA')

for ref in records:
    slide=page(atlas,ref['id']+'  /  '+ref['figure'],ref['title']+'  ·  '+ref['venue'])
    picture(slide,ROOT/ref['image'],.50,1.39,8.19,5.52)
    rect(slide,8.91,1.49,.012,5.60,'#DADADA')
    chosen=[r for r in objects if r['source']==ref['id']][:4]
    for j,r in enumerate(chosen):
        y=1.48+j*.78
        label(slide,9.10,y,3.67,.26,r['object']+' / '+r['form'],11.5,bold=True)
        label(slide,9.10,y+.27,3.67,.43,r['function'],9.3)
    y=4.83
    label(slide,9.10,y,3.60,.29,'从本图采色',11,bold=True)
    for j,c in enumerate(ref['palette'][:6]):
        x=9.10+(j%2)*1.82
        y=5.19+(j//2)*.50
        rect(slide,x,y,.22,.30,c['hex'],'#D0D0D0')
        label(slide,x+.30,y,1.49,.30,c['hex']+' '+c['role'],7.7)
    link=label(slide,9.12,6.84,3.6,.28,'打开正式论文',9,fg='#153d78')
    link.text_frame.paragraphs[0].runs[0].hyperlink.address=ref['url']

def swatch(key,i): return byid[key]['palette'][i]['hex']

def arrow(slide,x1,y1,x2,y2,fg='#2B2B2B',pt=0.9):
    c=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*[Inches(v) for v in (x1,y1,x2,y2)])
    c.line.color.rgb=color(fg); c.line.width=Pt(pt)
    end=OxmlElement('a:tailEnd'); end.set('type','triangle')
    c._element.spPr.get_or_add_ln().append(end)

def poly(slide,x,y,points,fill,stroke):
    first,*rest=points
    b=slide.shapes.build_freeform(*first,scale=Inches(.01))
    b.add_line_segments(rest,close=True)
    shape=b.convert_to_shape(Inches(x),Inches(y))
    shape.fill.solid(); shape.fill.fore_color.rgb=color(fill)
    shape.line.color.rgb=color(stroke); shape.line.width=Pt(1)
    return shape

def caption(slide,x,y,w,text,size=12,face='Arial',fg='#252525'):
    return label(slide,x,y,w,.35,text,size,fg,face,center=True)

slide=page(editable,'编码器  /  两种可编辑画法','按 SAM 图 1(b) 和 LDM 图 3 提取画法。两套配色在各自来源内使用。')
label(slide,.71,1.76,5.82,.46,'SAM  ·  矩形说明双路汇合',17,bold=True)
label(slide,6.93,1.76,5.65,.46,'LDM  ·  楔形说明跨表示变换',17,bold=True)
rect(slide,.73,2.50,5.54,2.97,swatch('SAM',0),swatch('SAM',4))
rect(slide,1.04,3.92,1.94,.66,swatch('SAM',2),swatch('SAM',6))
rect(slide,3.24,3.56,2.53,.98,swatch('SAM',3),swatch('SAM',7))
rect(slide,1.55,2.83,3.97,.54,swatch('SAM',1),swatch('SAM',5))
caption(slide,1.07,4.08,1.88,'Prompt encoder',12,'Times New Roman')
caption(slide,3.29,3.86,2.43,'Image encoder',13,'Times New Roman')
caption(slide,1.56,2.93,3.94,'Task decoder',13,'Times New Roman')
arrow(slide,2.00,3.92,2.00,3.39); arrow(slide,4.43,3.56,4.43,3.39)
caption(slide,1.12,4.87,1.70,'Prompts',12,'Times New Roman')
caption(slide,3.52,4.87,2.02,'Image',12,'Times New Roman')
arrow(slide,2,4.87,2,4.59);arrow(slide,4.43,4.87,4.43,4.55)
rect(slide,7.00,2.50,1.25,2.70,swatch('LDM',0),swatch('LDM',5),True)
rect(slide,8.37,2.50,2.42,2.70,swatch('LDM',1),swatch('LDM',6),True)
rect(slide,10.91,2.50,1.59,2.70,swatch('LDM',0),swatch('LDM',5),True)
caption(slide,7.06,2.72,1.1,'Input',11)
caption(slide,8.54,2.72,2.04,'Latent space',11)
caption(slide,11.09,2.72,1.18,'Output',11)
poly(slide,7.82,3.18,[(0,0),(95,27),(95,83),(0,110)],swatch('LDM',2),swatch('LDM',7))
poly(slide,10.42,3.18,[(0,27),(95,0),(95,110),(0,83)],swatch('LDM',2),swatch('LDM',7))
rect(slide,9.48,3.35,.21,.74,swatch('LDM',4),swatch('LDM',6),True)
arrow(slide,7.11,3.73,7.79,3.73,pt=1.05)
arrow(slide,8.80,3.73,9.45,3.73,pt=1.05)
arrow(slide,9.72,3.73,10.39,3.73,pt=1.05)
arrow(slide,11.40,3.73,12.24,3.73,pt=1.05)
caption(slide,7.86,3.54,.88,'E',17,'Times New Roman')
caption(slide,10.48,3.54,.87,'D',17,'Times New Roman')
caption(slide,9.1,4.23,.98,'z',14,'Times New Roman')
label(slide,.74,6.12,5.58,.68,'编码器是命名模块时，矩形、标签和准确的接入端口就够。',13)
label(slide,7.00,6.12,5.40,.68,'只有表示变换是阅读任务时，楔形和潜变量才增加信息。',13)

slide=page(editable,'病害、构件与风  /  对照用途再选形状','三组绘图提取件各自使用其来源的局部画法。')
label(slide,.64,1.70,3.93,.42,'SLAM  ·  病害处理步骤',15,bold=True)
label(slide,4.81,1.70,4.06,.42,'SYN  ·  构件空间关系',15,bold=True)
label(slide,9.03,1.70,3.71,.42,'AE  ·  环境变量输入',15,bold=True)
for y,word in [(2.64,'Crack segmentation'),(3.65,'Crack quantification'),(4.66,'Crack localization')]:
    shape=rect(slide,.79,y,3.18,.57,swatch('SLAM',1),'#202020',True)
    shape.line.dash_style=2
    caption(slide,.86,y+.10,3.04,word,13,'Times New Roman')
for y in (3.24,4.25):
    arrow(slide,2.38,y,2.38,y+.38,'#282828',1.0)
for x,y in ((5.15,3.27),(6.72,2.87)):
    poly(slide,x,y,[(0,0),(35,18),(35,139),(0,121)],swatch('SYN',4),swatch('SYN',3))
    poly(slide,x,y,[(35,18),(69,10),(69,130),(35,139)],swatch('SYN',2),swatch('SYN',3))
poly(slide,4.86,2.66,[(0,49),(221,0),(304,37),(80,85)],swatch('SYN',4),swatch('SYN',3))
poly(slide,4.86,2.66,[(80,85),(304,37),(304,55),(80,104)],swatch('SYN',3),swatch('SYN',3))
poly(slide,4.86,2.66,[(0,49),(80,85),(80,104),(0,68)],swatch('SYN',2),swatch('SYN',3))
caption(slide,4.95,5.0,3.50,'Deck and piers',13,'Arial')
rect(slide,9.06,2.54,3.63,2.66,swatch('AE',0),'#73736B',True)
caption(slide,9.16,2.76,3.41,'Weather Data',15,'Times New Roman')
label(slide,9.31,3.26,3.13,1.28,'Wind speed, U(t)\nWind direction, θ(t)',13,face='Times New Roman')
rect(slide,9.34,4.50,3.06,.43,swatch('AE',1))
caption(slide,9.35,4.53,3.04,'Feature extraction',12,'Times New Roman','#FFFFFF')
label(slide,.72,6.03,3.72,.70,'可读的步骤名已说明动作。',12)
label(slide,4.9,6.03,3.70,.70,'只有构件的空间关系要被读到，才展开立体表达。',12)
label(slide,9.08,6.03,3.61,.70,'只需要定义输入变量时，用文字与符号。',12)

for deck in (atlas,editable):
    for slide in deck.slides:
        for effect in slide._element.xpath('.//a:effectRef'):
            effect.set('idx','0')
for i,bounds in enumerate((((.70,6.5),(6.90,12.67)),((.64,4.12),(4.80,8.60),(9.0,12.82)))):
    slide=editable.slides[i]
    for idx,(left,right) in enumerate(bounds,1):
        group=[shape for shape in slide.shapes if Inches(2.4)<=shape.top<=Inches(5.52)
               and Inches(left)<=shape.left and shape.left+shape.width<=Inches(right)]
        slide.shapes.add_group_shape(group).name=f'Editable extraction {i+1}.{idx}'
atlas.save(ROOT/'Framework 主图图谱.pptx')
editable.save(ROOT/'可编辑素材'/'Framework 可编辑提取件.pptx')
print(len(records),'source figures;',len(objects),'object entries;',
      sum(len(r['palette']) for r in records),'documented color samples')
