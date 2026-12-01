"""Build the editable, single-slide bridge intelligence figure (python-pptx)."""
from contextlib import contextmanager
from pathlib import Path
from random import Random

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
EDGE = "454545"
WHITE = "FFFFFF"
BLUE = "4477AA"
GREEN = "228833"
PURPLE = "805186"
RED = "AB424C"
STEEL = "57717C"
GRAY = "DCE5E9"
PARTICLE = [(0,.54),(.19,.12),(.57,0),(.93,.29),(1,.72),(.62,1),(.15,.88)]


def rgb(value):
    return RGBColor.from_string(value)


class Drawing:
    def __init__(self, slide):
        self.slide = slide
        self.shapes = slide.shapes
        self.x = self.y = 0

    @contextmanager
    def group(self, name):
        parent = self.shapes
        group = parent.add_group_shape()
        group.name = name
        self.shapes = group.shapes
        try:
            yield
        finally:
            self.shapes = parent
            parent._recalculate_extents()

    def panel(self, x, y, name, title, background, border):
        self.x, self.y = x, y
        self.box(0, 0, 72, 46, background, border)
        self.label(3, 1.8, 66, 5.8, f"({name})  {title}", 10.5, True, False)

    @staticmethod
    def remove_theme_effect(shape):
        effect = shape._element.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}effectRef")
        if effect is not None:
            effect.set("idx", "0")

    def style(self, shape, fill, stroke, width):
        self.remove_theme_effect(shape)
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
        return shape

    def box(self, x, y, w, h, fill=WHITE, stroke=EDGE, width=.65, kind=MSO_SHAPE.RECTANGLE):
        shape = self.shapes.add_shape(kind, Mm(self.x+x), Mm(self.y+y), Mm(w), Mm(h))
        return self.style(shape, fill, stroke, width)

    def label(self, x, y, w, h, value, size=8, bold=False, centered=True):
        shape = self.shapes.add_textbox(Mm(self.x+x), Mm(self.y+y), Mm(w), Mm(h))
        frame = shape.text_frame
        frame.clear()
        frame.word_wrap = False
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for index, line in enumerate(value.split("\n")):
            paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.CENTER if centered else PP_ALIGN.LEFT
            paragraph.space_before = paragraph.space_after = Pt(0)
            paragraph.line_spacing = Pt(size*1.08)
            paragraph.text = line
            paragraph.font.name = "Arial"
            paragraph.font.size = Pt(size)
            paragraph.font.bold = bold
            paragraph.font.color.rgb = rgb(INK)
        return shape

    def line(self, x1, y1, x2, y2, color=EDGE, width=.65, arrow=False, dash=False):
        shape = self.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Mm(self.x+x1),
                                          Mm(self.y+y1), Mm(self.x+x2), Mm(self.y+y2))
        self.remove_theme_effect(shape)
        shape.line.color.rgb = rgb(color)
        shape.line.width = Pt(width)
        if dash:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        if arrow:
            tip = OxmlElement("a:tailEnd")
            tip.set("type", "triangle")
            shape.line._get_or_add_ln().append(tip)

    def path(self, points, stroke=EDGE, fill=None, width=.7, close=False):
        start, *rest = [(Mm(self.x+x), Mm(self.y+y)) for x, y in points]
        builder = self.shapes.build_freeform(*start)
        builder.add_line_segments(rest, close=close)
        return self.style(builder.convert_to_shape(), fill, stroke, width)

    def arrow(self, x, y, w=4):
        self.box(x, y-1.45, w, 2.9, STEEL, None, kind=MSO_SHAPE.RIGHT_ARROW)

    def dot(self, x, y, diameter, fill):
        self.box(x-diameter/2, y-diameter/2, diameter, diameter, fill, None,
                 kind=MSO_SHAPE.OVAL)

    def node(self, x, y, w, h, text, stroke, fill=WHITE):
        with self.group(text.replace("\n", " ")):
            self.box(x, y, w, h, fill, stroke)
            self.label(x, y, w, h, text)

    def track(self, x, y, w, h, mode):
        """Two-lane deck in plan, with cameras or observed trajectories."""
        self.box(x, y, w, h, GRAY, STEEL)
        self.line(x, y+h/2, x+w, y+h/2, WHITE, .65, dash=True)
        colors = (BLUE, PURPLE)
        for index, color in enumerate(colors):
            lane = y+h*(.25+.5*index)
            if mode != "sensors":
                self.path([(x+.7, lane+.4), (x+w*.33, lane+.4), (x+w*.62, lane-.45),
                           (x+w-.7, lane-.45)], color, width=1)
            car = x+w*(.4+.31*index)
            self.box(car-1.4, lane-.95, 2.8, 1.9, color, None)
        if mode == "sensors":
            self.line(x+w*.54, y, x+w*.54, y+h, GREEN, 1.65)
            for fraction in (.16, .83):
                cx = x+w*fraction
                self.path([(cx-.9, y-1.7), (cx+.9, y-1.7), (cx+2, y+3),
                           (cx-.4, y+3)], BLUE, "C0D7EA", .5, True)
                self.box(cx-1.25, y-2.6, 2.5, 1.35, BLUE, None)

    def weighted_span(self):
        self.box(50, 13.6, 20, 8, GRAY, STEEL)
        self.line(50, 17.6, 70, 17.6, WHITE, .55, dash=True)
        for x in (51, 69):
            self.path([(x-1,22.4),(x-.65,10.6),(x+.65,10.6),(x+1,22.4)],
                      STEEL, width=.75)
        for color, car, lane, weight, offset in (
            (BLUE, 57.5, 15.9, "W₁", -5.7),
            (PURPLE, 63.3, 19.7, "W₂", 1.6),
        ):
            self.path([(50.4,lane+.25),(54,lane+.25),(60,lane-.25),
                       (69.6,lane-.25)], color, width=.9)
            self.box(car-1.55, lane-1, 3.1, 2, color, WHITE, .45)
            self.line(car, lane + (-1 if offset < 0 else 1),
                      car, lane + (-2.1 if offset < 0 else 2.1), color, .6)
            self.label(car-2.8, lane+offset, 5.6, 3.6, weight)
        self.label(49.5, 25.2, 21, 4, "Full-span tracks")

    def expansion_joint(self, x, y, fault=False):
        """Section through adjacent deck ends and the modular joint."""
        self.box(x, y, 5.1, 2.8, GRAY, STEEL)
        self.box(x+9.1, y, 5.1, 2.8, GRAY, STEEL)
        self.box(x+5.1, y+.65, 4, 1.55, "BAC9D0", STEEL, .5)
        for offset in (5.5, 6.8, 8.1):
            color = RED if fault else STEEL
            self.box(x+offset, y-.15, .65, 1.35, color, None)
        if fault:
            self.box(x+4.75, y-.7, 4.65, 3.2, None, RED, .8)
        else:
            self.dot(x+7.1, y-1.65, 3.3, EDGE)
            self.dot(x+7.1, y-1.65, 1.25, GRAY)

    def particle(self, x, y, w, h):
        return [(x+w*a, y+h*b) for a, b in PARTICLE]

    def aggregate_tile(self, x, y, generated=False):
        """Draw a textured image tile with a distinct generated particle."""
        self.box(x, y, 12, 7.8, "DED4C5", "A39C8D", .55)
        rng = Random(31 if generated else 23)
        for _ in range(45):
            self.dot(x+rng.uniform(.3,11.7), y+rng.uniform(.3,7.5),
                     rng.uniform(.15,.38), rng.choice(("B7AC9C", "F1E9DF", "CAC0B0")))
        stones = ((3.6,1,5.8,5.8), (.55,2.8,2.4,3.2), (9.6,1,1.9,2.8))
        if not generated:
            stones = ((1,1.15,4.1,5.1), (6.15,2.0,4.9,4.7))
        for dx, dy, w, h in stones:
            points = self.particle(x+dx, y+dy, w, h)
            self.path(points, "776A5F", "938475", .45, True)
            for _ in range(round(3*w)):
                a, b = rng.uniform(.22,.79), rng.uniform(.24,.79)
                tone = rng.choice(("6D6358", "C7B9A6", "A99B89", "D9CABB"))
                self.dot(x+dx+a*w, y+dy+b*h, rng.uniform(.24,.58), tone)

    def stone_mesh(self, x, y, w, h):
        outer = self.particle(x, y, w, h)
        ridge = (x+w*.55, y+h*.42)
        palette = ("D8EBDD", "E5F2E7", "CBE3CB", "A5C8A8",
                   "80AD87", "A5C8A8", "BBDDBB")
        for i, vertex in enumerate(outer):
            face = [vertex, outer[(i+1)%len(outer)], ridge]
            self.path(face, GREEN, palette[i], .55, True)

    def catwalk(self, x, y, w, h, checked=False):
        color = GREEN if checked else PURPLE
        points = [(x+w*i/16, y+h*(1-(2*i/16-1)**2)) for i in range(17)]
        for end in (x, x+w):
            self.line(end, y-1, end, y+h+1, STEEL, .85)
        self.path(points, color, width=1)
        self.path([(px,py+1.3) for px,py in points], color, width=.65)
        for px, py in points[::2]:
            self.line(px, py, px, py+1.3, color, .55)


