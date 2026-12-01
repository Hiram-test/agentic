from pathlib import Path
from math import pi, sin, hypot
from html import escape
import csv
import json

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).parent
INK, GRAY, CLOUD, WHITE = '233447', '495E6E', 'EDF2F5', 'FFFFFF'
BLUE, SKY = '31536D', 'DCE8F2'
TEAL, MINT = '1E6E61', 'DDEEE8'
RED, ROSE = '9B3A34', 'F5E2DB'
VIOLET, LILAC = '584886', 'EAE3F4'
AMBER, SAND = '835016', 'F7ECD3'

def r(x,y,w,h,f=SKY,c=BLUE): return ('rect',(x,y,w,h),f,c,1.6)
def o(x,y,d,f=TEAL,c=''): return ('oval',(x-d/2,y-d/2,d,d),f,c,1.5)
def l(points,c=INK,w=1.9): return ('line',points,'',c,w)
def p(points,f=SKY,c=BLUE): return ('poly',points,f,c,1.7)
def t(x,y,value,size=12,c=INK): return ('text',(x,y,value,size),c,'',0)

def a(start,end,c=INK,w=1.8):
    x,y=end
    dx,dy=x-start[0],y-start[1]
    n=hypot(dx,dy)
    u,v=dx/n,dy/n
    bx,by=x-7*u,y-7*v
    return [l([start,(bx,by)],c,w),p([end,(bx-3.5*v,by+3.5*u),(bx+2*u,by+2*v),(bx+3.5*v,by-3.5*u)],c,'')]

def grid(x,y,w,h,cols,rows,fg=VIOLET,bg=LILAC):
    return [r(x,y,w,h,bg,fg),*[l([(x+i*w/cols,y),(x+i*w/cols,y+h)],fg,1) for i in range(1,cols)],
            *[l([(x,y+i*h/rows),(x+w,y+i*h/rows)],fg,1) for i in range(1,rows)]]

def curve(x0,x1,base,amplitude):
    return [(x,base+amplitude*sin(pi*(x-x0)/(x1-x0))) for x in range(x0,x1+1,4)]

def word(x,y,w,h,label,fill=LILAC,stroke=VIOLET):
    return [r(x,y,w,h,fill,stroke),t(x+w/2,y+h/2,label,11)]

def slab():
    return [r(25,12,110,48,CLOUD,GRAY)]

catalog = {}
def asset(key,cn,en,mode,note,*items):
    catalog.setdefault(section,[]).append((key,cn,en,mode,note,items))

section='桥型与结构'
asset('girder-bridge','梁桥','Girder bridge','draw','用于跨径、桥墩或测点随跨度变化的关系。',
      r(11,24,138,8),r(41,32,9,25),r(108,32,9,25),l([(28,57),(65,57)],GRAY),l([(95,57),(132,57)],GRAY))
asset('arch-bridge','拱桥','Arch bridge','draw','保留拱肋、桥面和竖向构件的相对位置。',
      r(12,19,136,6),l(curve(24,136,59,-30),BLUE,3.0),
      *[l([(x,25),(x,59-30*sin(pi*(x-24)/112))],BLUE,1.3) for x in (40,60,80,100,120)])
asset('cable-stayed','斜拉桥','Cable-stayed bridge','draw','索、塔、梁应明确相接。',
      r(10,44,140,6),r(77,9,6,52),
      *[l([(77 if x<80 else 83,y),(x,44)],BLUE,1.35) for x,y in ((23,12),(43,22),(60,32),(137,12),(117,22),(100,32))])
asset('suspension','悬索桥','Suspension bridge','draw','通过主缆与竖向吊索区分桥型。',
      r(10,48,140,6),r(36,15,5,48),r(119,15,5,48),
      l([(12,48),*curve(40,120,15,21),(149,48)],BLUE,2.5),
      *[l([(x,15+21*sin(pi*(x-40)/80)),(x,48)],BLUE,1.25) for x in (48,60,72,80,88,100,112)])
