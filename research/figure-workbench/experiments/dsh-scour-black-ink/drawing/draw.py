"""Build the editable, 150 mm-wide flood-scour framework.

Visual plan established from the supplied figures and their paper captions.
Merchant et al., Nature 624 (2023), Fig. 1a, doi:10.1038/s41586-023-06735-9
  Left fork and stacked pipeline frames → equal third-row spacing and left ports.
  DFT before right-hand fan → compact joint review before aligned output boxes.
  Lower dotted active-learning loop → dashed peripheral field-findings return.
  Light rounded outlines and solid arrowheads → thin black outlines and filled tips.
  Pipeline labels and molecular vignettes → compact Arial labels and native line art.
  Colored grouping and molecular fills → white interiors and shared outline weights.
Torzoni et al., CMAME 418 (2024), Fig. 1, doi:10.1016/j.cma.2023.116584
  Physical asset and sensing vignettes → bridge, sonar and sensor line drawings.
  Outer physical/digital loop → reserve the lower corridor for the findings return.
SUREBridge Fig. 5 (supplied third image)
  Directional decision outlets → each outlet carries its own condition.
  Paper caption and bibliographic details were not verified for this third sample.

Frame and route map in millimetres, before adding internal artwork:
  Evidence record (5–31) → fork (35) → three evidence cards (39–80)
  → three separate review inlets (89) → decision bus (115) → outcomes (120–145).
  Card centres at y=17, 42, 67. The y=85 return rejoins the record from below.
  The publication-width override uses pure black strokes and white cutouts.
  Heavier shared checkpoints and black instrument silhouettes provide emphasis.
"""

from pathlib import Path
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

ROOT = Path(__file__).resolve().parent
BLACK = RGBColor(0, 0, 0)
WHITE = RGBColor(255, 255, 255)
LAYOUT = '--layout' in sys.argv
prs = Presentation()
prs.slide_width, prs.slide_height = Mm(150), Mm(90)
slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = WHITE


def clear_theme_style(shape):
    theme_style = shape._element.find(qn('p:style'))
    if theme_style is not None:
        shape._element.remove(theme_style)


def style(shape, width, fill=None, dash=None):
    clear_theme_style(shape)
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if width:
        shape.line.color.rgb = BLACK
        shape.line.width = Pt(width)
        if dash:
            shape.line.dash_style = dash
    else:
        shape.line.fill.background()
    return shape


def box(x, y, w, h, width=.55, rounded=False, fill=WHITE):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    if rounded:
        shape.adjustments[0] = 0.085
    return style(shape, width, fill)


def dot(x, y, r, fill=BLACK, width=0):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Mm(x-r), Mm(y-r), Mm(2*r), Mm(2*r))
    return style(shape, width, fill)


def path(points, width=.62, fill=None, closed=False, dash=None):
    x, y = points[0]
    builder = slide.shapes.build_freeform(Mm(x), Mm(y))
    builder.add_line_segments([(Mm(a), Mm(b)) for a, b in points[1:]], close=closed)
    return style(builder.convert_to_shape(), width, fill, dash)


def line(a, b, width=.62, arrow=False, dash=None):
    shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *(Mm(v) for p in (a,b) for v in p))
    clear_theme_style(shape)
    shape.line.color.rgb = BLACK
    shape.line.width = Pt(width)
    if dash:
        shape.line.dash_style = dash
    if arrow:
        tip = OxmlElement('a:tailEnd')
        tip.set('type', 'triangle')
        tip.set('w', 'med')
        tip.set('len', 'med')
        shape.line._get_or_add_ln().append(tip)
    return shape


def route(points, width=.72, dash=None):
    if len(points) > 2:
        path(points[:-1], width, dash=dash)
    line(*points[-2:], width, arrow=True, dash=dash)


def label(value, x, cy, w, size=7, bold=False):
    shape = slide.shapes.add_textbox(Mm(x), Mm(cy-2), Mm(w), Mm(4))
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = value
    run.font.name = 'Arial'
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = BLACK


def bridge(x, y, span, depth):
    """Bridge elevation with an integral pier and deck silhouette."""
    outline = [(0,0),(span,0),(span,1.65),(span*.60,1.65),
               (span*.57,3.1),(span*.57,depth),(span*.43,depth),
               (span*.43,3.1),(span*.40,1.65),(0,1.65)]
    path([(x+a,y+b) for a,b in outline], .7, WHITE, True)
    line((x,y+.62), (x+span,y+.62), .45)


