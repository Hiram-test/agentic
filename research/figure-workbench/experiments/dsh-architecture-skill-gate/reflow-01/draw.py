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
    info, _ = region(shapes, "Engineering information", 8, 3, 59, 14, BLUE)
    label(info, 8, 4, 59, 5, "Engineering information", 9.5, True)
    label(info, 9, 9, 57, 7, "Observations and measurements\nDrawings and project records")

    req, _ = region(shapes, "Objectives and requirements", 77, 3, 69, 14, GRAY)
    label(req, 77, 4, 69, 5, "Objectives and requirements", 9.5, True)
    label(req, 78, 9, 67, 6, "Specifications, codes and assessment criteria")

    rep, _ = region(shapes, "Engineering representations", 8, 24, 59, 43, GREEN)
    label(rep, 8, 25, 59, 5, "Engineering representations", 9.5, True)
    pale_green = (WHITE, GREEN[1], GREEN[2])
    color = GREEN[2]
    records, _ = region(rep, "Structured records and graphs", 11, 32, 53, 9, pale_green)
    path(records, [(16, 36.5), (31, 36.5)], color)
    for x, identifier in ((16, "D1"), (23.5, "B1"), (31, "P1")):
        box(records, x - 2.8, 34.3, 5.6, 4.4, WHITE, GREEN[1])
        label(records, x - 2.8, 34.3, 5.6, 4.4, identifier)
    label(records, 35, 32, 28, 9, "Records and graphs")

    geometry, _ = region(rep, "Geometry and scenarios", 11, 43, 53, 12, pale_green)
    bridge(geometry, 13.5, 45, color, mesh=True)
    label(geometry, 34, 43, 29, 12, "Geometry and\nscenarios")

    signal, _ = region(rep, "Signals and features", 11, 57, 53, 8, pale_green)
    path(signal, [(14, 58.4), (14, 63.4), (33, 63.4)], color, 0.5)
    path(signal, [(14, 61.5), (17, 61.5), (19, 60), (21, 62.3),
                  (23, 58.9), (25, 62.2), (28, 60.2), (33, 61.2)], color)
    label(signal, 34, 57, 29, 8, "Signals and features")

    compute, _ = region(shapes, "Models and computation", 82, 24, 56, 43, VIOLET)
    label(compute, 82, 25, 56, 5, "Models and computation", 9.5, True)
    pale_violet = (WHITE, VIOLET[1], VIOLET[2])
    node(compute, "Shared computation inlet", 87, 32, 46, 6, pale_violet,
         "Task-specific model inputs")
    color = VIOLET[2]
    for y, title in ((40, "Structural analysis"), (49, "Estimation and prediction"),
                     (58, "Candidate or scenario synthesis")):
        parts, _ = region(compute, title, 92, y, 40, 7, pale_violet)
        label(parts, 99, y, 32, 7, title if y != 58 else "Candidate or\nscenario synthesis", 8)
        if y == 40:
            path(parts, [(93.3, y + 5), (98, y + 5), (95.65, y + 6.1), (93.3, y + 5)], color)
            for x in (94, 95.65, 97.3):
                path(parts, [(x, y + 1.2), (x, y + 4.2)], color, 0.55, arrow=True)
        elif y == 49:
            path(parts, [(93.5, y + 5.5), (98, y + 1.5)], color)
            for x, dy in ((94, 3.9), (95, 5.1), (96.6, 2), (97.8, 2.8)):
                dot(parts, x, y + dy, color, 0.8)
        else:
            path(parts, [(93.5, y + 3), (94.5, y + 1.5), (96.5, y + 1.5),
                         (98, y + 3), (93.5, y + 3)], color)
            path(parts, [(93.5, y + 5.8), (95.7, y + 4.1), (98, y + 5.8),
                         (93.5, y + 5.8)], color)

    node(shapes, "Engineering checks", 56, 77, 48, 12, GOLD,
         "Engineering checks", "Assessment result")
    node(shapes, "Decision support", 110, 77, 32, 12, GOLD,
         "Decision support", "Recommended action")

    path(group(shapes, "Encode engineering information"), [(37.5, 17), (37.5, 24)], arrow=True)
    block_arrow(group(shapes, "Representations supply model inputs"), 67, 87, 35)
    setup = group(shapes, "Requirements guide model setup")
    # Enter the inlet at its right edge below the computation heading.
    path(setup, [(109, 17), (109, 21), (140, 21), (140, 33), (133, 33)], arrow=True)
    label(setup, 110, 16.9, 26, 4, "Model setup")
    inlet = group(shapes, "Select computation as required")
    path(inlet, [(89, 38), (89, 61.5)])
    for y in (43.5, 52.5, 61.5):
        path(inlet, [(89, y), (92, y)], arrow=True)
    for y in (43.5, 52.5):
        dot(inlet, 89, y, FLOW, 0.8)

    generated = group(shapes, "Generated inputs")
    path(generated, [(101, 65), (101, 70), (72, 70), (72, 47), (64, 47)], arrow=True)
    label(generated, 73, 67, 27, 3, "Generated inputs")

    results = group(shapes, "Calculated and predicted results to checks")
    path(results, [(132, 43.5), (135, 43.5), (135, 72), (98, 72), (98, 77)], arrow=True)
    path(results, [(132, 52.5), (135, 52.5)])
    dot(results, 135, 52.5, FLOW, 0.95)

    direct = group(shapes, "Direct indicators to checks")
    path(direct, [(19, 65), (19, 82), (56, 82)], arrow=True)
    label(direct, 21, 77, 30, 4, "Direct indicators")

    repeat = group(shapes, "Conditional repeat or select another calculation")
    path(repeat, [(101, 89), (101, 93.5), (143, 93.5), (143, 37), (133, 37)],
         RETURN, arrow=True, dashed=True)
    label(repeat, 106, 89.5, 34, 3.8, "Repeat calculation")

    criteria = group(shapes, "Requirements supply assessment criteria")
    path(criteria, [(145, 17), (145, 74)])
    # A continuous solid overpass crosses the dashed return without a junction.
    jump = [(145, 74), (144.3, 73.1), (143, 72.7), (141.7, 73.1), (141, 74)]
    path(criteria, jump, WHITE, 2.3)
    path(criteria, jump)
    path(criteria, [(141, 74), (102, 74), (102, 77)], arrow=True)

    revised = group(shapes, "Conditional model revision")
    path(revised, [(61, 89), (61, 93.5), (4, 93.5), (4, 51), (11, 51)],
         RETURN, arrow=True, dashed=True)
    label(revised, 13, 89.5, 24, 3.8, "Revise model")

    block_arrow(group(shapes, "Checks inform decision support"), 104, 110, 83)
    legend = group(shapes, "Connector key")
    path(legend, [(65, 93.5), (71, 93.5)], RETURN, arrow=True, dashed=True)
    label(legend, 72, 91.5, 27, 4, "Conditional return")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(97)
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
