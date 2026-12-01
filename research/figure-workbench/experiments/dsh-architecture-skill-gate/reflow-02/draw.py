"""Build the editable, publication-width Figure 1."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


INK = "222222"
FLOW = "454B50"
RETURN = "626575"
WHITE = "FFFFFF"
BLUE = ("EAF3FA", "91AEC5", "386889")
GREEN = ("EAF4EF", "91B5A5", "34765F")
VIOLET = ("F0EDF7", "A99BBE", "665487")
GOLD = ("FBF3E5", "C7AA78", "8D6228")
GRAY = ("F4F4F1", "A7ABA5", "535B56")


def rgb(value):
    return RGBColor.from_string(value)


def group(shapes, name):
    item = shapes.add_group_shape()
    item.name = name
    return item.shapes


def clear_effects(item):
    # Suppress the default theme shadow in PowerPoint and Impress.
    for reference in item._element.xpath("./p:style/a:effectRef"):
        reference.set("idx", "0")


def box(shapes, x, y, w, h, fill, edge=None, kind=MSO_SHAPE.RECTANGLE):
    item = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    clear_effects(item)
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(fill)
    if edge:
        item.line.color.rgb = rgb(edge)
        item.line.width = Pt(0.6)
    else:
        item.line.fill.background()
    return item


def label(shapes, x, y, w, h, value, size=8, bold=False):
    item = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    frame = item.text_frame
    frame.word_wrap = False
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for index, line in enumerate(value.split("\n")):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = Pt(size * 1.09)
        run = paragraph.add_run()
        run.text = line
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(INK)
    return item


def path(shapes, points, color=FLOW, width=0.72, arrow=False, dashed=False):
    for index, ((x1, y1), (x2, y2)) in enumerate(zip(points, points[1:])):
        item = shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1), Mm(x2), Mm(y2)
        )
        clear_effects(item)
        item.line.color.rgb = rgb(color)
        item.line.width = Pt(width)
        if dashed:
            item.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        if arrow and index == len(points) - 2:
            tip = OxmlElement("a:tailEnd")
            tip.set("type", "triangle")
            tip.set("w", "med")
            tip.set("len", "med")
            item.line._get_or_add_ln().append(tip)


def block_arrow(shapes, x1, x2, y):
    item = box(shapes, x1, y - 1.65, x2 - x1, 3.3, FLOW,
               kind=MSO_SHAPE.RIGHT_ARROW)
    item.adjustments[0] = 0.53
    item.adjustments[1] = 0.38


def dot(shapes, x, y, color, diameter=1.4):
    box(shapes, x - diameter / 2, y - diameter / 2, diameter, diameter,
        color, kind=MSO_SHAPE.OVAL)


def bridge(shapes, x, y, color, mesh=False):
    path(shapes, [(x, y + 4), (x + 20, y + 4)], color, 1.1)
    for offset in (4, 16):
        path(shapes, [(x + offset, y + 4), (x + offset, y + 8)], color)
        path(shapes, [(x + offset - 1.5, y + 8), (x + offset + 1.5, y + 8)], color)
    if mesh:
        path(shapes, [(x + 4, y + 4), (x + 7, y), (x + 13, y),
                      (x + 16, y + 4)], color)
        path(shapes, [(x + 7, y), (x + 10, y + 4), (x + 13, y)], color)
        for offset in (4, 7, 10, 13, 16):
            dot(shapes, x + offset, y + 4, color, 0.85)
    else:
        path(shapes, [(x + 4, y + 4), (x + 7, y + 1), (x + 10, y),
                      (x + 13, y + 1), (x + 16, y + 4)], color)
        for offset in (7, 10, 13):
            dot(shapes, x + offset, y + 4, color, 1.25)


def region(shapes, name, x, y, w, h, palette):
    parts = group(shapes, name)
    face = box(parts, x, y, w, h, palette[0], palette[1])
    return parts, face


def node(shapes, name, x, y, w, h, palette, title, subtitle=None):
    parts, face = region(shapes, name, x, y, w, h, palette)
    if subtitle:
        label(parts, x + 1, y + 1, w - 2, 5, title, 9, True)
        label(parts, x + 1, y + 6, w - 2, h - 7, subtitle)
    else:
        label(parts, x + 1, y, w - 2, h, title, 8.5)
    return face


def build(shapes):
    info, _ = region(shapes, "Engineering information", 8, 3, 54, 14, BLUE)
    label(info, 8, 4, 54, 5, "Engineering information", 9.5, True)
    label(info, 8, 9, 54, 7, "Observations and measurements\nDrawings and project records")

    req, _ = region(shapes, "Objectives and requirements", 76, 3, 72, 14, GRAY)
    label(req, 76, 4, 72, 5, "Objectives and requirements", 9.5, True)
    label(req, 76, 9, 72, 6, "Specifications, codes and assessment criteria")

    rep, _ = region(shapes, "Engineering representations", 8, 24, 54, 40, GREEN)
    label(rep, 8, 25, 54, 5, "Engineering representations", 9.5, True)
    pale_green = (WHITE, GREEN[1], GREEN[2])
    color = GREEN[2]
    records, _ = region(rep, "Structured records and graphs", 10.5, 32, 49, 8, pale_green)
    path(records, [(15, 36), (28, 36)], color)
    for x, identifier in ((15, "D1"), (21.5, "B1"), (28, "P1")):
        box(records, x - 2.65, 33.8, 5.3, 4.4, WHITE, GREEN[1])
        label(records, x - 2.65, 33.8, 5.3, 4.4, identifier)
    label(records, 32, 32, 27, 8, "Records and graphs")

    geometry, _ = region(rep, "Geometry and scenarios", 10.5, 42, 49, 11, pale_green)
    bridge(geometry, 12, 43.5, color, mesh=True)
    label(geometry, 33, 42, 26, 11, "Geometry and\nscenarios")

    signal, _ = region(rep, "Signals and features", 10.5, 55, 49, 7, pale_green)
    path(signal, [(13, 56), (13, 60.7), (31, 60.7)], color, 0.5)
    path(signal, [(13, 59), (16, 59), (18, 57.5), (20, 60), (22, 56.3),
                  (24, 59.6), (27, 57.7), (31, 58.8)], color)
    label(signal, 32, 55, 27, 7, "Signals and features")

    compute, _ = region(shapes, "Models and computation", 76, 24, 66, 40, VIOLET)
    label(compute, 76, 25, 56, 5, "Models and computation", 9.5, True)
    pale_violet = (WHITE, VIOLET[1], VIOLET[2])
    node(compute, "Shared computation inlet", 79, 32, 53, 7, pale_violet,
         "Task-specific model inputs")
    color = VIOLET[2]
    for x, name, lines in (
        (88, "Candidate or scenario synthesis", "Candidate or\nscenario\nsynthesis"),
        (107, "Structural analysis", "Structural\nanalysis"),
        (126, "Estimation and prediction", "Estimation\n& prediction"),
    ):
        parts, _ = region(compute, name, x - 9, 45, 18, 15.5, pale_violet)
        label(parts, x - 9, 45.4, 18, 9.1, lines)
        if x == 107:
            path(parts, [(x - 3, 58.7), (x + 3, 58.7), (x, 59.7), (x - 3, 58.7)], color)
            for offset in (-2, 0, 2):
                path(parts, [(x + offset, 55.1), (x + offset, 58)], color, 0.55, arrow=True)
        elif x == 126:
            path(parts, [(x - 3, 59.6), (x + 3, 55.2)], color)
            for dx, y in ((-2.5, 57.9), (-1, 59.3), (1, 55.5), (2.6, 57.2)):
                dot(parts, x + dx, y, color, 0.75)
        else:
            path(parts, [(x - 6, 59), (x - 4.8, 56), (x - 2.4, 56),
                         (x - 1.2, 59), (x - 6, 59)], color)
            path(parts, [(x + 1.2, 59), (x + 3.6, 55.3), (x + 6, 59),
                         (x + 1.2, 59)], color)

    checks, _ = region(shapes, "Engineering checks", 27, 72, 115, 10, GOLD)
    label(checks, 32, 72, 51, 10, "Engineering checks", 9.5, True)
    label(checks, 85, 72, 50, 10, "Assessment result")
    node(shapes, "Decision support", 57, 88, 55, 12, GOLD,
         "Decision support", "Recommended action")

    path(group(shapes, "Encode engineering information"), [(35, 17), (35, 24)], arrow=True)
    block_arrow(group(shapes, "Representations supply model inputs"), 62, 79, 35.5)

    setup = group(shapes, "Requirements guide model setup")
    path(setup, [(135, 17), (135, 33.5), (132, 33.5)], arrow=True)
    label(setup, 109, 18.2, 24, 4.6, "Model setup")

    inlet = group(shapes, "Select computation as required")
    for x in (88, 107, 126):
        path(inlet, [(x, 39), (x, 45)], arrow=True)

    generated = group(shapes, "Generated inputs")
    path(generated, [(79, 49), (59.5, 49)], arrow=True)
    label(generated, 61, 40.4, 16, 7.4, "Generated\ninputs")

    results = group(shapes, "Calculated and predicted results to checks")
    path(results, [(107, 60.5), (107, 72)], arrow=True)
    path(results, [(126, 60.5), (126, 62.6), (107, 62.6)])
    dot(results, 107, 62.6, FLOW, 0.9)

    direct = group(shapes, "Direct indicators to checks")
    path(direct, [(37, 62), (37, 72)], arrow=True)
    label(direct, 39, 65.2, 25, 4.7, "Direct indicators")

    criteria = group(shapes, "Requirements supply assessment criteria")
    path(criteria, [(147, 17), (147, 77), (142, 77)], arrow=True)

    repeat = group(shapes, "Conditional repeat or select another calculation")
    path(repeat, [(139, 72), (139, 37.5), (132, 37.5)],
         RETURN, arrow=True, dashed=True)
    label(repeat, 109, 65.2, 28.5, 4.7, "Repeat calculation")

    revised = group(shapes, "Conditional model revision")
    path(revised, [(30, 82), (30, 94), (4, 94), (4, 47.5), (10.5, 47.5)],
         RETURN, arrow=True, dashed=True)
    label(revised, 5, 88.5, 24, 4.5, "Revise model")

    advance = group(shapes, "Checks inform decision support")
    arrow = box(advance, 82.85, 82, 3.3, 6, FLOW, kind=MSO_SHAPE.DOWN_ARROW)
    arrow.adjustments[0] = 0.53
    arrow.adjustments[1] = 0.38

    legend = group(shapes, "Connector key")
    path(legend, [(117, 88.5), (124, 88.5)], arrow=True)
    label(legend, 125, 86.3, 22, 4.4, "Forward flow")
    path(legend, [(117, 94), (124, 94)], RETURN, arrow=True, dashed=True)
    label(legend, 125, 90.3, 22, 7.4, "Conditional\nreturn")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(103)
    deck._element.sldSz.set("type", "custom")
    deck.core_properties.title = "A General Architecture for Bridge Engineering Intelligence"
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)

    build(slide.shapes)

    # Manuscript paragraph 12 replacement for the sentence referring to Figure 1.
    figure_callout = (
        'Figure 1 shows how engineering information, models, requirements, and checks support '
        'decisions across design, construction, and maintenance.'
    )
    caption = (
        'Figure 1. A general architecture for bridge engineering intelligence in design, '
        'construction, and maintenance. Observations and project records supply task-specific '
        'representations for structural analysis, prediction, or candidate generation. Generated '
        'geometries or scenarios can become inputs for subsequent analysis. Engineering '
        'objectives, specifications, and code provisions guide model setup and provide criteria '
        'for engineering checks. Checks use calculated results or directly derived indicators to '
        'inform decisions and can prompt model revision or repeat analysis. Rule-based checks, '
        'discriminative inference, generative modeling, and agentic coordination can be combined '
        'as the task requires.'
    )
    slide.notes_slide.notes_text_frame.text = f"{caption}\n\nParagraph 12: {figure_callout}"
    deck.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    main()
