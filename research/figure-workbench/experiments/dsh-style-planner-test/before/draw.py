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


def box(group, x, y, w, h, fill, stroke=None, kind=MSO_SHAPE.RECTANGLE, *, width=0.75):
    shape = group.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    clear_theme_style(shape)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(fill)
    if stroke:
        shape.line.color.rgb = color(stroke)
        shape.line.width = Pt(width)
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
    return shape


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


def panel(slide, name, bounds, fill, stroke, *, primary=False):
    group = group_named(slide.shapes, name)
    x, y, w, h = bounds
    box(group, x, y, w, h, fill, stroke, width=1 if primary else 0.65).name = (
        f"{name} boundary"
    )
    label(group, name, x + 1, y + 1.1, w - 2, 4.2,
          size=9 if primary else 8.5, bold=True, center=True)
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
    path(g, [(x+0.5, y+3.3), (x+2, y+2.6), (x+3.6, y+2.9),
             (x+5, y+1.8), (x+6.5, y+2), (x+8, y+0.6)], tone)


def candidates(g, x, y, tone):
    for dx, rise in ((0, 2.3), (4.6, 3.4)):
        path(g, [(x+dx, y+4), (x+dx+1, y+4-rise), (x+dx+2.8, y+4-rise),
                 (x+dx+3.8, y+4)], tone)
        segment(g, (x+dx, y+4), (x+dx+3.8, y+4), tone)


