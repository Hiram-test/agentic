"""Draw Figure 1 as native, editable PowerPoint artwork at 170 mm wide."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


INK = "222222"
FLOW = "3C4648"
FEEDBACK = "566773"
BLUE = "346687"
TEAL = "246D65"
GREEN = "3B6A49"
OCHRE = "856324"
INPUT = ("E7F1F8", "81A3B6")
REPRESENTATION = ("E7F4F2", "77A69F")
COMPUTATION = ("EAF3E5", "7B9F78")
EVALUATION = ("FBF3DD", "AD9253")
REQUIREMENTS = ("F1F2F3", "9CA4A8")

deck = Presentation()
deck.slide_width = Mm(170)
deck.slide_height = Mm(82)
slide = deck.slides.add_slide(deck.slide_layouts[6])


def rgb(value):
    return RGBColor.from_string(value)


def group(parent, name):
    result = parent.add_group_shape()
    result.name = name
    return result.shapes


def flat(shape):
    style = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if style is not None:
        effect = style.find("{http://schemas.openxmlformats.org/drawingml/2006/main}effectRef")
        if effect is not None:
            effect.set("idx", "0")


def box(parent, x, y, w, h, palette, name):
    shape = parent.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    flat(shape)
    shape.name = name
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(palette[0])
    shape.line.color.rgb = rgb(palette[1])
    shape.line.width = Pt(0.75)
    return shape


def label(parent, center, top, width, value, size=8, bold=False, height=3.8):
    shape = parent.add_textbox(Mm(center - width / 2), Mm(top), Mm(width), Mm(height))
    shape.name = value.replace("\n", " ")
    frame = shape.text_frame
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.text = value
    for paragraph in frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.space_after = paragraph.space_before = Pt(0)
        paragraph.line_spacing = Pt(size + 0.5)
        paragraph.font.name = "Arial"
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = rgb(INK)
    return shape


def route(parent, points, *, name="Engineering geometry", color=FLOW,
          width=0.65, dashed=False, arrow=False):
    for index, (start, end) in enumerate(zip(points, points[1:])):
        connector = parent.add_connector(
            MSO_CONNECTOR.STRAIGHT, Mm(start[0]), Mm(start[1]), Mm(end[0]), Mm(end[1])
        )
        flat(connector)
        connector.name = name
        connector.line.color.rgb = rgb(color)
        connector.line.width = Pt(width)
        if dashed:
            connector.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        if arrow and index == len(points) - 2:
            tail = OxmlElement("a:tailEnd")
            tail.set("type", "triangle")
            tail.set("w", "sm")
            tail.set("len", "med")
            connector.line._get_or_add_ln().append(tail)


def dot(parent, x, y, diameter, color, name="Junction"):
    shape = parent.add_shape(
        MSO_AUTO_SHAPE_TYPE.OVAL, Mm(x - diameter / 2), Mm(y - diameter / 2),
        Mm(diameter), Mm(diameter)
    )
    flat(shape)
    shape.name = name
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()


def trace(parent, x, y, offsets, color, step=2.2, width=0.9, dashed=False):
    route(parent, [(x + index * step, y + delta) for index, delta in enumerate(offsets)],
          color=color, width=width, dashed=dashed, name="Schematic signal")


def truss(parent, x, y, span, rise, color, nodes=False):
    dx = span / 4
    lower = [(x + j * dx, y) for j in range(5)]
    upper = [(x + j * dx, y - rise) for j in (1, 2, 3)]
    route(parent, lower, color=color, width=0.85)
    route(parent, [lower[0], *upper, lower[-1]], color=color, width=0.85)
    for j, point in enumerate(upper, 1):
        route(parent, [point, lower[j]], color=color, width=0.6)
    route(parent, [upper[0], lower[2], upper[2]], color=color, width=0.6)
    if nodes:
        for point in lower + upper:
            dot(parent, *point, 0.8, color, "Structural node")


def support(parent, x, y):
    route(parent, [(x, y), (x - 1.4, y + 2.2), (x + 1.4, y + 2.2), (x, y)],
          color=GREEN, width=0.6)
    route(parent, [(x - 2, y + 2.6), (x + 2, y + 2.6)], color=GREEN, width=0.6)


# Main domain boundaries and dedicated line corridors at the top and foot.
art = slide.shapes
information = group(art, "Engineering information")
box(information, 5, 24, 24, 41, INPUT, "Engineering information boundary")
label(information, 17, 25.6, 23, "Engineering\ninformation", 10, True, 7.8)
observations = group(information, "Bridge observations and measurements")
route(observations, [(8, 39), (26, 39)], color=BLUE, width=1.45)
for x in (10, 24):
    route(observations, [(x, 39), (x, 43), (x - 1.8, 43), (x + 1.8, 43)], color=BLUE)
for x in (11, 17, 23):
    dot(observations, x, 37.8, 1.2, BLUE, "Measurement point")
label(observations, 17, 44, 23, "Measurements")
records = group(information, "Drawings and project records")
box(records, 9, 50, 16, 7, ("F6FAFC", BLUE), "Drawing fragment")
for x in (11, 23):
    route(records, [(x, 50), (x, 57)], color=BLUE, width=0.5)
route(records, [(9, 53.5), (12, 53.5)], color=BLUE, width=0.5)
route(records, [(22, 53.5), (25, 53.5)], color=BLUE, width=0.5)
label(records, 17, 51.5, 10, "G1")
label(records, 17, 58.1, 23, "Plans & records")

representations = group(art, "Engineering representations")
box(representations, 34, 17, 34, 48, REPRESENTATION, "Engineering representations boundary")
label(representations, 51, 18.3, 33, "Engineering\nrepresentations", 10, True, 7.8)
signals = group(representations, "Signals and features")
route(signals, [(41, 28), (41, 33), (61, 33)], color=TEAL, width=0.5)
trace(signals, 42, 31, [0, -1.2, 0.7, -2.7, 0.5, -0.5, -1.6, -0.4, 0], TEAL)
label(signals, 51, 34, 30, "Signals & features")
knowledge = group(representations, "Structured records and knowledge relationships")
route(knowledge, [(44, 45), (51, 42), (58, 45)], color=TEAL, width=0.75)
for x, y, tag in ((44, 45, "G1"), (51, 42, "P1"), (58, 45, "G2")):
    dot(knowledge, x, y, 1.2, TEAL, "Linked component")
    label(knowledge, x, y + 0.5, 6, tag)
label(knowledge, 51, 50, 32, "Linked records")
geometry = group(representations, "Geometry and component model")
truss(geometry, 41, 59.2, 20, 3.8, TEAL, nodes=True)
label(geometry, 51, 60, 32, "Component geometry")

calculation = group(art, "Models and computation")
box(calculation, 73, 17, 55, 48, COMPUTATION, "Computation boundary")
label(calculation, 102, 17.8, 49, "Models & computation", 10, True)
analysis = group(calculation, "Structural analysis and simulation")
label(analysis, 102, 27.3, 35, "Structural analysis", 9)
for x in (89, 94, 99):
    route(analysis, [(x, 30.5), (x, 33)], color=GREEN, arrow=True, name="Applied load")
route(analysis, [(84, 34), (104, 34)], color=GREEN, width=1.15)
support(analysis, 85, 34)
support(analysis, 103, 34)
route(analysis, [(103.5, 34), (99, 35.6), (94, 36.2), (89, 35.6), (85, 34)],
      color=GREEN, width=0.8, name="Deformed geometry")
route(analysis, [(106, 34), (119, 34)], arrow=True, name="Calculated response")
dot(analysis, 120, 34, 0.95, GREEN, "Analysis result port")
prediction = group(calculation, "Estimation and prediction")
label(prediction, 100, 39.5, 40, "Estimation & prediction", 9)
route(prediction, [(84, 44.5), (84, 49), (119, 49)], color=GREEN, width=0.5)
trace(prediction, 85, 47.5, [0, -0.7, 0.25, -1.3, -0.15, -1.8, -1.1], GREEN, 2.6)
trace(prediction, 100.6, 46.4, [0, -0.8, -0.3, -1.35, -1.05, -2], TEAL, 3.25,
      dashed=True)
route(prediction, [(101, 44.5), (101, 49)], color=GREEN, width=0.5)
dot(prediction, 120, 46, 0.95, GREEN, "Prediction result port")
generation = group(calculation, "Candidate or scenario generation")
label(generation, 100, 51.2, 46, "Candidate generation", 9)
truss(generation, 84, 60, 15, 4, GREEN)
route(generation, [(104, 60), (119, 60)], color=GREEN, width=0.85)
route(generation, [(104, 60), (107, 56.9), (111.5, 55.8), (116, 56.9), (119, 60)],
      color=GREEN, width=0.85)
for x in (107, 111.5, 116):
    route(generation, [(x, 60), (x, 56.9 if x != 111.5 else 55.8)], color=GREEN, width=0.6)

requirements = group(art, "Objectives and requirements")
box(requirements, 73, 4, 92, 9, REQUIREMENTS, "Objectives and requirements boundary")
label(requirements, 119, 4.5, 90, "Objectives & requirements", 10, True)
label(requirements, 119, 8.4, 90, "Engineering goals, specifications & codes")

checks = group(art, "Engineering checks")
box(checks, 133, 23, 32, 29, EVALUATION, "Engineering checks boundary")
label(checks, 149, 26.2, 31, "Engineering\nchecks", size=10, bold=True, height=7)
label(checks, 149, 34, 31, "Compare with limit", 9)
route(checks, [(139, 41), (159, 41)], color=OCHRE, width=0.8)
route(checks, [(154, 38.5), (154, 43.5)], color=OCHRE, width=1)
dot(checks, 145, 41, 1.5, OCHRE, "Evaluated quantity")
label(checks, 149, 45.1, 31, "Assessment result")
decision = group(art, "Decision support")
box(decision, 133, 59, 32, 13, EVALUATION, "Decision support boundary")
label(decision, 149, 60.5, 31, "Decision support", 10, True)
label(decision, 149, 65.3, 31, "Alert or action", 9)

flows = group(art, "Information flow and requirements")
block = flows.add_shape(MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW, Mm(29), Mm(38.9), Mm(5), Mm(2.2))
flat(block)
block.name = "Encode and structure engineering information"
block.fill.solid()
block.fill.fore_color.rgb = rgb(FLOW)
block.line.fill.background()
route(flows, [(68, 40), (77, 40)], arrow=True, name="Representation to computation")
route(flows, [(77, 34), (77, 59)], name="Task-dependent computation entry")
dot(flows, 77, 40, 1.05, FLOW, "Representation inlet junction")
for y in (34, 46, 59):
    route(flows, [(77, y), (83.5, y)], arrow=True, name="Task branch inlet")
    dot(flows, 77, y, 0.85, FLOW)
route(flows, [(120, 34), (125, 34), (125, 46), (120, 46)], name="Calculated and predicted quantities")
route(flows, [(125, 40), (133, 40)], arrow=True, name="Calculated quantities to checks")
dot(flows, 125, 40, 1.05, FLOW, "Result junction")
route(flows, [(59.6, 31), (63, 31), (63, 26.5), (133, 26.5)], arrow=True,
      name="Direct indicators to checks")
label(flows, 111, 22.5, 32, "Direct indicators")
route(flows, [(78.5, 13), (78.5, 25.4)], name="Requirements to model setup")
route(flows, [(78.5, 27.6), (78.5, 31), (88.2, 31)], arrow=True, name="Requirements to load setup")
label(flows, 96, 13.1, 23, "Model setup")
route(flows, [(149, 13), (149, 23)], arrow=True, name="Requirements to check criteria")
label(flows, 157, 14.1, 14, "Criteria")
route(flows, [(149, 52), (149, 59)], arrow=True, name="Assessment result to decision support")
dot(flows, 149, 55, 1.05, FLOW, "Assessment output junction")
route(flows, [(111.5, 60), (111.5, 68), (60, 68), (60, 65)], arrow=True,
      name="Candidate to component geometry")
label(flows, 95, 64.8, 30, "Candidate geometry")

feedback = group(art, "Conditional feedback")
def return_path(points, name, arrow=False):
    route(feedback, points, name=name, color=FEEDBACK, dashed=True, arrow=arrow)

return_path([(149, 55), (130.5, 55), (130.5, 78)], "Assessment feedback trunk")
dot(feedback, 130.5, 73, 0.85, FEEDBACK, "Conditional feedback junction")
return_path([(130.5, 73), (77, 73), (77, 69)], "Repeat analysis")
return_path([(77, 67), (77, 59)], "Repeat analysis to task entry", True)
label(feedback, 104, 69.6, 42, "Repeat analysis")
return_path([(130.5, 78), (46, 78), (46, 65)], "Revise model geometry", True)
label(feedback, 98, 74.6, 42, "Revise model")

legend = group(art, "Line legend")
route(legend, [(5, 71.6), (11.8, 71.6)], arrow=True, name="Information flow sample")
label(legend, 27, 69.7, 27, "Information flow")
route(legend, [(5, 77), (11.8, 77)], color=FEEDBACK, dashed=True, arrow=True,
      name="Conditional feedback sample")
label(legend, 27, 75.1, 28, "Conditional feedback")

slide.notes_slide.notes_text_frame.text = (
    "Figure 1. A general architecture for bridge engineering intelligence in design, "
    "construction, and maintenance. Observations and project records supply task-specific "
    "representations for structural analysis, prediction, or candidate generation. Generated "
    "geometries or scenarios can become inputs for subsequent analysis. Engineering objectives, "
    "specifications, and code provisions guide model setup and provide criteria for engineering "
    "checks. Checks use calculated results or directly derived indicators to inform decisions "
    "and can prompt model revision or repeat analysis. Rule-based checks, discriminative "
    "inference, generative modeling, and agentic coordination can be combined as the task "
    "requires. All structural layouts and traces are conceptual schematics."
)
deck.save(Path(__file__).with_name("figure.pptx"))