asset('truss-bridge','桁架桥','Truss bridge','draw','杆系拓扑与支承方式按图意调整。',
      l([(14,54),(146,54)],BLUE,2.6),l([(30,20),(130,20)],BLUE,2.15),
      l([(14,54),(30,20),(47,54),(63,20),(80,54),(96,20),(113,54),(130,20),(146,54)],BLUE,2.15))
asset('span-load','跨内荷载','Span and loading','draw','示意施力位置及方向，载荷值取自正文。',
      r(19,38,122,6),p([(29,45),(21,57),(37,57)],CLOUD),p([(131,45),(123,57),(139,57)],CLOUD),
      *a((55,13),(55,34),AMBER),*a((80,13),(80,34),AMBER),*a((105,13),(105,34),AMBER))

section='构件'
asset('deck-slab','桥面板','Deck slab','draw','适合表达铺装层、板和钢筋的剖面关系。',
      r(24,20,112,11,CLOUD,GRAY),r(24,31,112,20),*[o(x,42,5,TEAL) for x in range(35,130,13)])
asset('i-girder','工字梁','I-girder','draw','区分腹板和上下翼缘。',
      p([(46,11),(114,11),(114,20),(85,20),(85,51),(114,51),(114,60),(46,60),(46,51),(75,51),(75,20),(46,20)]))
asset('box-girder','箱梁','Box girder','draw','可编辑箱室、顶底板和腹板。',
      p([(20,17),(140,17),(119,55),(41,55)]),p([(47,26),(113,26),(103,46),(57,46)],WHITE))
asset('pier-cap','桥墩与盖梁','Pier and cap','draw','用于构件定位或传力示意。',
      r(30,14,100,10),p([(67,24),(93,24),(91,55),(69,55)]),r(58,55,44,8))
asset('elastomeric-bearing','叠层橡胶支座','Laminated bearing','draw','适用叠层橡胶支座，型式须与图意相符。',
      r(39,15,82,8),r(48,23,64,26,MINT,TEAL),r(39,49,82,8),
      *[l([(49,y),(111,y)],TEAL,1.4) for y in (29,35,41)])
asset('expansion-joint','伸缩缝','Expansion joint','draw','用间隙和相对位移表示功能。',
      r(17,23,53,33),r(91,23,52,33),l([(70,27),(77,31),(75,43),(80,47),(85,43),(83,31),(91,27)],AMBER,2.0),
      *a((42,13),(68,13),GRAY),*a((118,13),(92,13),GRAY))

section='病害与状态'
asset('concrete-crack','裂缝','Crack trace','draw or evidence','形貌与宽度用对应位置的原图或测量。',
      *slab(),l([(76,12),(67,23),(82,31),(73,43),(86,51),(80,60)],RED,2.6),l([(82,31),(99,25),(106,30)],RED,1.4))
asset('spalling','剥落','Spalling','draw or evidence','示意表层缺损，范围以原图或记录为准。',
      *slab(),p([(53,33),(62,23),(77,27),(89,20),(102,26),(109,37),(102,46),(86,48),(72,44),(61,49)],ROSE,RED),
      *[l([(x,35),(x+6,39)],RED,1.15) for x in (63,78,91)])
asset('delamination','分层／脱层','Delamination','draw or evidence','剖面标出层间位置，实际范围须有证据。',
      *slab(),r(25,12,110,13,SKY,BLUE),p([(47,25),(65,23),(82,27),(99,24),(116,27),(106,33),(81,34),(56,31)],ROSE,RED),
      l([(44,40),(121,40)],GRAY,1.2))
asset('rebar-corrosion','钢筋锈蚀','Rebar corrosion','draw or evidence','图形可标位置，锈蚀程度须能溯源。',
      *slab(),r(42,29,76,14,SKY,BLUE),*[l([(x,30),(x-6,42)],BLUE,1.2) for x in range(50,120,9)],
      p([(70,29),(79,23),(88,25),(92,29),(88,34),(79,36)],ROSE,RED),o(97,39,6,RED))