def schematic(parent, diagram, x, y, width, height, tone):
    group = parent.add_group_shape()
    group.name = f"{diagram.__name__.title()} schematic"
    diagram(group.shapes, x, y, tone)
    group.shapes._recalculate_extents()
    group.left, group.top = Mm(x), Mm(y)
    group.width, group.height = Mm(width), Mm(height)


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
    deck.slide_width, deck.slide_height = Mm(150), Mm(72)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shapes = slide.shapes

    # Main row and return corridors in publication millimetres.
    # LDM Fig. 3: bounded processing region and independent condition ports.
    # SAM Fig. 1(b,c): parallel input branches and distinguishable return paths.
    top, bottom, axis = 20, 53, 35.5
    inputs = panel(slide, "Bridge inputs", (4, top, 24, bottom-top), "EDF4FA", "829DB2")
    reps = panel(slide, "Representations", (33, top, 36, bottom-top), "E8F4F0", "76A395")
    compute = panel(slide, "Models & Computation", (74, top, 40, bottom-top),
                    "F0EAF6", VIOLET, primary=True)
    checks = panel(slide, "Checks", (119, top, 27, bottom-top),
                   "FBF3DD", CHECK, primary=True)
    decision = panel(slide, "Decision Support", (119, 58, 27, 10), "EDF4FA", "829DB2")
    requirements = panel(slide, "Objectives & Requirements", (74, 6, 60, 9.5),
                         "F4F5F6", "8A9298")

    observations = group_named(inputs, "Bridge observations and measurements")
    box(observations, 7, 28, 18, 1, "D5E4F0", BLUE)
    for x in (9.5, 22.5):
        path(observations, [(x-.45, 29), (x-.65, 33), (x+.65, 33), (x+.45, 29)], BLUE)
        segment(observations, (x-1.25, 33), (x+1.25, 33), BLUE, width=0.5)
    for x in (12, 16, 20):
        box(observations, x-.5, 27.15, 1, 1, BLUE, kind=MSO_SHAPE.OVAL)
    label(observations, "Measurements", 5, 33.6, 22, 4, center=True)
    plans = group_named(inputs, "Drawings and project records")
    box(plans, 8, 39.6, 16, 3.5, "E1EBF4", BLUE)
    segment(plans, (8, 41.35), (24, 41.35), BLUE, width=0.5)
    for x in (9, 16, 23):
        segment(plans, (x, 39.6), (x, 43.1), BLUE, width=0.5)
        segment(plans, (x-.6, 45.5), (x+.6, 44.3), BLUE, width=0.5)
    segment(plans, (8, 44.9), (24, 44.9), BLUE, width=0.5)
    label(plans, "Plans & records", 5, 46.6, 22, 4, center=True)

    for y, title, diagram in ((27, "Signal features", trace), (35.5, "Linked records", graph),
                              (44, "Geometry", truss)):
        row = group_named(reps, title)
        box(row, 35, y, 32, 7, "F5FAF8")
        schematic(row, diagram, 36, y+1.15, 10, 4.7, TEAL)
        label(row, title, 48, y, 18, 7)

    for y, title, diagram in ((27, "Structural analysis", mesh), (35.5, "Estimate / predict", forecast),
                              (44, "Generate options", candidates)):
        row = group_named(compute, title)
        box(row, 78, y, 33.4, 7, "FCF8FE", "B5A0C1", width=0.5)
        schematic(row, diagram, 79, y+0.9, 7.5, 5.2, VIOLET)
        label(row, title, 87.5, y, 23.9, 7)

    label(requirements, "Engineering goals, specifications & codes", 75, 10.5, 58, 4, center=True)
    label(decision, "Alert or action", 120, 62.8, 25, 3.8, center=True)

    comparison = group_named(checks, "Evidence compared with prescribed criterion")
    box(comparison, 120.5, 29, 24, 12.3, "FFF9EA", "BAA66C", width=0.55)
    label(comparison, "Compare with limit", 121, 29.5, 23, 4.3, center=True)
    segment(comparison, (123, 37.2), (141, 37.2), CHECK, width=0.6)
    box(comparison, 127.2, 36.55, 1.3, 1.3, CHECK, kind=MSO_SHAPE.OVAL)
    segment(comparison, (136.5, 34.9), (136.5, 39.4), CHECK, width=0.75)
    assessment = group_named(checks, "Assessment result")
    box(assessment, 120.5, 45, 24, 6.1, "F4E6BF")
    label(assessment, "Assessment result", 121, 45, 23, 6.1, center=True)
    segment(checks, (132.5, 41.3), (132.5, 45), EDGE, arrow=True)

    main = group_named(shapes, "Main information flow")
    block_arrow(main, (28, axis), (33, axis))
    block_arrow(main, (69, axis), (74, axis))
    block_arrow(main, (114, axis), (119, axis))
    segment(main, (119, axis), (120.5, axis), EDGE, width=0.55)
    segment(main, (132.5, 51.1), (132.5, bottom), EDGE)
    block_arrow(main, (132.5, bottom), (132.5, 58))
    main._recalculate_extents()

    branches = group_named(compute, "Task-dependent computation branches")
    segment(branches, (74, axis), (76, axis), EDGE, width=0.55)
    segment(branches, (76, 30.5), (76, 47.5), EDGE, width=0.55)
    for y in (30.5, 39, 47.5):
        segment(branches, (76, y), (78, y), EDGE, arrow=True, width=0.5)
    for y in (30.5, 39):
        segment(branches, (111.4, y), (112.5, y), EDGE, width=0.55)
    segment(branches, (112.5, 30.5), (112.5, 39), EDGE, width=0.55)
    segment(branches, (112.5, axis), (114, axis), EDGE, width=0.55)

    constraints = group_named(shapes, "Model setup and check criteria")
    segment(constraints, (76, 15.5), (76, 20), EDGE, arrow=True)
    segment(constraints, (76, 20), (76, 30.5), EDGE, width=0.55)
    label(constraints, "Model setup", 79.7, 15.7, 20, 3.9)
    path(constraints, [(121.5, 15.5), (121.5, 27), (127, 27), (127, 29)],
         EDGE, arrow=True)
    label(constraints, "Criteria", 123, 15.7, 13, 3.9)

    indicators = group_named(shapes, "Direct indicators from signal features")
    path(indicators, [(67, 30.5), (68, 30.5), (68, 4), (140, 4), (140, 29)], EDGE, arrow=True)
    label(indicators, "Direct indicators", 46, 6.2, 21, 4)

    candidate = group_named(shapes, "Candidate geometries returned as model inputs")
    path(candidate, [(83, 51), (83, 57), (61, 57), (61, 51)], EDGE, arrow=True)
    label(candidate, "Candidate geometry", 61, 57.6, 22, 3.9, center=True)
    repeat = group_named(shapes, "Conditional repeat calculation")
    path(repeat, [(123, 51.1), (123, 55.6), (105, 55.6), (105, 53)],
         RETURN, dashed=True, arrow=True)
    revise = group_named(shapes, "Conditional model revision")
    path(revise, [(127, 51.1), (127, 56.6), (117, 56.6), (117, 63.5),
                  (40, 63.5), (40, 51)], RETURN, dashed=True, arrow=True)
    label(repeat, "Repeat analysis", 93, 56.5, 22, 3.9, center=True)
    label(revise, "Revise model", 67, 64, 29, 3.9, center=True)

    legend = group_named(shapes, "Connection legend")
    block_arrow(legend, (4, 58), (10, 58))
    segment(legend, (11.5, 58), (16, 58), EDGE, arrow=True)
    label(legend, "Information flow", 18, 56, 23, 4)
    path(legend, [(4, 65), (16, 65)], RETURN, dashed=True, arrow=True)
    label(legend, "Conditional feedback", 18, 63, 22, 4)
    legend._recalculate_extents()

    slide.notes_slide.notes_text_frame.text = (
        "Layout references: Rombach et al., CVPR 2022, Fig. 3 "
        "(https://arxiv.org/html/2112.10752), section 3.3, for a bounded processing "
        "region and explicit conditioning inputs; Kirillov et al., ICCV 2023, "
        "Fig. 1(b–c) (https://arxiv.org/html/2304.02643), for parallel branches "
        "and separately identified return paths. Artwork is drawn with native shapes. "
        "Engineering relationships follow manuscript paragraphs 10, 15, 19, 23, 31, "
        "39, 41, 43, 45, 48, and 50. The comparison graphic is schematic."
    )
    deck.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    draw()
