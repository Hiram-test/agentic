"""Draw the editable, 150 mm bridge-response framework slide."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


SLIDE_WIDTH = 150
SLIDE_HEIGHT = 51
LANES = (12.5, 38.5)
TOP, BOTTOM = 3, 48
UPPER_END, LOWER_START = 22, 29
# The 3 mm gutters carry the eight horizontal connections.
OBSERVATIONS = (2.5, 28.5)
SCREENING = (31.5, 52)
REPRESENTATIONS = (55, 80)
COMPARISON = (83, 116)
OUTPUTS = (119, 147.5)

INK = '222222'
EDGE = '454545'
INPUT = 'FBF7E4'
CONTEXT = 'F4F1F8'
RESULT = 'F8EBEB'
WINDOW = 'DEEDF2'
FONT = 'Times New Roman'


def color(hex_value):
    return RGBColor.from_string(hex_value)


def add_element(parent, tag, **attrs):
    child = OxmlElement(tag)
    for name, value in attrs.items():
        child.set(name, str(value))
    parent.append(child)
    return child


def add_text(shape, content, size, bold=False, italic=False):
    frame = shape.text_frame
    frame.clear()
    frame.margin_left = frame.margin_right = Mm(0)
    frame.margin_top = frame.margin_bottom = Mm(0)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    paragraph.line_spacing = Pt(size * 1.06)
    for index, line in enumerate(content.split('\n')):
        if index:
            paragraph.add_line_break()
        run = paragraph.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color(INK)


def label(shapes, center_x, center_y, width, height, content, size=8, bold=False):
    shape = shapes.add_textbox(
        Mm(center_x - width / 2), Mm(center_y - height / 2), Mm(width), Mm(height)
    )
    add_text(shape, content, size, bold)


def box(shapes, x, y, width, height, fill, stroke=0.55, rounded=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = shapes.add_shape(kind, Mm(x), Mm(y), Mm(width), Mm(height))
    shape._element.remove(shape._element.find(qn('p:style')))
    if rounded:
        shape.adjustments[0] = 0.055
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = color(fill)
    else:
        shape.fill.background()
    shape.line.color.rgb = color(EDGE)
    shape.line.width = Pt(stroke)
    return shape


def panel(parent, name, span, y, end, fill):
    group = parent.add_group_shape()
    group.name = name
    left, right = span
    body = box(group.shapes, left, y, right - left, end - y, fill, rounded=True)
    body.name = name + ' boundary'
    return group.shapes, body, (left + right) / 2


def spanning_ports(shapes, span):
    """Attach each lane to its own flush, invisible native boundary anchor."""
    ports = []
    for side, x in (('in', span[0]), ('out', span[1] - 0.25)):
        for index, y in enumerate(LANES, 1):
            port = box(shapes, x, y - 0.125, 0.25, 0.25, None)
            port.line.fill.background()
            port.name = f'Lane {index} {side} port'
            ports.append(port)
    return ports[:2], ports[2:]


def line(shapes, x1, y1, x2, y2, stroke=0.55):
    connector = shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Mm(x1), Mm(y1), Mm(x2), Mm(y2)
    )
    connector._element.remove(connector._element.find(qn('p:style')))
    connector.line.color.rgb = color(INK)
    connector.line.width = Pt(stroke)
    return connector


def arrow(shapes, left, right, y, source, source_site, target, target_site):
    connector = line(shapes, left, y, right, y, 0.6)
    ends = connector._element.nvCxnSpPr.cNvCxnSpPr
    add_element(ends, 'a:stCxn', id=source.shape_id, idx=source_site)
    add_element(ends, 'a:endCxn', id=target.shape_id, idx=target_site)
    add_element(connector._element.spPr.ln, 'a:tailEnd', type='triangle', w='med', len='sm')


def windows(shapes, centers, y, width=4.4):
    for x, key in zip(centers, 'ABC'):
        tile = box(shapes, x - width / 2, y - 1.85, width, 3.7, WINDOW, 0.45)
        tile.name = 'Window ' + key
        add_text(tile, key, 8, italic=True)


def grouped_windows(shapes, centers, y):
    # Two enclosing outlines denote two schematic wind-condition groups.
    a, b, c = centers
    box(shapes, a - 2.85, y - 2.55, b - a + 5.7, 5.1, None, 0.55, True)
    box(shapes, c - 2.85, y - 2.55, 5.7, 5.1, None, 0.55, True)
    windows(shapes, centers, y)


def draw():
    ppt = Presentation()
    ppt.slide_width = Mm(SLIDE_WIDTH)
    ppt.slide_height = Mm(SLIDE_HEIGHT)
    slide = ppt.slides.add_slide(ppt.slide_layouts[6])
    shapes = slide.shapes

    observed = shapes.add_group_shape()
    observed.name = 'Synchronized observations'
    lanes = ((TOP, UPPER_END), (LOWER_START, BOTTOM))
    observation_ports = []
    for (top, bottom), name in zip(lanes, ('Wind speed and\ndirection', 'Deck acceleration')):
        lane, body, cx = panel(observed.shapes, name.replace('\n', ' '), OBSERVATIONS, top, bottom, INPUT)
        observation_ports.append(body)
        label(lane, cx, top + 5.7, 24, 7, name)
        windows(lane, (cx - 4.7, cx, cx + 4.7), top + 13.2, width=4.7)
    label(observed.shapes, cx, 25.5, 26, 6.4, 'Shared observation\nwindows', 8.1, True)

    screen, _, cx = panel(shapes, 'Window screening', SCREENING, TOP, BOTTOM, INPUT)
    screen_in, screen_out = spanning_ports(screen, SCREENING)
    label(screen, cx, 20.3, 18.5, 7, 'Screen\nwindows', 8.8, True)
    label(screen, cx, 29, 18, 8, 'Missing or\nmisaligned\nmeasurements')

    representation_ports = []
    for index, ((top, bottom), name) in enumerate(zip(
        lanes, ('Wind-condition\ngroups', 'Spectral and\ncross-sensor\nfeatures')
    )):
        group, body, cx = panel(shapes, name.replace('\n', ' '), REPRESENTATIONS, top, bottom, INPUT)
        representation_ports.append(body)
        label(group, cx, top + 6.1, 23, 10, name, 8.6, True)
        ids = (cx - 6.6, cx - 1.95, cx + 5.3)
        if index == 0:
            grouped_windows(group, ids, top + 13.8)
        else:
            windows(group, ids, top + 13.8)

    comparison, _, cx = panel(shapes, 'Cross-condition comparison', COMPARISON, TOP, BOTTOM, CONTEXT)
    compare_in, compare_out = spanning_ports(comparison, COMPARISON)
    label(comparison, cx, 9, 31.5, 8, 'Compare across\nwind-condition groups', 8.8, True)
    label(comparison, cx, 16, 30, 4, 'Group membership')
    ids = (cx - 7.2, cx - 2.55, cx + 5.9)
    for x in ids:
        line(comparison, x, 23.85, x, 34.25, 0.5)
    grouped_windows(comparison, ids, 22)
    windows(comparison, ids, 36.1)
    label(comparison, cx, 41.7, 30, 4, 'Response features')

    pattern, pattern_body, cx = panel(shapes, 'Interpretable response pattern', OUTPUTS, TOP, UPPER_END, RESULT)
    label(pattern, cx, 7.1, 26, 7, 'Interpretable\nresponse pattern', 8.8, True)
    label(pattern, cx, 13.2, 26, 6, 'Dominant response\nfrequencies')
    label(pattern, cx, 18.7, 28, 6, 'Spatial response\npatterns')
    review, review_body, cx = panel(shapes, 'Review flag', OUTPUTS, LOWER_START, BOTTOM, RESULT)
    label(review, cx, 35.5, 26, 4.5, 'Review flag', 8.8, True)
    label(review, cx, 40.5, 26, 4.5, 'Insufficient evidence')

    for index, y in enumerate(LANES):
        arrow(shapes, OBSERVATIONS[1], SCREENING[0], y,
              observation_ports[index], 3, screen_in[index], 1)
        arrow(shapes, SCREENING[1], REPRESENTATIONS[0], y,
              screen_out[index], 3, representation_ports[index], 1)
        arrow(shapes, REPRESENTATIONS[1], COMPARISON[0], y,
              representation_ports[index], 3, compare_in[index], 1)
        arrow(shapes, COMPARISON[1], OUTPUTS[0], y,
              compare_out[index], 3, (pattern_body, review_body)[index], 1)

    ppt.save(Path(__file__).with_name('figure.pptx'))


if __name__ == '__main__':
    draw()
