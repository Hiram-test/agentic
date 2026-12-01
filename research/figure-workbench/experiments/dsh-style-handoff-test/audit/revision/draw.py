"""Generate the editable 170 mm bridge engineering architecture slide."""
from math import hypot
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm, Pt
from pptx.oxml.ns import qn

INK = "222222"
SECONDARY = "303030"
FEEDBACK = "777F86"
GREEN = "416849"
BLUE = "436795"
RED = "A95150"
AMBER = "96621C"
PINK = "F6CECE"
PALE_BLUE = "DAE7F8"
PALE_GREEN = "D3E7D1"
GRAY = "F2F2F2"
ORANGE = "FCE6BC"

deck = Presentation()
deck.slide_width, deck.slide_height = Mm(170), Mm(88)
slide = deck.slides.add_slide(deck.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")


def rgb(color):
    return RGBColor.from_string(color)


def group(parent, name):
    item = parent.add_group_shape()
    item.name = name
    return item.shapes


def flat(shape):
    style = shape._element.find(qn("p:style"))
    if style is not None:
        style.find(qn("a:effectRef")).set("idx", "0")


def box(parent, name, x, y, w, h, fill, edge, width=0.95, radius=2):
    kind = MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE if radius else MSO_AUTO_SHAPE_TYPE.RECTANGLE
    shape = parent.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    flat(shape)
    shape.name = name
    if radius:
        shape.adjustments[0] = radius / min(w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(edge)
    shape.line.width = Pt(width)
    return shape


def label(parent, value, x, y, w, h=4, size=8.5, bold=False, left=False):
    shape = parent.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = value.replace("\n", " ")
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for i, line in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = line
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.line_spacing = Pt(size * 1.03)
        paragraph.font.name = "Arial"
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = rgb(INK)
    return shape


def path(parent, points, color, width=0.7, *, fill=False, dashed=False, name="Engineering line"):
    vertices = [(round(x * 1000), round(y * 1000)) for x, y in points]
    builder = parent.build_freeform(*vertices[0], scale=36)
    builder.add_line_segments(vertices[1:], close=fill)
    shape = builder.convert_to_shape()
    flat(shape)
    shape.name = name
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(color)
        shape.line.fill.background()
    else:
        shape.fill.background()
        shape.line.color.rgb = rgb(color)
        shape.line.width = Pt(width)
        if dashed:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    return shape


def dot(parent, x, y, color, diameter=0.95):
    shape = parent.add_shape(MSO_AUTO_SHAPE_TYPE.OVAL, Mm(x-diameter/2), Mm(y-diameter/2),
                             Mm(diameter), Mm(diameter))
    flat(shape)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()


def blend(a, b, t):
    return tuple((1-t)*u+t*v for u, v in zip(a, b))


def rounded(points, radius=1.5):
    result = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        distance = min(radius, hypot(a[0]-b[0], a[1]-b[1])/2,
                       hypot(c[0]-b[0], c[1]-b[1])/2)
        entry = blend(b, a, distance/hypot(a[0]-b[0], a[1]-b[1]))
        leave = blend(b, c, distance/hypot(c[0]-b[0], c[1]-b[1]))
        result.append(entry)
        for t in (0.25, 0.5, 0.75, 1):
            result.append(blend(blend(entry, b, t), blend(b, leave, t), t))
    return result + [points[-1]]


def route(parent, name, points, kind="secondary", *, head=True, smooth=True):
    color, width, length, breadth = {
        "main": (INK, 1.10, 2.0, 1.8),
        "secondary": (SECONDARY, 0.85, 1.7, 1.4),
        "feedback": (FEEDBACK, 0.75, 1.7, 1.4),
    }[kind]
    link = group(parent, name)
    shaft = rounded(points) if smooth else list(points)
    if head:
        x, y = points[-1]
        px, py = points[-2]
        norm = hypot(x-px, y-py)
        dx, dy = (x-px)/norm, (y-py)/norm
        notch = (x-0.66*length*dx, y-0.66*length*dy)
        shaft[-1] = (x-0.55*length*dx, y-0.55*length*dy)
        left = (x-length*dx-breadth/2*dy, y-length*dy+breadth/2*dx)
        right = (x-length*dx+breadth/2*dy, y-length*dy-breadth/2*dx)
    path(link, shaft, color, width, dashed=kind == "feedback", name="Arrow shaft")
    if head:
        path(link, [(x,y), left, notch, right], color, fill=True, name="Filled concave arrowhead")


def title(parent, value, x, y, w, h=8):
    label(parent, value, x, y, w, h, 10, True)


def truss(parent, x, y, color, span=8, rise=3):
    a, b, c = (x,y), (x+span/2,y-rise), (x+span,y)
    path(parent, [a,b,c,a], color)
    path(parent, [b,(b[0],y)], color)


# Define regional boundaries and aligned content nodes before laying routes.
information = group(slide.shapes, "Engineering information")
box(information, "Information region", 4, 21, 27, 49, PINK, RED)
title(information, "Engineering\ninformation", 4, 22.5, 27)
measure = group(information, "Observations and measurements")
label(measure, "Observed\nreadings", 15, 34, 15, 8, left=True)
path(measure, [(6.5,39),(13.5,39)], RED, 1)
for x in (7.2,10,12.8):
    dot(measure,x,37.1,RED)
for x in (7.2,12.8):
    path(measure, [(x,39),(x,41)], RED)
records = group(information, "Drawings and project records")
label(records, "Drawings\n& records", 15, 54, 15, 8, left=True)
box(records, "Drawing sheet", 6.5, 55.5, 7, 5.5, "FCF1F1", RED, 0.7, 0)
path(records, [(7.5,59.5),(9,57),(11,57),(12.4,59.5),(7.5,59.5)], RED, 0.55)

representation = group(slide.shapes, "Engineering representations")
box(representation, "Representation region", 36, 21, 36, 49, PALE_BLUE, BLUE)
title(representation, "Engineering\nrepresentations", 36, 22.5, 36)
signals = group(representation, "Signals and features")
label(signals, "Signals &\nfeatures", 51, 32.5, 17, 8, left=True)
path(signals, [(39,38),(41,36),(43,39),(45,34),(47,37),(49,36)], BLUE, 0.9)
geometry = group(representation, "Geometry and component models")
label(geometry, "Component\nmodels", 51, 56, 19, 8, left=True)
truss(geometry, 39, 61.5, BLUE, 10, 3.6)
knowledge = group(representation, "Structured records and knowledge graph")
label(knowledge, "Linked records", 51, 45, 19, 5, left=True)
path(knowledge, [(39.5,49),(44,45),(48.5,49)], BLUE)
for x,y in ((39.5,49),(44,45),(48.5,49)):
    dot(knowledge,x,y,BLUE,1.35)
label(knowledge, "P1", 41.4, 41, 5.2, 3.4)
label(knowledge, "G1", 37, 50, 5.2, 3.4)
label(knowledge, "G2", 45.9, 50, 5.2, 3.4)
box(representation, "Structured evidence state", 69, 47, 3, 5, GREEN, GREEN, 0.5, 0.65)
for x, name in ((48,"Model revision input"),(63,"Candidate geometry input")):
    box(geometry, name, x-0.7, 68.2, 1.4, 1.8, GREEN, GREEN, 0.5, 0.4)
path(geometry, [(48,68.2),(48,64),(44,64),(44,61.5)], BLUE, 0.55)
path(geometry, [(63,68.2),(63,65.5),(48,65.5),(48,61.5)], BLUE, 0.55)

computation = group(slide.shapes, "Models and computation")
box(computation, "Computation region", 78, 21, 50, 49, PALE_GREEN, "6C9859")
title(computation, "Models and computation", 82, 22.5, 46, 4)
for name,y in (("Structural analysis",30),("Estimation & prediction",43),("Candidate generation",56)):
    node = group(computation, name)
    box(node, name+" boundary", 87, y, 38, 11, "E6EFFA", "668AB4", 0.7, 1)
    label(node, name, 88, y+0.55, 36, 3.8, 9.5)
    if y == 30:
        path(node, [(93,37),(119,37)], BLUE, 0.8)
        path(node, [(93,37),(99,39),(106,39.6),(113,39),(119,37)], GREEN, 0.85)
        for x in (94,118):
            path(node, [(x-1,39.7),(x,37),(x+1,39.7),(x-1,39.7)], BLUE, 0.55)
        for x in (101,106,111):
            path(node, [(x,35),(x,36.5)], GREEN, 0.6)
            path(node, [(x,37),(x-0.55,36),(x+0.55,36)], GREEN, fill=True)
        path(node, [(119,37),(123.5,37),(123.5,36.5),(125,36.5)], GREEN, 0.75)
    elif y == 43:
        path(node, [(92,52.5),(92,48),(92,52.5),(124,52.5)], BLUE, 0.5)
        path(node, [(93,51.5),(97,50),(100,51),(104,48.5),(109,50)], GREEN, 0.85)
        path(node, [(109,50),(113,49),(117,50),(122,48.5)], GREEN, 0.65, dashed=True)
        path(node, [(122,48.5),(124,48.5),(124,49.5),(125,49.5)], GREEN, 0.75)
    else:
        truss(node, 93, 65.3, BLUE, 10, 3.3)
        truss(node, 109, 65.3, GREEN, 10, 3.3)
        path(node, [(114,65.3),(114,67)], GREEN, 0.75)
    if y < 56:
        box(node, "Result state", 124.3, y+5.5, 1.4, 2, GREEN, GREEN, 0.5, 0.4)

evaluation = group(slide.shapes, "Evaluation and decisions")
box(evaluation, "Evaluation region", 134, 21, 32, 49, GRAY, "676B70")
title(evaluation, "Evaluation\nand decisions", 134, 22.5, 32)
checks = group(evaluation, "Engineering checks")
box(checks, "Check operation", 137, 32, 26, 20, ORANGE, "BD841C", 0.8, 1)
label(checks, "Engineering\nchecks", 137, 34, 26, 7, 9.5)
path(checks, [(140,43),(160,43)], AMBER)
dot(checks,145,43,AMBER,1.35)
path(checks, [(155,41),(155,45)], AMBER, 0.85)
label(checks, "Value", 140.5, 45, 9, 3.8)
label(checks, "Limit", 151, 45, 8, 3.8)
decision = group(evaluation, "Decision support")
box(decision, "Decision operation", 137, 59.5, 26, 8.5, "E4EAF0", "738392", 0.75, 1)
label(decision, "Decision support", 137, 59.7, 26, 4.1, 9.5)
label(decision, "Alert or action", 137, 63.7, 26, 3.7)

requirements = group(slide.shapes, "Objectives and requirements")
box(requirements, "Requirements region", 78, 4, 88, 10.5, GRAY, "676B70")
title(requirements, "Objectives and requirements", 78, 4.6, 88, 4.2)
label(requirements, "Objectives, specifications, codes and assessment criteria", 78, 9, 88, 4)

forward = group(slide.shapes, "Forward evidence and requirements")
route(forward, "Information to representations", [(31,49.5),(36,49.5)], "main")
route(forward, "Representations to task distributor", [(72,49.5),(83,49.5)], "main")
route(forward, "Task distribution bus", [(83,36.5),(83,62.5)], head=False)
for y in (36.5,49.5,62.5):
    route(forward, "Task-dependent input", [(83,y),(87,y)])
    dot(forward,83,y,INK,0.8)
route(forward, "Analysis evidence to result junction", [(125.7,36.5),(130.5,36.5),(130.5,43)])
route(forward, "Prediction evidence to result junction", [(125.7,49.5),(130.5,49.5),(130.5,43)])
route(forward, "Reported quantities to engineering checks", [(130.5,43),(137,43)], "main")
dot(forward,130.5,43,INK,1.0)
route(forward, "Direct indicators to independent evidence inlet",
      [(49,36),(49,31.5),(69,31.5),(69,17.7),(132.5,17.7),(132.5,33.5),(137,33.5)])
label(forward, "Direct indicators", 50, 12.8, 24, 3.6)

# The white underlay makes the rounded overpass unambiguous at the crossing.
setup_bridge = [(81,16.2),(81.8,16.5),(82.25,17.1),(82.35,17.7),
                (82.25,18.3),(81.8,18.9),(81,19.2)]
path(forward, setup_bridge, "FFFFFF", 2.5, name="Model setup crossover underlay")
setup = [(81,14.5)] + setup_bridge + [(81,27.1),(81.4,27.9),(82.2,28.2),
                                     (93.3,28.2),(94,28.6),(94,30)]
route(forward, "Requirements to analysis model setup", setup, smooth=False)
label(forward, "Model setup", 83.5, 14.5, 19, 3)
route(forward, "Requirements to check criteria inlet",
      [(164,14.5),(164,30.5),(159.5,30.5),(159.5,32)])
label(forward, "Criteria", 146, 15.2, 13, 3.5)
route(forward, "Assessment result to decision", [(150,52),(150,59.5)], "main")
label(forward, "Result", 151.5, 53.5, 11, 4)

returns = group(slide.shapes, "Conditional return paths")
route(returns, "Assessment to common feedback trunk",
      [(150,55.8),(131.5,55.8),(131.5,81),(83,81)], "feedback", head=False)
route(returns, "Repeat analysis to task distributor", [(83,81),(83,62.5)], "feedback")
route(returns, "Revise model to geometry inlet", [(83,81),(48,81),(48,70)], "feedback")
dot(returns,150,55.8,INK,1.0)
dot(returns,83,81,FEEDBACK,1.0)
label(returns, "Revise model", 52, 76.8, 23, 3.4)
label(returns, "Repeat analysis", 87, 76.8, 29, 3.4)

candidate = group(slide.shapes, "Candidate geometry return")
bridge = [(84.6,73.7),(84.2,73.0),(83.6,72.5),(83,72.4),
          (82.4,72.5),(81.8,73),(81.4,73.7)]
path(candidate, bridge, "FFFFFF", 2.5, name="Candidate return crossover underlay")
candidate_path = [(114,67),(114,72.6),(113.6,73.4),(112.9,73.7)] + bridge
candidate_path += [(64.1,73.7),(63.4,73.4),(63,72.6),(63,70)]
route(candidate, "Candidate output to component model", candidate_path, smooth=False)
label(candidate, "Candidate geometry", 85, 70, 28, 3.4)

legend = group(slide.shapes, "Flow legend")
route(legend, "Forward flow sample", [(4,75),(11,75)], "main")
label(legend, "Information flow", 13, 73, 32, 4, 9.5, left=True)
route(legend, "Conditional feedback sample", [(4,81),(11,81)], "feedback")
label(legend, "Conditional feedback", 13, 79, 34, 4, 9.5, left=True)

slide.notes_slide.notes_text_frame.text = (
    "Figure 1. A general architecture for bridge engineering intelligence in design, "
    "construction, and maintenance. Observations and project records are structured as "
    "task-specific representations for analysis, prediction, or candidate generation. "
    "Generated geometries or scenarios can supply subsequent model inputs. Objectives and "
    "requirements guide model setup and provide criteria for engineering checks. Checks "
    "evaluate direct indicators or calculated results, inform decisions, and may prompt "
    "model revision or repeat analysis. Rule-based checks, discriminative inference, "
    "generative modeling, and agentic coordination can be combined as needed. Curves "
    "and structural configurations are conceptual schematics."
)
deck.save(Path(__file__).with_name("figure.pptx"))
