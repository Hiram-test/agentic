"""Build the editable 150 mm bridge-pier scour framework."""
from argparse import ArgumentParser
from math import cos, hypot, pi, sin
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

PAPER = "FFFFFF"
FACE = "F1F0EE"
INK = "222222"
WARM = "C46B39"
RIM = "D59672"
ACTION = "454545"
FLOW = "454545"
AXIS = "A4ABB0"
WATER = "316784"
BED = "875C37"
MOTION = "675783"
COLS = (6, 50, 94)
WIDTH = 39
CENTERS = tuple(x + WIDTH / 2 for x in COLS)
MID = CENTERS[1]


def rgb(code):
    return RGBColor.from_string(code)


def label(shapes, x, y, w, h, words, size=9, bold=True, left=False):
    box = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    box.name = words.replace("\n", " ")
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for index, line in enumerate(words.split("\n")):
        paragraph = tf.add_paragraph() if index else tf.paragraphs[0]
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = Pt(size * 1.10)
        run = paragraph.add_run()
        run.text = line
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(INK)
    return box


def rounded(shapes, x, y, w, h, color, radius=None):
    shape = shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    shape.adjustments[0] = (min(1.5, h * 0.05) if radius is None else radius) / min(w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def path(shapes, points, *, color=None, weight=0.65, fill=None, dash=None):
    x, y = points[0]
    builder = shapes.build_freeform(round(x * 1000), round(y * 1000), scale=36)
    builder.add_line_segments(
        [(round(a * 1000), round(b * 1000)) for a, b in points[1:]],
        close=fill is not None,
    )
    shape = builder.convert_to_shape()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if color:
        shape.line.color.rgb = rgb(color)
        shape.line.width = Pt(weight)
        if dash:
            line = shape.line._get_or_add_ln()
            custom = OxmlElement("a:custDash")
            pair = OxmlElement("a:ds")
            for key, mm in zip(("d", "sp"), dash):
                pair.set(key, str(round(mm * 72 / 25.4 / weight * 100000)))
            custom.append(pair)
            line.append(custom)
    else:
        shape.line.fill.background()
    return shape


def line(shapes, a, b, color, weight):
    connector = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *(Mm(v) for v in (*a, *b)))
    connector.line.color.rgb = rgb(color)
    connector.line.width = Pt(weight)
    return connector


def arrow(shapes, name, points, weight, length, width, dash=None):
    group = shapes.add_group_shape()
    group.name = name
    (a, b), (x, y) = points[-2:]
    distance = hypot(x - a, y - b)
    dx, dy = (x - a) / distance, (y - b) / distance
    bx, by = x - length * dx, y - length * dy
    tail = [*points[:-1], (bx + 0.10 * dx, by + 0.10 * dy)]
    if len(tail) == 2 and not dash:
        line(group.shapes, *tail, FLOW, weight)
    else:
        path(group.shapes, tail, color=FLOW, weight=weight, dash=dash)
    half = width / 2
    path(group.shapes, [(x, y), (bx - half * dy, by + half * dx),
                        (bx + half * dy, by - half * dx)], fill=FLOW)


def enclosure(shapes):
    group = shapes.add_group_shape()
    group.name = "Evidence enclosure with open ports"
    left, top, right, bottom, r = 3, 20, 136, 59, 1.6

    def arc(cx, cy, start):
        return [(cx + r * cos((start + i * 15) * pi / 180),
                 cy + r * sin((start + i * 15) * pi / 180)) for i in range(7)]

    # Follow each side from the quality node to the nearest bottom port.
    paths = [
        [(44, top), *arc(left + r, top + r, 180)[::-1],
         *arc(left + r, bottom - r, 90)[::-1], (CENTERS[0] - 1, bottom)],
        [(95, top), *arc(right - r, top + r, 270),
         *arc(right - r, bottom - r, 0), (CENTERS[-1] + 1, bottom)],
    ]
    for a, b in zip(CENTERS, CENTERS[1:]):
        paths.append([(a + 1, bottom), (b - 1, bottom)])
    for points in paths:
        path(group.shapes, points, color=WARM, weight=0.55)


