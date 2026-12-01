from html import escape
from math import atan2, cos, sin
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt
from collections import Counter
from zipfile import ZipFile

W,H=1100,780
scale=Inches(.01)
def u(n): return round(n*scale)
def rgb(h): return RGBColor.from_string(h.strip('#'))
ink='#222222'
line='#4F575B'
warm='#AB6741'
feedback='#526779'
pr=Presentation()
pr.slide_width=u(W)
pr.slide_height=u(H)
s=pr.slides.add_slide(pr.slide_layouts[6])
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>']
sh=s.shapes

def group(name, draw):
    global sh
    g=s.shapes.add_group_shape()
    g.name=name
    sh=g.shapes
    draw()
    sh=s.shapes
    return g

def flat(shape):
    for effect in shape._element.xpath('./p:style/a:effectRef'):
        effect.set('idx', '0')

def box(x,y,w,h,fill,edge,r=8,weight=1.25):
    a=sh.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE,u(x),u(y),u(w),u(h))
    flat(a)
    if r: a.adjustments[0]=r/min(w,h)
    if fill:
        a.fill.solid()
        a.fill.fore_color.rgb=rgb(fill)
    else: a.fill.background()
    if edge:
        a.line.color.rgb=rgb(edge)
        a.line.width=Pt(weight*.72)
    else: a.line.fill.background()
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill or "none"}" stroke="{edge or "none"}" stroke-width="{weight}"/>')
    return a

def label(x,y,w,h,t,size=19,bold=False):
    a=sh.add_textbox(u(x),u(y),u(w),u(h))
    a.name=t
    tf=a.text_frame
    tf.auto_size=MSO_AUTO_SIZE.NONE
    tf.word_wrap=False
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    p=tf.paragraphs[0]
    p.alignment=PP_ALIGN.CENTER
    p.space_before=p.space_after=Pt(0)
    rn=p.add_run()
    rn.text=t
    rn.font.name='Arial'
    rn.font.size=Pt(size*.72)
    rn.font.bold=bold
    rn.font.color.rgb=rgb(ink)
    svg.append(f'<text x="{x+w/2}" y="{y+h/2+size*.345}" font-family="Arial, Liberation Sans, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{ink}" text-anchor="middle">{escape(t)}</text>')

def stroke(points,color=line,width=1.8,dash=False,arrow=False,name=None):
    if len(points)==2:
        a=sh.add_connector(MSO_CONNECTOR.STRAIGHT,*(u(v) for p in points for v in p))
    else:
        p=sh.build_freeform(round(points[0][0]),round(points[0][1]),scale=scale)
        p.add_line_segments([(round(x),round(y)) for x,y in points[1:]],close=False)
        a=p.convert_to_shape()
        a.fill.background()
    flat(a)
    if name: a.name=name
    a.line.color.rgb=rgb(color)
    a.line.width=Pt(width*.72)
    if dash: a.line.dash_style=MSO_LINE_DASH_STYLE.DASH
    if arrow:
        end=OxmlElement('a:tailEnd')
        end.set('type','triangle')
        end.set('w','med')
        end.set('len','med')
        a.line._get_or_add_ln().append(end)
    coords=' '.join(f'{x},{y}' for x,y in points)
    d=' stroke-dasharray="7 5"' if dash else ''
    svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{d}/>')
    if arrow:
        (x0,y0),(x,y)=points[-2:]
        ang=atan2(y-y0,x-x0)
        base=[(x-8*cos(ang)+side*4*sin(ang),y-8*sin(ang)-side*4*cos(ang)) for side in (-1,1)]
        coords=' '.join(f'{xx},{yy}' for xx,yy in [(x,y),*base])
        svg.append(f'<polygon points="{coords}" fill="{color}"/>')

def panel(name,x,y,w,h,fill,edge,sub=None):
    def draw():
        box(x,y,w,h,fill,edge)
        if sub:
            label(x+5,y+5,w-10,27,name,22,True)
            label(x+5,y+34,w-10,h-38,sub,19)
        else:
            label(x+12,y,w-24,h,name,19 if len(name)>24 else 22,True)
    group(name,draw)

# Evidence region and the routing channels are set before the node contents.
box(49,174,1002,206,None,'#C28B69',12)
label(260,177,240,24,'Parallel evidence',18,True)
stroke([(550,72),(550,94)],arrow=True,name='Shared event context to alignment')
stroke([(550,159),(550,207)],warm,arrow=True,name='Alignment to acoustic evidence')
# Open a passage in the center heading by routing the center feed behind its text.
# The heading is placed inside the left part of the enclosure below via replacement.
for x in (210,890):
    stroke([(550,166),(x,166),(x,207)],warm,arrow=True,name='Quality-flagged evidence feed')
