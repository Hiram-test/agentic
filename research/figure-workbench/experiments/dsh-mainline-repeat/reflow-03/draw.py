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
             ink="454545", weight=0.65, start=None, end=None):
        shapes = self.slide.shapes if parent is None else parent
        if len(points) > 2 and parent is None:
            group = shapes.add_group_shape()
            group.name = name
            shapes = group.shapes
        for index, ((x, y), (u, v)) in enumerate(zip(points, points[1:])):
            segment = shapes.add_connector(
                MSO_CONNECTOR.STRAIGHT, Mm(x), Mm(y), Mm(u), Mm(v)
            )
            if index == 0 and start:
                segment.begin_connect(*start)
            if index == len(points) - 2 and end:
                segment.end_connect(*end)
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
        return shape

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
        if title:
            self.label(shapes, x + 2, y + 1, w - 4, title_height, title,
                       size=heading, bold=True)
        return shapes, box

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


def node(f, parent, x, y, w, h, title, role):
    shape = parent.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    f.clear_theme_style(shape)
    shape.name = title
    _, outline = f.palette[role]
    shape.fill.solid()
    shape.fill.fore_color.rgb = color("FFFFFF")
    shape.line.color.rgb = color(outline)
    shape.line.width = Pt(.55)
    if title:
        f.label(parent, x, y, w, h, title, center=True)
    return shape


def port(f, parent, x, y, title, role, side):
    # The named connection site is exactly on the panel edge.
    offsets = {"top": (.45, 0, 0), "left": (0, .45, 1),
               "bottom": (.45, .9, 2), "right": (.9, .45, 3)}
    dx, dy, site = offsets[side]
    shape = parent.add_shape(MSO_SHAPE.RECTANGLE, Mm(x - dx), Mm(y - dy), Mm(.9), Mm(.9))
    f.clear_theme_style(shape)
    shape.name = title
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(f.palette[role][1])
    shape.line.fill.background()
    return shape, site


