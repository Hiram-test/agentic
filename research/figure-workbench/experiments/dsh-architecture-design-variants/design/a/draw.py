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

    def save(self):
        self.deck.save(Path(__file__).with_name("figure.pptx"))


def draw():
    f = Figure(94)
    label = f.label
    p = f.panel(4, 24, 30, 28, "Engineering\ninformation", "information",
                title_height=8)
    label(p, 6, 35, 26, 7, "Observations and\nmeasurements")
    label(p, 6, 43, 26, 7, "Drawings and\nproject records")

    p = f.panel(41, 24, 35, 28, "Engineering\nrepresentations", "representation",
                title_height=8)
    for y, glyph, value in [(34, "trace", "Signals, features"),
                             (40, "mesh", "Geometry"),
                             (46, "graph", "Linked records")]:
        f.glyph(p, glyph, 43, y)
        label(p, 52.5, y, 23, 5, value)

    p = f.panel(82, 24, 58, 28, "Models and computation", "computation")
    for y, value in [(31, "Structural analysis and simulation"),
                     (37.5, "Estimation and prediction"),
                     (44, "Geometry or scenario generation")]:
        label(p, 85, y, 52, 6, value)

    p = f.panel(82, 4, 62, 13, "Objectives and requirements", "requirements")
    label(p, 84, 10.5, 58, 5, "Engineering goals, specifications and codes")

    p = f.panel(81, 67, 35, 20, "Engineering checks", "checks")
    label(p, 83, 74, 31, 10, "Compliance and\ncondition assessment")

    p = f.panel(122, 67, 24, 20, "Decision\nsupport", "decision",
                title_height=8, heading=9)
    label(p, 124, 76.5, 21, 9, "Alerts and\naction advice")

    f.line([(34, 36), (41, 36)], name="Information to representations", weight=0.9)
    f.line([(76, 35), (82, 35)], name="Representations to computation", weight=0.9)
    f.line([(82, 47), (76, 47)], name="Generated geometry or scenario to representations")
    f.line([(96, 17), (96, 24)], name="Objectives and requirements to model setup")
    f.line([(144, 11), (147, 11), (147, 60), (111, 60), (111, 67)],
           name="Objectives and requirements to check criteria")
    f.line([(92, 52), (92, 67)], name="Computed evidence to checks", weight=0.9)
    f.line([(63, 52), (63, 73), (81, 73)], name="Direct indicators to checks")
    label(f.slide.shapes, 64.5, 68, 18, 4, "Indicators")
    f.line([(116, 75), (122, 75)], name="Check outcome to decision support", weight=0.9)
    f.line([(101, 67), (101, 52)], name="Checks to repeat analysis", dashed=True)
    label(f.slide.shapes, 102.5, 54, 21, 4, "Recheck")
    f.line([(90, 87), (90, 89), (48, 89), (48, 52)],
           name="Checks to model revision", dashed=True)
    label(f.slide.shapes, 51, 84.3, 28, 4, "Model revision")
    legend = f.slide.shapes.add_group_shape()
    legend.name = "Line legend"
    for y, value, dashed in [(71, "Information flow", False),
                              (78, "Conditional feedback", True)]:
        f.line([(4, y + 2), (12, y + 2)], name=value,
               parent=legend.shapes, dashed=dashed)
        label(legend.shapes, 14, y, 33, 4, value)
    f.save()


if __name__ == "__main__":
    draw()
