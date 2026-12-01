from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


def color(hex_value):
    return RGBColor.from_string(hex_value)


class Figure:
    palette = {
        "information": ("EDF4FA", "7393AD"),
        "representation": ("E5F1F8", "688CA8"),
        "computation": ("EAF3E8", "70916D"),
        "requirements": ("FBF3DC", "A28A52"),
        "checks": ("F3EBF5", "92799E"),
        "decision": ("F5EDF6", "92799E"),
    }

    def __init__(self, height):
        self.deck = Presentation()
        self.deck.slide_width = Mm(150)
        self.deck.slide_height = Mm(height)
        self.slide = self.deck.slides.add_slide(self.deck.slide_layouts[6])

    @staticmethod
    def clear_theme_style(shape):
        style = shape._element.find(
            "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
        )
        if style is not None:
            shape._element.remove(style)

    def line(self, points, *, name, parent=None, arrow=True, dashed=False,
             ink="454545", weight=0.65):
        shapes = self.slide.shapes if parent is None else parent
        if len(points) > 2 and parent is None:
            group = shapes.add_group_shape()
            group.name = name
            shapes = group.shapes
        for index, ((x, y), (u, v)) in enumerate(zip(points, points[1:])):
            segment = shapes.add_connector(
                MSO_CONNECTOR.STRAIGHT, Mm(x), Mm(y), Mm(u), Mm(v)
            )
            self.clear_theme_style(segment)
            segment.name = f"{name} ({index + 1})"
            segment.line.color.rgb = color(ink)
            segment.line.width = Pt(weight)
            if dashed:
                segment.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            if arrow and index == len(points) - 2:
                head = OxmlElement("a:tailEnd")
                head.set("type", "triangle")
                segment.line._get_or_add_ln().append(head)

    def label(self, parent, x, y, w, h, value, *, size=8, bold=False, center=False):
        shape = parent.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
        shape.name = value.replace("\n", " ")
        frame = shape.text_frame
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        frame.word_wrap = False
        for index, text in enumerate(value.split("\n")):
            paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
            paragraph.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
            paragraph.space_before = paragraph.space_after = Pt(0)
            paragraph.line_spacing = Pt(size + 0.8)
            run = paragraph.add_run()
            run.text = text
            run.font.name = "Liberation Sans"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color("222222")

    def panel(self, x, y, w, h, title, role, *, title_height=6, heading=9.3):
        group = self.slide.shapes.add_group_shape()
        group.name = title.replace("\n", " ")
        shapes = group.shapes
        box = shapes.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
        self.clear_theme_style(box)
        box.name = "Module boundary"
        fill, outline = self.palette[role]
        box.fill.solid()
        box.fill.fore_color.rgb = color(fill)
        box.line.color.rgb = color(outline)
        box.line.width = Pt(0.8)
        self.label(shapes, x + 2, y + 1, w - 4, title_height, title,
                   size=heading, bold=True)
        return shapes

    def glyph(self, parent, kind, x, y):
        paths = {
            "trace": [[(0, 3.6), (1.6, 3.6), (2.9, 1.1), (4.1, 4.9),
                       (5.4, 2.1), (6.7, 3.1), (8.1, 1.5)]],
            "mesh": [[(0, 4.6), (8, 4.6), (6, 1), (2, 1), (0, 4.6)],
                     [(0, 4.6), (4, 4.6), (2, 1)],
                     [(4, 4.6), (6, 1)]],
            "graph": [[(1, 2.6), (4, 0.9), (7, 3.9), (1, 2.6)]],
        }
        group = parent.add_group_shape()
        group.name = {"trace": "Signal trace", "mesh": "Structural mesh",
                      "graph": "Component links"}[kind]
        for path in paths[kind]:
            self.line([(x + a, y + b) for a, b in path],
                      name=kind, parent=group.shapes, arrow=False, ink="456A83")
        if kind == "graph":
            for a, b in [(1, 2.6), (4, 0.9), (7, 3.9)]:
                node = group.shapes.add_shape(
                    MSO_SHAPE.OVAL, Mm(x + a - .58), Mm(y + b - .58), Mm(1.16), Mm(1.16)
                )
                self.clear_theme_style(node)
                node.fill.solid()
                node.fill.fore_color.rgb = color("456A83")
                node.line.fill.background()
        parent._recalculate_extents()

    def sketch(self, parent, name, x, y, paths, ink="55765A"):
        group = parent.add_group_shape()
        group.name = name
        for path in paths:
            self.line([(x + a, y + b) for a, b in path], name=name,
                      parent=group.shapes, arrow=False, ink=ink)
        parent._recalculate_extents()

    def save(self):
        self.deck.save(Path(__file__).with_name("figure.pptx"))


