"""Editable 150 mm framework, redrawn from the approved composition.

Applied Energy Fig. 1 supplies the continuous input/extraction, integration
and output domains, with internal serif headings and restrained arrowheads.
PointNet Fig. 2 informs the shared boundaries around equal child nodes.
SAM 2 Fig. 3 informs the return path outside the forward reading sequence.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm, Pt
from pptx.oxml.ns import qn

INK = '222222'
EDGE = '454545'
BLUE = '32678E'
WATER = 'D9ECF5'
EARTH = '865D47'
VIOLET = '725987'
METAL = 'D6DCE1'
FONT = 'Times New Roman'

# Physical slide coordinates in mm. Every receiving edge is explicit.
ROWS = (17, 30, 43)
ROW_HEIGHT = 11.5
INPUT = (6, 11.25, 28, 42.75)
SCREEN_X, SCREEN_W = 40, 35
REVIEW = (84.5, 16.5, 26, 27)
OUTCOME_X, OUTCOME_W = 118, 27
ARCHIVE = (84.5, 51, 26, 5.5)
FINDINGS = (118, 51, 27, 5.5)
INPUT_SPLIT, MERGE, OUTPUT_SPLIT = 37, 78, 116.5


def rgb(value):
    return RGBColor.from_string(value)


def flat(shape):
    style = shape._element.find(qn('p:style'))
    if style is not None:
        style.find(qn('a:effectRef')).set('idx', '0')


def box(shapes, bounds, fill, *, name, border=None, weight=0.35, radius=0):
    x, y, w, h = bounds
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = name
    flat(shape)
    if radius:
        shape.adjustments[0] = radius / min(w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if border:
        shape.line.color.rgb = rgb(border)
        shape.line.width = Pt(weight)
    else:
        shape.line.fill.background()
    return shape


def label(shapes, text, bounds, size=8.5, *, bold=False, italic=False, left=False):
    frame = shapes.add_textbox(*(Mm(v) for v in bounds)).text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    for index, line in enumerate(text.split('\n')):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = Pt(size * 1.09)
        run = paragraph.add_run()
        run.text = line
        run.font.name = FONT
        run.font.color.rgb = rgb(INK)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic


def stroke(shape, color, width, dash=None):
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    if dash is not None:
        shape.line.dash_style = dash


def freeform(shapes, points, name, fill=None, color=EDGE, width=0.5, dash=None):
    builder = shapes.build_freeform(*points[0], scale=36000/100)
    builder.add_line_segments(points[1:], close=fill is not None)
    shape = builder.convert_to_shape()
    shape.name = name
    flat(shape)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
        shape.line.fill.background()
    else:
        shape.fill.background()
        stroke(shape, color, width, dash)
    return shape


def polygon(shapes, vertices, name, **style):
    return freeform(shapes, [(round(x*100), round(y*100)) for x, y in vertices],
                    name, **style)


def wire(shapes, start, end, name, *, width=0.5, color=EDGE, dash=None, tip=None):
    # Draw an explicit editable triangle so PowerPoint and PDF render its
    # physical dimensions consistently. The connector meets its base.
    shaft_end = end
    if tip:
        length, half_width = tip[0], tip[1] / 2
        dx, dy = end[0] - start[0], end[1] - start[1]
        magnitude = (dx*dx + dy*dy)**0.5
        ux, uy = dx / magnitude, dy / magnitude
        shaft_end = (end[0] - ux * length, end[1] - uy * length)
        if dash:
            # A short solid lead-in keeps the broken shaft attached to the tip.
            shaft_end = (shaft_end[0] - ux * 0.3, shaft_end[1] - uy * 0.3)
        bx, by = shaft_end
        base = (end[0] - ux * length, end[1] - uy * length)
        polygon(shapes, [end, (base[0] - uy*half_width, base[1] + ux*half_width),
                         (base[0] + uy*half_width, base[1] - ux*half_width)],
                name + ' arrowhead', fill=color)
        if dash:
            wire(shapes, (bx, by), base, name + ' tip lead-in', width=width, color=color)
    shape = shapes.add_connector(MSO_CONNECTOR.STRAIGHT,
                                 *(Mm(v) for v in (*start, *shaft_end)))
    shape.name = name
    flat(shape)
    stroke(shape, color, width, dash)
    return shape


def panel(shapes, name, bounds, fill, border='A9A39A', weight=0.35, radius=0.7):
    group = shapes.add_group_shape()
    group.name = name
    box(group.shapes, bounds, fill, name=name + ' boundary', border=border,
        weight=weight, radius=radius)
    return group.shapes


def stage(shapes, name, x, w, fill):
    box(shapes, (x, 3, w, 54), fill, name=name + ' region',
        border=EDGE, weight=0.55, radius=1.4)
    label(shapes, name, (x + 1, 4.5, w - 2, 4.5), 10.5, bold=True)


def draw_input(shapes):
    g = panel(shapes, 'Event and data quality', INPUT, 'FFFCF4')
    label(g, 'Event and quality', (7, 13, 26, 3.6), 9, bold=True)
    label(g, 'Flood-event window', (7, 17, 26, 3.2))
    box(g, (13, 21.4, 14, 6.4), WATER, name='Shared event window')
    polygon(g, [(8.6, 27.3), (11, 27), (14, 26.4), (17.7, 23.6), (20, 22),
                (23.3, 24), (26.3, 25.3), (31.4, 27.1)],
            'Schematic flood hydrograph', color=BLUE, width=0.65)
    for x in (13, 27):
        wire(g, (x, 21.4), (x, 27.8), 'Window boundary', color=BLUE, width=0.4)
    label(g, 'Pier ID', (7, 28.6, 26, 3.5), 9, bold=True)
    wire(g, (10, 33.2), (30, 33.2), 'Input and processing divider',
         color='C6BFAF', width=0.35)
    label(g, 'Align observations\nto event window', (7, 34.2, 26, 7), 9)
    label(g, 'Flag records', (7, 41.9, 26, 3.6), 9)
    label(g, 'Missing, delayed,\nor incompatible', (7, 45.7, 26, 6.4))


def draw_hydraulics(g, y):
    box(g, (42.6, y - 0.8, 12.9, 3.8), WATER, name='River cross section')
    wire(g, (42.6, y - 0.8), (55.5, y - 0.8), 'Water level', color=BLUE, width=0.45)
    box(g, (48.7, y - 2.3, 1.6, 5.6), METAL, name='Pier', border=EDGE)
    box(g, (46.8, y - 3.1, 5.4, 0.9), METAL, name='Deck', border=EDGE)
    for start, end in ((43.2, 48.1), (50.9, 55)):
        wire(g, (start, y + 1.1), (end, y + 1.1), 'River flow direction',
             color=BLUE, width=0.45, tip=(0.62, 0.53))


def draw_profiles(g, y):
    box(g, (48.5, y - 3.2, 1.7, 5.4), METAL, name='Pier section', border=EDGE)
    polygon(g, [(42.6, y + 1), (45.4, y + 0.6), (49, y + 0.9),
                (52.2, y + 0.7), (55.5, y + 0.4)], 'Earlier acoustic bed profile',
            color=EARTH, width=0.5, dash=MSO_LINE_DASH_STYLE.DASH)
    polygon(g, [(42.6, y + 1.52), (45.4, y + 1.15), (47.4, y + 2.4),
                (49.4, y + 3.5), (51, y + 3), (53.4, y + 1.5), (55.5, y + 1.0)],
            'Later acoustic bed profile', color=EARTH, width=0.65)
    box(g, (44.4, y - 2.9, 1.3, 0.7), BLUE, name='Sonar head')
    for x in (44, 46.1):
        wire(g, (45.05, y - 2.2), (x, y + 0.45), 'Sonar beam', color=BLUE, width=0.42)


def draw_motion(g, y):
    box(g, (44.2, y - 1.7, 1.5, 5), METAL, name='Pier', border=EDGE)
    box(g, (42.6, y - 2.55, 5.1, 0.95), METAL, name='Deck', border=EDGE)
    box(g, (46, y - 3.25, 1.35, 0.65), VIOLET, name='Motion sensor')
    polygon(g, [(47.8, y + 1), (48.7, y + 1), (49.5, y - 0.4),
                (50.3, y + 2), (51.2, y - 1.25), (52, y + 2.4),
                (52.9, y - 0.1), (53.7, y + 1.65), (54.4, y + 0.8),
                (55.5, y + 1.0)], 'Schematic motion signal', color=VIOLET, width=0.65)


def draw_screens(shapes):
    screens = [
        ('Hydraulic loading', 'River level\nand flow', draw_hydraulics),
        ('Bed change', 'Repeat sonar\nprofiles', draw_profiles),
        ('Structural response', 'Pier or deck\nmotion', draw_motion),
    ]
    for y, (name, signal, schematic) in zip(ROWS, screens):
        g = panel(shapes, name, (SCREEN_X, y - ROW_HEIGHT/2, SCREEN_W, ROW_HEIGHT),
                  'FFFCF4')
        schematic(g, y + 1.2)
        label(g, name, (41, y - 5.2, 33, 3.4), 9, bold=True)
        label(g, signal, (56.8, y - 1.2, 17.8, 6.8), left=True)


def draw_review(shapes):
    g = panel(shapes, 'Joint review', REVIEW, 'C5DAEA', border='647E92', weight=0.45)
    label(g, 'Joint review', (87, 18, 21, 3.7), 9, bold=True)
    label(g, 'Check agreement', (85.5, 22.0, 24, 3.4), 9)
    label(g, 'Timing, location,\nand direction', (87, 25.9, 21, 6.9))
    wire(g, (89, 34), (106, 34), 'Review criteria divider',
         color='9DB6C8', width=0.35)
    label(g, 'Check observation\nsufficiency', (85.5, 35.3, 24, 7.0), 9)


def draw_outcomes(shapes):
    outcomes = [
        ('Continue\nmonitoring', 'No escalation basis'),
        ('Analyst review', 'Gaps or conflicts'),
        ('Request targeted\ninspection', 'Supported concern'),
    ]
    for y, (name, condition) in zip(ROWS, outcomes):
        g = panel(shapes, name.replace('\n', ' '),
                  (OUTCOME_X, y - ROW_HEIGHT/2, OUTCOME_W, ROW_HEIGHT), 'FFF8F8',
                  border='B4A2A5', radius=0.45)
        label(g, name, (119, y - 5.1, 25, 6.3), 9, bold=True)
        label(g, condition, (119, y + 1.1, 25, 4.5))


def draw_feedback_nodes(shapes):
    g = panel(shapes, 'Same-pier evidence record', ARCHIVE, 'E9E2EF', border='AB9BB5')
    label(g, 'Same-pier record', (85, 51.5, 25, 4.5), 9, bold=True)
    g = panel(shapes, 'Field inspection findings', FINDINGS, 'F4E4E4', border='B4A2A5')
    label(g, 'Field findings', (120, 51.5, 23, 4.5), 9, bold=True)
    label(shapes, 'Next review', (83.9, 45.2, 13.2, 3.4), 8, italic=True)


def draw_connections(shapes):
    tip = (0.9, 0.7)
    for x, name in [(INPUT_SPLIT, 'Evidence input split'), (MERGE, 'Evidence merge'),
                    (OUTPUT_SPLIT, 'Triage output split')]:
        wire(shapes, (x, ROWS[0]), (x, ROWS[-1]), name)
        dot = shapes.add_shape(MSO_SHAPE.OVAL, Mm(x - 0.22), Mm(30 - 0.22),
                               Mm(0.44), Mm(0.44))
        dot.name = name + ' junction'
        flat(dot)
        dot.fill.solid()
        dot.fill.fore_color.rgb = rgb(EDGE)
        dot.line.fill.background()

    wire(shapes, (34, 30), (INPUT_SPLIT, 30), 'Aligned observations', width=0.6)
    wire(shapes, (MERGE, 30), (REVIEW[0], 30), 'Combined evidence to joint review',
         width=0.6, tip=tip)
    wire(shapes, (REVIEW[0] + REVIEW[2], 30), (OUTPUT_SPLIT, 30), 'Common review outlet', width=0.6)

    for y, evidence, outcome in zip(ROWS, ('Hydraulics', 'Acoustic profiles', 'Motion'),
                                   ('Monitoring', 'Analyst review', 'Targeted inspection')):
        wire(shapes, (INPUT_SPLIT, y), (SCREEN_X, y), 'Observations to ' + evidence, tip=tip)
        wire(shapes, (SCREEN_X + SCREEN_W, y), (MERGE, y), evidence + ' to common inlet')
        wire(shapes, (OUTPUT_SPLIT, y), (OUTCOME_X, y), 'Disposition to ' + outcome, tip=tip)

    wire(shapes, (131.5, ROWS[-1] + ROW_HEIGHT/2), (131.5, FINDINGS[1]),
         'Targeted inspection to field findings', tip=tip)
    for start, end, name in [
        ((FINDINGS[0], 53.75), (ARCHIVE[0] + ARCHIVE[2], 53.75), 'Field findings to same-pier record'),
        ((97.5, 51), (97.5, 43.5), 'Same-pier record to next joint review'),
    ]:
        wire(shapes, start, end, name, color=BLUE,
             dash=MSO_LINE_DASH_STYLE.DASH_DOT, tip=tip)


def main():
    presentation = Presentation()
    presentation.slide_width = Mm(150)
    presentation.slide_height = Mm(60)
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb('FFFFFF')
    shapes = slide.shapes
    stage(shapes, 'Event preparation and evidence screening', 3, 77, 'FCF7E5')
    stage(shapes, 'Evidence review', 83, 29, 'F3F0F7')
    stage(shapes, 'Inspection triage', 115, 32, 'FAEEEE')
    draw_input(shapes)
    draw_screens(shapes)
    draw_review(shapes)
    draw_outcomes(shapes)
    draw_feedback_nodes(shapes)
    draw_connections(shapes)
    presentation.save(Path(__file__).with_name('figure.pptx'))


if __name__ == '__main__':
    main()