for x in (210,550,890):
    stroke([(x,360),(x,411)],arrow=True,name='Evidence to joint review')
for x in (210,550,890):
    stroke([(x,480),(x,504)],name='Review output, upper segment')
    stroke([(x,534),(x,557)],arrow=True,name='Review output to action')
stroke([(210,611),(210,652)],arrow=True,name='Inspection request to field findings')
stroke([(355,679),(745,679)],feedback,1.95,True,True,'Write findings to same-pier archive')
stroke([(1035,679),(1073,679),(1073,446),(1035,446)],feedback,1.95,True,True,'Archive to next joint review')

panel('Flood event window and pier ID',315,20,470,52,'#F3F1EF','#A68B7B')
panel('Time alignment and data quality',315,94,470,65,'#F5F1ED','#B38B73','Flag missing, delayed or incompatible records')

def evidence(x,title,sub,description,fill,edge,sketch):
    def draw():
        box(x,207,290,153,fill,edge)
        label(x+5,215,280,27,title,22,True)
        label(x+5,242,280,23,sub,18)
        sketch(x+51,272)
        label(x+11,326,268,25,description,18,True)
    group(title,draw)

def hydraulic(x,y):
    stroke([(x,y+41),(x+188,y+41)],'#718594',1.1)
    stroke([(x,y+33),(x+26,y+30),(x+50,y+23),(x+71,y+13),(x+91,y+7),(x+106,y+11),(x+131,y+22),(x+157,y+28),(x+188,y+32)],'#4477AA',2.7)
    stroke([(x,y+39),(x+30,y+37),(x+55,y+30),(x+80,y+22),(x+103,y+17),(x+127,y+23),(x+155,y+32),(x+188,y+36)],'#4477AA',1.45,True)

def acoustic(x,y):
    box(x+84,y+2,20,27,'#CCCDC5','#566861',1)
    stroke([(x,y+24),(x+57,y+23),(x+84,y+25),(x+104,y+25),(x+134,y+24),(x+188,y+23)],'#397465',1.7,True)
    stroke([(x,y+24),(x+46,y+24),(x+64,y+28),(x+75,y+36),(x+83,y+39),(x+105,y+39),(x+119,y+34),(x+139,y+26),(x+161,y+24),(x+188,y+23)],'#397465',2.6)

def motion(x,y):
    stroke([(x,y+41),(x+188,y+41)],'#81728F',1.1)
    ys=[22,17,23,25,18,15,25,29,17,10,30,32,14,8,28,31,16,14,27,25,17,20,23]
    stroke([(x+188*i/(len(ys)-1),y+v) for i,v in enumerate(ys)],'#76558B',2.45)

evidence(65,'Hydraulics','River level and flow','Characterize hydraulic loading','#EAF3FA','#86A8C5',hydraulic)
evidence(405,'Bed profiles','Repeated acoustic surveys','Screen for bed change','#EAF4EF','#83AC9D',acoustic)
evidence(745,'Structural motion','Pier or deck motion records','Screen for response change','#F1EDF6','#AD9BBC',motion)
panel('Joint review',65,411,970,69,'#F0F2F3','#606B72','Check agreement in timing, location and direction, and assess evidence sufficiency')
for x, condition, action, fill, edge in [
    (65,'Supported concern','Targeted inspection request','#F9EFE7','#B47C53'),
    (405,'Missing or conflicting evidence','Analyst review','#F8F4E7','#AC9763'),
    (745,'No support for escalation','Continued monitoring','#EEF2F3','#83929B')]:
    label(x-5,504,300,30,condition,18)
    panel(action,x,557,290,54,fill,edge)
panel('Field inspection findings',65,652,290,54,'#F9EFE7','#B47C53')
panel('Same-pier evidence record',745,652,290,54,'#ECF1F5','#8297A7')
label(398,646,304,27,'Archive findings',18)
label(943,385,130,23,'Next review',17)
# Position return label beside the perimeter, vertically above action arrows
# with a dedicated white gap on the right just below the archive. 
label(65,728,970,28,'All diagrams and signals are schematic.',17)

svg.append('</svg>')
pr.core_properties.title='Multi-evidence screening and inspection decisions for bridge-pier scour during floods'
pr.core_properties.subject='Editable manuscript framework figure, based on paragraphs 1–3'
pr.save('scour_framework.pptx')
open("/tmp/scour-preview.svg","w").write("".join(svg))