def draw():
    f = Figure(94)
    label = f.label
    slide = f.slide.shapes

    p = f.panel(4, 4, 40, 24, "Engineering\ninformation", "information",
                title_height=8)
    f.sketch(p, "Bridge deck and observation points", 7, 13, [
        [(0, 4), (12, 4)], [(1, 4), (3, 1), (9, 1), (11, 4)],
        [(4, 1), (4, 4)], [(8, 1), (8, 4)],
        [(2, 4), (2, 9), (0, 9)], [(10, 4), (10, 9), (12, 9)],
        [(4, 5.7), (5.1, 5.7), (6, 4.8), (7, 6.5), (8, 5.7)],
    ], ink="456A83")
    label(p, 21, 11.5, 22, 6.6, "Observations,\nmeasurements")
    label(p, 21, 19, 22, 6.6, "Drawings,\nproject records")

    p = f.panel(4, 35, 40, 33, "Engineering\nrepresentations", "representation",
                title_height=9)
    for y, glyph, value in [(46, "trace", "Signals and features"),
                            (53, "graph", "Linked records"),
                            (60, "mesh", "Geometry and\nscenarios")]:
        f.glyph(p, glyph, 6.5, y)
        label(p, 16, y - 1, 27, 7, value)

    p = f.panel(62, 4, 84, 13, "Objectives and requirements", "requirements")
    label(p, 64, 10.6, 80, 4.6, "Engineering goals, specifications and codes")

    p = f.panel(62, 27, 43, 41, "Models and computation", "computation")
    f.sketch(p, "Loaded span and deflected shape", 65, 36, [
        [(0, 2), (8, 2)], [(0, 2), (1, 4), (2, 2)],
        [(6, 2), (7, 4), (8, 2)],
        [(1, 2), (3, 3.5), (5, 3.5), (7, 2)],
        [(4, 0), (4, 1.5)], [(3.3, .8), (4, 1.5), (4.7, .8)],
    ])
    label(p, 75, 34.5, 25, 7, "Structural analysis\nand simulation")
    f.sketch(p, "Observed and predicted response trace", 65, 47, [
        [(0, 0), (0, 5), (8, 5)],
        [(0.6, 3.9), (2, 2.5), (3, 3.2), (4.6, 2.1)],
        [(5.1, 1.9), (6, 1.5)], [(6.6, 1.2), (7.7, .5)],
    ])
    label(p, 75, 45.5, 25, 7, "Estimation and\nprediction")
    f.sketch(p, "Analysis and prediction output bracket", 100.5, 38, [
        [(0, 0), (2, 0), (2, 11), (0, 11)], [(2, 5.5), (4.5, 5.5)],
    ], ink="454545")
    f.sketch(p, "Alternative structural geometries", 65, 59, [
        [(0, 4), (8, 4)], [(0, 4), (4, 0), (8, 4)],
        [(0, 4), (2, 2.4), (6, 2.4), (8, 4)],
    ])
    label(p, 75, 57.5, 27, 7, "Candidate and\nscenario generation")
    f.line([(64.8, 62), (62, 62)], name="Generation branch output", parent=p,
           arrow=False)

    p = f.panel(122, 27, 24, 42, "Engineering\nchecks", "checks", title_height=9)
    label(p, 124, 40, 20, 6, "Compliance")
    label(p, 124, 50, 20, 8, "Condition\nassessment")

    p = f.panel(122, 75, 24, 16, "Decision\nsupport", "decision",
                heading=8.8, title_height=7.5)
    label(p, 124, 83.5, 20, 6.5, "Alerts and\naction advice")

    f.line([(24, 28), (24, 35)], name="Information to representations", weight=.85)
    f.line([(44, 39), (62, 39)], name="Representations to model inputs", weight=.85)
    label(slide, 44, 34, 18, 4, "Model inputs", center=True)
    f.line([(62, 62), (44, 62)], name="Generated candidates to geometry and scenarios")
    label(slide, 44, 52.5, 18, 8, "Generated\ncandidates", center=True)

    f.line([(83, 17), (83, 27)], name="Requirements to model setup")
    label(slide, 85, 19.5, 26, 4.5, "Model setup")
    f.line([(133, 17), (133, 27)], name="Requirements to check criteria")
    label(slide, 116, 19.5, 15, 4.5, "Criteria", center=True)

    f.line([(105, 43.5), (122, 43.5)], name="Analysis and prediction evidence to checks",
           weight=.85)
    label(slide, 105, 34.5, 17, 8, "Results or\npredictions", center=True)
    f.line([(39, 68), (39, 74), (111, 74), (111, 59), (122, 59)],
           name="Direct indicators to checks")
    label(slide, 67, 69.4, 25, 4.2, "Direct indicators")
    f.line([(135, 69), (135, 75)], name="Check outcome to decision support", weight=.85)

    f.line([(122, 51), (105, 51)], name="Checks to repeat analysis", dashed=True)
    label(slide, 105, 51.8, 17, 4.2, "Recheck", center=True)
    f.line([(122, 65), (117, 65), (117, 84), (30, 84), (30, 68)],
           name="Checks to model revision", dashed=True)
    label(slide, 55, 79, 33, 4.5, "Model revision")

    legend = slide.add_group_shape()
    legend.name = "Line legend"
    for x, value, dashed in [(4, "Information flow", False),
                              (48, "Conditional feedback", True)]:
        f.line([(x, 89), (x + 7, 89)], name=value,
               parent=legend.shapes, dashed=dashed)
        label(legend.shapes, x + 9, 87, 34, 4, value)
    f.save()


if __name__ == "__main__":
    draw()