def logic(d):
    d.panel(1.5, 1.5, "a", "Logic-based models", "F1F7FC", "A7C1D9")
    with d.group("Girder, piers and coded targets"):
        d.path([(4,17),(31,17),(34,14),(7,14)], STEEL, "EAF0F3", .75, True)
        d.box(4, 17, 27, 4, "BBCDD5", STEEL, .85)
        d.path([(31,17),(34,14),(34,18),(31,21)], STEEL, "9BB3C0", .75, True)
        for x in (6, 25):
            d.box(x, 21.8, 4, 9.6, GRAY, STEEL)
            d.box(x-1.2, 31.4, 6.4, 1.1, "BBCDD5", STEEL)
        for x,y in ((8,19),(15,19),(22,19),(27,24)):
            d.box(x-1, y-1, 2, 2, WHITE, BLUE, .65)
            d.box(x-.65, y-.65, .65, .65, BLUE, None)
            d.box(x, y, .65, .65, BLUE, None)
        d.line(15,20,15,33,BLUE,.55,dash=True)
        d.label(4, 33, 27, 5, "Coded targets")
    with d.group("Deflection history and prescribed limit"):
        d.box(39, 10, 29, 24, WHITE, "A7C1D9")
        d.label(39, 10.6, 29, 4.2, "Girder deflection")
        d.line(42, 28.5, 66, 28.5, arrow=True)
        d.line(42, 28.5, 42, 15.5, arrow=True)
        d.line(42, 21.8, 66, 21.8, RED, .7, dash=True)
        d.label(43, 17.3, 15, 4, "Preset limit", centered=False)
        d.path([(42,26),(45,25.3),(47,26.2),(50,24.5),(52,25.6),(55,23.5),
                (58,24.1),(61,18.4),(63,20),(66,17.3)], BLUE, width=1)
        d.dot(59.2,21.8,1.6,RED)
        d.label(56, 29, 10, 4, "Time")
    d.arrow(34.1, 21)
    d.node(42, 38.5, 23, 5.3, "Overlimit alert", RED, "FBE8EA")
    d.line(53.5,34,53.5,38.5,RED,.85,arrow=True)


