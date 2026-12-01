"""Build the editable Figure 1 slide with python-pptx (150 × 78 mm).

Visual references: Segment Anything (ICCV 2023), Fig. 1, for concrete
technical objects; Latent Diffusion Models (CVPR 2022), Fig. 3, for
bounded processing regions and an external conditioning input.
"""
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


def panel(shapes, name, heading, x, w, palette):
    region = group(shapes, name)
    box(region, x, 28, w, 38, palette[0], palette[1])
    label(region, x, 29, w, 8, heading, 9, True)
    return region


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


def information(shapes):
    region = panel(shapes, "Engineering information", "Engineering\ninformation", 3, 26, BLUE)
    observed = group(region, "Observations and measurements")
    bridge(observed, 6, 37.5, BLUE[2])
    label(observed, 4, 46, 24, 6.8, "Observations and\nmeasurements")

    records = group(region, "Drawings and project records")
    color = BLUE[2]
    box(records, 6.8, 54, 10, 4.8, WHITE, BLUE[1])
    path(records, [(8, 57.5), (10, 55.5), (13, 55.5), (15.6, 57.5)], color, 0.5)
    box(records, 18.5, 54, 6.8, 4.8, WHITE, BLUE[1])
    for y in (55.6, 57.2):
        path(records, [(19.3, y), (24.4, y)], color, 0.45)
    path(records, [(21.5, 54), (21.5, 58.8)], color, 0.45)
    label(records, 4, 59, 24, 6.5, "Drawings and\nproject records")


def representations(shapes):
    region = panel(shapes, "Engineering representations", "Engineering\nrepresentations", 35, 32, GREEN)
    color = GREEN[2]

    signal = group(region, "Signals and features")
    path(signal, [(41, 38), (41, 43), (61, 43)], color, 0.45)
    trace = [(41, 41), (44, 41), (45.5, 40), (47, 41.5), (49, 39),
             (50, 42), (53, 38.7), (55, 41.4), (57, 40.6), (61, 41)]
    path(signal, trace, color, 0.7)
    label(signal, 36, 43, 30, 4.2, "Signals and features")

    geometry = group(region, "Geometry and component models")
    bridge(geometry, 41, 47.3, color, mesh=True)
    label(geometry, 36, 55, 30, 3.8, "Component geometry")

    graph = group(region, "Structured records and knowledge graphs")
    path(graph, [(43, 60.5), (59, 60.5)], color, 0.55)
    for x, identifier in ((43, "D1"), (51, "B1"), (59, "P1")):
        box(graph, x - 2.8, 58.8, 5.6, 3.5, WHITE, GREEN[1])
        label(graph, x - 2.8, 58.8, 5.6, 3.5, identifier, 7.5)
    label(graph, 35.7, 62.4, 30.6, 3.4, "Records and graphs")


def computation(shapes):
    region = panel(shapes, "Models and computation", "Models and\ncomputation", 73, 35, VIOLET)
    color = VIOLET[2]
    rows = (
        (37.8, "Structural analysis\nand simulation"),
        (47.3, "Estimation and\nprediction"),
        (56.8, "Candidate or\nscenario synthesis"),
    )
    for y, name in rows:
        node = group(region, name.replace("\n", " "))
        box(node, 76.5, y, 30, 7.8, WHITE, VIOLET[1])
        label(node, 82.2, y, 24, 7.8, name)
        if y == 37.8:
            for x in (77.9, 79.5, 81.1):
                path(node, [(x, y + 1.5), (x, y + 4.1)], color, 0.55, arrow=True)
            path(node, [(77.7, y + 4.9), (81.4, y + 4.9)], color, 0.85)
            path(node, [(77.7, y + 4.9), (79.55, y + 6.1), (81.4, y + 4.9)],
                 color, 0.55)
        elif y == 47.3:
            path(node, [(77.7, y + 6), (79.3, y + 4.5), (81.3, y + 2)], color)
            for x, dy in ((78, 4.6), (79, 5.3), (80.1, 3.1), (81.1, 3.3)):
                dot(node, x, y + dy, color, 0.85)
        else:
            path(node, [(77.5, y + 3.7), (78.4, y + 2.2), (80.5, y + 2.2),
                        (81.5, y + 3.7), (77.5, y + 3.7)], color)
            path(node, [(77.5, y + 6.3), (79.5, y + 4.7),
                        (81.5, y + 6.3), (77.5, y + 6.3)], color)


def decisions(shapes):
    region = panel(shapes, "Evaluation and decisions", "Evaluation\nand decisions", 115, 32, GOLD)
    for y, title, result in (
        (38, "Engineering checks", "Assessment result"),
        (54, "Decision support", "Recommended action"),
    ):
        node = group(region, title)
        box(node, 116.5, y, 29.5, 10, WHITE, GOLD[1])
        label(node, 116.5, y + 0.8, 29.5, 4.7, title, 8, True)
        label(node, 116.5, y + 5.2, 29.5, 4.1, result)