ys = (17, 42, 67)
# Routes are placed first so arrowheads meet the visible borders cleanly.
line((31,42), (35,42), .72)
line((35,17), (35,67), .72)
dot(35,42,.38)
for y in ys:
    route([(35,y),(39,y)])
route([(80,17),(84,17),(84,36),(89,36)])
route([(80,42),(89,42)])
route([(80,67),(84,67),(84,48),(89,48)])
line((111,42),(115,42),.72)
line((115,17),(115,67),.72)
dot(115,42,.38)
for y in ys:
    route([(115,y),(120,y)])
route([(132.5,74.5),(132.5,85),(18,85),(18,55)], .72, MSO_LINE_DASH_STYLE.DASH)

box(5,29,26,26,.85,True)
label('Evidence record',5,33.7,26,7.4,True)
if not LAYOUT:
    label('Flood event window',5,38.0,26)
    label('Common pier ID',5,41.5,26)
    line((8,44.4),(28,44.4),.45)
    label('Align observations',5,47.3,26,6.9)
    label('Flag record issues',5,51,26,6.9)

box(89,30.5,22,23,.85,True)
label('Joint review',89,34.4,22,7.6,True)
if not LAYOUT:
    label('Timing · location',89,39.0,22,7)
    label('Direction',89,43.0,22,7)
    label('Data sufficiency',89,47.0,22,7)

for y, title, role in zip(
    ys,
    ('River level & flow', 'Repeated acoustic profiles', 'Pier or deck motion'),
    ('Hydraulic loading', 'Bed change', 'Structural response'),
):
    box(39,y-10,41,20,.58,True)
    label(title,39,y-7,41,7.5,True)
    if not LAYOUT:
        label(role,39,y+7.1,41,7)

for y, condition, title in zip(
    ys,
    ('No basis to escalate', 'Missing or conflicting', 'Supported concern'),
    ('Continue\nmonitoring', 'Analyst review', 'Request targeted\ninspection'),
):
    box(120,y-7.5,25,15,.63,True)
    label(condition,120,y-4.1,25,6.4)
    for i, row in enumerate(title.split('\n')):
        cy = y+1.8 if '\n' not in title else y+.15+3.15*i
        label(row,120,cy,25,7.0,True)

# A bridge detail, an acoustic sampling geometry, and a mounting detail occupy
# the same internal band. Their strokes are separate from workflow connectors.
if not LAYOUT:
    # Hydraulic loading. A staff gauge stands in the flow beside a bridge pier.
    bridge(50.5,13.0,22.5,9.0)
    box(44.5,13.2,2.1,8.6,.55)
    for offset in (1.4,2.9,4.4,5.9,7.4):
        line((44.5,13.2+offset),(45.7,13.2+offset),.46)
    line((46.6,17.1),(60.15,17.1),.5)
    line((63.35,17.1),(74.8,17.1),.5)
    for x, end in ((48.2,55.6),(65.7,73.1)):
        line((x,19.7),(end,19.7),.62,True)

    # A transducer samples several lateral positions on a single schematic bed.
    # The repeated-pass role is carried by the title, avoiding comparative traces.
    path([(46,44.7),(51,44.7),(55,45.0),(62,45.0),(67,44.7),(73,44.7)],.73)
    for x in (48,53,58,63,68):
        line((x,46.3),(x+1,45.5 if x not in (58,63) else 46.0),.39)
    path([(54.8,38.0),(64.4,38.0),(63.2,39.6),(56,39.6)],.6,WHITE,True)
    box(58.55,39.6,2.1,.85,0,fill=BLACK)
    for x in (51,55.5,63.5,68):
        line((59.6,40.5),(x,44.8),.42,dash=MSO_LINE_DASH_STYLE.DASH)
    line((45,39.15),(54.7,39.15),.46)
    line((64.1,39.15),(74,39.15),.46)

    # Sensor mounted to a bridge. Short paired arcs indicate motion sensing.
    bridge(47.3,64.45,24.4,7.55)
    box(62.8,62.5,3.2,1.95,0,fill=BLACK)
    for reach in (1.7,3.2):
        path([(66.5,62.4),(66.5+reach*.67,62.8),
              (66.5+reach,63.55),(66.5+reach*.67,64.3),(66.5,64.7)],.48)

    # A white label interrupts the return stroke, with clear space at both ends.
    box(52,82.8,46,4.4,0)
    label('Field findings · same pier · next review',52,85,46,7)

if LAYOUT:
    prs.save('/tmp/scour-layout.pptx')
else:
    prs.save(ROOT / 'figure.pptx')
