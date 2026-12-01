"""Build the editable bridge engineering figure with python-pptx."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
LINE = "425464"
BLUE = "4477AA"
RED = "AC4553"
STEEL = "D6E4EE"
PROCESS = "FFF2D6"
RESULT = "E4F1E8"
INPUT = "EAF2FA"
PANEL = "F6F8FA"
WHITE = "FFFFFF"
GREEN = "337557"


def rgb(value):
    return RGBColor.from_string(value)


class Canvas:
    def __init__(self, shapes, x=0, y=0):
        self.shapes, self.x, self.y = shapes, x, y

    def group(self, name, x, y):
        group = self.shapes.add_group_shape()
        group.name = name
        return Canvas(group.shapes, self.x + x, self.y + y)

    def rect(self, x, y, w, h, fill, stroke=None, kind=MSO_SHAPE.RECTANGLE):
        shape = self.shapes.add_shape(kind, Mm(self.x + x), Mm(self.y + y), Mm(w), Mm(h))
        self.paint(shape, fill, stroke)
        return shape

    @staticmethod
    def paint(shape, fill, stroke, width=0.65):
        Canvas.remove_theme_style(shape)
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        else:
            shape.fill.background()
        if stroke:
            shape.line.color.rgb = rgb(stroke)
            shape.line.width = Pt(width)
        else:
            shape.line.fill.background()

    @staticmethod
    def remove_theme_style(shape):
        style = shape._element.find(qn("p:style"))
        if style is not None:
            shape._element.remove(style)

    def text(self, x, y, w, h, value, size=8, bold=False, left=False):
        shape = self.shapes.add_textbox(Mm(self.x + x), Mm(self.y + y), Mm(w), Mm(h))
        frame = shape.text_frame
        frame.margin_left = frame.margin_right = 0
        frame.margin_top = frame.margin_bottom = 0
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for index, text in enumerate(value.split("\n")):
            paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
            paragraph.space_before = paragraph.space_after = Pt(0)
            paragraph.line_spacing = 1.0
            run = paragraph.add_run()
            run.text = text
            run.font.name = "Arial"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = rgb(INK)

    def path(self, points, stroke=LINE, fill=None, width=0.65):
        first, *rest = points
        builder = self.shapes.build_freeform(
            round(Mm(first[0])), round(Mm(first[1]))
        )
        builder.add_line_segments(
            [(round(Mm(x)), round(Mm(y))) for x, y in rest], close=fill is not None
        )
        shape = builder.convert_to_shape(Mm(self.x), Mm(self.y))
        self.paint(shape, fill, stroke, width)

    def line(self, a, b, color=LINE, width=0.7, arrow=False):
        x, y = a
        u, v = b
        line = self.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT, Mm(self.x+x), Mm(self.y+y), Mm(self.x+u), Mm(self.y+v)
        )
        self.remove_theme_style(line)
        line.line.color.rgb = rgb(color)
        line.line.width = Pt(width)
        if arrow:
            tail = OxmlElement("a:tailEnd")
            tail.set("type", "triangle")
            line.line._get_or_add_ln().append(tail)
        return line

    def route(self, *points, color=LINE):
        for index, (start, end) in enumerate(zip(points, points[1:])):
            self.line(start, end, color, arrow=index == len(points)-2)

    def block(self, start, end, y):
        self.rect(start, y-0.9, end-start, 1.8, LINE, kind=MSO_SHAPE.RIGHT_ARROW)

    def node(self, x, y, w, h, title, fill=PROCESS, bold=False):
        group = self.group(title.replace("\n", " "), x, y)
        group.rect(0, 0, w, h, fill)
        group.text(0, 0, w, h, title, bold=bold)
        return group


def panel(canvas, x, y, number, title):
    group = canvas.group(title, x, y)
    group.rect(0, 0, 71.5, 40, PANEL)
    group.text(2.2, 0.8, 67, 5.2, f"({number})  {title}", 10, True, True)
    return group


def vehicle(c, x, y, fill=BLUE):
    c.rect(x, y, 4.1, 1.75, fill)
    c.rect(x+4.1, y+0.43, 1.25, 1.32, fill)
    for dx in (0.65, 3.8):
        c.rect(x+dx, y+1.39, 0.83, 0.83, INK, kind=MSO_SHAPE.OVAL)


def trace(c, x, y, w, h, data, threshold=False):
    c.path([(x, y), (x, y+h), (x+w, y+h)], width=0.55)
    if threshold:
        limit_y = y + h * 0.43
        limit = c.line((x, limit_y), (x+w, limit_y), RED, 0.65)
        limit.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    points = [(x+i*w/(len(data)-1), y+h*(1-z)) for i, z in enumerate(data)]
    c.path(points, BLUE, width=0.95)
    if threshold:
        px, py = points[data.index(max(data))]
        c.rect(px-0.62, py-0.62, 1.24, 1.24, RED, kind=MSO_SHAPE.OVAL)


def monitoring(p):
    bridge = p.group("Camera and coded bridge targets", 2, 7.5)
    bridge.rect(0, 0, 30, 30, INPUT)
    bridge.rect(1.5, 3, 27, 4.3, STEEL, LINE)
    bridge.rect(1.5, 3, 27, 1, LINE)
    bridge.rect(5, 7.3, 5.2, 1.4, LINE)
    bridge.rect(5.8, 8.7, 3.6, 13.5, STEEL, LINE)
    bridge.rect(3.8, 22.2, 7.6, 0.85, LINE)
    for tx, ty in [(7.6, 12.5), (14, 5.65), (21, 5.65)]:
        bridge.rect(tx-1.05, ty-1.05, 2.1, 2.1, WHITE, BLUE)
        bridge.rect(tx-0.55, ty-0.55, 1.1, 1.1, BLUE)
    bridge.path([(22.7, 15.2), (14, 6.75)], BLUE, width=0.55)
    bridge.path([(22.7, 17), (8.7, 13)], BLUE, width=0.55)
    bridge.path([(22.7, 15), (24.7, 15.6), (24.7, 17), (22.7, 17.6)], LINE, WHITE)
    bridge.rect(24.7, 14.5, 3.5, 3.8, STEEL, LINE)
    bridge.line((26.45, 18.3), (26.45, 22.2))
    bridge.line((24.7, 22.2), (28.2, 22.2))
    bridge.text(0, 24.4, 30, 4, "Coded bridge targets")
    signal = p.group("Deflection, preset limit and alert", 38, 7.5)
    signal.rect(0, 0, 31.5, 30, INPUT)
    signal.text(0, 0.5, 31.5, 4.1, "Girder deflection")
    trace(signal, 3.5, 5.3, 24.5, 10.3, [.2, .21, .31, .27, .4, .48, .83, .44, .25], True)
    signal.text(19, 15.6, 9, 3.3, "Time")
    limit_key = signal.line((3, 20), (6.3, 20), RED, 0.65)
    limit_key.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    signal.text(7.5, 18.2, 21, 3.6, "Preset limit", left=True)
    signal.node(2.4, 24, 26.7, 4.7, "Alert if exceeded", "F8E2E5", True)
    signal.route((21.875, 7.05), (29.8, 7.05), (29.8, 23), (25, 23),
                 (25, 24), color=RED)
    p.block(32.4, 37.6, 16.5)


def deck(c, x, y, *, pylons=False, weighted=False):
    c.rect(x, y, 21, 7.3, STEEL, LINE)
    for dx in (2, 7, 12, 17):
        c.line((x+dx, y+3.65), (x+dx+2.2, y+3.65), WHITE, 0.85)
    if pylons:
        for dx in (2.8, 18.2):
            datum = c.line((x+dx, y+0.55), (x+dx, y+6.75), LINE, 0.5)
            datum.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            for dy in (0, 7.3):
                c.rect(x+dx-0.65, y+dy-0.55, 1.3, 1.1, LINE)
    c.path([(x+1, y+2.7), (x+6, y+2.5), (x+11, y+1.6), (x+19, y+1.6)], BLUE)
    c.path([(x+2, y+6.1), (x+9, y+6.0), (x+16, y+5.2), (x+20, y+4.8)], BLUE)
    vehicle(c, x+4, y+0.9)
    vehicle(c, x+12, y+4)
    if weighted:
        c.text(x+3.7, y-3.5, 6, 3.5, "W₁")
        c.text(x+11.7, y+7.3, 6, 3.5, "W₂")


def recognition(p):
    vis = p.group("Camera tracks on bridge deck", 2, 7)
    deck(vis, 0, 0, pylons=True)
    vis.text(0, 7.8, 21, 3.3, "Camera tracks")
    wim = p.group("Vehicle crossing weigh-in-motion sensors", 2, 18.2)
    wim.rect(0, 0, 21, 4.9, STEEL, LINE)
    for x in (9.8, 11.2):
        wim.line((x, 0.3), (x, 4.6), BLUE, 0.8)
    vehicle(wim, 7.5, 1.35)
    wim.text(14.5, 0.35, 6, 4.2, "W")
    wim.text(0, 4.7, 21, 3.8, "WIM records")
    p.node(28, 9.3, 16, 11, "Bayesian\nmatching")
    result = p.group("Weighted vehicles across the bridge", 48, 6.5)
    result.rect(0, 0, 21.5, 18.3, RESULT)
    deck(result, 0.25, 3.4, pylons=True, weighted=True)
    result.text(0, 14.2, 21.5, 3.8, "Traffic load map")
    p.route((23, 10.7), (26.4, 10.7), (26.4, 13.3), (28, 13.3))
    p.route((23, 20.65), (26.4, 20.65), (26.4, 16.8), (28, 16.8))
    p.block(44.3, 47.7, 14.8)
    p.line((2, 27.1), (69.5, 27.1), "DDE5EB", 0.5)
    joint = p.group("Wheel impact at a modular expansion joint", 2, 28)
    joint.rect(0, 4.4, 5.1, 2.9, STEEL, LINE)
    joint.rect(13.7, 4.4, 4.1, 2.9, STEEL, LINE)
    joint.rect(4.8, 6.7, 9.2, 0.6, STEEL, LINE)
    for x in (5.9, 8.5, 11.1):
        joint.rect(x, 4.4, 1.7, 1.25, LINE)
        joint.rect(x+0.5, 5.65, 0.7, 1.05, LINE)
    joint.rect(7.1, 0.4, 4.0, 4.0, LINE, kind=MSO_SHAPE.OVAL)
    joint.rect(8.3, 1.6, 1.6, 1.6, STEEL, kind=MSO_SHAPE.OVAL)
    joint.path([(18.7, 4.4), (19.6, 4.4), (20.3, 2.4), (20.9, 6.5),
                (21.6, 3.1), (22.4, 4.8), (23.2, 4.4), (25.3, 4.4)], BLUE)
    joint.text(0, 7.45, 25.4, 3.7, "Joint impact sound")
    p.node(32, 29.4, 16, 8.6, "ConFormer")
    p.node(52, 29.4, 17.5, 8.6, "Normal or\nfaulty joint", RESULT)
    p.block(27.6, 31.7, 33.7)
    p.block(48.3, 51.7, 33.7)


def mesh(c, x, y, rim, ridge, lower):
    left, back_left, back_right, right, front = rim
    bottom_right, bottom_front, bottom_left = lower
    faces = [
        ([left, front, bottom_left], "ADC9DF"),
        ([front, bottom_front, bottom_left], "ADC9DF"),
        ([front, right, bottom_right], "83ABC9"),
        ([front, bottom_right, bottom_front], "83ABC9"),
        ([left, back_left, ridge], "DCEBF5"),
        ([back_left, back_right, ridge], "F2F7FB"),
        ([back_right, right, ridge], "C5DCEC"),
        ([right, front, ridge], "D6E7F1"),
        ([front, left, ridge], "E8F2F8"),
    ]
    for points, fill in faces:
        c.path([(x+u, y+v) for u, v in points], BLUE, fill, 0.58)


def generation(p):
    traffic = p.group("Measured vehicle trajectories", 2, 8.4)
    deck(traffic, 0, 0)
    traffic.text(0, 7.3, 21, 4.4, "Vehicle tracks")
    p.node(28, 8.8, 16.5, 11.4, "Simulate\ntraffic")
    loads = p.group("Generated load history", 50, 6.4)
    loads.rect(0, 0, 19.5, 14.8, RESULT)
    loads.text(2, 0.1, 10, 3.2, "Load", left=True)
    trace(loads, 2, 3.3, 15.5, 6.8, [.12, .46, .18, .8, .68, .2, .44, .68, .12])
    loads.text(9, 10.3, 9, 3.7, "Time")
    p.block(23.3, 27.7, 13.9)
    p.block(44.8, 49.7, 13.9)
    p.line((2, 22.2), (69.5, 22.2), "DDE5EB", 0.5)
    first = [(0, 3), (1.3, 0), (5.2, 0.4), (7, 3.1), (5.4, 6.7), (1.2, 5.9)]
    second = [(0, 2.1), (3.2, 0), (6.4, 1.4), (7, 4.1), (4.5, 6.5), (1, 5.6)]
    stones = p.group("Aggregate image input", 2, 23.5)
    stones.rect(0, 0, 14, 14.8, INPUT)
    stones.rect(2.8, 1, 8.4, 7.8, STEEL)
    stones.path([(3.5+x, 1.5+y) for x, y in first], LINE, WHITE)
    stones.text(0, 8.65, 14, 6.05, "Aggregate\nimage")

    augmented = p.group("GAN-generated aggregate images", 18, 23.5)
    augmented.rect(0, 0, 12, 14.8, PROCESS)
    for x, y in ((0.7, 0.7), (3.5, 1.55), (6.3, 3)):
        augmented.rect(x, y, 5, 5.1, STEEL, WHITE)
        outline = first if x == 0.7 else second
        augmented.path([(x+0.65+u*0.53, y+0.65+v*0.56) for u, v in outline],
                       LINE, WHITE, 0.48)
    augmented.text(0, 8.65, 12, 6.05, "GAN\nsynthesis")

    masks = p.group("Segmented aggregate masks", 33, 23.5)
    masks.rect(0, 0, 11, 14.8, PROCESS)
    for x, y, outline in ((0.9, 1.4, first), (5.6, 3.7, second)):
        masks.path([(x+u*0.66, y+v*0.66) for u, v in outline], BLUE, BLUE)
    masks.text(0, 8.65, 11, 6.05, "Extract\nmasks")

    meshes = p.group("Reconstructed aggregate meshes", 47, 23.5)
    meshes.rect(0, 0, 22.5, 14.8, RESULT)
    meshes.rect(0, 0, 22.5, 3.55, PROCESS)
    meshes.text(0, 0, 22.5, 3.55, "TripoSR")
    mesh(meshes, 0.9, 3.8,
         [(0, 4.0), (2.3, 0.9), (7.7, 0.0), (9.4, 3.6), (4.6, 5.9)],
         (5.0, 2.4), [(8.7, 6.2), (4.7, 8.0), (1.3, 6.4)])
    mesh(meshes, 11.2, 3.75,
         [(0, 3.2), (3.1, 0.0), (7.7, 1.35), (10, 4.9), (4.0, 5.8)],
         (5.1, 2.5), [(8.0, 7.6), (3.8, 8.1), (0.65, 5.55)])
    meshes.text(0, 11.75, 22.5, 3.0, "3D meshes")
    for start, end in ((16.25, 17.75), (30.25, 32.75)):
        p.block(start, end, 28)
    p.route((44.25, 28), (45.35, 28), (45.35, 25.28), (47, 25.28))


def agentic(p):
    p.node(2, 10, 17, 8.4, "Drawings\nand codes", INPUT)
    p.node(23, 10.8, 14.5, 6.8, "Plan\nchecks")
    catwalk = p.group("Parametric suspension bridge catwalk", 41, 6.5)
    catwalk.rect(0, 0, 26.5, 14.9, INPUT)
    for x in (2.6, 23.9):
        catwalk.rect(x-0.65, 1.4, 1.3, 9.2, STEEL, LINE)
        catwalk.rect(x-1.15, 3.1, 2.9, 2.0, STEEL, LINE)
    rear_rope = [(2.6, 3.5), (4.8, 4.8), (6.8, 5.7), (9, 6.45),
                 (11.1, 6.95), (13.25, 7.1), (15.4, 6.95), (17.5, 6.45),
                 (19.7, 5.7), (21.7, 4.8), (23.9, 3.5)]
    front_rope = [(x+0.9, y+1.25) for x, y in rear_rope]
    catwalk.path(rear_rope + list(reversed(front_rope)), LINE, WHITE, 0.5)
    for rear, front in zip(rear_rope[1:-1], front_rope[1:-1]):
        catwalk.line(rear, front, LINE, 0.55)
    for rope in (rear_rope, front_rope):
        catwalk.path(rope, LINE, width=0.9)
        for x, y in (rope[0], rope[-1]):
            catwalk.rect(x-0.34, y-0.34, 0.68, 0.68, LINE, kind=MSO_SHAPE.OVAL)
    for x, y in (rear_rope[2], rear_rope[5], rear_rope[8]):
        catwalk.line((x+0.45, 1.3), (x+0.45, y-0.35), BLUE, 0.6, arrow=True)
    catwalk.text(0, 10.2, 26.5, 4.5, "Catwalk model")
    analysis = p.group("Load combination analysis and schematic deflection", 46, 23.4)
    analysis.rect(0, 0, 22, 12.2, RESULT)
    analysis.rect(0, 0, 22, 6.15, PROCESS)
    analysis.text(0, 0, 22, 6.15, "Analyze load\ncombinations")
    analysis.path([(3.35, 6.8), (7.05, 7.65), (11, 7.95),
                   (14.95, 7.65), (18.65, 6.8)], LINE, width=0.55)
    analysis.path([(3.35, 6.8), (7.05, 8.6), (11, 9.15),
                   (14.95, 8.6), (18.65, 6.8)], BLUE, width=0.85)
    analysis.text(0, 9.15, 22, 3.05, "Deflection sketch")
    p.node(28, 23.8, 16.5, 7.6, "Check code\nlimits")
    outcome = p.group("Possible code check outcomes", 2, 22.8)
    outcome.rect(0, 0, 22, 4.8, RESULT)
    outcome.rect(0, 5.3, 22, 4.8, "F8E2E5")
    outcome.rect(1.5, 2.1, 1.1, 1.1, GREEN, kind=MSO_SHAPE.OVAL)
    outcome.rect(1.5, 6.9, 1.1, 1.1, RED, kind=MSO_SHAPE.OVAL)
    outcome.text(3.6, 0.5, 18, 4.3, "Within limits", left=True)
    outcome.text(3.6, 5.3, 18, 4.3, "Outside limits", left=True)
    p.block(19.3, 22.7, 14.2)
    p.block(37.8, 40.7, 14.2)
    p.line((57, 21.4), (57, 23.4), arrow=True)
    p.line((46, 28.9), (44.5, 28.9), arrow=True)
    checks = p.group("Code check branches", 0, 0)
    checks.line((28, 27.6), (26, 27.6))
    checks.route((26, 27.6), (26, 25.2), (24, 25.2))
    checks.route((26, 27.6), (26, 30.5), (24, 30.5))
    loop = p.group("Geometry revision and reanalysis", 0, 0)
    loop.route((22.5, 32.9), (22.5, 37), (69, 37),
               (69, 15.5), (67.5, 15.5), color=RED)
    loop.text(24, 32.9, 22, 4.1, "Revise geometry")


def main():
    presentation = Presentation()
    presentation.slide_width = Mm(150)
    presentation.slide_height = Mm(86)
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    canvas = Canvas(slide.shapes)
    monitoring(panel(canvas, 2, 2, "a", "Logic-based models"))
    recognition(panel(canvas, 76.5, 2, "b", "Discriminative models"))
    generation(panel(canvas, 2, 44, "c", "Generative models"))
    agentic(panel(canvas, 76.5, 44, "d", "Agentic systems"))
    presentation.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    main()