def requirements(shapes):
    requirement_group = shapes.add_group_shape()
    requirement_group.name = "Objectives and requirements"
    region = requirement_group.shapes
    box(region, 73, 7, 74, 12, GRAY[0], GRAY[1])
    label(region, 73, 8.1, 74, 4.5, "Objectives and requirements", 9, True)
    label(region, 74, 12.3, 17, 6.5, "Engineering\nobjectives")
    label(region, 91, 12.3, 20, 6.5, "Technical\nspecifications")
    label(region, 111, 12.3, 17, 6.5, "Code\nprovisions")
    label(region, 128, 12.3, 18, 6.5, "Assessment\ncriteria")
    return requirement_group


def connections(shapes):
    for name, start, end in (
        ("Encode and structure evidence", 29, 35),
        ("Model inputs and engineering context", 67, 74.1),
    ):
        block_arrow(group(shapes, name), start, end, 49)

    results = group(shapes, "Calculated or predicted quantities")
    path(results, [(106.5, 41.7), (111, 41.7), (111, 51.2), (106.5, 51.2)])
    block_arrow(results, 111, 116.5, 45.6)
    dot(results, 111, 45.6, FLOW, 1.15)

    setup = group(shapes, "Model setup and load combinations")
    path(setup, [(75, 21), (75, 39.4), (76.5, 39.4)], arrow=True)
    label(setup, 76, 21.05, 18, 3.6, "Model setup")

    inlet = group(shapes, "Task-specific model inputs")
    path(inlet, [(74.1, 42.6), (74.1, 60.7)])
    for y in (42.6, 51.2, 60.7):
        path(inlet, [(74.1, y), (76.5, y)], arrow=True)

    direct = group(shapes, "Direct indicators")
    path(direct, [(61, 41), (65.6, 41), (65.6, 26), (73.2, 26)])
    # A white underlay keeps the overpass distinct from the vertical setup line.
    overpass = [(73.2, 26), (73.75, 25.05), (75, 24.6), (76.25, 25.05), (76.8, 26)]
    path(direct, overpass, WHITE, 2.0)
    path(direct, overpass)
    path(direct, [(76.8, 26), (113.2, 26), (113.2, 40.3), (116.5, 40.3)],
         arrow=True)
    label(direct, 43, 21.6, 22, 4.2, "Direct indicators")

    criteria = group(shapes, "Assessment criteria input")
    path(criteria, [(146, 21), (146, 36.3), (143, 36.3), (143, 38)], arrow=True)
    label(criteria, 117, 22, 28, 4.2, "Assessment criteria")
    path(group(shapes, "Checks inform decisions"), [(131.25, 48), (131.25, 54)],
         arrow=True)

    candidate = group(shapes, "Generated inputs for analysis")
    path(candidate, [(82, 64.6), (82, 69.5), (66.1, 69.5), (66.1, 51.3),
                     (61, 51.3)], arrow=True)
    label(candidate, 43, 65.8, 23, 4, "Generated inputs")

    feedback = group(shapes, "Conditional feedback from engineering checks")
    path(feedback, [(116.5, 47.3), (114.2, 47.3), (114.2, 74), (33, 74),
                    (33, 51.3), (41, 51.3)], RETURN, 0.7, arrow=True, dashed=True)
    # The repeat path crosses the prediction output without a junction.
    path(feedback, [(109, 74), (109, 52.3)], RETURN, 0.7, dashed=True)
    path(feedback, [(109, 50.1), (109, 44.3), (106.5, 44.3)],
         RETURN, 0.7, arrow=True, dashed=True)
    dot(feedback, 109, 74, RETURN, 1.15)
    label(feedback, 37, 69.7, 24, 4.2, "Revise model")
    label(feedback, 82, 69.7, 27, 4.2, "Repeat calculation")


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(78)
    deck.core_properties.title = "A General Architecture for Bridge Engineering Intelligence"
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)

    shapes = slide.shapes
    information(shapes)
    representations(shapes)
    computation(shapes)
    decisions(shapes)
    requirement_group = requirements(shapes)
    requirement_group.top += Mm(2)
    connections(shapes)

    key = group(shapes, "Flow legend")
    block_arrow(key, 37, 43, 78.6)
    path(key, [(45, 78.6), (51, 78.6)], arrow=True)
    label(key, 52, 76.5, 20, 4.2, "Forward flow")
    path(key, [(78, 78.6), (86, 78.6)], RETURN, arrow=True, dashed=True)
    label(key, 87, 76.5, 30, 4.2, "Conditional feedback")

    for item in shapes:
        item.top -= Mm(4)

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
