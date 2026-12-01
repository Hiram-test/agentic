from pathlib import Path
from math import exp, sin, pi
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN, MSO_AUTO_SIZE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt
from pptx.enum.dml import MSO_LINE_DASH_STYLE

ROOT = Path(__file__).resolve().parent
W, H = 1020, 346
SCALE = 180 / W
u = lambda n: Mm(n * SCALE)
ink, stroke = '222222', '454545'
cream, lavender, rose = 'FFF9E6', 'F7F5FA', 'F9EDED'
white, blue, violet = 'FFFFFF', '4783B9', '7F639E'
wind_fill, deck_fill = 'DBEEF4', 'EAE4F2'
wind_line, deck_line = '557887', '78658A'
alert_fill, alert_line = 'F1DCD9', '8C5753'

prs = Presentation()
prs.slide_width, prs.slide_height = u(W), u(H)
prs.core_properties.title = 'Wind-induced bridge-response identification'
prs.core_properties.subject = 'Conceptual framework for synchronized wind and deck observations'
s = prs.slides.add_slide(prs.slide_layouts[6])
s.background.fill.solid()
s.background.fill.fore_color.rgb = RGBColor.from_string(white)

def tint(fill, color):
    if color:
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(color)
    else:
        fill.background()

def pen(line, color, width=0.62, dash=False):
    tint(line.fill, color)
    if color:
        line.width = Pt(width)
        if dash:
            line.dash_style = MSO_LINE_DASH_STYLE.DASH

def flat(o):
    # Suppress theme-provided effects for print and consistent Office rendering.
    for child in list(o._element):
        if child.tag.endswith('}style'):
            o._element.remove(child)
    return o