asset('deflection','挠度','Deflection','draw or evidence','位移幅值由测量或计算提供。',
      *[l([(x,20),(x+7,20)],GRAY,1.3) for x in range(18,141,10)],l(curve(20,140,20,27),BLUE,2.6),*a((80,22),(80,44),AMBER))
asset('defect-overlay','病害掩膜叠加','Defect overlay','draw or evidence','同场景成对呈现，检测效果用真实输入输出。',
      r(8,17,53,36,CLOUD,GRAY),r(100,17,53,36,CLOUD,GRAY),
      l([(27,21),(22,28),(36,37),(29,47)],RED,2.1),
      p([(120,19),(131,36),(126,49),(115,47),(119,37),(109,27)],ROSE,''),
      l([(119,21),(114,28),(128,37),(121,47)],RED,2.1),*a((69,35),(92,35),TEAL))

section='监测与数据'
asset('sensor-layout','测点布置','Sensor layout','draw or evidence','实桥测点要保留对应构件及位置。',
      r(10,34,140,7),r(41,41,7,18),r(112,41,7,18),*[o(x,37,8,TEAL,WHITE) for x in (23,54,80,106,137)])
asset('camera-view','相机视场','Camera field of view','draw','用于表达观察方向、范围与目标的位置。',
      r(15,25,30,20,MINT,TEAL),p([(45,30),(61,24),(61,46),(45,40)],MINT,TEAL),
      l([(62,32),(121,15),(146,22),(146,55),(121,60),(62,38)],TEAL,1.3),r(118,25,24,24,CLOUD,GRAY))
asset('point-cloud','点云','Point cloud','draw or evidence','输入与重建对照时保持视角可核对。',
      *[o(25+13*i+4*j,23+7*j+i/1.6,3.3,TEAL) for i in range(8) for j in range(3)],
      *[o(x+j*2,38+j*4,3.1,TEAL) for x in (53,108) for j in range(6)])
asset('time-series','时序波形','Time series','draw or evidence','机制示意可用无刻度波形；定量用原数据。',
      l([(22,13),(22,56),(142,56)],GRAY,1.5),
      l([(26,42),(35,39),(43,45),(55,25),(63,42),(72,33),(81,44),(91,30),(101,37),(113,20),(123,41),(138,36)],TEAL,2.2))
asset('finite-element-mesh','有限元网格','Finite-element mesh','draw or evidence','示意可简化，验证使用实际模型与网格。',
      p([(15,43),(109,14),(145,28),(51,57)]),
      *[l([(15+23.5*i,43-7.25*i),(51+23.5*i,57-7.25*i)],BLUE,1.15) for i in range(1,4)],
      l([(33,50),(127,21)],BLUE,1.15),l([(15,43),(57,39),(80,36),(103,26),(109,14)],BLUE,1.15))
asset('evidence-threshold','证据与阈值','Evidence and limit','draw or evidence','关系可以示意，限值须有真实依据。',
      l([(22,38),(138,38)],GRAY,1.9),l([(108,29),(108,48)],AMBER,2.2),o(65,38,8,TEAL),
      t(65,21,'Evidence',11),t(108,56,'Limit',11))

section='AI 与计算'
asset('encoder-decoder','编码／解码','Encoder–decoder','text or draw','只命名时用文字；表示变化重要时展开。',
      p([(12,18),(50,27),(50,43),(12,52)],LILAC,VIOLET),r(75,26,10,18,MINT,TEAL),
      p([(110,27),(148,18),(148,52),(110,43)],LILAC,VIOLET),
      *a((51,35),(73,35),VIOLET),*a((87,35),(108,35),VIOLET),t(29,35,'Enc.',11),t(129,35,'Dec.',11),t(80,57,'z',11))
asset('feature-tensor','特征张量','Feature tensor','draw','尺寸、空间或通道变化有意义时使用。',
      r(45,12,44,36,LILAC,VIOLET),r(54,20,44,36,LILAC,VIOLET),*grid(63,28,44,32,4,3),t(128,43,'C',12))
