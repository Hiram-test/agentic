
from pathlib import Path
import json
from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

p = Path(__file__).resolve().parent
case = json.loads((p/'seed.json').read_text())
prs = Presentation()
prs.slide_width, prs.slide_height = Mm(150), Mm(79)
slide = prs.slides.add_slide(prs.slide_layouts[6])

def label(text,x,y,w,h,size,color,bold=False):
    frame = slide.shapes.add_textbox(Mm(x),Mm(y),Mm(w),Mm(h)).text_frame
    frame.margin_top=frame.margin_bottom=frame.margin_left=frame.margin_right=0
    para=frame.paragraphs[0]
    para.alignment=PP_ALIGN.CENTER
    run=para.add_run()
    run.text=text
    run.font.name='Arial'
    run.font.size=Pt(size)
    run.font.bold=bold
    run.font.color.rgb=RGBColor.from_string(color)

if case['id']=='depth':
    boxes=[(8,12,53,18),(89,12,53,18),(8,49,49,19),(93,49,49,19),(61,51,28,16)]
    label('Stereo processing',40,3,70,7,14,'12253C',True)
elif case['id']=='forecasting':
    boxes=[(5,11,31,16),(40,11,31,16),(76,11,42,16),(111,41,33,19),(64,50,45,17)]
else:
    boxes=[(5,17,30,20),(41,17,30,20),(77,17,30,20),(113,17,32,20),(72,54,39,17)]
def port(box, end):
    x,y,w,h=box
    return {'l':(x,y+h/2),'r':(x+w,y+h/2),'t':(x+w/2,y),'b':(x+w/2,y+h)}[end]

for raw in case['edges']:
    s,si,e,ei=raw
    x,y=port(boxes[s],si)
    a,b=port(boxes[e],ei)
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Mm(x),Mm(y),Mm(a),Mm(b))
    line.line.color.rgb=RGBColor.from_string('444444')
    line.line.width=Pt(1.1)
    arrow=OxmlElement('a:tailEnd')
    arrow.set('type','triangle')
    line._element.spPr.get_or_add_ln().append(arrow)
for i, ((title, body), (x,y,w,h)) in enumerate(zip(case['nodes'],boxes)):
    shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Mm(x),Mm(y),Mm(w),Mm(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb=RGBColor.from_string(('ECF1F7','EAF0F8','E8EFF8','E2ECF9','EEF3F8')[i])
    shape.line.color.rgb=RGBColor.from_string('65798B')
    shape.line.width=Pt(0.8)
    label(title,x+1,y+2,w-2,5,9,'23374B',True)
    label(body,x+1,y+9,w-2,4,7,'23374B')
if case['id']=='forecasting':
    label('Observed demand updates the next history window',8,70,134,5,8,'23374B')
prs.save(p/'figure.pptx')
