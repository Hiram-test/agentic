"""Build the editable bridge-response figure on a 150 mm publication canvas."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
EDGE = "65738E"
YELLOW = "FBF7E4"
LAVENDER = "F4F1F8"
PINK = "F8EBEB"
WINDOW = "DEEDF2"
FEATURE = "F8F8FC"
SCREEN = "DCE2EF"
COMPARE = "C9D1E8"
GROUP = "ECECF5"
WIDTH, HEIGHT = 150, 51
LANES = (12.5, 38.5)


def color(value):
    return RGBColor.from_string(value)


def shape(shapes, name, x, y, w, h, fill=None, stroke=None, radius=0):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    item = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    item.name = name
    item._element.remove(item._element.find("{*}style"))
    if radius:
        item.adjustments[0] = radius / min(w, h)
    if fill:
        item.fill.solid()
        item.fill.fore_color.rgb = color(fill)
    else:
        item.fill.background()
    if stroke:
        item.line.color.rgb = color(EDGE)
        item.line.width = Pt(stroke)
    else:
        item.line.fill.background()
    return item


def text(item, value, size, bold=False, italic=False, left=False):
    frame = item.text_frame
    frame.clear()
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = Mm(0)
    frame.margin_top = frame.margin_bottom = Mm(0)
    for index, value_line in enumerate(value.split("\n")):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.line_spacing = Pt(1.05 * size)
        paragraph.space_after = Pt(0)
        paragraph.space_before = Pt(0)
        run = paragraph.add_run()
        run.text = value_line
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color(INK)


def label(shapes, value, x, y, w, h, size=8.0, bold=False, left=False):
    item = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    item.name = value.replace("\n", " ")
    text(item, value, size, bold=bold, left=left)


def group(shapes, name):
    item = shapes.add_group_shape()
    item.name = name
    return item.shapes


def port(shapes, x, y, entry):
    # Left and right connection sites sit on the exact lane axis.
    if entry:
        # The arrowhead belongs to the receiving group, so its size is stable
        # across renderers and it travels with the attached connector.
        head = shapes.build_freeform(Mm(x - 0.8), Mm(y - 0.325))
        head.add_line_segments([(Mm(x), Mm(y)), (Mm(x - 0.8), Mm(y + 0.325))])
        tip = head.convert_to_shape()
        tip.name = "Flow arrowhead"
        tip._element.remove(tip._element.find("{*}style"))
        tip.fill.solid()
        tip.fill.fore_color.rgb = color(INK)
        tip.line.fill.background()
    item = shape(shapes, "Inlet" if entry else "Outlet",
                 x - 0.74 if entry else x - 0.2, y - 0.1, 0.2, 0.2)
    return item, 1 if entry else 3


def line(shapes, name, x1, y1, x2, y2, width, ink):
    item = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1), Mm(x2), Mm(y2))
    item.name = name
    item._element.remove(item._element.find("{*}style"))
    item.line.width = Pt(width)
    item.line.color.rgb = color(ink)
    return item


def flow(shapes, name, x1, x2, y, outlet, inlet):
    item = line(shapes, name, x1, y, x2 - 0.74, y, 0.55, INK)
    for tag, (anchor, site) in (("stCxn", outlet), ("endCxn", inlet)):
        node = OxmlElement("a:" + tag)
        node.set("id", str(anchor.shape_id))
        node.set("idx", str(site))
        item._element.nvCxnSpPr.cNvCxnSpPr.append(node)


def identifiers(shapes, centers, y, kind):
    if kind == "groups":
        a, b, c = centers
        shape(shapes, "Wind-condition group A and B", a - 3.25, y - 2.35,
              b - a + 6.50, 4.7, GROUP, 0.40, 0.8)
        shape(shapes, "Wind-condition group C", c - 3.25, y - 2.35,
              6.50, 4.7, GROUP, 0.40, 0.8)
    for letter, x in zip("ABC", centers):
        if kind == "features":
            item = shape(shapes, f"Response feature {letter}", x - 2.8,
                         y - 1.65, 5.6, 3.3, FEATURE, 0.45, 1.65)
        elif kind == "groups":
            item = shape(shapes, f"Group member {letter}", x - 2.15,
                         y - 1.65, 4.3, 3.3, WINDOW, 0.40)
        else:
            item = shape(shapes, f"Observation window {letter}", x - 2.2,
                         y - 1.65, 4.4, 3.3, WINDOW, 0.40)
        text(item, letter, 7.6, italic=True)


def build():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(WIDTH), Mm(HEIGHT)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    canvas = slide.shapes

    shape(canvas, "Observation and representation region", 2.5, 3, 78.75, 45, YELLOW)
    shape(canvas, "Comparison region", 81.85, 3, 35.35, 45, LAVENDER)
    shape(canvas, "Identification region", 117.8, 3, 29.7, 45, PINK)

    observations = group(canvas, "Synchronized observations")
    label(observations, "Synchronized observations", 5, 3.7, 51, 4, 9.6, True, left=True)
    shape(observations, "Shared input boundary", 4, 8.1, 24.5, 39.4,
          stroke=0.40, radius=1)
    observed = []
    for name, y in zip(("Wind speed and direction", "Deck acceleration"), LANES):
        row = group(observations, name)
        label(row, name, 5.5, y + 3.0, 22.0, 4.0, left=True)
        identifiers(row, (17.5, 21.9, 26.3), y, "raw")
        observed.append(port(row, 28.5, y, False))
    label(observations, "Shared observation\nwindows", 4, 21.6, 24.5, 7)

    screening = group(canvas, "Window screening")
    shape(screening, "Screening operator", 31.5, 8.1, 20.5, 39.4, SCREEN, 0.50, 1)
    label(screening, "Screen windows", 31.5, 18.1, 20.5, 4.2, 8.6, True)
    label(screening, "Missing or\nmisaligned\nmeasurements", 32, 23.5, 19.5, 10.4)
    screen_ports = [(port(screening, 31.5, y, True), port(screening, 52, y, False))
                    for y in LANES]

    representations = group(canvas, "Parallel representations")
    label(representations, "Representations", 55, 3.7, 25, 4, 9.6, True)
    represented = []
    for name, kind, y in zip(("Wind-condition groups", "Spectral and cross-\nsensor features"),
                             ("groups", "features"), LANES):
        row = group(representations, name.replace("\n", ""))
        shape(row, "Representation field", 55, y - 3.8, 25, 13.3, "FFFDF5", radius=1)
        identifiers(row, (60.0, 66.0, 75.0), y, kind)
        label(row, name, 55.2, y + 3.0, 24.6, 6.0)
        represented.append((port(row, 55, y, True), port(row, 80, y, False)))

    comparison = group(canvas, "Cross-condition comparison")
    label(comparison, "Evidence comparison", 83, 3.7, 33, 4, 9.6, True)
    shape(comparison, "Comparison operator", 83, 8.1, 33, 39.4, COMPARE, 0.50, 1)
    label(comparison, "Compare across\nwind-condition groups", 83.5, 8.7, 32, 6.9, 8.6, True)
    evidence = group(comparison, "Matched window evidence")
    shape(evidence, "Evidence field", 84.5, 16.5, 30, 28.5, FEATURE, radius=0.8)
    label(evidence, "Group membership", 84.5, 17.0, 30, 3.6)
    centers = (91.5, 97.9, 107.5)
    for letter, x in zip("ABC", centers):
        line(evidence, f"Same window {letter}", x, 25.85, x, 33.35, 0.45, EDGE)
    identifiers(evidence, centers, 23.5, "groups")
    identifiers(evidence, centers, 35.0, "features")
    label(evidence, "Response features", 84.5, 37.5, 30, 3.6)
    compare_ports = [(port(comparison, 83, y, True), port(comparison, 116, y, False))
                     for y in LANES]

    outputs = group(canvas, "Identification outputs")
    label(outputs, "Identification", 119, 3.7, 28.5, 4, 9.6, True)
    pattern = group(outputs, "Interpretable response pattern")
    shape(pattern, "Response field", 119, 8.1, 27.3, 20.9, "FDF5F5", radius=1)
    label(pattern, "Interpretable\nresponse pattern", 119.4, 8.4, 26.5, 6.4, 8.6, True)
    label(pattern, "Dominant response\nfrequencies", 119.4, 15.5, 26.5, 6.0)
    label(pattern, "Spatial response\npatterns", 119.4, 22.5, 26.5, 5.4)
    review = group(outputs, "Review flag")
    shape(review, "Review field", 119, 32.0, 27.3, 13.0, "FDF5F5", radius=1)
    label(review, "Review flag", 119.4, 33.0, 26.5, 4.3, 8.6, True)
    label(review, "Insufficient evidence", 119.4, 38.5, 26.5, 4.1)
    destinations = [port(row, 119, y, True) for row, y in zip((pattern, review), LANES)]

    for index, (lane, y) in enumerate(zip(("Wind", "Deck"), LANES)):
        screen_in, screen_out = screen_ports[index]
        representation_in, representation_out = represented[index]
        compare_in, compare_out = compare_ports[index]
        flow(canvas, f"{lane} observations to screening", 28.5, 31.5, y, observed[index], screen_in)
        flow(canvas, f"Screened {lane.lower()} to representation", 52, 55, y,
             screen_out, representation_in)
        flow(canvas, f"{lane} representation to comparison", 80, 83, y,
             representation_out, compare_in)
        flow(canvas, ("Comparison to response", "Comparison to review")[index], 116, 119, y,
             compare_out, destinations[index])

    deck.save(Path(__file__).with_name("figure.pptx"))


if __name__ == "__main__":
    build()
