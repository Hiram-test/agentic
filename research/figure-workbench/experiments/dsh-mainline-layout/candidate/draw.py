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

    def link(name, points, start, end, *, caption=None, dashed=False, main=False, crossing=None):
        group = f.slide.shapes.add_group_shape()
        group.name = name
        if crossing:
            f.line(crossing, name="Crossing clearance", parent=group.shapes,
                   arrow=False, ink="FFFFFF", weight=3.4)
        f.line(points, name=name, parent=group.shapes, start=start, end=end,
               dashed=dashed, weight=.95 if main else .65)
        if caption:
            x, y, w, h, value = caption
            label(group.shapes, x, y, w, h, value, center=True)

    p, information = f.panel(4, 4, 39, 25, "Engineering\ninformation", "information", title_height=8)
    f.sketch(p, "Bridge deck and observed response", 7, 13, [
        [(0, 4), (12, 4)], [(1, 4), (3, 1), (9, 1), (11, 4)],
        [(4, 1), (4, 4)], [(8, 1), (8, 4)],
        [(2, 4), (2, 9), (0, 9)], [(10, 4), (10, 9), (12, 9)],
        [(4, 6), (5, 6), (6, 5), (7, 7), (8, 6)],
    ], ink="456A83")
    label(p, 21, 13, 21, 7, "Observations,\nmeasurements")
    label(p, 21, 21, 21, 7, "Drawings,\nproject records")

    p, representation = f.panel(4, 35, 39, 34, "Engineering\nrepresentations",
                                "representation", title_height=8)
    for y, glyph, value in [(45, "graph", "Linked records"),
                            (53, "mesh", "Geometry and scenarios"),
                            (61, "trace", "Signals and features")]:
        f.glyph(p, glyph, 9, y)
        label(p, 19, y - 1, 23, 7, value)
    model_out = port(f, p, 43, 44, "Model inputs and engineering context",
                     "representation", "right")
    geometry_in = port(f, p, 43, 58, "Candidate geometry or scenario input",
                       "representation", "right")
    revision_in = port(f, p, 7, 69, "Geometry and model revision input",
                       "representation", "bottom")
    indicator_out = port(f, p, 30, 69, "Direct indicators from signals and features",
                         "representation", "bottom")
    for name, path in [
        ("Geometry input lead", [(36, 58), (42.55, 58)]),
        ("Geometry revision lead", [(9, 57.6), (7, 57.6), (7, 68.55)]),
        ("Indicators from signals and features", [(30, 66), (30, 68.55)]),
    ]:
        f.line(path, name=name, parent=p, arrow=False, ink="688CA8")

    p, _ = f.panel(66, 4, 74, 13, "Objectives and requirements", "requirements")
    label(p, 68, 10.6, 70, 4.6, "Engineering goals, specifications and codes")
    setup_out = port(f, p, 75, 17, "Model setup requirements", "requirements", "bottom")
    criteria_out = port(f, p, 118.5, 17, "Engineering check criteria", "requirements", "bottom")

    p, _ = f.panel(59, 27, 42, 43, "Models and\ncomputation", "computation", title_height=8)
    setup_in = port(f, p, 75, 27, "Model setup input", "computation", "top")
    model_in = port(f, p, 59, 44, "Model inputs and context", "computation", "left")
    f.sketch(p, "Loaded span and deflected shape", 62, 36, [
        [(0, 2), (9, 2)], [(0, 2), (1, 4), (2, 2)],
        [(7, 2), (8, 4), (9, 2)], [(1, 2), (3, 3.5), (6, 3.5), (8, 2)],
        [(4.5, 0), (4.5, 1.5)], [(3.8, .8), (4.5, 1.5), (5.2, .8)],
    ])
    label(p, 73, 34.5, 24, 7, "Structural analysis\nand simulation")
    f.sketch(p, "Observed and predicted response", 62, 45, [
        [(0, 0), (0, 5), (9, 5)], [(1, 3.9), (2.2, 2.4), (3.3, 3.2), (5, 2.1)],
        [(5.5, 1.9), (6.7, 1.4)], [(7.3, 1.1), (8.7, .5)],
    ])
    label(p, 73, 44, 24, 7, "Estimation and\nprediction")
    f.line([(96.5, 38), (98.5, 38), (98.5, 47.5), (96.5, 47.5)],
           name="Analysis and prediction output bracket", parent=p, arrow=False)
    f.line([(98.5, 44), (100.55, 44)], name="Model evidence lead",
           parent=p, arrow=False)
    evidence_out = port(f, p, 101, 44, "Calculated or predicted results",
                        "computation", "right")
    f.sketch(p, "Alternative structural geometries", 63, 55, [
        [(0, 3), (8, 3), (4, 0), (0, 3)], [(0, 3), (2, 1.8), (6, 1.8), (8, 3)],
    ])
    label(p, 73, 54.5, 26, 7, "Candidate and\nscenario generation")
    f.line([(63, 58), (59.45, 58)], name="Generated candidate lead",
           parent=p, arrow=False, ink="55765A")
    candidates_out = port(f, p, 59, 58, "Generated candidate output", "computation", "left")
    tool = node(f, p, 75, 63, 26, 5, "Select tool or rerun", "computation")

    p, _ = f.panel(117, 27, 29, 43, "Engineering\nchecks", "checks", title_height=8)
    criteria = node(f, p, 121, 35.5, 21, 5, "Criteria", "checks")
    evidence = node(f, p, 117, 41.5, 23, 5, "Model evidence", "checks")
    indicators = node(f, p, 117, 49, 23, 5, "Direct indicators", "checks")
    status = node(f, p, 121, 57, 21, 9, "Compliance /\ncondition status", "checks")
    for name, path in [
        ("Evidence comparison", [(140, 44), (143.8, 44), (143.8, 55),
                                 (131.5, 55), (131.5, 57)]),
        ("Direct indicator comparison", [(140, 51.5), (143.8, 51.5)]),
        ("Applicable criteria for comparison", [(142, 38), (143.8, 38),
                                                (143.8, 44)]),
        ("Recheck and revision leads", [(121, 61.5), (119.4, 61.5),
                                        (119.4, 65.5), (117.45, 65.5)]),
        ("Model revision lead", [(119.4, 65.5), (119.4, 68.5), (117.45, 68.5)]),
        ("Assessment output lead", [(131.5, 66), (131.5, 69.55)]),
    ]:
        f.line(path, name=name, parent=p, arrow=False, ink="795987")
    revision_out = port(f, p, 117, 68.5, "Conditional model revision output", "checks", "left")
    recheck_out = port(f, p, 117, 65.5, "Conditional recheck output", "checks", "left")
    status_out = port(f, p, 131.5, 70, "Assessment outcome for decision", "checks", "bottom")

    p, decision = f.panel(117, 75, 29, 16, "Decision\nsupport", "decision", title_height=8)
    label(p, 119, 85, 25, 5, "Alerts or advice")

    link("Information to representations", [(23.5, 29), (23.5, 35)],
         (information, 2), (representation, 0), main=True)
    link("Representations to model inputs", [(43, 44), (59, 44)], model_out, model_in,
         caption=(43, 38.5, 16, 4, "Model inputs"), main=True)
    link("Generated candidates to geometry and scenarios", [(59, 58), (43, 58)],
         candidates_out, geometry_in, caption=(43, 48.5, 16, 8, "Generated\ncandidates"))
    link("Requirements to model setup", [(75, 17), (75, 27)], setup_out, setup_in,
         caption=(76, 19, 19, 5, "Model setup"))
    link("Requirements to check criteria", [(118.5, 17), (118.5, 38), (121, 38)],
         criteria_out, (criteria, 1))
    link("Analysis and prediction evidence to checks", [(101, 44), (117, 44)],
         evidence_out, (evidence, 1), main=True)
    link("Checks to repeat or select a tool", [(117, 65.5), (101, 65.5)],
         recheck_out, (tool, 3), dashed=True)
    # A short white underlay marks the crossing as a non-junction.
    link("Direct indicators to checks", [(30, 69), (30, 75), (109, 75), (109, 51.5),
                                        (117, 51.5)], indicator_out, (indicators, 1),
         caption=(52, 70.5, 27, 4, "Direct indicators"),
         crossing=[(109, 64.45), (109, 66.55)])
    link("Check outcome to decision support", [(131.5, 70), (131.5, 75)],
         status_out, (decision, 0), main=True)
    link("Checks to representation revision", [(117, 68.5), (114, 68.5), (114, 84),
                                               (7, 84), (7, 69)], revision_out, revision_in,
         caption=(43, 79, 32, 4.5, "Model revision"), dashed=True)

    legend = f.slide.shapes.add_group_shape()
    legend.name = "Line legend"
    for x, value, dashed in [(12, "Information flow", False),
                             (48, "Conditional feedback", True)]:
        f.line([(x, 90), (x + 6, 90)], name=value, parent=legend.shapes, dashed=dashed)
        label(legend.shapes, x + 8, 88, 35, 4, value)
    f.save()


if __name__ == "__main__":
    draw()