def node(shapes, x, y, w, h, title, *, rim=None, detail=None, prominent=False):
    group = shapes.add_group_shape()
    group.name = title.replace("\n", " ")
    local = group.shapes
    radius = min(1.5, h * 0.05)
    if rim:
        rounded(local, x, y, w, h, rim, radius)
    rounded(local, x, y, w, h - (0.7 if rim else 0), FACE, radius)
    if detail:
        label(local, x + 1, y + 0.65, w - 2, 4.6, title, 10 if prominent else 9)
        label(local, x + 1, y + 5.25, w - 2, 4.35, detail, 7.5, False)
    else:
        label(local, x + 1, y, w - 2, h, title)
    return local


def evidence_diagram(shapes, center, kind):
    group = shapes.add_group_shape()
    group.name = f"Editable {kind} schematic"
    local = group.shapes
    edge, lit, front, side = "52606A", "E6EBEC", "BFC9CC", "899BA3"
    blue, water, datum = "316784", "C9DEE6", "9AA9AE"

    def trace(vertices, *, color=None, weight=0.56, fill=None):
        return path(local, [(center - 15 + x, 39.7 + y) for x, y in vertices],
                    color=color, weight=weight, fill=fill)

    def dot(x, y, diameter, color):
        marker = local.add_shape(MSO_SHAPE.OVAL, Mm(center - 15 + x - diameter / 2),
                                 Mm(39.7 + y - diameter / 2), Mm(diameter), Mm(diameter))
        marker.fill.solid()
        marker.fill.fore_color.rgb = rgb(color)
        marker.line.fill.background()

    def curve(points, color, weight=0.65):
        # Interpolate the schematic anchors without introducing new extrema.
        vertices = [points[0]]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
            slope = (y1 - y0) / (x1 - x0)
            before = points[max(0, i - 1)]
            after = points[min(len(points) - 1, i + 2)]
            m0 = (y1 - before[1]) / (x1 - before[0])
            m1 = (after[1] - y0) / (after[0] - x0)
            dx = x1 - x0
            for step in range(1, 6):
                t = step / 5
                y = ((1 - t)**2 * ((1 + 2*t)*y0 + t*dx*m0)
                     + t**2 * ((3 - 2*t)*y1 + (t - 1)*dx*m1))
                vertices.append((x0 + t*dx, min(max(y, min(y0, y1)), max(y0, y1))))
        return trace(vertices, color=color, weight=weight)

    if kind == "hydraulic":
        # A staff intersects the water surface. The arrow lies in the flow plane.
        trace([(0.3, 7.9), (3.8, 3.5), (11.7, 3.5), (8, 7.9)],
              color=blue, weight=0.47, fill=water)
        trace([(0.3, 7.9), (8, 7.9), (8, 9.1), (0.3, 9.1)], fill="ADC8D3")
        trace([(8, 7.9), (11.7, 3.5), (11.7, 4.6), (8, 9.1)], fill="8EAEBB")
        trace([(2.5, 0.3), (4.05, 0.3), (4.05, 6.5), (2.5, 6.5)],
              color=edge, weight=0.44, fill=lit)
        trace([(2.5, 5.45), (4.05, 5.45), (4.05, 6.5), (2.5, 6.5)], fill="8DB2C3")
        for y, length in ((1.15, 1.05), (2.2, 0.7), (3.25, 1.05),
                          (4.3, 0.7), (5.35, 1.05)):
            trace([(2.58, y), (2.58 + length, y)], color=edge, weight=0.36)
        trace([(5.05, 6.75), (8.85, 5.05)], color=blue, weight=0.68)
        trace([(9.3, 4.85), (8.18, 6.0), (7.74, 5.03)], fill=blue)
        trace([(13.6, 0.7), (13.6, 9.45), (29.7, 9.45)], color=datum, weight=0.34)
        trace([(13.6, 4.75), (29.7, 4.75)], color=datum, weight=0.34)
        curve([(14.2, 3.85), (17, 3.35), (20.25, 1.62), (22.7, 1.3),
               (25.6, 2.18), (29.5, 3.35)], blue)
        curve([(14.2, 8.55), (17, 8.1), (19.6, 7.1), (22, 5.65),
               (24.35, 6.05), (26.7, 7.12), (29.5, 8.15)], blue)

    elif kind == "bed":
        # Matched sections at the same pier. The fan indicates acoustic sampling.
        for offset, depth in ((0.4, 6.85), (15.8, 7.5)):
            def section(points, **style):
                return trace([(offset + x, y) for x, y in points], **style)

            bedline = [(0, 6.0), (2.2, 6.15), (4.0, 6.05), (5.6, 6.2),
                       (7.25, 6.45), (8.8, depth), (10.15, depth - 0.12),
                       (11.9, 6.65), (13.8, 6.4)]
            section([(0, 2.72), (13.8, 2.72), *reversed(bedline)], fill="DFEBEF")
            section([*bedline, (13.8, 9.55), (0, 9.55)], fill="E5D8C5")
            section([(0, 8.0), (3.3, 8.17), (6.1, 8.12), (9.6, 8.7), (13.8, 8.2)],
                    color="B5A48E", weight=0.38)
            section([(0, 2.72), (13.8, 2.72)], color=blue, weight=0.44)
            section([(10, 3.42), (6.7, 6.37), *bedline[4:8], (12.85, 6.53)],
                    color="7199AB", fill="C4DCE5", weight=0.39)
            for x, y in ((8.8, depth), (10.15, depth - 0.12), (11.9, 6.65)):
                section([(10, 3.42), (x, y)], color="7199AB", weight=0.35)
            section(bedline, color="7E634B", weight=0.66)
            section([(2.8, 1.64), (4.52, 1.64), (4.52, 8.66), (2.8, 8.66)],
                    fill=front, color=edge, weight=0.45)
            section([(4.52, 1.64), (5.24, 1.28), (5.24, 8.3), (4.52, 8.66)],
                    fill=side, color=edge, weight=0.37)
            section([(1.2, 0.37), (6.62, 0.37), (6.62, 1.65), (1.2, 1.65)],
                    fill=lit, color=edge, weight=0.48)
            section([(9.44, 2.39), (10.56, 2.39), (10.42, 3.38), (9.58, 3.38)],
                    fill=edge)

    else:
        # Shallow oblique view of the deck, with one deck-mounted sensing point.
        for x, bottom in ((2.65, 9.35), (9.7, 8.5)):
            trace([(x, 4.72), (x + 1.5, 4.52), (x + 1.5, bottom - 0.16), (x, bottom)],
                  color=edge, weight=0.43, fill=front)
            trace([(x + 1.5, 4.52), (x + 2.36, 3.75),
                   (x + 2.36, bottom - 1), (x + 1.5, bottom - 0.16)],
                  color=edge, weight=0.4, fill=side)
        trace([(0.2, 3.75), (3.15, 1.95), (13.25, 0.55), (10.3, 2.35)],
              color=edge, weight=0.5, fill=lit)
        trace([(0.2, 3.75), (10.3, 2.35), (10.3, 4.47), (0.2, 5.85)],
              color=edge, weight=0.54, fill=front)
        trace([(10.3, 2.35), (13.25, 0.55), (13.25, 2.65), (10.3, 4.47)],
              color=edge, weight=0.5, fill=side)
        trace([(1.22, 4.85), (8.95, 3.78)], color="899BA3", weight=0.41)
        trace([(6.48, 2.03), (6.48, 0.43), (15.1, 0.43), (15.1, 5.1)],
              color=datum, weight=0.37)
        dot(6.48, 2.50, 1.34, "FFFFFF")
        dot(6.48, 2.50, 0.91, blue)
        trace([(15.1, 5.1), (29.75, 5.1)], color=datum, weight=0.34)
        curve([(15.1, 5.1), (16.15, 4.6), (17.05, 5.7), (18, 3.8),
               (19.15, 7.3), (20.55, 2.45), (21.75, 7.7), (22.8, 3.58),
               (23.85, 6.05), (24.65, 4.72), (25.6, 5.78), (26.7, 4.11),
               (27.8, 6.2), (28.75, 4.75), (29.65, 5.1)], blue, 0.72)

    # Freeform insertion does not refresh the editable group’s selection bounds.
    local._recalculate_extents()

