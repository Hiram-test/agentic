"""Build the editable Figure 1 slide with python-pptx."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
EDGE = "454545"
BLUE = "446987"
TEAL = "277568"
VIOLET = "705782"
CHECK = "77632F"
RETURN = "59636D"


def color(hex_value):
    return RGBColor.from_string(hex_value)


def clear_theme_style(shape):
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)


def box(group, x, y, w, h, fill, stroke=None, kind=MSO_SHAPE.RECTANGLE):
    shape = group.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    clear_theme_style(shape)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(fill)
    if stroke:
        shape.line.color.rgb = color(stroke)
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    return shape


def label(group, value, x, y, w, h, *, size=8, bold=False, center=False):
    shape = group.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = value
    frame = shape.text_frame
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
    run = paragraph.add_run()
    run.text = value
    run.font.name = "Liberation Sans"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color(INK)


def line_style(shape, tone, width, dashed=False, arrow=False):
    shape.line.color.rgb = color(tone)
    shape.line.width = Pt(width)
    if dashed:
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:
        tip = OxmlElement("a:tailEnd")
        tip.set("type", "triangle")
        tip.set("w", "med")
        tip.set("len", "med")
        shape.line._get_or_add_ln().append(tip)


def segment(group, a, b, tone, *, arrow=False, width=0.65):
    shape = group.add_connector(MSO_CONNECTOR.STRAIGHT, *map(Mm, (*a, *b)))
    clear_theme_style(shape)
    line_style(shape, tone, width, arrow=arrow)
    return shape


def path(group, points, tone, *, fill=None, dashed=False, arrow=False, width=0.65):
    if len(points) == 2 and not dashed:
        return segment(group, *points, tone, arrow=arrow, width=width)
    freeform = group.build_freeform(*map(Mm, points[0]))
    freeform.add_line_segments([tuple(map(Mm, point)) for point in points[1:]], close=bool(fill))
    shape = freeform.convert_to_shape()
    clear_theme_style(shape)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = color(fill)
        shape.line.fill.background()
    else:
        shape.fill.background()
        line_style(shape, tone, width, dashed, arrow)
    return shape


def group_named(parent, name):
    group = parent.add_group_shape()
    group.name = name
    return group.shapes


def panel(slide, name, bounds, fill):
    group = group_named(slide.shapes, name)
    x, y, w, h = bounds
    box(group, x, y, w, h, fill, EDGE).name = f"{name} boundary"
    label(group, name, x + 1, y + 1, w - 2, 4, size=8.5, bold=True, center=True)
    return group


def trace(g, x, y, tone):
    path(g, [(x, y), (x, y+4), (x+7, y+4)], tone, width=0.5)
    path(g, [(x+0.5, y+2), (x+1.5, y+2.8), (x+2.5, y+1),
             (x+3.5, y+3.6), (x+4.5, y+1.9), (x+5.5, y+2.6), (x+7, y+2)], tone)


def truss(g, x, y, tone):
    path(g, [(x, y+3), (x+2, y), (x+4, y+3), (x+6, y), (x+8, y+3)], tone)
    segment(g, (x, y+3), (x+8, y+3), tone)
    segment(g, (x+2, y), (x+6, y), tone)


def graph(g, x, y, tone):
    points = [(x+1, y+2), (x+4, y+0.5), (x+7, y+3.5), (x+4, y+4)]
    for end in (1, 2, 3):
        segment(g, points[0], points[end], tone)
    segment(g, points[1], points[2], tone)
    for px, py in points:
        box(g, px-0.56, py-0.56, 1.12, 1.12, tone, kind=MSO_SHAPE.OVAL)


def mesh(g, x, y, tone):
    path(g, [(x, y+1), (x+3.8, y+0.25), (x+7.8, y+1),
             (x+7.5, y+4), (x+3.8, y+3.2), (x+0.3, y+4), (x, y+1)], tone)
    path(g, [(x+0.3, y+4), (x+3.8, y+0.25), (x+7.5, y+4)], tone, width=0.5)
    segment(g, (x+3.8, y+0.25), (x+3.8, y+3.2), tone, width=0.5)


def forecast(g, x, y, tone):
    path(g, [(x, y), (x, y+4), (x+8, y+4)], tone, width=0.5)
    path(g, [(x+0.4, y+3.3), (x+1.7, y+2.6), (x+3.2, y+2.9), (x+4.6, y+2)], tone)
    path(g, [(x+4.6, y+2), (x+6.2, y+1.1), (x+8, y+0.6)], tone, dashed=True)


def candidates(g, x, y, tone):
    segment(g, (x, y+3.8), (x+8, y+3.8), tone)
    path(g, [(x, y+3.8), (x+2, y+1.2), (x+4, y+0.6), (x+6, y+1.2), (x+8, y+3.8)], tone)
    path(g, [(x, y+3.8), (x+2, y+2.3), (x+4, y+1.9), (x+6, y+2.3), (x+8, y+3.8)], tone, width=0.5)


def rows(group, x, items, tone):
    for y, (caption, diagram) in zip((31.6, 37.5, 43.4), items):
        row = group_named(group, caption)
        diagram(row, x+2, y+0.25, tone)
        label(row, caption, x+10.8, y, 23, 4.6)


def block_arrow(group, start, end):
    x, y = start
    a, b = end
    if y == b:
        points = [(x, y-.42), (a-1.8, y-.42), (a-1.8, y-1.24), (a, y),
                  (a-1.8, y+1.24), (a-1.8, y+.42), (x, y+.42)]
    else:
        points = [(x-.42, y), (x-.42, b-1.8), (x-1.24, b-1.8), (x, b),
                  (x+1.24, b-1.8), (x+.42, b-1.8), (x+.42, y)]
    path(group, points, EDGE, fill=EDGE)


def draw():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(77)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shapes = slide.shapes

    inputs = panel(slide, "Bridge Inputs", (4, 16, 25, 34), "E8F0F7")
    observations = group_named(inputs, "Bridge observations and measurements")
    path(observations, [(6.5, 29), (26.5, 29), (26.5, 30.3), (6.5, 30.3), (6.5, 29)], BLUE)
    for x in (9, 24):
        path(observations, [(x-0.65, 30.3), (x-0.65, 34.5), (x+0.65, 34.5),
                            (x+0.65, 30.3)], BLUE)
        segment(observations, (x-1.6, 34.5), (x+1.6, 34.5), BLUE)
    for x in (12, 16.5, 21):
        segment(observations, (x, 25.2), (x, 28.6), BLUE, arrow=True, width=0.55)
    for x in (13, 20):
        box(observations, x-.52, 29.65, 1.04, 1.04, BLUE, kind=MSO_SHAPE.OVAL)
    label(observations, "Measurements", 6, 35.8, 21, 3.8, center=True)
    label(inputs, "Plans & records", 5, 42, 23, 4.3, center=True)

    reps = panel(slide, "Representations", (35, 25, 32, 25), "E6F3EF")
    rows(reps, 35, [("Signal features", trace), ("Geometry", truss),
                    ("Linked records", graph)], TEAL)
    compute = panel(slide, "Models & Computation", (73, 25, 35, 25), "F1EBF6")
    rows(compute, 73, [("Structural analysis", mesh), ("Predict / estimate", forecast),
                       ("Generate variants", candidates)], VIOLET)

    checks = panel(slide, "Engineering Checks", (114, 25, 32, 25), "F8F1DD")
    comparison = group_named(checks, "Schematic comparison with a prescribed limit")
    label(comparison, "Evidence", 116.2, 32.1, 15, 3.5)
    label(comparison, "Limit", 116.2, 37, 15, 3.5)
    box(comparison, 129, 33.2, 9, 1.25, CHECK)
    box(comparison, 129, 38.1, 13, 1.25, "C6AD73")
    path(comparison, [(142, 31.7), (142, 41.2)], CHECK, dashed=True, width=0.55)
    label(checks, "Compliance / condition", 116, 43.9, 28, 4.2, center=True)

    decision = panel(slide, "Decision Support", (114, 62, 32, 11), "F8F1DD")
    label(decision, "Alert or action", 115, 67.1, 30, 4, center=True)
    requirements = panel(slide, "Objectives & Requirements", (76, 12, 59, 8), "F0F1F2")
    label(requirements, "Specifications, codes & assessment criteria",
          77, 16.5, 57, 3.2, center=True)

    main = group_named(shapes, "Main information flow")
    for start, end in [((29, 37), (35, 37)), ((67, 37), (73, 37)),
                       ((108, 37), (114, 37)), ((137, 50), (137, 62))]:
        block_arrow(main, start, end)

    bypass = group_named(shapes, "Direct indicator bypass")
    path(bypass, [(53, 25), (53, 9), (140, 9), (140, 25)], EDGE, arrow=True)
    label(bypass, "Direct indicators", 56, 4, 27, 4)
    criteria = group_named(shapes, "Requirements to model setup and checks")
    segment(criteria, (91, 20), (91, 25), EDGE, arrow=True)
    segment(criteria, (127, 20), (127, 25), EDGE, arrow=True)
    label(criteria, "Model setup", 93, 20.4, 19, 4)
    label(criteria, "Criteria", 129, 20.4, 10, 4)

    candidate = group_named(shapes, "Candidates as model inputs")
    path(candidate, [(80, 50), (80, 54), (61, 54), (61, 50)], EDGE, arrow=True)
    label(candidate, "Candidate input", 56, 55.6, 28, 4, center=True)
    repeat = group_named(shapes, "Conditional repeat analysis")
    path(repeat, [(119, 50), (119, 54), (98, 54), (98, 50)], RETURN, dashed=True, arrow=True)
    label(repeat, "Repeat analysis", 94.5, 55.6, 28, 4, center=True)
    revise = group_named(shapes, "Conditional model revision")
    path(revise, [(126, 50), (126, 60.5), (48, 60.5), (48, 50)], RETURN, dashed=True, arrow=True)
    label(revise, "Revise model", 62, 62.1, 30, 4, center=True)

    legend = group_named(shapes, "Connection legend")
    segment(legend, (4, 60.5), (11, 60.5), EDGE, arrow=True)
    label(legend, "Information flow", 13, 58.5, 31, 4)
    path(legend, [(4, 66.5), (11, 66.5)], RETURN, dashed=True, arrow=True)
    label(legend, "Conditional feedback", 13, 64.5, 31, 4)
    deck.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    draw()
