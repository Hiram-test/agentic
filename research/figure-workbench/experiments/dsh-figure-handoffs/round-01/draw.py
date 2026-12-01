"""Build the editable bridge engineering figure with python-pptx."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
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
        for dx in range(0, int(w)-1, 3):
            c.line((x+dx, y+h*0.43), (x+dx+1.7, y+h*0.43), RED, 0.65)
    points = [(x+i*w/(len(data)-1), y+h*(1-z)) for i, z in enumerate(data)]
    c.path(points, BLUE, width=0.95)
    if threshold:
        px, py = points[data.index(max(data))]
        c.rect(px-0.62, py-0.62, 1.24, 1.24, RED, kind=MSO_SHAPE.OVAL)


def monitoring(p):
    bridge = p.group("Camera and girder targets", 2, 9.5)
    bridge.rect(0, 0, 29, 4.3, STEEL, LINE)
    bridge.rect(0, 0, 29, 1.05, LINE)
    bridge.rect(5, 4.35, 4.4, 1.2, LINE)
    bridge.rect(5.7, 5.55, 3, 9, STEEL, LINE)
    bridge.rect(4, 14.55, 6.4, 0.8, LINE)
    for tx, ty in [(7.2, 7.4), (14, 2.45), (20, 2.45)]:
        bridge.rect(tx-0.9, ty-0.9, 1.8, 1.8, WHITE, BLUE)
        bridge.rect(tx-0.48, ty-0.48, 0.96, 0.96, BLUE)
    bridge.path([(24, 9.8), (13.1, 3.3)], BLUE, width=0.55)
    bridge.path([(24, 11.3), (7.2, 8.4)], BLUE, width=0.55)
    bridge.path([(24, 9.5), (26, 10.1), (26, 11.9), (24, 12.5)], LINE, WHITE)
    bridge.rect(26, 9.1, 3.0, 3.8, STEEL, LINE)
    bridge.line((27.5, 12.9), (27.5, 15.7))
    bridge.line((26, 15.7), (29, 15.7))
    bridge.text(0, 16.6, 29, 4, "Girder targets")
    signal = p.group("Deflection and preset limit", 38, 7.5)
    signal.rect(0, 0, 31.5, 23.5, INPUT)
    signal.text(0, 0.4, 31.5, 4.1, "Girder deflection")
    trace(signal, 4, 5.3, 23, 10.5, [.2, .21, .31, .27, .4, .48, .83, .44, .25], True)
    signal.text(18, 15.6, 10, 3.3, "Time")
    signal.line((4, 20.6), (7.2, 20.6), RED)
    signal.text(8.5, 18.6, 21, 4, "Preset limit", left=True)
    p.node(43, 34, 26.5, 4.9, "Alert if exceeded", "F8E2E5", True)
    p.block(32, 37, 16.5)
    p.line((56, 31), (56, 34), arrow=True)


def deck(c, x, y, weighted=False):
    c.rect(x, y, 21, 7.3, STEEL, LINE)
    for dx in (2, 7, 12, 17):
        c.line((x+dx, y+3.65), (x+dx+2.2, y+3.65), WHITE, 0.85)
    c.path([(x+1, y+2.7), (x+6, y+2.5), (x+11, y+1.6), (x+19, y+1.6)], BLUE)
    c.path([(x+2, y+6.1), (x+9, y+6.0), (x+16, y+5.2), (x+20, y+4.8)], BLUE)
    vehicle(c, x+4, y+0.9)
    vehicle(c, x+12, y+4, GREEN if weighted else BLUE)
    if weighted:
        c.text(x+9, y-3.7, 10, 3.6, "W₁")
        c.text(x+14, y+7.1, 10, 3.6, "W₂")


def recognition(p):
    vis = p.group("Camera tracks on bridge deck", 2, 7)
    deck(vis, 0, 0)
    vis.text(0, 7.3, 21, 3.8, "Camera tracks")
    wim = p.group("Weigh-in-motion records", 2, 18.2)
    wim.rect(2, 0, 17, 4, INPUT)
    wim.line((4, 1.25), (17, 1.25), BLUE)
    wim.line((4, 2.8), (17, 2.8), BLUE)
    wim.line((11, 0.5), (11, 3.5), LINE)
    wim.text(0, 3.8, 21, 3.9, "WIM records")
    p.node(29, 9.3, 17, 11, "Bayesian\nmatching")
    result = p.group("Weighted vehicles across the bridge", 49.5, 6.5)
    result.rect(0, 0, 20, 19.4, RESULT)
    deck(result, -0.5, 4.3, True)
    result.text(0, 14.5, 20, 4, "Deck loads")
    p.route((23, 10.7), (26.4, 10.7), (26.4, 13.3), (29, 13.3))
    p.route((23, 20.2), (26.4, 20.2), (26.4, 16.8), (29, 16.8))
    p.block(46.2, 49.3, 14.8)
    p.line((2, 27), (69.5, 27), "DDE5EB", 0.5)
    joint = p.group("Expansion joint impact sound", 2, 28.8)
    joint.rect(0, 1, 6.4, 5.2, STEEL, LINE)
    joint.rect(10.6, 1, 5, 5.2, STEEL, LINE)
    for x in (6.85, 8.25, 9.65):
        joint.rect(x, 1.4, 0.65, 4.4, LINE)
    joint.path([(17, 3.6), (18, 3.6), (18.8, 1.1), (19.5, 5.9),
                (20.2, 2.7), (21.4, 3.6), (23, 3.6)], BLUE)
    joint.text(0, 6.2, 23, 4.0, "Joint impacts")
    p.node(29, 29.4, 17, 8.6, "ConFormer")
    p.node(50, 29.4, 19.5, 8.6, "Joint fault\nclass", RESULT)
    p.block(25.1, 28.8, 33.7)
    p.block(46.2, 49.8, 33.7)


def mesh(c, x, y, points):
    shifted = [(x+dx, y+dy) for dx, dy in points]
    c.path(shifted, LINE, STEEL)
    center = (x+4.1, y+3.3)
    for index, point in enumerate(shifted):
        fill = ("EAF2FA", "BDD4E6", STEEL)[index % 3]
        c.path([center, point, shifted[(index+1) % len(shifted)]], BLUE, fill, 0.48)


def generation(p):
    traffic = p.group("Measured vehicle trajectories", 2, 8.4)
    deck(traffic, 0, 0)
    traffic.text(0, 7.3, 21, 4.4, "Measured tracks")
    p.node(28, 8.8, 16.5, 11.4, "Simulate\ntraffic")
    loads = p.group("Generated load history", 50, 6.4)
    loads.rect(0, 0, 19.5, 14.8, RESULT)
    trace(loads, 2, 2.1, 15.5, 7.0, [.12, .46, .18, .8, .68, .2, .44, .68, .12])
    loads.text(0, 9.1, 19.5, 4.7, "Load history")
    p.block(23.3, 27.7, 13.9)
    p.block(44.8, 49.7, 13.9)
    p.line((2, 22.2), (69.5, 22.2), "DDE5EB", 0.5)
    stones = p.group("Aggregate image silhouettes", 2, 23.5)
    stones.rect(0, 0, 21, 9.6, INPUT)
    for dx, dy in [(2, 1.2), (11, 1.5)]:
        stones.path([(dx, dy+3), (dx+1.3, dy), (dx+5.2, dy+0.4),
                     (dx+7, dy+3.1), (dx+5.4, dy+6.7), (dx+1.2, dy+5.9)],
                    LINE, STEEL)
    stones.text(0, 10.1, 25, 5, "Aggregate images", left=True)
    p.node(28, 23.9, 16.5, 14.4, "Augment\nSegment\nReconstruct")
    meshes = p.group("Distinct closed aggregate meshes", 50, 23.5)
    meshes.rect(0, 0, 19.5, 14.8, RESULT)
    mesh(meshes, 0.8, 1.7, [(0, 4.7), (1.5, 1.4), (5.7, 0), (8, 2.6), (7.5, 5.7), (3, 7.1)])
    mesh(meshes, 10.2, 1.7, [(0, 2.7), (3.1, 0.4), (7.3, 1.6), (8.3, 4.8), (4.9, 6.9), (1, 6.5)])
    meshes.text(0, 10.1, 19.5, 4.5, "3D meshes")
    p.block(23.3, 27.7, 30.5)
    p.block(44.8, 49.7, 30.5)


def agentic(p):
    p.node(2, 7.4, 20, 9.4, "Drawings\nand codes", INPUT)
    p.node(27, 7.4, 16.5, 9.4, "Plan checks")
    catwalk = p.group("Catwalk model and applied loads", 49, 6.5)
    catwalk.rect(0, 0, 20.5, 14.2, INPUT)
    for x in (1.7, 18.8):
        catwalk.line((x, 1), (x, 8.8), LINE, 1.1)
    profile = [(1.7, 2.2), (5.5, 5.4), (10.25, 6.5), (15, 5.4), (18.8, 2.2)]
    catwalk.path(profile, BLUE, width=0.95)
    catwalk.path([(x, y+1.3) for x, y in profile], BLUE)
    for x in (5.5, 10.25, 15):
        catwalk.line((x, 1.4), (x, 4.4 if x != 10.25 else 5.5), BLUE, arrow=True)
    catwalk.text(0, 9.2, 20.5, 4.7, "Catwalk model")
    p.node(49, 23.4, 20.5, 9.4, "Analyze load\ncombinations")
    p.node(27, 23.4, 16.5, 9.4, "Check codes")
    p.node(2, 23.4, 20, 9.4, "Check results", RESULT)
    p.block(22.3, 26.7, 12.1)
    p.block(43.8, 48.7, 12.1)
    p.line((59.25, 20.7), (59.25, 23.4), arrow=True)
    p.line((49, 28.1), (43.5, 28.1), arrow=True)
    p.line((27, 28.1), (22, 28.1), arrow=True)
    p.route((12, 32.8), (12, 37.3), (24.6, 37.3), (24.6, 19),
            (35.2, 19), (35.2, 16.8), color=RED)
    p.text(28, 34.2, 41.5, 4.5, "Revise geometry if limits fail", left=True)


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