def rect(c, x, y, w, h, fc, lc=None, name='Region', radius=0, lw=.62, dash=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    o = c.add_shape(kind, u(x), u(y), u(w), u(h))
    o.name = name
    if radius:
        o.adjustments[0] = radius / min(w,h)
    tint(o.fill, fc)
    pen(o.line, lc, lw, dash)
    return flat(o)

def txt(c, x, y, w, h, label, size=16.3, bold=False, align=PP_ALIGN.CENTER, italic=False):
    o = c.add_textbox(u(x), u(y), u(w), u(h))
    o.name = label
    f = o.text_frame
    f.clear()
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    f.word_wrap = False
    f.auto_size = MSO_AUTO_SIZE.NONE
    f.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, part in enumerate(label.split('\n')):
        p = f.paragraphs[0] if not i else f.add_paragraph()
        p.alignment = align
        p.space_before = p.space_after = Pt(0)
        p.line_spacing = 1.0
        r = p.add_run()
        r.text = part
        r.font.name = 'Times New Roman'
        r.font.size = Pt(size / 2)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = RGBColor.from_string(ink)
    return flat(o)

def group(c, name):
    o = c.add_group_shape()
    o.name = name
    return o.shapes

def dot(c, x, y, d, fc, name='Sensor position', lc=None):
    o = c.add_shape(MSO_SHAPE.OVAL, u(x-d/2), u(y-d/2), u(d), u(d))
    o.name = name
    tint(o.fill, fc)
    pen(o.line, lc, .5)
    return flat(o)

def line(c, a, b, color=stroke, width=.68, arrow=False, dash=False, name='Line'):
    o = c.add_connector(MSO_CONNECTOR.STRAIGHT, u(a[0]), u(a[1]), u(b[0]), u(b[1]))
    o.name = name
    pen(o.line, color, width, dash)
    if arrow:
        end = OxmlElement('a:tailEnd')
        end.set('type', 'triangle')
        end.set('w', 'sm')
        end.set('len', 'sm')
        o.line._get_or_add_ln().append(end)
    return flat(o)

def path(c, points, color, width=.68, name='Schematic trace'):
    # A single native freeform retains its control points on Edit Points.
    k = 100
    p = c.build_freeform(*(round(v*k) for v in points[0]), scale=u(1)/k)
    p.add_line_segments([tuple(round(v*k) for v in point) for point in points[1:]], close=False)
    o = p.convert_to_shape()
    o.name = name
    tint(o.fill, None)
    pen(o.line, color, width)
    return flat(o)

def frame(c, x,y,w,h, fc=white, lc=stroke, name='Module boundary'):
    return rect(c,x,y,w,h,fc,lc,name,7)

def flow(name, *pts):
    c = s.shapes if len(pts)==2 else group(s.shapes, name)
    for i, (a,b) in enumerate(zip(pts,pts[1:])):
        line(c,a,b,ink,.72,i==len(pts)-2,name=name)

# Stage zones and shared headline axis. Cream covers both observation and representation.
for x,w,fc,name in [(12,582,cream,'Observations and representations zone'),
                    (605,209,lavender,'Evidence zone'), (825,183,rose,'Outputs zone')]:
    rect(s.shapes,x,12,w,322,fc,name=name)
for x,w,label in [(24,348,'Synchronized observations'),(405,179,'Representations'),
                  (617,185,'Evidence check'),(837,159,'Outputs')]:
    c=group(s.shapes,label+' heading')
    txt(c,x,24,w,30,label,21,True)

# The wind stream needs names and symbols, not a weather or turbine icon.
c=group(s.shapes,'Wind measurements')
frame(c,24,62,146,114,'FFFDFA',wind_line)
txt(c,30,71,134,28,'Wind records',17.8,True)
for y,sym,label in [(111,'U','Wind speed'), (140,'θ','Wind direction')]:
    rect(c,34,y,24,22,wind_fill,wind_line,sym+' variable',3,.5)
    txt(c,34,y,24,22,sym,17.3,italic=True)
    txt(c,65,y,99,22,label,16.5,align=PP_ALIGN.LEFT)

sub = '₁₂₃₄₅'
def deck(c, x, y, w):
    # Positions are symbolic and shared by the two depictions of the deck.
    rect(c,x,y-2,w,4,'DAD8DC',stroke,'Deck datum',lw=.52)
    return [x+w*t for t in (.17,.50,.83)]

def sensors(c, xs, y, label_y):
    for i,x in enumerate(xs):
        dot(c,x,y,6.3,deck_line,'Sensor S'+sub[i])
        txt(c,x-12,label_y,24,19,'S'+sub[i],16.2,italic=True)

c=group(s.shapes,'Deck acceleration recordings')
frame(c,24,202,146,114,'FFFDFA',deck_line)
txt(c,30,211,134,28,'Deck acceleration',17.8,True)
txt(c,30,237,134,23,'aᵢ(t)',17,italic=True)
xs=deck(c,39,270,116)
sensors(c,xs,270,278)

# Matched columns represent time alignment, not a series of quantitative readings.
c=group(s.shapes,'Screen shared time windows')
frame(c,199,62,173,254,'FFFDFA')
txt(c,206,71,159,28,'Screen windows',17.8,True)
txt(c,206,102,159,26,'Shared time windows')
for j in range(5):
    x=249+j*22
    txt(c,x,131,21,22,'W'+sub[j],16.2,italic=True)
    if j==1:
        rect(c,x+.2,155,20.6,49,alert_fill,None,'Window excluded from the paired set',2)
    for y,fc,lc in [(158,wind_fill,wind_line),(184,deck_fill,deck_line)]:
        missing = j==1 and y==184
        rect(c,x+2,y,17,16,white if missing else fc,alert_line if missing else lc,
             ('Incomplete ' if missing else 'Observed ')+'W'+sub[j],1.4,.50,missing)
        if missing:
            line(c,(x+5,y+4),(x+16,y+12),alert_line,.55,name='Missing channel mark')
            line(c,(x+16,y+4),(x+5,y+12),alert_line,.55,name='Missing channel mark')
txt(c,208,154,38,23,'Wind',16.2,align=PP_ALIGN.LEFT)
txt(c,208,180,38,23,'Deck',16.2,align=PP_ALIGN.LEFT)
txt(c,206,215,159,24,'Missing or misaligned')
txt(c,206,251,159,23,'Retained pairs',16.8,True)
for j,i in enumerate([0,2,3,4]):
    x=230+j*28
    rect(c,x,279,25,22,white,'8C8880','Retained window W'+sub[i],3,.5)
    txt(c,x,279,25,22,'W'+sub[i],16.2,italic=True)

# Two branch representations use the same port heights as the measurements.
c=group(s.shapes,'Wind-condition groups')
frame(c,405,62,179,114,'FFFDFA',wind_line)
txt(c,410,71,169,28,'Group by wind',17.8,True)
for y,g,idx in [(107,'A',[0,2]),(138,'B',[3,4])]:
    txt(c,416,y,64,23,'Group '+g,16.6)
    for x,i in zip((491,530),idx):
        rect(c,x,y,32,23,wind_fill,wind_line,'Group '+g+' window W'+sub[i],3,.5)
        txt(c,x,y,32,23,'W'+sub[i],16.2,italic=True)

c=group(s.shapes,'Spectral and cross-sensor features')
frame(c,405,202,179,114,'FFFDFA',deck_line)
txt(c,410,211,169,28,'Extract features',17.8,True)
line(c,(419,276),(474,276),'6E6871',.52,name='Frequency axis')
pts=[]
for i in range(49):
    t=i/48
    h=23*exp(-((t-.34)/.12)**2)+10*exp(-((t-.70)/.14)**2)
    pts.append((420+52*t,274-h))
path(c,pts,blue,.83,'Schematic spectral descriptor')
txt(c,474,262,13,19,'f',16.2,italic=True)
px=[510,535,560]
for x1,x2 in zip(px,px[1:]):
    path(c,[(x1+(x2-x1)*i/16,271-19*sin(pi*i/16)) for i in range(17)],violet,.73,'Cross-sensor link')
for i,x in enumerate(px):
    dot(c,x,271,6.3,deck_line,'Cross-sensor position S'+sub[i])
txt(c,411,284,79,21,'Spectral')
txt(c,492,284,86,21,'Cross-sensor')

# Separate ports meet at the candidate-identification module, not on a wire.
c=group(s.shapes,'Identify candidate bridge responses')
frame(c,639,92,149,82,'F0ECF5')
txt(c,645,99,137,42,'Identify candidate\nresponses',17.8,True)
txt(c,645,141,137,25,'By wind group',16.3)

c=group(s.shapes,'Compare evidence across wind groups')
frame(c,639,214,149,78,'F0ECF5')
txt(c,647,219,133,42,'Compare across\nwind groups',18,True)
for x,g in [(687,'A'),(716,'B')]:
    rect(c,x,265,24,19,wind_fill,wind_line,'Compared wind group '+g,2.5,.5)
    txt(c,x,265,24,19,g,16.2)

c=group(s.shapes,'Interpretable response pattern')
frame(c,837,62,159,135,'FFFAFA')
txt(c,843,69,147,23,'Response pattern',17.8,True)
txt(c,842,93,149,23,'Plausible link to wind',16.1)
txt(c,842,116,149,22,'Dominant frequencies',16.3)
txt(c,842,139,149,21,'Spatial pattern',16.3)
xs=deck(c,853,189,127)
shape = lambda t: 187-20*(sin(pi*t)**1.08)
for x in xs:
    y=shape((x-853)/127)
    line(c,(x,y),(x,188),deck_line,.49,dash=True,name='Sensor-to-pattern correspondence')
path(c,[(853+127*i/48,shape(i/48)) for i in range(49)],violet,.75,'Schematic spatial response profile')
for i,x in enumerate(xs):
    dot(c,x,shape((x-853)/127),5.3,deck_line,'Response at sensor S'+sub[i])

c=group(s.shapes,'Review flag for insufficient evidence')
frame(c,837,230,159,86,'FFF6F6',alert_line)
txt(c,843,248,147,23,'Review flag',17.8,True)
txt(c,842,274,149,23,'Insufficient evidence')

# Inter-module data flows, drawn after grouping the technical objects.
flow('Wind → screening',(170,119),(199,119))
flow('Deck acceleration → screening',(170,259),(199,259))
flow('Retained wind windows → grouping',(372,119),(405,119))
flow('Retained deck windows → feature extraction',(372,259),(405,259))
flow('Wind-condition groups → candidate identification',(584,119),(639,119))
flow('Response features → candidate identification',(584,259),(620,259),(620,151),(639,151))
flow('Candidates by group → comparison',(713.5,174),(713.5,214))
c=group(s.shapes,'Evidence decision and two possible outcomes')
line(c,(788,253),(809,253),ink,.72,name='Compared evidence')
line(c,(809,253),(809,130),ink,.72,name='Plausible association branch')
line(c,(809,130),(837,130),ink,.72,arrow=True,name='Plausible association → response pattern')
line(c,(809,253),(809,273),ink,.72,name='Insufficient evidence branch')
line(c,(809,273),(837,273),ink,.72,arrow=True,name='Insufficient evidence → review flag')
dot(c,809,253,4.7,ink,'Outcome fork')

s.notes_slide.notes_text_frame.text = (
    'Conceptual framework for wind-induced bridge-response identification. Wind speed and direction '
    'and deck acceleration are aligned within shared time windows. Screening excludes missing or '
    'misaligned pairs. Wind-condition groups and spectral and cross-sensor features are combined '
    'to identify candidate frequencies and spatial patterns. Cross-group comparison yields an '
    'interpretable pattern with plausible wind association, or a review flag when evidence is '
    'insufficient. Association does not establish causation. Window IDs, sensor positions, the '
    'spectrum, and the spatial profile are schematic; they do not represent measured results.'
)
prs.save(ROOT / 'framework.pptx')
