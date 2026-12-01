"""Build the editable, single-slide bridge engineering architecture."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
FLOW = "41464B"
BLUE = "356881"
GREEN = "426C53"
PLUM = "73547E"
GOLD = "81652E"


def rgb(value):
    return RGBColor.from_string(value)


def group(shapes, name):
    item = shapes.add_group_shape()
    item.name = name
    return item.shapes


def remove_theme_style(shape):
    element = shape._element
    style = element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if style is not None:
        element.remove(style)


def box(shapes, x, y, w, h, fill, edge=None, kind=MSO_SHAPE.RECTANGLE):
    shape = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    remove_theme_style(shape)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if edge:
        shape.line.color.rgb = rgb(edge)
        shape.line.width = Pt(0.65)
    else:
        shape.line.fill.background()
    return shape


def label(shapes, x, y, w, h, value, size=8, bold=False, center=False):
    shape = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = value
    frame = shape.text_frame
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    for index, line_text in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        paragraph.line_spacing = Pt(size + 0.7)
        paragraph.space_before = paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line_text
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(INK)


def line(shapes, start, end, color=FLOW, width=0.7, dash=False, arrow=False):
    item = shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Mm(start[0]), Mm(start[1]), Mm(end[0]), Mm(end[1])
    )
    remove_theme_style(item)
    item.line.color.rgb = rgb(color)
    item.line.width = Pt(width)
    if dash:
        item.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:
        head = OxmlElement("a:tailEnd")
        head.set("type", "triangle")
        head.set("w", "med")
        head.set("len", "med")
        item.line._get_or_add_ln().append(head)


def path(shapes, points, color=FLOW, width=0.7, dash=False, arrow=False):
    for index, (start, end) in enumerate(zip(points, points[1:])):
        line(shapes, start, end, color, width, dash, arrow and index == len(points) - 2)


def panel(shapes, name, bounds, title, fill, edge):
    area = group(shapes, name)
    x, y, w, h = bounds
    box(area, x, y, w, h, fill, edge)
    label(area, x + 1, y + 0.9, w - 2, 4.9, title, 9, True, True)
    return area


def dot(shapes, x, y, color, diameter=1.15):
    box(shapes, x - diameter / 2, y - diameter / 2,
        diameter, diameter, color, kind=MSO_SHAPE.OVAL)


def glyph(shapes, name, x, y, color):
    """Schematic engineering marks on a 9 × 5 mm coordinate grid."""
    area = group(shapes, name)
    def stroke(points, dash=False, arrow=False):
        path(area, [(x + dx, y + dy) for dx, dy in points], color, 0.6, dash, arrow)

    if name == "Signal trace":
        stroke([(0, 4.5), (0, 0.3)])
        stroke([(0, 4.5), (9, 4.5)])
        stroke([(0.4, 3.4), (1.7, 3.1), (2.7, 1.2), (3.5, 3.5),
                (4.6, 2.7), (5.5, 3.2), (7, 0.8), (8.8, 2.4)])
    elif name == "Linked component records":
        nodes = [(0.8, 3.9), (4.1, 1), (4.7, 4.3), (8.4, 2.3)]
        for first, second in [(0, 1), (0, 2), (1, 3), (2, 3)]:
            stroke([nodes[first], nodes[second]])
        for dx, dy in nodes:
            dot(area, x + dx, y + dy, color)
    elif name == "Component geometry":
        stroke([(0, 4), (1.2, 1.1), (7.9, 1.1), (9, 4), (0, 4),
                (2.8, 1.1), (4.5, 4), (6.2, 1.1), (9, 4)])
    elif name == "Loaded structural model":
        stroke([(0.3, 3.4), (8.7, 3.4)])
        for position in (2, 4.5, 7):
            stroke([(position, 0.3), (position, 2.9)], arrow=True)
        for position in (1.2, 7.8):
            stroke([(position, 3.5), (position-0.8, 4.8),
                    (position+0.8, 4.8), (position, 3.5)])
    elif name == "Estimated response":
        stroke([(0, 0.3), (0, 4.5), (9, 4.5)])
        stroke([(0.6, 3.7), (1.8, 2.5), (3, 3), (4.7, 1.7)])
        stroke([(4.7, 1.7), (6.1, 2.1), (7.2, 0.8), (8.8, 1.1)], dash=True)
    elif name == "Alternative candidate geometries":
        stroke([(0, 4.3), (4.5, 0.7), (9, 4.3), (0, 4.3)])
        stroke([(0, 4.3), (2.5, 2.6), (6.5, 2.6), (9, 4.3)], dash=True)


def bridge(shapes):
    area = group(shapes, "Bridge elevation with observation points")
    path(area, [(6.5, 41.3), (23.5, 41.3)], BLUE, 0.85)
    path(area, [(7.3, 41.3), (10, 37.8), (20, 37.8), (22.7, 41.3)], BLUE)
    for x in (10, 15, 20):
        line(area, (x, 37.8), (x, 41.3), BLUE)
    for x in (10, 20):
        path(area, [(x, 41.5), (x, 44.1), (x-1.3, 44.1)], BLUE)
    for x in (12.5, 17.5):
        dot(area, x, 41.3, BLUE, 1.2)


def comparison(shapes):
    area = group(shapes, "Evidence compared against a limit")
    path(area, [(116.3, 37.3), (116.3, 46.5), (126.3, 46.5)], PLUM)
    line(area, (116.3, 40.1), (126.3, 40.1), PLUM, dash=True)
    points = [(117.5, 44.6), (120, 42.2), (122.5, 43), (125.4, 38.2)]
    path(area, points, PLUM)
    for x, y in points:
        dot(area, x, y, PLUM, 0.9)
    line(area, (128.1, 39.5), (131.3, 39.5), PLUM, dash=True)
    line(area, (128.1, 44.2), (131.3, 44.2), PLUM)
    label(area, 132, 37.5, 12, 4, "Criterion")
    label(area, 132, 42.2, 12, 4, "Evidence")


def block_arrow(shapes, x0, x1, y):
    item = shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Mm(x0), Mm(y-1.05),
                            Mm(x1-x0), Mm(2.1))
    remove_theme_style(item)
    item.adjustments[0] = 0.55
    item.adjustments[1] = 0.6
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(FLOW)
    item.line.fill.background()


def build():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(84)
    deck.core_properties.title = "A General Architecture for Bridge Engineering Intelligence"
    shapes = deck.slides.add_slide(deck.slide_layouts[6]).shapes

    inputs = panel(shapes, "Engineering inputs", (4, 30, 22, 28),
                   "Inputs", "EBF3F7", BLUE)
    bridge(inputs)
    label(inputs, 5, 46, 20, 4, "Measurements", center=True)
    label(inputs, 5, 50.1, 20, 4.9, "Drawings\nand records", center=True)

    reps = panel(shapes, "Engineering representations", (32, 30, 29, 28),
                 "Representations", "EBF3F7", BLUE)
    for name, text, y in [
        ("Signal trace", "Signals &\nfeatures", 39),
        ("Linked component records", "Linked\nrecords", 46),
        ("Component geometry", "Geometry", 53),
    ]:
        row = group(reps, name + " and label")
        glyph(row, name, 34, y-2.4, BLUE)
        label(row, 44.7, y-3, 15.1, 6, text)

    models = panel(shapes, "Models and computation", (69, 30, 36, 28),
                   "Models & computing", "EAF2E9", GREEN)
    for name, text, y in [
        ("Loaded structural model", "Structural\nanalysis", 39),
        ("Estimated response", "Estimate &\npredict", 46),
        ("Alternative candidate geometries", "Generate\ncandidates", 53),
    ]:
        row = group(models, name + " and label")
        glyph(row, name, 71.4, y-2.4, GREEN)
        label(row, 81.6, y-3.1, 22.1, 6.2, text)

    checks = panel(shapes, "Engineering checks", (113, 30, 33, 28),
                   "Engineering checks", "F3EDF5", PLUM)
    comparison(checks)
    box(checks, 116, 49.5, 27, 5.8, "FCF9FC", PLUM)
    label(checks, 116.5, 50, 26, 4.8, "Assessment status", center=True)

    decisions = panel(shapes, "Decision support", (113, 67, 33, 13),
                      "Decision support", "F3EDF5", PLUM)
    label(decisions, 114.2, 73, 30.6, 5, "Alerts or advice", center=True)

    requirements = panel(shapes, "Objectives and requirements", (72, 4, 68, 12),
                         "Objectives & requirements", "F8F2E3", GOLD)
    label(requirements, 73, 9.5, 66, 5, "Engineering goals, specifications and codes",
          center=True)

    main = group(shapes, "Main information flow")
    for start, end in [(26, 32), (61, 69), (105, 113)]:
        block_arrow(main, start + 0.25, end - 0.25, 44)

    direct = group(shapes, "Direct indicators")
    path(direct, [(46, 30), (46, 22), (82.9, 22)], BLUE)
    path(direct, [(85.1, 22), (118, 22), (118, 30)], BLUE, arrow=True)
    label(direct, 49, 17.4, 31, 4, "Direct indicators")

    setup = group(shapes, "Model setup requirements")
    line(setup, (84, 16), (84, 30), GOLD, arrow=True)
    label(setup, 86, 25.2, 24, 3.9, "Model setup")
    criteria = group(shapes, "Check criteria")
    line(criteria, (132, 16), (132, 30), GOLD, arrow=True)
    label(criteria, 133.6, 19.2, 12, 4, "Criteria")

    candidates = group(shapes, "Generated candidates to geometry")
    line(candidates, (69, 53), (61, 53), GREEN, arrow=True)

    line(shapes, (129.5, 58), (129.5, 67), FLOW, arrow=True)
    repeat = group(shapes, "Conditional recalculation or tool call")
    path(repeat, [(116, 58), (116, 63), (88, 63), (88, 58)], PLUM, dash=True, arrow=True)
    label(repeat, 90, 58.5, 26, 3.8, "Rerun / switch tool")

    revise = group(shapes, "Conditional model revision")
    path(revise, [(120, 58), (120, 65), (107, 65), (107, 72), (40, 72), (40, 58)],
         PLUM, dash=True, arrow=True)
    label(revise, 47, 67.7, 27, 3.8, "Revise model")

    legend = group(shapes, "Flow legend")
    line(legend, (4, 78.2), (11, 78.2), FLOW, arrow=True)
    label(legend, 13, 76.2, 24, 4, "Information flow")
    line(legend, (40, 78.2), (47, 78.2), PLUM, dash=True, arrow=True)
    label(legend, 49, 76.2, 35, 4, "Conditional feedback")
    return deck


if __name__ == "__main__":
    build().save(Path(__file__).resolve().with_name("figure.pptx"))