def discriminative(d):
    d.panel(76.5, 1.5, "b", "Discriminative models", "F3F7F8", "ABC1C9")
    with d.group("Bridge deck cameras and single-section weigh-in-motion"):
        d.track(3, 13, 19, 9, "sensors")
        d.label(2,22.1,21,6.3,"Cameras + WIM")
    d.node(27, 11, 19, 15, "Track vehicles\nMatch weights\n(Bayesian)", "ABC1C9")
    with d.group("Full-span trajectories with identified vehicle weights"):
        d.weighted_span()
    d.arrow(22.6,18.5)
    d.arrow(46.6,18.5)
    d.line(3,30.1,69,30.1,"C8D8DE",.5)
    with d.group("Expansion joint and acoustic waveform"):
        d.expansion_joint(3, 36.9)
        d.path([(10.1,34.2),(11.8,32.8),(13,32.8),(14,31.6),(15,34),
                (16,31.4),(17,33.6),(18,32.4),(19,32.8),(21.8,32.8)], BLUE)
        d.label(2, 40, 21, 4.4, "Joint acoustics")
    d.node(27, 32, 19, 11.5, "Classify\n(ConFormer)", "ABC1C9")
    with d.group("Joint fault classification"):
        d.expansion_joint(53, 35.4, fault=True)
        d.label(50, 39.3, 21, 4.4, "Joint fault")
    d.arrow(22.6,37.75)
    d.arrow(46.6,37.75)


def generative(d):
    d.panel(1.5, 50.5, "c", "Generative models", "F3F8F3", "AFC9B0")
    with d.group("Observed vehicle trajectories for calibration"):
        d.track(3, 12, 19, 8.5, "observed")
        d.label(2,21,21,7.5,"Observed\ntrajectories")
    d.node(27, 11.4, 19, 4.9, "Fit model", "AFC9B0")
    d.node(27, 19.1, 19, 4.9, "Simulate traffic", "AFC9B0")
    d.line(36.5,16.3,36.5,19.1,GREEN,.65,arrow=True)
    with d.group("Simulated load history"):
        d.line(51,20.5,69,20.5,arrow=True)
        d.line(51,20.5,51,12.2,arrow=True)
        d.path([(51,19.7),(52.5,19.7),(54,12.4),(55,19.4),(56,19.4),(57.5,15.2),
                (59,19.4),(60,19.4),(62,11.9),(63.3,15.8),(64.2,19.4),(66,19.4),
                (67,16.4),(68.6,19.4)],GREEN,width=1)
        d.label(49.7,8.5,9,3.5,"Load", centered=False)
        d.label(61,20.7,8,3.25,"Time")
        d.label(49,24,22,5.5,"Simulated load\nhistory")
    d.arrow(22.6,13.85)
    d.arrow(46.6,19.1)
    d.line(3,29.65,69,29.65,"CDDCCC",.5)
    with d.group("Source aggregate images"):
        d.aggregate_tile(3, 34.4)
        d.label(.3, 42.3, 17.4, 3.4, "Input images")
    with d.group("Generated aggregate image"):
        d.aggregate_tile(21, 34.4, generated=True)
    with d.group("Segmented two-dimensional particle"):
        d.box(39, 34.4, 12, 7.8, WHITE, "AFC9B0", .55)
        d.path(d.particle(42.6, 35.4, 5.8, 5.8), GREEN, "89BB90", .65, True)
    with d.group("Watertight aggregate mesh"):
        d.stone_mesh(58.8, 34.4, 8.6, 7.8)
        d.label(52, 42.3, 19.8, 3.4, "3D mesh")
    for x, w, action in ((18,15,"Generate"), (36,15,"Segment"),
                         (55.8,18,"Reconstruct")):
        d.label(x-w/2, 30.05, w, 3.8, action)
        d.arrow(x-2.25, 38.3, 4.5)