asset('mlp','多层感知机','MLP','text or draw','连接拓扑需要读懂时，才画节点和连边。',
      *[l([(x,y),(xx,yy)],'9B8DB4',0.9) for x,xx,ys,zs in ((38,80,(25,46),(15,35,55)),(80,122,(15,35,55),(35,))) for y in ys for yy in zs],
      *[o(x,y,10,LILAC,VIOLET) for x,ys in ((38,(25,46)),(80,(15,35,55)),(122,(35,))) for y in ys])
asset('cnn-stages','卷积特征序列','Convolutional stages','text or draw','强调特征尺度变化时展开。',
      *grid(12,16,32,38,3,4),*grid(64,22,27,26,3,3),*grid(117,28,23,15,2,2),
      *a((45,35),(62,35),VIOLET),*a((92,35),(115,35),VIOLET))
asset('attention-qkv','注意力输入','Q/K/V attention','text or draw','Q、K、V 的来源或汇合重要时展开。',
      *[item for x,label in ((33,'Q'),(67,'K'),(101,'V')) for item in (*word(x,8,26,18,label),*a((x+13,26),(x+13,39),VIOLET))],
      *word(30,40,100,21,'Attention'))
asset('multi-scale-skip','多尺度跳连','Multi-scale skip','draw','用于阅读跨尺度特征通路。',
      *[r(x,y,w,h,LILAC,VIOLET) for x,y,w,h in ((12,18,22,31),(48,41,19,20),(94,41,19,20),(127,18,22,31))],
      *a((34,42),(47,50),VIOLET),*a((68,51),(93,51),VIOLET),*a((114,50),(126,42),VIOLET),
      l([(23,17),(23,9),(137,9)],TEAL,1.7),*a((137,9),(137,18),TEAL))
asset('message-passing','图消息传递','Graph message passing','text or draw','节点和连边表达实际邻接和消息方向。',
      *[l([a1,b],VIOLET,1.5) for a1,b in (((36,21),(77,34)),((36,50),(77,34)),((77,34),(120,17)),((77,34),(122,53)),((120,17),(122,53)))],
      *a((49,44),(71,36),TEAL),*[o(x,y,12,LILAC,VIOLET) for x,y in ((36,21),(36,50),(77,34),(120,17),(122,53))],o(77,34,8,TEAL))
asset('residual-add','残差加和','Residual addition','draw','恒等支路和加和节点须符合实际计算。',
      *word(44,27,52,20,'F(x)'),*a((13,37),(43,37),VIOLET),*a((97,37),(115,37),VIOLET),
      l([(27,37),(27,12),(126,12)],TEAL,1.65),*a((126,12),(126,28),TEAL),
      o(126,37,18,WHITE,VIOLET),t(126,36,'+',13),*a((136,37),(151,37),VIOLET))

section='文字标签与连线'
asset('operation-label','操作标签','Operation label','text','操作已清楚时用短词，保留主体空间。',t(80,35,'Normalize',18))
asset('status-label','状态标签','Status label','text','只有状态命名时用文字。',t(80,35,'Within tolerance',17))
asset('module-label','模块名','Module label','text','内部实现未展开时，可用短标签加边界。',*word(30,22,100,26,'Feature encoder',CLOUD,GRAY))
asset('primary-flow','主线箭头','Primary flow','draw','箭形、线宽和颜色按选定样图调整。',*a((25,35),(135,35),INK,3.2))
asset('conditional-feedback','条件反馈','Conditional feedback','draw','用于确有条件反馈的路径，图例复用。',*[l([(x,36),(x+9,36)],VIOLET,2) for x in range(26,121,13)],*a((119,36),(135,36),VIOLET,2))
asset('aligned-pair','对位对照','Aligned comparison','draw','用同列位置本身说明输入与结果的对应。',r(41,8,78,25),r(41,38,78,25,MINT,TEAL),
      l([(52,23),(66,15),(85,22),(105,15)],BLUE,1.5),l([(52,53),(66,45),(85,52),(105,45)],TEAL,1.5))

