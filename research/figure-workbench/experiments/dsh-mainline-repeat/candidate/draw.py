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
    blue, green, purple = "456A83", "55765A", "795987"

    def unit(parent, x, y, w, h, title, role, *, contents=None):
        group = parent.add_group_shape()
        group.name = title.replace("\n", " ")
        box = node(f, group.shapes, x, y, w, h, title if contents is None else "", role)
        box.name = "Unit boundary"
        if contents:
            contents(group.shapes)
        return group.shapes, box

    def route(name, points, start=None, end=None, *, parent=None, caption=None,
              dashed=False, main=False, ink="454545", arrow=True):
        if parent is None:
            group = f.slide.shapes.add_group_shape()
            group.name = name
            parent = group.shapes
        # Bind each bend to a shared, invisible connection site so the path
        # remains joined when a visible endpoint is repositioned.
        joints = [start]
        for x, y in points[1:-1]:
            anchor = parent.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), 0, 0)
            anchor.name = f"{name} bend"
            anchor.fill.background()
            anchor.line.fill.background()
            joints.append((anchor, 0))
        joints.append(end)
        for i in range(len(points) - 1):
            f.line(points[i:i + 2], name=name, parent=parent,
                   start=joints[i], end=joints[i + 1],
                   dashed=dashed, weight=1.18 if main else .65, ink=ink,
                   arrow=arrow and i == len(points) - 2)
        if caption:
            label(parent, *caption, center=True)

    p, information = f.panel(4, 7, 37, 22, "Engineering inputs", "information")
    f.sketch(p, "Bridge and measured response", 6.5, 17.5, [
        [(0, 3), (11, 3)], [(1, 3), (3, 0), (8, 0), (10, 3)],
        [(4, 0), (4, 3)], [(7, 0), (7, 3)], [(2, 3), (2, 9), (0, 9)],
        [(9, 3), (9, 9), (11, 9)], [(3.5, 6), (4.5, 6), (5.5, 5), (6.5, 7), (7.5, 6)],
    ], ink=blue)
    label(p, 18.5, 14.5, 21.5, 13, "Observations\nMeasurements\nDrawings\nProject records")

    rep, representation = f.panel(4, 34, 37, 48, "Engineering\nrepresentations",
                                     "representation", title_height=8)
    rep_units = []
    for y, glyph, value in [
        (45, "trace", "Signals and\nfeatures"),
        (56, "graph", "Linked\nrecords"),
        (67, "mesh", "Geometry /\nscenarios"),
    ]:
        def rep_contents(shapes):
            f.glyph(shapes, glyph, 8, y + 2.2)
            label(shapes, 17.5, y, 17.2, 9, value)

        rep_units.append(unit(rep, 6.5, y, 29, 9, value, "representation",
                              contents=rep_contents))
    signal_group, _ = rep_units[0]
    geometry_group, geometry = rep_units[2]
    indicator_out = port(f, rep, 41, 46.5, "Direct indicators outlet", "representation", "right")
    model_out = port(f, rep, 41, 56, "Aggregated model inputs", "representation", "right")
    geometry_in = port(f, rep, 41, 76, "Generated geometries and scenarios",
                       "representation", "right")
    revision_in = port(f, rep, 21, 82, "Model revision inlet", "representation", "bottom")
    signal_tap = port(f, signal_group, 35.5, 46.5, "Signal indicator tap", "representation", "right")
    geometry_tap = port(f, geometry_group, 35.5, 74, "Candidate geometry inlet", "representation", "right")
    for y, box in zip((49.5, 60.5, 71.5), (box for _, box in rep_units)):
        route("Representation contribution", [(35.5, y), (37.5, y)],
              (box, 3), parent=rep, ink=blue, arrow=False)
    route("Representation aggregation", [(37.5, 49.5), (37.5, 71.5)],
          parent=rep, ink=blue, arrow=False)
    route("Aggregated representations", [(37.5, 56), (41, 56)],
          end=model_out, parent=rep, ink=blue, arrow=False)
    route("Signal indicators", [(35.5, 46.5), (41, 46.5)], signal_tap, indicator_out,
          parent=rep, ink=blue, arrow=False)
    route("Apply generated geometry", [(41, 76), (38.5, 76), (38.5, 74), (35.5, 74)],
          geometry_in, geometry_tap, parent=rep, ink=blue)
    route("Revise geometry or scenario", [(21, 82), (21, 76)], revision_in, (geometry, 2),
          parent=rep, ink=blue, dashed=True)

    req, _ = f.panel(52, 19, 54, 13, "Objectives and requirements", "requirements")
    label(req, 54, 25.6, 50, 4, "Goals, specifications and codes")
    setup_out = port(f, req, 57, 32, "Model setup requirements", "requirements", "bottom")
    criteria_out = port(f, req, 106, 27, "Check requirements", "requirements", "right")

    comp, _ = f.panel(55, 38, 51, 44, "", "computation")
    f.slide.shapes[-1].name = "Models and computation"
    label(comp, 59, 39, 44, 6, "Models and computation", size=9.3, bold=True)
    sketches = [
        ("Analysis and\nsimulation", [
            [(0, 4), (19, 4)], [(1, 4), (2.5, 6), (4, 4)],
            [(15, 4), (16.5, 6), (18, 4)],
            [(2.5, 4), (6, 5.6), (9.5, 6.1), (13, 5.6), (16.5, 4)],
            *[[(x, 0), (x, 3), (x - .8, 2.1)] for x in (6, 9.5, 13)],
            *[[(x, 3), (x + .8, 2.1)] for x in (6, 9.5, 13)],
        ]),
        ("Estimation and\nprediction", [
            [(0, 0), (0, 6), (19, 6)],
            [(1, 4.9), (3, 3), (5, 3.7), (7.5, 2), (9.8, 2.8), (11.2, 1.8)],
            [(12, 1.45), (13.6, 1.15)], [(14.4, 1.12), (16, 1.45)],
            [(16.8, 1.34), (18.4, .5)],
        ]),
        ("Candidate or\nscenario synthesis", [
            [(0, 6), (19, 6)], [(0, 6), (4, 2), (15, 2), (19, 6)],
            [(0, 6), (9.5, .5), (19, 6)], [(4, 2), (4, 6)], [(15, 2), (15, 6)],
        ]),
    ]
    comp_units = []
    for y, (title, paths) in zip((45.5, 56.5, 71.5), sketches):
        def computation_contents(shapes):
            f.sketch(shapes, title.replace("\n", " ") + " sketch", 62, y + 1.4,
                     [[(x * .78, dy) for x, dy in path] for path in paths])
            label(shapes, 77.3, y, 24.3, 9, title, center=True)

        comp_units.append(unit(comp, 60, y, 42, 9, title, "computation",
                               contents=computation_contents))
    (_, analysis), (_, prediction), (generation_group, generation) = comp_units
    model_in = port(f, comp, 55, 56, "Model inputs and context", "computation", "left")
    setup_in = port(f, comp, 57, 38, "Model setup and load combinations", "computation", "top")
    evidence_out = port(f, comp, 106, 51.5, "Calculated and predicted evidence", "computation", "right")
    candidate_out = port(f, comp, 55, 76, "Candidate output", "computation", "left")
    generation_input = port(f, generation_group, 60, 73.5, "Generation input", "computation", "left")
    _, tool = unit(comp, 70, 66, 30, 4.5, "Rerun or switch tool", "computation")
    rerun_in = port(f, comp, 106, 68.25, "Repeat computation inlet", "computation", "right")
    route("Model selection and input distribution", [(57, 38), (57, 73.5)],
          setup_in, parent=comp, ink=green, arrow=False)
    route("Model inputs", [(55, 56), (57, 56)], model_in,
          parent=comp, ink=green, arrow=False)
    for y, target in [(50, (analysis, 1)), (61, (prediction, 1)), (73.5, generation_input)]:
        route("Task-dependent computation input", [(57, y), (60, y)],
              end=target, parent=comp, ink=green)
    for y, box in [(50, analysis), (61, prediction)]:
        route("Calculation evidence outlet", [(102, y), (104, y)], (box, 3),
              parent=comp, ink=green, arrow=False)
    route("Calculation evidence collection", [(104, 50), (104, 61)],
          parent=comp, ink=green, arrow=False)
    route("Collected model evidence", [(104, 51.5), (106, 51.5)], end=evidence_out,
          parent=comp, ink=green, arrow=False)
    route("Generated geometry outlet", [(60, 76), (55, 76)], (generation, 1), candidate_out,
          parent=comp, ink=green, arrow=False)
    route("Repeat or change tool", [(106, 68.25), (100, 68.25)], rerun_in, (tool, 3),
          parent=comp, ink=green, dashed=True)
    route("Re-enter computation selection", [(70, 68.25), (57, 68.25)], (tool, 1),
          parent=comp, ink=green, dashed=True)

    check, _ = f.panel(114, 19, 32, 57, "", "checks")
    f.slide.shapes[-1].name = "Engineering checks"
    label(check, 115.6, 20.2, 28, 5, "Engineering checks", size=8.25, bold=True)
    _, criteria = unit(check, 119.5, 29, 21, 8, "Check criteria", "checks")
    criteria_in = port(f, check, 114, 27, "Requirements inlet", "checks", "left")
    _, compare = unit(check, 118, 45, 24, 13, "Evaluate\nevidence", "checks")
    indicator_in = port(f, check, 144.5, 19, "Direct indicators inlet", "checks", "top")
    status_group, status = unit(check, 117, 63, 26, 10, "Compliance or\ncondition status", "checks")
    recheck_tap = port(f, status_group, 117, 66, "Repeat tool branch", "checks", "left")
    revision_tap = port(f, status_group, 117, 71, "Model revision branch", "checks", "left")
    recheck_out = port(f, check, 114, 66, "Repeat calculation outlet", "checks", "left")
    revision_out = port(f, check, 114, 71, "Model revision outlet", "checks", "left")
    status_out = port(f, check, 130, 76, "Assessment outlet", "checks", "bottom")
    route("Requirements to criteria node", [(114, 27), (130, 27), (130, 29)],
          criteria_in, (criteria, 0), parent=check, ink=purple)
    route("Apply check criteria", [(130, 37), (130, 45)],
          (criteria, 2), (compare, 0), parent=check, ink=purple)
    route("Evaluate direct indicators", [(144.5, 19), (144.5, 51.5), (142, 51.5)],
          indicator_in, (compare, 3), parent=check, ink=purple)
    route("Assessment result", [(130, 58), (130, 63)],
          (compare, 2), (status, 0), parent=check, ink=purple)
    for y, source, target in [(66, recheck_tap, recheck_out), (71, revision_tap, revision_out)]:
        route("Conditional feedback lead", [(117, y), (114, y)], source, target,
              parent=check, ink=purple, dashed=True, arrow=False)
    route("Assessment outcome lead", [(130, 73), (130, 76)], (status, 2), status_out,
          parent=check, ink=purple, arrow=False)

    decision_group, decision = f.panel(114, 81, 32, 10, "Decision support", "decision")
    label(decision_group, 116, 86.3, 28, 4, "Alerts or advice")

    route("Information to representations", [(22.5, 29), (22.5, 34)],
          (information, 2), (representation, 0), main=True)
    route("Representations to computation", [(41, 56), (55, 56)], model_out, model_in,
          caption=(41.2, 49, 13.6, 6, "Model\ninputs"), main=True)
    route("Calculated evidence to checks", [(106, 51.5), (118, 51.5)], evidence_out,
          (compare, 1), main=True)
    route("Assessment to decision", [(130, 76), (130, 81)], status_out,
          (decision, 0), main=True)
    route("Requirements to setup", [(57, 32), (57, 38)], setup_out, setup_in,
          caption=(59, 33, 21, 4, "Model setup"), ink="826B38")
    route("Requirements to checks", [(106, 27), (114, 27)], criteria_out, criteria_in,
          ink="826B38", arrow=False)
    route("Direct indicators", [(41, 46.5), (46, 46.5), (46, 13), (144.5, 13), (144.5, 19)],
          indicator_out, indicator_in, caption=(78, 8, 33, 4, "Direct indicators"),
          ink=blue, arrow=False)
    route("Generated candidates to representation", [(55, 76), (41, 76)], candidate_out,
          geometry_in, caption=(41.1, 68.8, 13.8, 6, "Generated\ninputs"),
          ink=green, arrow=False)
    route("Recheck returns to computation", [(114, 66), (110, 66), (110, 68.25), (106, 68.25)],
          recheck_out, rerun_in, dashed=True, arrow=False)
    route("Status to model or geometry revision", [(114, 71), (111.5, 71), (111.5, 86), (21, 86), (21, 82)],
          revision_out, revision_in, dashed=True,
          caption=(30, 82.3, 27, 3.5, "Model revision"), arrow=False)

    legend = f.slide.shapes.add_group_shape()
    legend.name = "Line legend"
    for x, value, dashed in [(25, "Information flow", False),
                             (62, "Conditional feedback", True)]:
        f.line([(x, 90.5), (x + 6, 90.5)], name=value, parent=legend.shapes, dashed=dashed)
        label(legend.shapes, x + 8, 88.5, 35, 4, value)
    f.save()


if __name__ == "__main__":
    draw()
