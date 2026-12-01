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

    def legend(self, x, y):
        group = self.slide.shapes.add_group_shape()
        group.name = "Line legend"
        self.line([(x, y + 2), (x + 8, y + 2)], name="Forward",
                  parent=group.shapes)
        self.label(group.shapes, x + 10, y, 30, 4, "Information flow")
        self.line([(x + 38, y + 2), (x + 46, y + 2)], name="Conditional",
                  parent=group.shapes, dashed=True)
        self.label(group.shapes, x + 48, y, 35, 4, "Conditional feedback")

    def save(self):
        self.deck.save(Path(__file__).with_name("figure.pptx"))


def draw():
    f = Figure(112)
    label = f.label
    p = f.panel(19, 4, 127, 14, "Engineering information", "information")
    label(p, 21, 11, 58, 5, "Observations and measurements")
    label(p, 86, 11, 58, 5, "Drawings and project records")

    p = f.panel(19, 25, 75, 23, "Engineering representations", "representation")
    for x, glyph, value in [(21, "trace", "Signals and\nfeatures"),
                             (45, "mesh", "Structural\ngeometry"),
                             (69, "graph", "Knowledge\ngraphs")]:
        f.glyph(p, glyph, x + 6, 33)
        label(p, x, 38.5, 20, 8, value, center=True)

    p = f.panel(19, 55, 75, 23, "Models and computation", "computation")
    for x, value in [(21, "Geometry or\nscenario\ngeneration"),
                     (46, "Structural\nanalysis and\nsimulation"),
                     (71, "Estimation and\nprediction")]:
        label(p, x, 64, 22, 9, value, center=True)

    p = f.panel(105, 25, 41, 53, "Objectives and\nrequirements", "requirements",
                title_height=9)
    label(p, 108, 37, 34, 6, "Engineering goals")
    label(p, 108, 49, 34, 9, "Specifications and\ncode provisions")
    label(p, 108, 65, 34, 8, "Assessment criteria")

    p = f.panel(38, 87, 68, 16, "Engineering checks", "checks")
    label(p, 40, 94, 64, 6, "Compliance and condition assessment")
    p = f.panel(114, 87, 32, 16, "Decision support", "decision")
    label(p, 116, 94, 28, 7, "Alerts and\nrecommendations")

    f.line([(56, 18), (56, 25)], name="Information to representations", weight=0.9)
    f.line([(56, 48), (56, 55)], name="Representations to computation", weight=0.9)
    f.line([(19, 68), (14, 68), (14, 44), (19, 44)],
           name="Generated geometry or scenario to representations")
    f.line([(105, 59), (94, 59)], name="Objectives and requirements to model setup")
    f.line([(125, 78), (125, 82), (101, 82), (101, 87)],
           name="Objectives and requirements to check criteria")
    f.line([(57, 78), (57, 87)], name="Computed evidence to checks", weight=0.9)
    f.line([(19, 35), (4, 35), (4, 96), (38, 96)], name="Direct indicators to checks")
    label(f.slide.shapes, 7, 97.5, 29, 4.5, "Indicators")
    f.line([(106, 95), (114, 95)], name="Check outcome to decision support", weight=0.9)
    f.line([(70, 87), (70, 78)], name="Checks to repeat analysis", dashed=True)
    label(f.slide.shapes, 72, 79, 22, 5, "Recheck")
    f.line([(44, 87), (44, 83), (9, 83), (9, 40), (19, 40)],
           name="Checks to model revision", dashed=True)
    label(f.slide.shapes, 12, 84, 24, 5, "Model revision")
    f.legend(54, 106)
    f.save()


if __name__ == "__main__":
    draw()