def draw():
    f = Figure(94)
    label = f.label

    def link(name, points, start, end, *, caption=None, dashed=False, main=False):
        group = f.slide.shapes.add_group_shape()
        group.name = name
        f.line(points, name=name, parent=group.shapes, start=start, end=end,
               dashed=dashed, weight=1.05 if main else .65)
        if caption:
            label(group.shapes, *caption, center=True)

    p, information = f.panel(4, 4, 38, 20, "Engineering inputs", "information")
    f.sketch(p, "Bridge and measured response", 6, 12, [
        [(0, 3), (12, 3)], [(1, 3), (3, 0), (9, 0), (11, 3)],
        [(4, 0), (4, 3)], [(8, 0), (8, 3)], [(2, 3), (2, 9), (0, 9)],
        [(10, 3), (10, 9), (12, 9)], [(4, 6), (5, 6), (6, 5), (7, 7), (8, 6)],
    ], ink="456A83")
    label(p, 19, 10.5, 22, 12.5, "Measurements\nand observations\nDrawings and records")

    p, representation = f.panel(4, 30, 38, 43, "Engineering\nrepresentations",
                                "representation", title_height=8)
    for y, glyph, value in [(41, "trace", "Signals and\nfeatures"),
                            (50, "graph", "Linked records"),
                            (61, "mesh", "Geometry and\nscenarios")]:
        f.glyph(p, glyph, 7, y)
        label(p, 18, y - .5, 23, 6.5, value)
    direct_out = port(f, p, 42, 44, "Indicators derived from signals and features",
                      "representation", "right")
    f.line([(36, 44), (41.55, 44)], name="Indicator lead", parent=p,
           arrow=False, ink="688CA8")
    model_out = port(f, p, 42, 53, "Model inputs and context", "representation", "right")
    geometry_in = port(f, p, 42, 64, "Generated geometry or scenario",
                       "representation", "right")
    revision_in = port(f, p, 23, 73, "Geometry and model revision", "representation", "bottom")
    f.line([(23, 72.55), (23, 69.5), (12, 69.5), (12, 65.6)], name="Geometry revision lead",
           parent=p, arrow=True, ink="688CA8")

    p, _ = f.panel(58, 15, 68, 12, "Objectives and requirements", "requirements")
    label(p, 60, 21.4, 64, 4, "Engineering goals, specifications and codes")
    setup_out = port(f, p, 101, 27, "Model setup requirements", "requirements", "bottom")
    criteria_out = port(f, p, 118, 27, "Check criteria", "requirements", "bottom")

    p, _ = f.panel(54, 34, 53, 39, "Models and computation", "computation")
    setup_in = port(f, p, 101, 34, "Model setup and load combinations", "computation", "top")
    model_in = port(f, p, 54, 53, "Engineering representation input", "computation", "left")
    candidates_out = port(f, p, 54, 64, "Candidate generation output", "computation", "left")
    evidence_out = port(f, p, 107, 53, "Calculated and predicted results", "computation", "right")
    calculation = node(f, p, 57, 42.5, 47, 16, "", "computation")
    calculation.name = "Analysis and prediction"
    f.sketch(p, "Loaded span and deflected shape", 59, 44, [
        [(0, 4), (20, 4)], [(1, 4), (2.5, 6), (4, 4)],
        [(16, 4), (17.5, 6), (19, 4)],
        [(2.5, 4), (5, 5.5), (8, 6.2), (12, 6.2), (15, 5.5), (17.5, 4)],
        [(6, 0), (6, 3), (5.2, 2.1)], [(6, 3), (6.8, 2.1)],
        [(10, 0), (10, 3), (9.2, 2.1)], [(10, 3), (10.8, 2.1)],
        [(14, 0), (14, 3), (13.2, 2.1)], [(14, 3), (14.8, 2.1)],
    ])
    label(p, 58, 51, 22, 6.5, "Analysis and\nsimulation", center=True)
    f.sketch(p, "Observed and predicted response", 82, 44, [
        [(0, 0), (0, 6), (19, 6)],
        [(1, 4.9), (3, 3), (5, 3.7), (7.5, 2), (9.8, 2.8)],
        [(9.8, 2.8), (11.2, 1.8)], [(12, 1.45), (13.6, 1.15)],
        [(14.4, 1.12), (16, 1.45)], [(16.8, 1.34), (18.4, .5)],
    ])
    label(p, 81, 51, 22, 6.5, "Estimation and\nprediction", center=True)
    f.sketch(p, "Alternative structural geometries", 57, 60.5, [
        [(0, 6), (16, 6)], [(0, 6), (4, 2), (12, 2), (16, 6)],
        [(0, 6), (8, .5), (16, 6)], [(4, 2), (4, 6)], [(12, 2), (12, 6)],
    ])
    label(p, 56, 66.7, 24, 6, "Candidate\ngeneration", center=True)
    tool = node(f, p, 81, 65.5, 23, 5, "Rerun / new tool", "computation")
    for name, points in [
        ("Model inputs into calculation", [(54.9, 53), (57, 53)]),
        ("Model setup into calculation", [(101, 34.9), (101, 42.5)]),
        ("Analysis and prediction evidence", [(104, 53), (106.55, 53)]),
        ("Generated geometry or scenario lead", [(57, 64), (54.9, 64)]),
    ]:
        f.line(points, name=name, parent=p, arrow=False, ink="55765A")
    f.line([(92.5, 65.5), (92.5, 58.5)], name="Re-enter analysis or prediction",
           parent=p, arrow=True, ink="55765A", start=(tool, 0))

    p, _ = f.panel(116, 34, 30, 39, "", "checks")
    f.slide.shapes[-1].name = "Engineering checks"
    label(p, 119, 36, 24, 5, "Engineering checks", size=8.1, bold=True, center=True)
    criteria_in = port(f, p, 118, 34, "Applicable criteria", "checks", "top")
    indicator_in = port(f, p, 144, 34, "Direct indicators", "checks", "top")
    label(p, 121, 42, 16, 4, "Criteria")
    f.line([(118, 34.9), (118, 44), (120, 44)], name="Criteria label lead", parent=p, arrow=False,
           ink="795987")
    compare = node(f, p, 119, 50, 24, 6, "Evaluate evidence", "checks")
    evidence_in = port(f, p, 116, 53, "Model evidence for evaluation", "checks", "left")
    for name, points in [
        ("Criteria applied in evaluation", [(122, 46.5), (122, 50)]),
        ("Indicators enter evaluation", [(144, 34.9), (144, 46), (140, 46), (140, 50)]),
        ("Model evidence enters evaluation", [(116.9, 53), (119, 53)]),
    ]:
        f.line(points, name=name, parent=p, ink="795987")
    status = node(f, p, 119, 60, 24, 9, "Compliance /\ncondition status", "checks")
    f.line([(131, 56), (131, 60)], name="Evaluation produces status", parent=p,
           start=(compare, 2), end=(status, 0), ink="795987")
    recheck_out = port(f, p, 116, 64.5, "Conditional recheck", "checks", "left")
    revision_out = port(f, p, 116, 69, "Conditional revision", "checks", "left")
    f.line([(119, 64.5), (117.6, 64.5), (117.6, 69), (116.9, 69)],
           name="Conditional revision lead", parent=p, arrow=False, ink="795987")
    f.line([(119, 64.5), (116.9, 64.5)], name="Conditional recheck lead",
           parent=p, arrow=False, ink="795987")
    status_out = port(f, p, 131, 73, "Assessment outcome", "checks", "bottom")
    f.line([(131, 69), (131, 72.55)], name="Assessment outcome lead", parent=p,
           arrow=False, ink="795987")
    p, decision = f.panel(116, 78, 30, 12, "Decision support", "decision", heading=8.5)
    label(p, 118, 84.4, 26, 4, "Alerts or advice")

    link("Information to representations", [(23, 24), (23, 30)],
         (information, 2), (representation, 0), main=True)
    link("Representations to computation", [(42, 53), (54, 53)], model_out, model_in,
         main=True)
    link("Generated candidates to representation", [(54, 64), (42, 64)],
         candidates_out, geometry_in, caption=(42, 55.5, 12, 6.5, "New\ninputs"))
    link("Requirements to model setup", [(101, 27), (101, 34)], setup_out, setup_in,
         caption=(80, 28.5, 18, 4, "Model setup"))
    link("Requirements to criteria", [(118, 27), (118, 34)], criteria_out, criteria_in)
    link("Direct indicators to evaluation", [(42, 44), (47, 44), (47, 9),
                                             (144, 9), (144, 34)],
         direct_out, indicator_in, caption=(79, 4, 29, 4, "Direct indicators"))
    link("Model evidence to evaluation", [(107, 53), (116, 53)],
         evidence_out, evidence_in, main=True)
    link("Status to decision", [(131, 73), (131, 78)], status_out, (decision, 0), main=True)
    link("Recheck returns to computation", [(116, 64.5), (109, 64.5), (109, 78.5),
                                            (92.5, 78.5), (92.5, 70.5)],
         recheck_out, (tool, 2), dashed=True)
    link("Status to model or geometry revision", [(116, 69), (112, 69), (112, 85),
                                                (23, 85), (23, 73)],
         revision_out, revision_in, dashed=True, caption=(36, 79.5, 31, 4, "Model revision"))

    legend = f.slide.shapes.add_group_shape()
    legend.name = "Line legend"
    for x, value, dashed in [(12, "Information flow", False),
                             (53, "Conditional feedback", True)]:
        f.line([(x, 90), (x + 6, 90)], name=value, parent=legend.shapes, dashed=dashed)
        label(legend.shapes, x + 8, 88, 35, 4, value)
    f.save()


if __name__ == "__main__":
    draw()
