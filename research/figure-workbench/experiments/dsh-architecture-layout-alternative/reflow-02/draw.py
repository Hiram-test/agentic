"""Build the editable bridge engineering architecture at publication width."""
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


def bridge(shapes, x, y, color):
    path(shapes, [(x, y + 3), (x + 15, y + 3)], color, 1)
    for offset in (3, 12):
        path(shapes, [(x + offset, y + 3), (x + offset, y + 5.6)], color)
        path(shapes, [(x + offset - 1.1, y + 5.6),
                      (x + offset + 1.1, y + 5.6)], color)
    path(shapes, [(x + 3, y + 3), (x + 5.25, y), (x + 9.75, y),
                  (x + 12, y + 3)], color)
    path(shapes, [(x + 5.25, y), (x + 7.5, y + 3), (x + 9.75, y)], color)
    for offset in (3, 5.25, 7.5, 9.75, 12):
        dot(shapes, x + offset, y + 3, color, 0.65)


def region(shapes, title, x, y, w, h, palette):
    nodes = group(shapes, title)
    box(nodes, x, y, w, h, *palette[:2])
    label(nodes, x + 1, y + 0.5, w - 2, 5.5, title, 9, True)
    return nodes


def engineering_inputs(shapes):
    info = region(shapes, "Engineering information", 3, 3, 46, 14, BLUE)
    label(info, 4, 9, 44, 7, "Observations and measurements\nDrawings and project records")
    criteria = region(shapes, "Objectives and requirements", 100, 3, 46, 14, GRAY)
    label(criteria, 101, 9, 44, 7, "Specifications and codes\nAssessment criteria")


def representations(shapes):
    nodes = region(shapes, "Engineering representations", 3, 24, 46, 43, GREEN)

    records = group(nodes, "Records and graphs")
    box(records, 8, 32, 39, 9, WHITE, GREEN[1])
    path(records, [(12, 36.5), (24, 36.5)], GREEN[2], 0.55)
    for x, identifier in ((12, "D1"), (18, "B1"), (24, "P1")):
        box(records, x - 2.45, 34.4, 4.9, 4.2, WHITE, GREEN[1])
        label(records, x - 2.45, 34.4, 4.9, 4.2, identifier)
    label(records, 28, 32, 18, 9, "Records\nand graphs")

    geometry = group(nodes, "Geometry and scenarios")
    box(geometry, 8, 43, 39, 11, WHITE, GREEN[1])
    bridge(group(geometry, "Bridge geometry sketch"), 10.5, 45.7, GREEN[2])
    label(geometry, 27, 43, 19, 10.5, "Geometry\nand scenarios")

    signals = group(nodes, "Signals and features")
    box(signals, 8, 56, 31, 9, WHITE, GREEN[1])
    label(signals, 22, 56, 16, 9, "Signals\nand features")
    path(signals, [(10, 58), (10, 63), (21, 63)], GREEN[2], 0.45)
    path(signals, [(10, 61.4), (12, 61.4), (13.5, 59), (15, 61.8),
                   (17, 58.4), (19, 61.4), (20, 60.2), (21, 60.8)], GREEN[2])

    collector = group(nodes, "Representation input collector")
    path(collector, [(49, 30.5), (5.5, 30.5), (5.5, 60.5), (8, 60.5)])
    for y in (36.5, 48.5):
        path(collector, [(8, y), (5.5, y)])
        dot(collector, 5.5, y, FLOW, 0.82)


