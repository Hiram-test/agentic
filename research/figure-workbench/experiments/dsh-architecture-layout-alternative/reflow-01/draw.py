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
    info = region(shapes, "Engineering information", 3, 3, 49, 14, BLUE)
    label(info, 4, 9, 47, 7, "Observations and measurements\nDrawings and project records")
    criteria = region(shapes, "Objectives and requirements", 68, 3, 77, 14, GRAY)
    label(criteria, 69, 9, 75, 7, "Specifications and codes\nAssessment criteria")


def representations(shapes):
    nodes = region(shapes, "Engineering representations", 3, 23, 49, 33, GREEN)
    records = group(nodes, "Records and graphs")
    box(records, 5, 30, 43, 7, WHITE, GREEN[1])
    path(records, [(10, 33.5), (24, 33.5)], GREEN[2], 0.55)
    for x, identifier in ((10, "D1"), (17, "B1"), (24, "P1")):
        box(records, x - 2.6, 31.5, 5.2, 4, WHITE, GREEN[1])
        label(records, x - 2.6, 31.5, 5.2, 4, identifier)
    label(records, 28, 30, 19, 7, "Records\nand graphs")

    signals = group(nodes, "Signals and features")
    box(signals, 5, 40, 20, 14, WHITE, GREEN[1])
    label(signals, 5, 40.3, 20, 6.5, "Signals\nand features")
    path(signals, [(8, 47.6), (8, 52), (22, 52)], GREEN[2], 0.45)
    path(signals, [(8, 50.4), (10, 50.4), (12, 48.5), (14, 50.8),
                   (16, 47.8), (18, 50.4), (20, 49), (22, 50)], GREEN[2])

    geometry = group(nodes, "Geometry and scenarios")
    box(geometry, 27, 40, 21, 14, WHITE, GREEN[1])
    label(geometry, 27, 40.1, 21, 6.4, "Geometry\nand scenarios")
    bridge(group(geometry, "Bridge geometry sketch"), 30, 47, GREEN[2])

    collector = group(nodes, "Representation input collector")
    path(collector, [(48, 33.5), (50, 33.5), (50, 38.5), (15, 38.5), (15, 40)])
    path(collector, [(37.5, 40), (37.5, 38.5)])
    path(collector, [(50, 33.5), (52, 33.5)])
    dot(collector, 37.5, 38.5, FLOW, 0.85)
    dot(collector, 50, 33.5, FLOW, 0.85)


def computation(shapes):
    nodes = region(shapes, "Models and computation", 68, 23, 77, 32, VIOLET)
    inputs = group(nodes, "Task-specific model inputs")
    box(inputs, 70, 30, 67, 7, WHITE, VIOLET[1])
    label(inputs, 71, 30, 65, 7, "Task-specific model inputs", 8.5)
    color = VIOLET[2]
    for x, name in ((70, "Candidate\nsynthesis"), (92.5, "Structural\nanalysis"),
                    (115, "Estimation\n& prediction")):
        node = group(nodes, name.replace("\n", " "))
        box(node, x + 0.5, 40.5, 21, 12.5, WHITE, VIOLET[1])
        label(node, x, 40.8, 22, 6.3, name)
        path(nodes, [(x + 11, 37), (x + 11, 40.5)], arrow=True)
        if x == 70:
            path(node, [(75, 51.5), (76.5, 48), (79, 48), (80.5, 51.5), (75, 51.5)], color)
            path(node, [(82, 51.5), (84.5, 47.5), (87, 51.5), (82, 51.5)], color)
        elif x == 92.5:
            for load_x in (101, 103.5, 106):
                path(node, [(load_x, 47.6), (load_x, 50)], color, 0.55, arrow=True)
            path(node, [(99.5, 50.6), (107.5, 50.6)], color)
            path(node, [(99.5, 50.6), (103.5, 52), (107.5, 50.6)], color, 0.55)
        else:
            path(node, [(121.5, 52), (130.5, 47.5)], color)
            for px, py in ((122.5, 49.8), (125.5, 51.2), (127, 47.8), (130, 50)):
                dot(node, px, py, color, 0.85)


def evaluation(shapes):
    checks = region(shapes, "Engineering checks", 48, 66, 69, 11, GOLD)
    label(checks, 49, 71.5, 67, 4.5, "Assessment result")
    decision = region(shapes, "Decision support", 3, 66, 37, 11, GOLD)
    label(decision, 4, 71.5, 35, 4.5, "Recommended action")


def connections(shapes):
    path(group(shapes, "Encode and structure evidence"), [(27.5, 17), (27.5, 23)], arrow=True)
    block_arrow(group(shapes, "Supply engineering representations"), 52, 70, 33.5)

    generated = group(shapes, "Generated inputs")
    path(generated, [(70.5, 50), (48, 50)], arrow=True)
    label(generated, 49, 42.6, 20, 6.6, "Generated\ninputs")

    direct = group(shapes, "Direct indicators")
    path(direct, [(15, 54), (15, 63), (58, 63), (58, 66)], arrow=True)
    label(direct, 16, 57.6, 22, 4.2, "Direct indicators")

    results = group(shapes, "Analysis and prediction results")
    path(results, [(103.5, 53), (103.5, 57), (126, 57), (126, 53)])
    path(results, [(103.5, 57), (103.5, 66)], arrow=True)
    dot(results, 103.5, 57, FLOW, 0.9)

    setup = group(shapes, "Model setup")
    path(setup, [(143, 17), (143, 31.5), (137, 31.5)], arrow=True)
    label(setup, 119, 17.8, 23, 4.2, "Model setup")
    path(group(shapes, "Assessment criteria"),
         [(145, 12), (148, 12), (148, 71.5), (117, 71.5)], arrow=True)

    revise = group(shapes, "Revise model")
    path(revise, [(69, 66), (69, 58), (39, 58), (39, 54)],
         RETURN, 0.7, arrow=True, dashed=True)
    label(revise, 43, 58.35, 23, 4.1, "Revise model")

    recalculate = group(shapes, "Recalculate")
    path(recalculate, [(114, 66), (114, 61.5), (140, 61.5), (140, 35.5), (137, 35.5)],
         RETURN, 0.7, arrow=True, dashed=True)
    label(recalculate, 116, 62, 23, 4.2, "Recalculate")

    decision_link = group(shapes, "Assessment informs decision")
    arrow = box(decision_link, 40, 69.85, 8, 3.3, FLOW, kind=MSO_SHAPE.LEFT_ARROW)
    arrow.adjustments[0] = 0.53
    arrow.adjustments[1] = 0.38


def legend(shapes):
    key = group(shapes, "Flow legend")
    path(key, [(39, 81.5), (45, 81.5)], arrow=True)
    block_arrow(key, 47, 53, 81.5)
    label(key, 54, 79.4, 18.5, 4.2, "Forward flow")
    path(key, [(79, 81.5), (85, 81.5)], RETURN, arrow=True, dashed=True)
    label(key, 86, 79.4, 27, 4.2, "Conditional return")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(85)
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
