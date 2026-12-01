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


def rows(group, x, panel_width, items, tone):
    for y, (caption, diagram) in zip((31.6, 40.6, 49.6), items):
        row = group_named(group, caption)
        illustration = row.add_group_shape()
        illustration.name = f"{caption} schematic"
        diagram(illustration.shapes, x + 2.2, y, tone)
        # Some illustrations end with a freeform, which does not refresh group extents.
        illustration.shapes._recalculate_extents()
        illustration.width = Mm(9.2)
        illustration.height = Mm(4.7)
        label(row, caption, x + 12.7, y, panel_width - 14, 4.7)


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

    top, bottom, axis = 24, 57, 40.5
    input_bounds = (4, top, 26, bottom - top)
    rep_bounds = (35, top, 33, bottom - top)
    compute_bounds = (73, top, 37, bottom - top)
    check_bounds = (115, top, 31, bottom - top)
    check_left, _, check_width, _ = check_bounds
    check_center = check_left + check_width / 2
    decision_top = 64

    inputs = panel(slide, "Bridge Inputs", input_bounds, "E8F0F7")
    observations = group_named(inputs, "Bridge observations and measurements")
    box(observations, 6.5, 34.8, 21, 1.2, "E8F0F7", BLUE)
    for x in (9, 25):
        path(observations, [(x-.65, 36), (x-.65, 39.8), (x+.65, 39.8),
                            (x+.65, 36)], BLUE)
        segment(observations, (x-1.5, 39.8), (x+1.5, 39.8), BLUE)
    for x in (12, 17, 22):
        segment(observations, (x, 31.2), (x, 34.4), BLUE, arrow=True, width=0.55)
    for x in (13, 21):
        box(observations, x-.52, 35.48, 1.04, 1.04, BLUE, kind=MSO_SHAPE.OVAL)
    label(observations, "Measurements", 5, 40.6, 24, 4.1, center=True)

    plans = group_named(inputs, "Bridge plans and project records")
    segment(plans, (8, 48), (26, 48), BLUE)
    for x in (9, 17, 25):
        segment(plans, (x, 46.6), (x, 49.4), BLUE, width=0.5)
        segment(plans, (x-.55, 48.55), (x+.55, 47.45), BLUE, width=0.5)
    label(plans, "Plans & records", 5, 50.4, 24, 4.1, center=True)

    reps = panel(slide, "Representations", rep_bounds, "E6F3EF")
    rows(reps, rep_bounds[0], rep_bounds[2],
         [("Signal features", trace), ("Geometry", truss), ("Linked records", graph)], TEAL)
    compute = panel(slide, "Models & Computation", compute_bounds, "F1EBF6")
    rows(compute, compute_bounds[0], compute_bounds[2],
         [("Structural analysis", mesh), ("Predict / estimate", forecast),
          ("Generate variants", candidates)], VIOLET)

    checks = panel(slide, "Engineering Checks", check_bounds, "F8F1DD")
    comparison = group_named(checks, "Schematic comparison with a prescribed limit")
    label(comparison, "Evidence", 117, 33.5, 13, 4, center=True)
    label(comparison, "Limit", 132, 33.5, 13, 4, center=True)
    segment(comparison, (118.5, 43), (142.5, 43), CHECK)
    segment(comparison, (123.5, 38.6), (123.5, 42), CHECK, width=0.5)
    segment(comparison, (138.5, 38.6), (138.5, 46.4), CHECK)
    box(comparison, 122.7, 42.2, 1.6, 1.6, CHECK, kind=MSO_SHAPE.OVAL)
    label(checks, "Compliance / condition", 116, 50, 29, 4.6, center=True)

    decision = panel(slide, "Decision Support",
                     (check_left, decision_top, check_width, 9), "EAF0F6")
    label(decision, "Alert or action", check_left + 1, decision_top + 4.7,
          check_width - 2, 3.8, center=True)
    requirements_left = compute_bounds[0]
    requirements_right = check_bounds[0] + check_bounds[2]
    requirements_width = requirements_right - requirements_left
    requirements_bottom = 19.2
    requirements = panel(slide, "Objectives & Requirements",
                         (requirements_left, 11.1, requirements_width, 8.1), "F0F1F2")
    label(requirements, "Specifications, codes & assessment criteria",
          requirements_left + 1, 15.6, requirements_width - 2, 3.3, center=True)

    main = group_named(shapes, "Main information flow")
    for start, end in [((30, axis), (35, axis)), ((68, axis), (73, axis)),
                       ((110, axis), (115, axis)),
                       ((check_center, bottom), (check_center, decision_top))]:
        block_arrow(main, start, end)
    main._recalculate_extents()

    bypass = group_named(shapes, "Direct indicator bypass")
    bypass_outer_x = requirements_right + 2.5
    bypass_turn_y = (requirements_bottom + top) / 2
    path(bypass, [(47, top), (47, 9), (bypass_outer_x, 9),
                  (bypass_outer_x, bypass_turn_y), (141, bypass_turn_y), (141, top)],
         EDGE, arrow=True)
    label(bypass, "Direct indicators", 49, 4, 29, 4)
    criteria = group_named(shapes, "Requirements to model setup and checks")
    model_setup_port = compute_bounds[0] + compute_bounds[2] / 2
    criteria_port = check_bounds[0] + 9
    segment(criteria, (model_setup_port, requirements_bottom), (model_setup_port, top),
            EDGE, arrow=True)
    segment(criteria, (criteria_port, requirements_bottom), (criteria_port, top),
            EDGE, arrow=True)
    label(criteria, "Model setup", model_setup_port + 2, 19.5, 21, 4)
    label(criteria, "Criteria", criteria_port + 2, 19.5, 13, 4)

    candidate = group_named(shapes, "Candidates as model inputs")
    path(candidate, [(80, bottom), (80, 61.3), (62, 61.3), (62, bottom)], EDGE, arrow=True)
    label(candidate, "Candidate input", 57, 62.2, 28, 4, center=True)
    repeat = group_named(shapes, "Conditional repeat analysis")
    path(repeat, [(119, bottom), (119, 60.5), (98, 60.5), (98, bottom)],
         RETURN, dashed=True, arrow=True)
    label(repeat, "Repeat analysis", 89, 62.2, 25, 4, center=True)
    revise = group_named(shapes, "Conditional model revision")
    revision_turn_x = check_left - 2
    path(revise, [(126, bottom), (126, 62.75), (revision_turn_x, 62.75),
                  (revision_turn_x, 68), (45, 68), (45, bottom)],
         RETURN, dashed=True, arrow=True)
    label(revise, "Revise model", 60, 69, 31, 4, center=True)

    legend = group_named(shapes, "Connection legend")
    segment(legend, (4, 11), (11, 11), EDGE, arrow=True)
    label(legend, "Information flow", 13, 9, 31, 4)
    path(legend, [(4, 17), (11, 17)], RETURN, dashed=True, arrow=True)
    label(legend, "Conditional feedback", 13, 15, 31, 4)
    deck.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    draw()