def computation(shapes):
    nodes = region(shapes, "Models and computation", 66, 24, 80, 35, VIOLET)
    inputs = group(nodes, "Task-specific model inputs")
    box(inputs, 68, 30.5, 71, 7, WHITE, VIOLET[1])
    label(inputs, 69, 30.5, 69, 7, "Task-specific model inputs", 8.5)
    color = VIOLET[2]
    for index, (x, name) in enumerate(((68, "Candidate\nsynthesis"),
                                       (92, "Structural\nanalysis"),
                                       (116, "Estimation\n& prediction"))):
        node = group(nodes, name.replace("\n", " "))
        box(node, x, 42, 22, 15, WHITE, VIOLET[1])
        label(node, x, 42.6, 22, 6.4, name)
        cx = x + 11
        path(nodes, [(cx, 37.5), (cx, 42)], arrow=True)
        if index == 0:
            path(node, [(cx-7, 54.7), (cx-5.5, 51), (cx-3, 51),
                        (cx-1.5, 54.7), (cx-7, 54.7)], color)
            path(node, [(cx+1, 54.7), (cx+3.5, 50.5), (cx+6, 54.7),
                        (cx+1, 54.7)], color)
        elif index == 1:
            for dx in (-2.5, 0, 2.5):
                path(node, [(cx+dx, 50.3), (cx+dx, 52.8)], color, 0.55, arrow=True)
            path(node, [(cx-4, 53.4), (cx+4, 53.4)], color)
            path(node, [(cx-4, 53.4), (cx, 55), (cx+4, 53.4)], color, 0.55)
        else:
            path(node, [(cx-4.5, 55), (cx+4.5, 50.5)], color)
            for dx, py in ((-3.5, 52.8), (-0.5, 54.2), (1, 50.8), (4, 53)):
                dot(node, cx + dx, py, color, 0.85)


def evaluation(shapes):
    checks = region(shapes, "Engineering checks", 84, 71, 62, 12, GOLD)
    label(checks, 85, 77, 60, 4.7, "Assessment result")
    decision = region(shapes, "Decision support", 104, 89, 42, 11, GOLD)
    label(decision, 105, 94.5, 40, 4.5, "Recommended action")


def connections(shapes):
    path(group(shapes, "Encode and structure evidence"), [(26, 17), (26, 24)], arrow=True)
    supply = group(shapes, "Supply engineering representations")
    path(supply, [(49, 30.5), (52, 30.5), (52, 34)])
    block_arrow(supply, 52, 68, 34)

    generated = group(shapes, "Generated inputs")
    path(generated, [(68, 52), (47, 52)], arrow=True)
    label(generated, 49, 43.3, 17, 7, "Generated\ninputs")

    direct = group(shapes, "Direct indicators")
    path(direct, [(24, 65), (24, 88), (94, 88), (94, 83)], arrow=True)
    label(direct, 33, 83.1, 28, 4.2, "Direct indicators")

    results = group(shapes, "Analysis and prediction results")
    path(results, [(103, 57), (103, 63), (127, 63), (127, 57)])
    path(results, [(115, 63), (115, 71)], arrow=True)
    dot(results, 115, 63, FLOW, 0.9)

    setup = group(shapes, "Model setup")
    path(setup, [(135, 17), (135, 30.5)], arrow=True)
    label(setup, 111, 18.2, 23, 4.2, "Model setup")
    path(group(shapes, "Assessment criteria"),
         [(146, 11), (148.5, 11), (148.5, 77), (146, 77)], arrow=True)

    revise = group(shapes, "Revise model")
    path(revise, [(84, 76), (44, 76), (44, 54)],
         RETURN, 0.7, arrow=True, dashed=True)
    label(revise, 49, 71.2, 28, 4.2, "Revise model")

    recalculate = group(shapes, "Recalculate")
    path(recalculate, [(137, 71), (137, 66), (143, 66), (143, 34), (139, 34)],
         RETURN, 0.7, arrow=True, dashed=True)
    label(recalculate, 119, 64.2, 18, 4.1, "Recalculate")

    decision_link = group(shapes, "Assessment informs decision")
    arrow = box(decision_link, 123.35, 83, 3.3, 6, FLOW, kind=MSO_SHAPE.DOWN_ARROW)
    arrow.adjustments[0] = 0.53
    arrow.adjustments[1] = 0.38


def legend(shapes):
    key = group(shapes, "Flow legend")
    path(key, [(27, 96), (33, 96)], arrow=True)
    block_arrow(key, 35, 41, 96)
    label(key, 42, 93.9, 18.5, 4.2, "Forward flow")
    path(key, [(65, 96), (71, 96)], RETURN, arrow=True, dashed=True)
    label(key, 72, 93.9, 27, 4.2, "Conditional return")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(103)
    deck.core_properties.title = "A General Architecture for Bridge Engineering Intelligence"
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    shapes = slide.shapes
    engineering_inputs(shapes)
    representations(shapes)
    computation(shapes)
    evaluation(shapes)
    connections(shapes)
    legend(shapes)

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
