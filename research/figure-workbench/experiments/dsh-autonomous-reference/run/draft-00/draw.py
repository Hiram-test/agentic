"""Build the editable, single-slide bridge-pier scour framework.

Visual plan (Applied Energy Fig. 1, viewed at the target width):
- Left input and stacked extraction regions: cream domains, thin dark
  rounded outlines → shared event block and three equal screening lanes.
- Fusion and prediction regions: pale lavender and rose, respectively
  → joint review and alternative dispositions.
- Centered bold serif panel titles and regular serif signal labels
  → Times New Roman near-black throughout for print.
- Thin dark shafts with small solid triangular tips → forward paths.
  The blue broken residual path and SAM 2 Fig. 3's external memory routes
  inform the dashed, low return channel for the next review.
- Compact graphics inside extraction blocks → original water/pier,
  bed-profile and motion drawings. PointNet Fig. 2 informs the aligned
  lane boundaries. All drawings are schematic and use native vectors.

Layout check at 150 mm: the event, evidence, review and triage blocks share
top and bottom extents. The evidence and triage rows share three port
levels. The event outlet, common review inlet and common review outlet
share the center reading axis. The record and findings share their parent
column edges and center axes. The 7 mm feedback gap carries an upward
return at the review and a downward inspection path at the findings.
The 7 mm column gutters isolate the split and convergence rails. The
footer occupies the right-hand columns beneath the modules it connects.
The typeset labels and thin, flat arrow treatment were checked after
removing template shadows and correcting wrapped labels.
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


INK = '222222'
EDGE = '454545'
CREAM = 'FCF7E5'
LAVENDER = 'F3EFF7'
ROSE = 'F9EEED'
BLUE = '386B93'
WATER = 'DCECF3'
GRAY = 'D8DDE0'
VIOLET = '756387'
EARTH = '8A614F'


def rgb(value):
    return RGBColor.from_string(value)


def label(shapes, value, x, y, w, h, size=8.6, bold=False, italic=False,
          align=PP_ALIGN.CENTER):
    shape = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = value.replace('\n', ' ')
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    for index, line in enumerate(value.split('\n')):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = Pt(size * 1.09)
        run = paragraph.add_run()
        run.text = line
        run.font.name = 'Times New Roman'
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = rgb(INK)
    return shape


def flat(shape):
    effect = shape._element.find(qn('p:style'))
    if effect is not None:
        effect.find(qn('a:effectRef')).set('idx', '0')


def rect(shapes, x, y, w, h, fill, outline=None, rounded=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    item = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    flat(item)
    if rounded:
        item.adjustments[0] = 0.085
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(fill)
    if outline:
        item.line.color.rgb = rgb(outline)
        item.line.width = Pt(0.62)
    else:
        item.line.fill.background()
    return item


def panel(slide, name, x, y, w, h, fill):
    group = slide.shapes.add_group_shape()
    group.name = name
    frame = rect(group.shapes, x, y, w, h, fill, EDGE, rounded=True)
    frame.name = name + ' boundary'
    return group.shapes


def stroke(item, color, width, dashed=False):
    item.line.color.rgb = rgb(color)
    item.line.width = Pt(width)
    if dashed:
        item.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def line(shapes, start, end, *, color=EDGE, width=0.64, arrow=False,
         dashed=False, name='Schematic line'):
    item = shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, *(Mm(v) for v in (*start, *end))
    )
    item.name = name
    flat(item)
    stroke(item, color, width, dashed)
    if arrow:
        tip = OxmlElement('a:tailEnd')
        tip.set('type', 'triangle')
        tip.set('w', 'med')
        tip.set('len', 'med')
        item.line._get_or_add_ln().append(tip)
    return item


def trace(shapes, points, color, width=0.65, dashed=False, name='Schematic trace'):
    origin, *vertices = [(Mm(x), Mm(y)) for x, y in points]
    builder = shapes.build_freeform(*origin)
    builder.add_line_segments(vertices, close=False)
    shape = builder.convert_to_shape()
    shape.name = name
    flat(shape)
    shape.fill.background()
    stroke(shape, color, width, dashed)
    return shape


def junction(shapes, x, y):
    size = 0.9
    item = shapes.add_shape(
        MSO_SHAPE.OVAL, Mm(x - size / 2), Mm(y - size / 2), Mm(size), Mm(size)
    )
    item.name = 'Shared junction'
    flat(item)
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(EDGE)
    item.line.fill.background()


def event_inputs(slide):
    shapes = panel(slide, 'Event and data quality', 3, 7, 31, 47, CREAM)
    label(shapes, 'Flood-event window', 3.8, 9.7, 29.4, 4, 8.8, True)
    rect(shapes, 12, 15, 13, 5.1, WATER)
    trace(shapes, [(7, 19.1), (10, 18.9), (12, 18.2), (15, 16.8),
                   (17.4, 15.6), (20, 16.4), (22.5, 17.2),
                   (25, 18.1), (30, 19)], BLUE, name='Flood hydrograph')
    for x in (12, 25):
        line(shapes, (x, 15), (x, 20.4), color=BLUE, width=0.45)
    label(shapes, 'Pier ID', 5, 21.8, 27, 4, 9.4, True)
    line(shapes, (7, 28), (30, 28), color='C8BFA9', width=0.45)
    label(shapes, 'Align to event window', 4, 29.2, 29, 4, 8.5, True)
    label(shapes, 'Flag records', 5, 34.6, 27, 4, 9.2, True)
    label(shapes, 'Missing\nDelayed\nIncompatible', 5, 39, 27, 11.6, 8.7)


def hydraulic(shapes, y):
    rect(shapes, 44, y + 8.4, 15, 3.9, WATER)
    line(shapes, (44, y + 8.4), (59, y + 8.4), color=BLUE)
    rect(shapes, 52.4, y + 6.1, 2.2, 6.2, GRAY, EDGE)
    rect(shapes, 49.6, y + 5.5, 7.8, 1.1, GRAY, EDGE)
    line(shapes, (45, y + 10.1), (50.9, y + 10.1), color=BLUE, arrow=True)
    line(shapes, (55.4, y + 10.1), (58.8, y + 10.1), color=BLUE, arrow=True)
    line(shapes, (45.9, y + 8.4), (45.9, y + 6.5), color=BLUE, width=0.48)
    line(shapes, (45.2, y + 6.5), (46.6, y + 6.5), color=BLUE, width=0.48)


def bed(shapes, y):
    rect(shapes, 51.5, y + 5.5, 2.6, 5.1, GRAY, EDGE)
    trace(shapes, [(44, y+9.1), (47, y+8.8), (49, y+9.0), (52, y+9.2),
                   (55, y+9), (59, y+8.8)], EARTH, dashed=True, name='Earlier bed profile')
    trace(shapes, [(44, y+9.4), (47, y+9.2), (49, y+10.4), (51, y+11.6),
                   (53, y+12.1), (55, y+11.3), (57, y+9.7), (59, y+9.4)],
          EARTH, name='Later bed profile')
    rect(shapes, 47.1, y + 5.6, 1.5, 0.8, BLUE)
    for x in (46.8, 48.9):
        line(shapes, (47.85, y + 6.4), (x, y + 8.69), color=BLUE, width=0.42)


def motion(shapes, y):
    rect(shapes, 47.3, y + 6.3, 1.6, 5.8, GRAY, EDGE)
    rect(shapes, 44.1, y + 5.6, 7.8, 1.1, GRAY, EDGE)
    rect(shapes, 49.4, y + 5.0, 1.4, 0.75, VIOLET)
    trace(shapes, [(51.7, y+9.6), (52.5, y+9.6), (53.2, y+8.6),
                   (53.9, y+10.6), (54.6, y+7.8), (55.4, y+11.2),
                   (56.2, y+8.6), (56.9, y+10.3), (57.6, y+9.3),
                   (59, y+9.6)], VIOLET, name='Motion signal')


def evidence(slide, y, title, source, drawing):
    shapes = panel(slide, title, 41, y, 39, 14, CREAM)
    label(shapes, title, 43, y + 1.0, 35, 4.0, 9.7, True)
    drawing(shapes, y)
    label(shapes, source, 61, y + 5, 18.0, 7.6, 8.4, align=PP_ALIGN.LEFT)


def review(slide):
    shapes = panel(slide, 'Joint review', 87, 7, 24, 47, LAVENDER)
    label(shapes, 'Evidence\nagreement', 88, 13.5, 22, 8.5, 9.6, True)
    label(shapes, 'Timing\nLocation\nDirection', 88, 23.1, 22, 10.8, 8.7)
    line(shapes, (91, 36.8), (107, 36.8), color='C6BDCF', width=0.45)
    label(shapes, 'Observation\nsufficiency', 88, 39.5, 22, 8.7, 9.6, True)


def disposition(slide, y, outcome, condition):
    shapes = panel(slide, outcome.replace('\n', ' '), 118, y, 29, 14, ROSE)
    label(shapes, outcome, 118.6, y + 1, 27.8, 6.5, 9.25, True)
    label(shapes, condition, 118.6, y + 7.5, 27.8, 5.1, 8.25)


def connect_workflow(shapes):
    for x, name in [(37.5, 'Aligned evidence split'), (83.5, 'Evidence convergence'),
                    (114.5, 'Triage split')]:
        line(shapes, (x, 14), (x, 47), name=name)
        junction(shapes, x, 30.5)
    line(shapes, (34, 30.5), (37.5, 30.5), name='Shared aligned observations')
    line(shapes, (83.5, 30.5), (87, 30.5), arrow=True, name='All evidence to review')
    line(shapes, (111, 30.5), (114.5, 30.5), name='Common review outlet')

    for y, evidence_name, outcome in [
        (14, 'Hydraulic loading', 'Continued monitoring'),
        (30.5, 'Bed change', 'Analyst review'),
        (47, 'Structural response', 'Targeted inspection request'),
    ]:
        line(shapes, (37.5, y), (41, y), arrow=True, name='Input to ' + evidence_name)
        line(shapes, (80, y), (83.5, y), name=evidence_name + ' to shared review inlet')
        line(shapes, (114.5, y), (118, y), arrow=True, name='Triage to ' + outcome)

    line(shapes, (132.5, 54), (132.5, 61), arrow=True,
         name='Targeted inspection to field findings')
    line(shapes, (118, 65), (111, 65), color=BLUE, arrow=True, dashed=True,
         name='Field findings to same-pier record')
    line(shapes, (99, 61), (99, 54), color=BLUE, arrow=True, dashed=True,
         name='Same-pier record to next joint review')
    label(shapes, 'Next review', 76, 55.1, 21.2, 4.5, 8.3, italic=True,
          align=PP_ALIGN.RIGHT)


def main():
    prs = Presentation()
    prs.slide_width = Mm(150)
    prs.slide_height = Mm(72)
    prs.core_properties.title = 'Multi-evidence screening and inspection triage for bridge-pier scour'
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb('FFFFFF')

    for x, w, title in [(3, 31, 'Event & quality'), (41, 39, 'Parallel evidence screens'),
                        (87, 24, 'Joint review'), (118, 29, 'Inspection triage')]:
        label(slide.shapes, title, x - 0.5, 1.9, w + 1, 4.2, 10.1, True)

    event_inputs(slide)
    evidence(slide, 7, 'Hydraulic loading', 'River level\nand flow', hydraulic)
    evidence(slide, 23.5, 'Bed change', 'Repeat sonar\nprofiles', bed)
    evidence(slide, 40, 'Structural response', 'Pier or deck\nmotion', motion)
    review(slide)
    disposition(slide, 7, 'Continued\nmonitoring', 'No basis to escalate')
    disposition(slide, 23.5, 'Analyst review', 'Missing or conflicting\nevidence')
    disposition(slide, 40, 'Targeted inspection\nrequest', 'Supported concern')

    shapes = panel(slide, 'Same-pier evidence record', 87, 61, 24, 8, LAVENDER)
    label(shapes, 'Same-pier\nevidence record', 87.5, 61.1, 23, 7.8, 9.2, True)
    shapes = panel(slide, 'Field findings', 118, 61, 29, 8, ROSE)
    label(shapes, 'Field findings', 119, 61.1, 27, 7.8, 9.2, True)
    connect_workflow(slide.shapes)

    slide.notes_slide.notes_text_frame.text = (
        'Flood-event workflow for multi-evidence screening of potential bridge-pier scour and '
        'inspection triage. Observations for the same pier are aligned to a shared event '
        'window and flagged for data quality before hydraulic loading, bed change and '
        'structural response are screened in parallel. No single evidence stream confirms '
        'scour. Joint review checks agreement in timing, location and direction and '
        'assesses observation sufficiency. Supported concerns prompt a targeted inspection '
        'request, missing or conflicting evidence prompts analyst review, and evidence that '
        'does not support escalation leads to continued monitoring. Field inspection '
        'findings are added to the same pier’s evidence record for the next review. All '
        'engineering scenes and signals are schematic and convey neither measured '
        'outcomes nor numerical alarm thresholds.\n\n'
        'Visual references: Cao et al., Applied Energy, Fig. 1 '
        '(https://www.sciencedirect.com/science/article/pii/S0306261926004757); '
        'Ravi et al., SAM 2, Fig. 3 (https://arxiv.org/html/2408.00714#S4.F3); '
        'Qi et al., PointNet, Fig. 2 (https://arxiv.org/pdf/1612.00593#page=3).'
    )
    prs.save(Path(__file__).resolve().with_name('figure.pptx'))


if __name__ == '__main__':
    main()
