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
    node(shapes, "Engineering information", 5, 3, 47, 15, BLUE,
         "Engineering information",
         "Observations and measurements\nDrawings and project records")
    node(shapes, "Objectives and requirements", 96, 3, 52, 15, GRAY,
         "Objectives and requirements",
         "Specifications and codes\nAssessment criteria")

    rep, _ = region(shapes, "Engineering representations", 5, 24, 47, 40, GREEN)
    label(rep, 5, 25, 47, 5, "Engineering representations", 9.5, True)
    pale_green = (WHITE, GREEN[1], GREEN[2])
    color = GREEN[2]

    records, _ = region(rep, "Structured records and graphs", 7, 32, 37, 8, pale_green)
    path(records, [(10.5, 36), (21.5, 36)], color)
    for x, identifier in ((10.5, "D1"), (16, "B1"), (21.5, "P1")):
        box(records, x - 2.35, 33.8, 4.7, 4.4, WHITE, GREEN[1])
        label(records, x - 2.35, 33.8, 4.7, 4.4, identifier)
    label(records, 24.5, 32, 19, 8, "Records\nand graphs")

    geometry, _ = region(rep, "Geometry and scenarios", 7, 53.5, 37, 10, pale_green)
    bridge(geometry, 8, 54.3, color, mesh=True)
    label(geometry, 28, 53.5, 15, 10, "Geometry\n& scenarios")

    signal, _ = region(rep, "Signals and features", 7, 42, 37, 10, pale_green)
    path(signal, [(9, 44.5), (9, 49.5), (26.5, 49.5)], color, 0.5)
    path(signal, [(9, 47.5), (12, 47.5), (14, 46), (16, 48.5), (18, 44.8),
                  (20, 48.1), (23, 46.2), (26.5, 47.3)], color)
    label(signal, 27, 42, 16, 10, "Signals\nand features")

    bundle = group(rep, "Shared representation outlet")
    for y in (36, 47, 58):
        path(bundle, [(44, y), (49, y)])
    path(bundle, [(49, 36), (49, 58)])
    path(bundle, [(49, 39), (52, 39)])
    for y in (39, 47):
        dot(bundle, 49, y, FLOW, 0.9)

    compute, _ = region(shapes, "Models and computation", 69, 24, 75, 42, VIOLET)
    label(compute, 69, 25, 75, 5, "Models and computation", 9.5, True)
    pale_violet = (WHITE, VIOLET[1], VIOLET[2])
    node(compute, "Shared computation inlet", 71, 33, 64, 8, pale_violet,
         "Task-specific model inputs")
    color = VIOLET[2]
    for x, name, lines in (
        (82.5, "Candidate and scenario generation", "Candidate\nsynthesis"),
        (106.5, "Structural analysis", "Structural\nanalysis"),
        (130.5, "Estimation and prediction", "Estimation\n& prediction"),
    ):
        parts, _ = region(compute, name, x - 11.5, 47, 23, 16, pale_violet)
        label(parts, x - 11.5, 47.7, 23, 7.7, lines)
        if x == 106.5:
            path(parts, [(x - 4, 60.7), (x + 4, 60.7), (x, 62), (x - 4, 60.7)], color)
            for offset in (-2.5, 0, 2.5):
                path(parts, [(x + offset, 56), (x + offset, 60.1)], color, 0.55, arrow=True)
        elif x == 130.5:
            path(parts, [(x - 4, 61.8), (x + 4, 56)], color)
            for dx, y in ((-3.2, 59.4), (-1.4, 61.4), (1, 56.3), (3.6, 59.2)):
                dot(parts, x + dx, y, color, 0.8)
        else:
            path(parts, [(x - 6, 61), (x - 4.8, 57), (x - 2.4, 57),
                         (x - 1.2, 61), (x - 6, 61)], color)
            path(parts, [(x + 1.2, 61), (x + 3.6, 56.2), (x + 6, 61),
                         (x + 1.2, 61)], color)

    node(shapes, "Engineering checks", 95, 75, 49, 13, GOLD,
         "Engineering checks", "Assessment result")
    node(shapes, "Decision support", 53, 75, 34, 13, GOLD,
         "Decision support", "Recommended action")

    path(group(shapes, "Encode engineering information"), [(28.5, 18), (28.5, 24)], arrow=True)
    block_arrow(group(shapes, "Representations supply model inputs"), 52, 71, 39)

    setup = group(shapes, "Requirements guide model setup")
    path(setup, [(139, 18), (139, 34.5), (135, 34.5)], arrow=True)
    label(setup, 112, 18.5, 25, 5, "Model setup")
    path(group(shapes, "Requirements supply assessment criteria"),
         [(147.5, 18), (147.5, 81.5), (144, 81.5)], arrow=True)

    inlet = group(shapes, "Select computation as required")
    for x in (82.5, 106.5, 130.5):
        path(inlet, [(x, 41), (x, 47)], arrow=True)

    generated = group(shapes, "Generated inputs")
    path(generated, [(71, 60), (44, 60)], arrow=True)
    label(generated, 50, 50, 19, 8, "Generated\ninputs")

    results = group(shapes, "Calculated and predicted results to checks")
    path(results, [(106.5, 63), (106.5, 75)], arrow=True)
    path(results, [(130.5, 63), (130.5, 68), (106.5, 68)])
    dot(results, 106.5, 68, FLOW, 0.9)

    direct = group(shapes, "Direct indicators to checks")
    path(direct, [(7, 47), (2.5, 47), (2.5, 71), (91, 71), (91, 77.5), (95, 77.5)], arrow=True)
    label(direct, 7, 66, 27, 4.5, "Direct indicators")

    repeat = group(shapes, "Conditional repeat or select another calculation")
    path(repeat, [(141.5, 75), (141.5, 68.5), (145.8, 68.5),
                  (145.8, 39.5), (135, 39.5)], RETURN, arrow=True, dashed=True)
    label(repeat, 112, 70, 28, 4.5, "Repeat calculation")

    revised = group(shapes, "Conditional model revision")
    path(revised, [(95, 76), (93, 76), (93, 67.2), (41, 67.2), (41, 63.5)],
         RETURN, arrow=True, dashed=True)
    label(revised, 53.5, 60.4, 15.5, 7, "Revise\nmodel")

    advance = group(shapes, "Checks inform decision support")
    arrow = box(advance, 87, 79.85, 8, 3.3, FLOW, kind=MSO_SHAPE.LEFT_ARROW)
    arrow.adjustments[0] = 0.53
    arrow.adjustments[1] = 0.38

    legend = group(shapes, "Connector key")
    path(legend, [(8, 77.5), (15, 77.5)], arrow=True)
    label(legend, 16, 75.25, 24, 4.5, "Forward flow")
    path(legend, [(8, 83), (15, 83)], RETURN, arrow=True, dashed=True)
    label(legend, 16, 80.75, 24, 4.5, "Conditional return")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(91)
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
