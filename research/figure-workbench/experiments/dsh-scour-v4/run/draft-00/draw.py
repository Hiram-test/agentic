"""Build the editable 150 mm bridge-pier scour framework with python-pptx."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


WIDTH, HEIGHT = 150, 113
INK = "222222"
FLOW = "4B5359"
WARM = "C26E3D"
RETURN = "526B80"
EDGE = "B4B8BC"
NEUTRAL = "F2F2F2"
WHITE = "FFFFFF"
CENTERS = (26, 72, 118)
CARD_WIDTH = 42


def rgb(hex_color):
    return RGBColor.from_string(hex_color)


def fill(shape, color):
    if color is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(color)


def stroke(shape, color, width, dashed=False, arrow=False):
    if color is None:
        shape.line.fill.background()
        return
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    if dashed:
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:
        tip = OxmlElement("a:tailEnd")
        tip.set("type", "triangle")
        tip.set("w", "med")
        tip.set("len", "med")
        shape.line._get_or_add_ln().append(tip)


def clear_theme_effects(shape):
    style = shape._element.find(qn("p:style"))
    if style is not None:
        style.find(qn("a:effectRef")).set("idx", "0")


def box(shapes, x, y, w, h, color, border=None, width=0.55, radius=1.5):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    # Explicitly suppress theme effects so the colored foot stays flat.
    clear_theme_effects(shape)
    if radius:
        shape.adjustments[0] = radius / min(w, h)
    fill(shape, color)
    stroke(shape, border, width)
    return shape


def label(shapes, value, x, y, w, h, size=8, bold=False, align=PP_ALIGN.CENTER):
    shape = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = shape.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = False
    for index, line in enumerate(value.split("\n")):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = p.space_before = Pt(0)
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(INK)
    return shape


def path(shapes, points, color=FLOW, width=0.85, dashed=False, arrow=False):
    if len(points) == 2:
        (x1, y1), (x2, y2) = points
        shape = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1),
                                     Mm(x2), Mm(y2))
    else:
        start, *rest = points
        builder = shapes.build_freeform(Mm(start[0]), Mm(start[1]))
        builder.add_line_segments([(Mm(x), Mm(y)) for x, y in rest], close=False)
        shape = builder.convert_to_shape()
        fill(shape, None)
    clear_theme_effects(shape)
    stroke(shape, color, width, dashed, arrow)
    return shape


def group(shapes, name):
    module = shapes.add_group_shape()
    module.name = name
    return module.shapes


def panel(shapes, name, x, y, w, h, color=NEUTRAL, rim=EDGE, accent=None):
    items = group(shapes, name)
    if accent:
        box(items, x, y + 0.75, w, h - 0.75, accent)
    box(items, x, y, w, h - (0.75 if accent else 0), color, rim)
    return items


def node(shapes, name, x, y, w, h, detail=None, accent=None, color=NEUTRAL,
         size=9):
    items = panel(shapes, name, x, y, w, h, color, accent=accent)
    if detail:
        label(items, name, x + 2, y + 0.6, w - 4, 4.7, size, True)
        label(items, detail, x + 2, y + 5.25, w - 4, h - 5.9)
    else:
        label(items, name, x + 2, y, w - 4, h - 0.55, size, True)


def make_figure(layout_only=False):
    prs = Presentation()
    prs.slide_width = Mm(WIDTH)
    prs.slide_height = Mm(HEIGHT)
    prs.core_properties.title = "Multi-evidence screening and inspection decisions for bridge-pier scour during floods"
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    shapes = slide.shapes

    box(shapes, 2.3, 33, 139.4, 31, None, WARM, 0.65, 2)
    node(shapes, "Flood event window + pier ID", 34, 3, 76, 8, accent=WARM)
    node(shapes, "Align observations and flag records", 34, 15, 76, 11.5,
         "Missing, delayed or incompatible", accent=WARM)
    path(shapes, [(72, 11), (72, 15)], arrow=True)
    path(shapes, [(72, 26.5), (72, 30)], WARM)
    path(shapes, [(26, 30), (118, 30)], WARM)

    for center in CENTERS:
        path(shapes, [(center, 30), (center, 36)], WARM, arrow=True)
        path(shapes, [(center, 61), (center, 68)], arrow=True)

    evidence(shapes, layout_only)
    node(shapes, "Joint review", 5, 68, 134, 10.5,
         "Agreement in timing, location and direction   /   Evidence sufficiency",
         accent="6A8497", color="EDF2F5")

    outcomes = (
        ("Supported concern", "Targeted inspection\nrequest"),
        ("Missing or conflicting\nevidence", "Analyst review"),
        ("No support for\nescalation", "Continue monitoring"),
    )
    for center, (condition, action) in zip(CENTERS, outcomes):
        # The left-hand port leaves an uninterrupted arrow beside its condition.
        port = center - 16
        path(shapes, [(port, 78.5), (port, 88)], arrow=True)
        label(shapes, condition, port + 2.2, 79.2, 33, 7.3, 8,
              align=PP_ALIGN.LEFT)
        node(shapes, action, center - 21, 88, CARD_WIDTH, 9.1, size=8.7)

    path(shapes, [(26, 97.1), (26, 101.7)], arrow=True)
    node(shapes, "Field inspection findings", 5, 101.7, 42, 8.2, size=8.3)
    node(shapes, "Same-pier evidence record", 97, 101.7, 42, 8.2,
         color="EDF2F5", size=8.3)
    path(shapes, [(47, 105.8), (97, 105.8)], RETURN, dashed=True, arrow=True)
    path(shapes, [(139, 105.8), (146, 105.8), (146, 73.25), (139, 73.25)],
         RETURN, dashed=True, arrow=True)
    label(shapes, "Next review", 124.8, 64.5, 21, 3.2, 7.5)
    label(shapes, "Sketches and signals are schematic", 47, 108.4, 50, 3.5, 7)
    return prs


def evidence(shapes, layout_only):
    specs = (
        ("Hydraulic loading", "River level and flow", "EAF2F7", "5684A8"),
        ("Bed change", "Repeated acoustic profiles", "F5EFE6", "9B744E"),
        ("Structural response", "Pier or deck motion", "F0EDF6", "776794"),
    )
    sketches = (hydraulic, bed_section, motion)
    for center, sketch, (title, source, color, accent) in zip(CENTERS, sketches, specs):
        x = center - 21
        items = panel(shapes, title, x, 36, CARD_WIDTH, 25, color, accent=accent)
        label(items, title, x + 1, 37, 40, 4.5, 8.7, True)
        label(items, source, x + 1, 56.1, 40, 3.7, 8)
        if layout_only:
            box(items, x + 5, 43, 32, 11.6, None, EDGE, radius=0)
        else:
            sketch(items, x + 5, 43)


def local_path(shapes, x, y, points, color, width=0.8, dashed=False):
    path(shapes, [(x + dx, y + dy) for dx, dy in points], color, width,
         dashed=dashed)


def hydraulic(shapes, x, y):
    local_path(shapes, x, y, [(0, 0), (0, 11.6), (32, 11.6)], EDGE, 0.6)
    local_path(shapes, x, y, [
        (0, 9.1), (3, 8.9), (6, 7.9), (9, 6.0), (12, 3.6), (15, 1.7),
        (17, 1.1), (19, 1.4), (22, 3.0), (25, 5.3), (29, 7.0), (32, 7.7),
    ], "336281", 1.1)
    local_path(shapes, x, y, [
        (0, 10.6), (4, 10.4), (8, 9.3), (12, 7.1), (16, 4.9), (19, 4.3),
        (22, 4.8), (26, 6.9), (29, 8.4), (32, 9.1),
    ], "567E9D", 0.95, dashed=True)


def bed_section(shapes, x, y):
    profile = [(0, 7.2), (4, 7.2), (8, 7.5), (11, 8.5), (14, 10.7),
               (18, 10.7), (22, 8.7), (26, 7.7), (32, 7.3)]
    builder = shapes.build_freeform(Mm(x), Mm(y + 7.2))
    builder.add_line_segments(
        [(Mm(x + dx), Mm(y + dy)) for dx, dy in profile[1:] + [(32, 11.6), (0, 11.6)]],
        close=True,
    )
    ground = builder.convert_to_shape()
    clear_theme_effects(ground)
    fill(ground, "E5D5BC")
    stroke(ground, None, 0)
    local_path(shapes, x, y, [(0, 4), (32, 4)], "6492AC", 0.7)
    local_path(shapes, x, y, [(0, 7.2), (7, 7.0), (14, 7.5), (20, 7.5),
                               (25, 7.2), (32, 7.3)], "9B744E", 0.9, dashed=True)
    local_path(shapes, x, y, profile, "825E38", 1.02)
    box(shapes, x + 14, y + 1.1, 4, 10.5, "CDD2D7", "59636B", 0.7, 0)
    box(shapes, x + 7, y, 18, 1.6, "CDD2D7", "59636B", 0.7, 0)


def motion(shapes, x, y):
    local_path(shapes, x, y, [(0, 0), (0, 11.6), (32, 11.6)], EDGE, 0.6)
    local_path(shapes, x, y, [(0, 5.8), (32, 5.8)], EDGE, 0.5)
    local_path(shapes, x, y, [
        (0, 5.8), (1.6, 5.0), (3, 6.5), (4.5, 5.4), (6, 6.0),
        (7.5, 4.8), (9, 7), (10.5, 5.1), (12, 5.9), (13.5, 3.4),
        (15, 8.7), (16.5, 2.4), (18, 9.5), (19.5, 1.1), (21, 9.8),
        (22.5, 3.3), (24, 7.9), (25.5, 4.2), (27, 7.3), (28.5, 4.8),
        (30, 6.7), (32, 5.8),
    ], "695780", 1.05)


if __name__ == "__main__":
    make_figure().save(Path(__file__).with_name("figure.pptx"))