def build(output, mockup=False):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(109)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(PAPER)
    shapes = slide.shapes

    enclosure(shapes)
    node(shapes, 44, 3, 51, 7.5, "Flood window and pier ID")
    node(shapes, 44, 14.5, 51, 11.5, "Align & flag quality", rim=WARM)

    names = ("Hydraulic loading", "Bed change", "Structural response")
    sources = ("River level and flow", "Repeat acoustic profiles", "Pier or deck motion")
    for x, center, title, source, kind in zip(COLS, CENTERS, names, sources, ("hydraulic", "bed", "motion")):
        group = shapes.add_group_shape()
        group.name = title
        local = group.shapes
        rounded(local, x, 34, WIDTH, 22, RIM)
        rounded(local, x, 34, WIDTH, 21.3, FACE, 1.1)
        label(local, x + 1, 34.75, WIDTH - 2, 4.6, title)
        label(local, x + 1, 50.65, WIDTH - 2, 4.1, source, 7.5, False)
        if not mockup:
            evidence_diagram(local, center, kind)

    node(shapes, 6, 64, 127, 11, "Joint review", rim=ACTION, prominent=True,
         detail="Agreement & sufficiency")
    actions = ("Request targeted\ninspection", "Analyst review", "Continue monitoring")
    conditions = ("Supported concern", "Missing / conflicting\nevidence", "No basis to escalate")
    for x, action, condition in zip(COLS, actions, conditions):
        node(shapes, x, 85, WIDTH, 9, action)
        arrow(shapes, f"Joint review to {action.replace(chr(10), ' ')}",
              [(x + 4.5, 75), (x + 4.5, 85)], 0.65, 1.2, 0.9)
        label(shapes, x + 7, 76, WIDTH - 8, 7.4, condition, 7.5, False, left=True)

    node(shapes, 6, 99, 39, 9, "Field findings")
    node(shapes, 94, 99, 39, 9, "Same-pier\nevidence record")
    arrow(shapes, "Flood context to observation alignment", [(MID, 10.5), (MID, 14.5)],
          0.70, 1.4, 1.0)
    fan = shapes.add_group_shape()
    fan.name = "Evidence fan-out"
    line(fan.shapes, (MID, 26), (MID, 29.4), FLOW, 0.75)
    line(fan.shapes, (CENTERS[0], 29.4), (CENTERS[-1], 29.4), FLOW, 0.75)
    for center, title in zip(CENTERS, names):
        arrow(fan.shapes, f"Aligned observations to {title}", [(center, 29.4), (center, 34)],
              0.75, 1.4, 1.0)
        arrow(shapes, f"{title} to joint review", [(center, 56), (center, 64)],
              0.75, 1.4, 1.0)
    arrow(shapes, "Inspection request to field findings", [(CENTERS[0], 94), (CENTERS[0], 99)],
          0.65, 1.2, 0.9)
    arrow(shapes, "Write field findings to the same-pier record", [(45, 103.5), (94, 103.5)],
          0.55, 1.1, 0.8, (1.2, 0.7))
    arrow(shapes, "Read same-pier evidence at the next joint review",
          [(133, 103.5), (142, 103.5), (142, 69.5), (133, 69.5)],
          0.55, 1.1, 0.8, (1.2, 0.7))
    label(shapes, 135.3, 81.5, 20, 4, "Next review", 7.5, False).rotation = 270
    # The default PowerPoint theme can add shadows to native shapes.
    for style in list(slide._element.iter(qn("p:style"))):
        style.getparent().remove(style)
    deck.save(output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--mockup", action="store_true")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("figure.pptx"))
    args = parser.parse_args()
    build(args.output, args.mockup)
