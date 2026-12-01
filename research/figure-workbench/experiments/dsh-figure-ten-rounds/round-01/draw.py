"""Build the editable, single-slide bridge intelligence figure (python-pptx)."""
from contextlib import contextmanager
from pathlib import Path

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
        """Two-lane deck in plan, with cameras, trajectories or linked vehicle weights."""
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
            if mode == "weights":
                self.label(car-3, lane-5.25, 6, 4, ("W₁", "W₂")[index], 8)
        if mode == "sensors":
            self.line(x+w*.54, y, x+w*.54, y+h, GREEN, 1.65)
            for fraction in (.16, .83):
                cx = x+w*fraction
                self.path([(cx-.9, y-1.7), (cx+.9, y-1.7), (cx+2, y+3),
                           (cx-.4, y+3)], BLUE, "C0D7EA", .5, True)
                self.box(cx-1.25, y-2.6, 2.5, 1.35, BLUE, None)

    def stone(self, x, y, size, variant, mesh=False):
        outlines = [
            [(0,.38),(.27,.04),(.75,.08),(1,.49),(.77,.91),(.3,1),(.04,.75)],
            [(0,.54),(.19,.12),(.57,0),(.93,.29),(1,.72),(.62,1),(.15,.88)],
            [(0,.45),(.25,.02),(.83,.14),(1,.51),(.86,.85),(.48,1),(.11,.76)],
        ]
        outer = [(x+size*a,y+size*b) for a,b in outlines[variant]]
        self.path(outer, GREEN, ("E1EFE3" if mesh else "8BAA88"), .65, True)
        if mesh:
            center = (x+size*.52, y+size*.49)
            self.path([center, outer[1], outer[2], outer[3]], None, "BBDDBB", .45, True)
            self.path([center, outer[4], outer[5], outer[6]], None, "A5C8A8", .45, True)
            for px, py in outer:
                self.line(*center, px, py, GREEN, .45)
            self.line(*outer[1], *outer[3], GREEN, .45)
            self.line(*outer[4], *outer[6], GREEN, .45)
        else:
            self.path([outer[1], (x+size*.53,y+size*.29), outer[4], outer[5]],
                      "668968", "BBD4B8", .45, True)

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
        d.track(51, 13, 18, 9, "weights")
        d.label(49,22.2,22,7.2,"Full-span tracks\nwith weights")
    d.arrow(22.6,18.5)
    d.arrow(46.6,18.5)
    d.line(3,30.1,69,30.1,"C8D8DE",.5)
    with d.group("Expansion joint and acoustic waveform"):
        for i in range(3):
            d.box(4+i*2.3, 33.5, 1.5, 4.8, GRAY, STEEL, .55)
        d.path([(12,36),(13.3,36),(14.1,34.4),(15,38),(16.2,32.7),(17.1,37.5),
                (18.2,35.1),(19.5,36),(21.5,36)], BLUE)
        d.label(2,38.7,21,6,"Joint acoustics")
    d.node(27, 32, 19, 11.5, "Classify\n(ConFormer)", "ABC1C9")
    d.node(51, 34, 18, 7.5, "Joint fault", RED, "FBE8EA")
    d.arrow(22.6,37.75)
    d.arrow(46.6,37.75)


def generative(d):
    d.panel(1.5, 50.5, "c", "Generative models", "F3F8F3", "AFC9B0")
    with d.group("Observed vehicle trajectories for calibration"):
        d.track(3, 12, 19, 8.5, "observed")
        d.label(2,21,21,7.5,"Observed\ntrajectories")
    d.node(27, 10.2, 19, 15, "Calibrate\ntraffic model", "AFC9B0")
    with d.group("Simulated load history"):
        d.line(51,20.5,69,20.5,arrow=True)
        d.line(51,20.5,51,10.8,arrow=True)
        d.path([(51,19.7),(52.5,19.7),(54,12.4),(55,19.4),(56,19.4),(57.5,15.2),
                (59,19.4),(60,19.4),(62,11.9),(63.3,15.8),(64.2,19.4),(66,19.4),
                (67,16.4),(68.6,19.4)],GREEN,width=1)
        d.label(51,21,19,7.5,"Simulated\nload history")
    d.arrow(22.6,17.7)
    d.arrow(46.6,17.7)
    d.line(3,29.1,69,29.1,"CDDCCC",.5)
    with d.group("Aggregate images"):
        d.box(4,31.4,16,7.6,"E8EEE7",GREEN,.6)
        d.stone(5,32.6,4.5,0)
        d.stone(10,32.2,5.4,1)
        d.stone(16,35,3.1,2)
        d.label(2,39,21,6.5,"Aggregate\nimages")
    d.node(27, 30.5, 19, 13.5, "Generate\nSegment\nReconstruct", "AFC9B0")
    with d.group("Watertight aggregate meshes"):
        d.stone(50,32.6,5.1,0,True)
        d.stone(56,31,7.5,1,True)
        d.stone(65,33.2,4.5,2,True)
        d.label(48,39,23,5.5,"Watertight meshes")
    d.arrow(22.6,37)
    d.arrow(46.6,37)


def agentic(d):
    d.panel(76.5, 50.5, "d", "Agentic systems", "F8F4FA", "C8B5CE")
    with d.group("Project drawings and code provisions"):
        d.box(3,11.5,15,17,WHITE,"C8B5CE")
        d.label(3,11.8,15,7.2,"Drawings\n+ codes")
        d.catwalk(5.2,20.2,10.6,3)
    with d.group("Parametric model of the construction catwalk"):
        d.box(23,11.5,23,17,WHITE,"C8B5CE")
        d.label(23,11.8,23,7.2,"Parametric\ncatwalk")
        d.catwalk(25.7,20,17.6,4)
        d.line(25.7,27.2,43.3,27.2,PURPLE,.55)
        for x in (25.7,43.3):
            d.line(x,26.4,x,27.9,PURPLE,.55)
    with d.group("Load combinations and structural analysis"):
        d.box(51,11.5,18,17,WHITE,"C8B5CE")
        d.label(51,12.2,18,7.1,"Load combos\nAnalyze")
        for x in (54,58,62,66):
            d.line(x,19.9,x,22.7,PURPLE,.6,arrow=True)
        d.path([(53,23.6),(56.5,24.7),(60,25.2),(63.5,24.7),(67,23.6)],PURPLE)
        d.line(53,23.6,67,23.6,STEEL,.5,dash=True)
    d.node(51,33,18,6.4,"Code check",PURPLE)
    d.node(26,33,16,6.4,"Checked\ncatwalk",GREEN,"E6F2E8")
    d.node(3,33,16,6.4,"Adjust\ngeometry",PURPLE)
    d.arrow(18.5,20)
    d.arrow(46.5,20)
    d.line(60,28.5,60,33,PURPLE,.8,arrow=True)
    d.line(51,36.2,42,36.2,GREEN,.8,arrow=True)
    d.label(42.2,31.9,8.4,3.7,"Pass")
    d.line(60,39.4,60,43.3,RED,.8)
    d.line(60,43.3,11,43.3,RED,.8)
    d.line(11,43.3,11,39.4,RED,.8,arrow=True)
    d.label(61.5,39.5,6.4,3.6,"Fail")
    d.line(11,33,11,30.5,PURPLE,.8)
    d.line(11,30.5,34.5,30.5,PURPLE,.8)
    d.line(34.5,30.5,34.5,28.5,PURPLE,.8,arrow=True)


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