def hexcolor(color):
    return '#'+color if color else 'none'

def export_svg(primitives):
    rows=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 72">']
    for kind,shape,fill,stroke,width in primitives:
        style=f'fill="{hexcolor(fill)}" stroke="{hexcolor(stroke)}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"'
        if kind in ('line','poly'):
            points=' '.join(f'{x:.2f},{y:.2f}' for x,y in shape)
            rows.append(f'<{"polygon" if kind=="poly" else "polyline"} points="{points}" {style}/>')
        elif kind=='text':
            x,y,label,size=shape
            rows.append(f'<text x="{x}" y="{y}" fill="{hexcolor(fill)}" font-family="Arial, sans-serif" font-size="{size}" text-anchor="middle" dominant-baseline="central">{escape(label)}</text>')
        else:
            x,y,w,h=shape
            if kind=='oval':
                rows.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" {style}/>')
            else:
                rows.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {style}/>')
    return '\n'.join([*rows,'</svg>'])+'\n'

def rgb(value): return RGBColor.from_string(value)

def fill_shape(item,fill,stroke,width):
    for effect in item._element.xpath('./p:style/a:effectRef'):
        effect.set('idx','0')
    if fill:
        item.fill.solid()
        item.fill.fore_color.rgb=rgb(fill)
    else:
        item.fill.background()
    if stroke:
        item.line.color.rgb=rgb(stroke)
        item.line.width=Pt(width)
    else:
        item.line.fill.background()

def text(shapes,x,y,w,h,label,size,fg=INK,bold=False,center=False):
    frame=shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame
    frame.margin_left=frame.margin_right=frame.margin_top=frame.margin_bottom=0
    frame.vertical_anchor=MSO_ANCHOR.MIDDLE
    frame.word_wrap=True
    paragraph=frame.paragraphs[0]
    paragraph.alignment=PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
    run=paragraph.add_run()
    run.text=label
    run.font.name='Noto Sans CJK SC' if any('\u4e00'<=c<='\u9fff' for c in label) else 'Arial'
    run.font.size=Pt(size)
    run.font.color.rgb=rgb(fg)
    run.font.bold=bold

def primitive_group(shapes,group_name,primitives,x,y,s=.020):
    group=shapes.add_group_shape()
    group.name=group_name
    for kind,geo,fill,stroke,width in primitives:
        if kind in ('line','poly'):
            first,*rest=geo
            b=group.shapes.build_freeform(round(first[0]),round(first[1]),scale=Inches(s))
            b.add_line_segments([(round(px),round(py)) for px,py in rest],close=kind=='poly')
            item=b.convert_to_shape(Inches(x),Inches(y))
        elif kind=='text':
            cx,cy,label,size=geo
            w=min(150,max(18,len(label)*size*.6))
            text(group.shapes,x+(cx-w/2)*s,y+(cy-size*.7)*s,w*s,size*1.4*s,label,size*72*s,fill,center=True)
            continue
        else:
            px,py,w,h=geo
            item=group.shapes.add_shape(MSO_SHAPE.OVAL if kind=='oval' else MSO_SHAPE.RECTANGLE,
                                        Inches(x+px*s),Inches(y+py*s),Inches(w*s),Inches(h*s))
        fill_shape(item,fill,stroke,max(.65,width*s*72))

def bar(slide,x,y,w):
    line=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(.012))
    fill_shape(line,'DAE3E8','',0)

def header(slide,title,sub):
    text(slide.shapes,.54,.32,12.15,.52,title,27,INK,True)
    text(slide.shapes,.56,.95,12.10,.28,sub,11,GRAY)
    bar(slide,.54,1.39,12.20)