def agentic(d):
    d.panel(76.5, 50.5, "d", "Agentic systems", "F8F4FA", "C8B5CE")
    d.node(3, 11, 17, 5.4, "Drawings", "C8B5CE")
    d.node(3, 21, 17, 9.2, "Agent\nSet geometry", PURPLE, "EEE4F2")
    d.node(26, 8.1, 17, 5.4, "Codes", "C8B5CE")
    with d.group("Parametric model of the construction catwalk"):
        d.box(24, 17, 21, 13.4, WHITE, "C8B5CE")
        d.label(24, 17.3, 21, 6.2, "Parametric\ncatwalk")
        d.catwalk(26.4, 24.5, 16.2, 3.3)
    d.node(49, 13.1, 20, 9.3, "Combine loads\nDead + wind\n+ construction", "C8B5CE")
    with d.group("Structural analysis and deflection response"):
        d.box(49, 24, 20, 8.6, WHITE, "C8B5CE")
        d.label(49, 24, 20, 4.1, "Analyze")
        d.line(51, 29.1, 67, 29.1, STEEL, .5, dash=True)
        d.path([(51,29.1),(55,29.8),(59,30.6),(63,29.8),(67,29.1)], PURPLE)
    d.node(49, 37.1, 20, 5.0, "Code check", PURPLE)
    d.node(22, 36.4, 18, 6.4, "Checked\ncatwalk", GREEN, "E6F2E8")

    # Drawings and codes supply the agent. Geometry and loads enter analysis.
    d.line(26,10.8,22,10.8,STEEL,.65)
    d.line(22,10.8,22,18.6,STEEL,.65)
    d.line(22,18.6,16.8,18.6,STEEL,.65)
    d.line(16.8,18.6,16.8,21,STEEL,.65,arrow=True)
    d.line(11.5,16.4,11.5,21,PURPLE,.75,arrow=True)
    d.arrow(20,25.6)
    d.arrow(45,26.2)
    d.line(59,22.4,59,24,PURPLE,.75,arrow=True)
    d.line(59,32.6,59,37.1,PURPLE,.75,arrow=True)
    d.label(45,32.7,13.5,3.8,"Deflection")

    # A separate control path invokes analysis.
    d.line(20,29,22,29,PURPLE,.8,dash=True)
    d.line(22,29,22,33,PURPLE,.8,dash=True)
    d.line(22,33,47,33,PURPLE,.8,dash=True)
    d.line(47,33,47,30.6,PURPLE,.8,dash=True)
    d.line(47,30.6,49,30.6,PURPLE,.8,arrow=True)
    d.label(22.5, 33.1, 20.5, 3.5, "Run analysis")

    # One code source branches to load combination and compliance checking.
    d.line(43,10.8,70.5,10.8,STEEL,.65)
    d.line(59,10.8,59,13.1,STEEL,.65,arrow=True)
    d.dot(59,10.8,.85,STEEL)
    d.line(70.5,10.8,70.5,39.6,STEEL,.65)
    d.line(70.5,39.6,69,39.6,STEEL,.65,arrow=True)

    d.line(49,39.6,40,39.6,GREEN,.8,arrow=True)
    d.label(40,40,8.5,3.5,"Pass")
    d.line(59,42.1,59,44.2,RED,.8)
    d.line(59,44.2,11.5,44.2,RED,.8)
    d.line(11.5,44.2,11.5,30.2,RED,.8,arrow=True)
    d.label(60,42.2,8,3.5,"Fail")


def main():
    presentation = Presentation()
    presentation.slide_width = Mm(150)
    presentation.slide_height = Mm(98)
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    drawing = Drawing(slide)
    for name, draw in (("Logic-based models", logic), ("Discriminative models", discriminative),
                       ("Generative models", generative), ("Agentic systems", agentic)):
        with drawing.group(name):
            draw(drawing)
    presentation.save(Path(__file__).resolve().with_name("figure.pptx"))


if __name__ == "__main__":
    main()