def make():
    deck=Presentation()
    deck.slide_width,deck.slide_height=Inches(13.333),Inches(7.5)
    def slide(): return deck.slides.add_slide(deck.slide_layouts[6])

    intro=slide()
    header(intro,'桥梁工程 × AI 科研作图素材库','V1  ·  编辑指南与原创矢量素材')
    for i,(title,when,example) in enumerate([
        ('直接用文字','词本身已经说明名称或操作','如 Normalize、Feature encoder 或 Within tolerance。用一行短标签把空间留给主图。'),
        ('使用自绘示意','形状、位置、拓扑或对应参与读图','如梁和支座怎样相接、测点在哪、特征尺寸如何变化、同一场景哪里被分割。'),
        ('使用真实证据','读者须核对形貌、数值、模型表现或现场事实','用可溯源的照片、影像、模型实际输出或测量记录。合成示意应标明其性质。'),
    ]):
        y=1.76+i*1.69
        text(intro.shapes,.66,y,3.5,.38,title,20,INK,True)
        text(intro.shapes,4.12,y,8.44,.40,when,15,INK,True)
        text(intro.shapes,4.12,y+.50,8.36,.57,example,12,GRAY)
        bar(intro,.66,y+1.28,12)
    for section,items in catalog.items():
        for offset in range(0,len(items),6):
            page=slide()
            header(page,section+('（续）' if offset else ''),'复制图形组到你的图稿，取消组合即可编辑内部构件、线型、颜色及文字。')
            for i,(key,cn,en,mode,note,primitives) in enumerate(items[offset:offset+6]):
                x=.67+(i%3)*4.12
                y=1.65+(i//3)*2.70
                primitive_group(page.shapes,en,primitives,x+.31,y,.020)
                text(page.shapes,x,y+1.54,3.84,.35,cn+' / '+en,12,INK,True)
                text(page.shapes,x,y+1.98,3.77,.37,note,10,GRAY)
                bar(page,x,y+2.41,3.77)

    palette=slide()
    header(palette,'配色与线型','按技术角色用色；指定样图、期刊规范及连续数据色标优先。')
    colors=[('结构','structure',BLUE,SKY),('监测与数据','monitoring',TEAL,MINT),
            ('病害','damage',RED,ROSE),('算法与处理','processing',VIOLET,LILAC),
            ('结果与阈值','output',AMBER,SAND),('中性辅助','neutral',GRAY,CLOUD)]
    for i,(cn,en,fg,bg) in enumerate(colors):
        x=.7+(i%3)*4.13
        y=1.67+(i//3)*1.42
        for j,value in enumerate((fg,bg)):
            xx=x+j*1.86
            swatch=palette.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(xx),Inches(y),Inches(1.76),Inches(.44))
            fill_shape(swatch,value,'DCE4E9',.6)
            text(palette.shapes,xx,y+.45,1.76,.27,'#'+value,10,GRAY)
        text(palette.shapes,x,y+.79,3.8,.31,cn+' / '+en,13,INK,True)
    bar(palette,.66,4.54,12)
    text(palette.shapes,.70,4.83,11.8,.38,'终稿检查',16,INK,True)
    text(palette.shapes,.70,5.34,11.8,.44,'等宽与样图对照，检查文字、线型、净空和对象辨识。灰阶下用形状、位置与线型辅助区分。',12,GRAY)
    text(palette.shapes,.70,5.94,11.8,.44,'病害强调色只用于病害。深度、误差等连续量使用另设图例的色序。',12,GRAY)

    deck.save(ROOT/'科研作图素材库 V1.pptx')
    with (ROOT/'素材索引.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(('category','key','zh','en','recommended','note','svg'))
        for section,items in catalog.items():
            for key,cn,en,mode,note,primitives in items:
                filename='vectors/'+key+'.svg'
                (ROOT/filename).write_text(export_svg(primitives))
                writer.writerow((section,key,cn,en,mode,note,filename))
    (ROOT/'配色.json').write_text(json.dumps(
        {en:{'label':cn,'stroke':'#'+fg,'fill':'#'+bg} for cn,en,fg,bg in colors}|{'text':'#'+INK},
        ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':
    make()
