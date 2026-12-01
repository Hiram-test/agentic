"""Generate the editable, single-slide bridge localization figure."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


WIDTH, HEIGHT = 150, 66
INK, LINE = "222222", "454545"
IMAGE, MODEL, CHECK, RECORD = "D3E5D0", "DFD2E6", "FFF1CC", "D9E2F2"
ROSE, REGION = "B85A70", "76518A"
WHITE = "FFFFFF"

# Layout in millimetres. Each evidence row uses the same two window columns.
ROWS = (3, 35)
COLUMNS = (5.5, 33.5)
VIEW_W, VIEW_H = 21, 13
VIEW_OFFSET = 7.5
CHECK_BOX = (61.5, 3, 42, 60)
RECORD_BOX = (120.5, 14, 26.5, 38)
REVIEW_BOX = (120.5, 55.5, 26.5, 7.5)

DECK = [(0, .13), (1, .13), (1, .24), (0, .24)]
GIRDER = [(0, .24), (1, .24), (1, .52), (.90, .60), (0, .60)]
FLANGE = [(0, .52), (1, .52), (.90, .60), (0, .60)]
BEARING = [(.32, .60), (.47, .60), (.47, .68), (.32, .68)]
PIER = [(.10, .68), (.72, .68), (.72, .79), (.57, .83),
        (.57, 1), (.25, 1), (.25, .83), (.10, .79)]
DEFECT = [(.59, .32), (.65, .30), (.69, .35), (.74, .37), (.71, .41),
          (.76, .45), (.70, .49), (.65, .46), (.60, .47), (.61, .42),
          (.56, .39)]


def color(value):
    return RGBColor.from_string(value)


def xml(parent, name, **attributes):
    element = OxmlElement(name)
    for key, value in attributes.items():
        element.set(key, str(value))
    parent.append(element)
    return element


def paint(shape, fill, stroke, weight):
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = color(fill)
    else:
        shape.fill.background()
    if stroke:
        shape.line.color.rgb = color(stroke)
        shape.line.width = Pt(weight)
    else:
        shape.line.fill.background()
    for effect in shape._element.xpath("./p:style/a:effectRef"):
        effect.set("idx", "0")
    return shape


def box(shapes, x, y, w, h, fill=None, stroke=None, weight=.6):
    shape = shapes.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    return paint(shape, fill, stroke, weight)


def label(shapes, text, x, y, w, h, size=8, heading=False, left=False):
    shape = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = text.replace("\n", " ")
    frame = shape.text_frame
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for index, line in enumerate(text.split("\n")):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.line_spacing = Pt(size + .5)
        run = paragraph.add_run()
        run.text = line
        # Times New Roman provides regular text and a distinct group-heading face.
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = heading
        run.font.color.rgb = color(INK)
    return shape


def path(shapes, points, fill=None, stroke=None, weight=.55, closed=True):
    units = [(Mm(x), Mm(y)) for x, y in points]
    builder = shapes.build_freeform(*units[0])
    builder.add_line_segments(units[1:], close=closed)
    return paint(builder.convert_to_shape(), fill, stroke, weight)


def group(shapes, name):
    result = shapes.add_group_shape()
    result.name = name
    return result.shapes


def connect(shapes, start, end, source=None, target=None, elbow=False):
    kind = MSO_CONNECTOR.ELBOW if elbow else MSO_CONNECTOR.STRAIGHT
    connector = shapes.add_connector(kind, *map(Mm, (*start, *end)))
    connector.line.color.rgb = color(LINE)
    connector.line.width = Pt(.65)
    for effect in connector._element.xpath("./p:style/a:effectRef"):
        effect.set("idx", "0")
    xml(connector._element.spPr.get_or_add_ln(), "a:tailEnd",
        type="triangle", w="sm", len="sm")
    # Bind the XML endpoints directly so the exact port coordinates are retained.
    refs = connector._element.nvCxnSpPr.cNvCxnSpPr
    for tag, binding in (("a:stCxn", source), ("a:endCxn", target)):
        if binding:
            shape, index = binding
            xml(refs, tag, id=shape.shape_id, idx=index)
    return connector


def check_ports(shapes, row_axes, output_axes):
    x, y, w, h = CHECK_BOX
    box(shapes, x, y, w, h, CHECK, "D6AE55", .7)
    # Invisible native rectangles supply separate, portable attachment sites.
    ports = []
    for edge, axes, left in [(x, row_axes, True), (x+w, output_axes, False)]:
        for axis in axes:
            port = box(shapes, edge if left else edge-.4, axis-.4, .4, .8)
            port.name = "Evidence inlet" if left else "Disposition outlet"
            ports.append((port, 1 if left else 3))
    return ports


def crop(shapes, x, y, w, h, mode):
    frame = box(shapes, x, y, w, h, "F7F8F7")
    frame.name = "Local view background"

    def feature(points, fill=None, stroke=None, weight=.48, closed=True):
        return path(shapes, [(x + w*u, y + h*v) for u, v in points],
                    fill, stroke, weight, closed)

    image = mode in ("source", "mask")
    feature(DECK, "A7B0B3" if image else "DCE0E0")
    feature(GIRDER, "CCD1D0" if image else "E4E7E7")
    feature(FLANGE, "A6AEAF" if image else "C9CECF")
    feature(PIER, "B6BFC0" if image else "E0E3E3")
    feature(BEARING, "5D676A")
    if mode in ("regions", "overlap"):
        feature(GIRDER, "E8DDED", REGION, .72)
        feature(PIER, "E8DDED", REGION, .72)
        size = 8
        label(shapes, "G-02", x+.08*w, y+.28*h, .37*w, .23*h, size)
        label(shapes, "P-01", x+.19*w, y+.73*h, .45*w, .23*h, size)
    if mode in ("source", "mask", "overlap"):
        feature(DEFECT, "77706C" if mode == "source" else ROSE)
    return box(shapes, x, y, w, h, None, LINE, .62)


def model_view(shapes, x, y):
    box(shapes, x, y, VIEW_W, VIEW_H, "F7F8F7")

    def geometry(points, fill):
        path(shapes, [(x + VIEW_W*u, y + VIEW_H*v) for u, v in points], fill)

    # The local bounding box is an affine projection of the same elevation.
    ox, oy, sx, sy = .34, .20, .66, .66
    for points, fill in [(DECK, "A7B0B3"), (GIRDER, "CCD1D0"),
                         (FLANGE, "A6AEAF"), (PIER, "B6BFC0"), (BEARING, "5D676A")]:
        geometry([(ox + sx*u, 1 if v == 1 else oy + sy*v)
                  for u, v in points], fill)
    deck_top, deck_base = oy + sy*.13, oy + sy*.24
    geometry([(0, deck_top), (ox, deck_top), (ox, deck_base), (0, deck_base)], "A7B0B3")
    geometry([(0, deck_base), (.31, deck_base), (.31, .60), (0, .60)], "BBC3C4")
    geometry([(.13, .60), (.23, .60), (.23, .66), (.13, .66)], "5D676A")
    geometry([(.06, .66), (.30, .66), (.30, .75), (.24, .80),
              (.24, 1), (.12, 1), (.12, .80), (.06, .75)], "B6BFC0")
    box(shapes, x+ox*VIEW_W, y+oy*VIEW_H, sx*VIEW_W, sy*VIEW_H,
        None, REGION, .7)
    return box(shapes, x, y, VIEW_W, VIEW_H, None, LINE, .62)


def main():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(WIDTH), Mm(HEIGHT)
    deck.core_properties.title = "Framework for Component-Level Bridge Defect Localization"
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(WHITE)
    shapes = slide.shapes
    row_axes = [row + VIEW_OFFSET + VIEW_H/2 for row in ROWS]
    outputs = (33, 44)
    views = []
    for i, (y, name, fill, stroke, windows) in enumerate([
        (ROWS[0], "Image evidence", IMAGE, "94B98D",
         [("Inspection image", "source"), ("Defect mask", "mask")]),
        (ROWS[1], "Component context", MODEL, "B89BC7",
         [("Registered\ncomponent model", "model"), ("Candidate\ncomponent regions", "regions")])
    ]):
        branch = group(shapes, name)
        box(branch, 3, y, 54, 28, fill, stroke)
        label(branch, name, 3, y+1.1, 54, 5.4, 9, heading=True)
        row_frames = []
        for x, (title, mode) in zip(COLUMNS, windows):
            unit = group(branch, title.replace("\n", " "))
            top = y + VIEW_OFFSET
            frame = model_view(unit, x, top) if mode == "model" else crop(
                unit, x, top, VIEW_W, VIEW_H, mode)
            label(unit, title, x-2, top+VIEW_H+.45, VIEW_W+4, 6.2)
            row_frames.append(frame)
        if i == 1:
            # The fine callout is separate from the projection workflow arrow.
            x = COLUMNS[0] + VIEW_W
            top = y + VIEW_OFFSET
            path(branch, [(x, top+.20*VIEW_H), (COLUMNS[1], top+.20*VIEW_H)],
                 stroke=REGION, weight=.45, closed=False)
        views.append((branch, row_frames))

    check = group(shapes, "Spatial overlap check")
    ports = check_ports(check, row_axes, outputs)
    label(check, "Spatial overlap check", 61.5, 11, 42, 5.4, 9, heading=True)
    overlay = group(check, "Shared-view overlay")
    crop(overlay, 64.5, 22, 36, 36*VIEW_H/VIEW_W, "overlap")
    label(overlay, "Shared view", 64.5, 46, 36, 4.6)

    record = group(shapes, "Component-linked defect record")
    record_edge = box(record, *RECORD_BOX, RECORD, "97ACCC", .65)
    label(record, "Component-linked\ndefect record", 120.8, 15.5, 25.9, 8.7, 8.5, heading=True)
    label(record, "Component ID  G-02", 121.2, 25, 25.1, 3.8)
    label(record, "Defect location\nGirder web", 121.2, 29, 25.1, 6.3)
    thumbnail = group(record, "Source image")
    crop(thumbnail, 125.5, 36.2, 16.5, 16.5*VIEW_H/VIEW_W, "source")
    label(thumbnail, "Source image", 121.2, 46.6, 25.1, 4.2)

    review = group(shapes, "Manual review")
    review_edge = box(review, *REVIEW_BOX, "F2F2F0", "A2A3A2")
    label(review, "Manual review", *REVIEW_BOX)

    for i, (branch, (first, second)) in enumerate(views):
        y = row_axes[i]
        connect(branch, (26.5, y), (33.5, y), (first, 3), (second, 1))
        connect(shapes, (54.5, y), (61.5, y), (second, 3), ports[i])
    connect(shapes, (103.5, outputs[0]), (120.5, outputs[0]),
            ports[2], (record_edge, 1))
    connect(shapes, (103.5, outputs[1]), (120.5, 59.25),
            ports[3], (review_edge, 1), elbow=True)
    label(shapes, "Verified", 103.8, 28.1, 16.2, 4.4)
    label(shapes, "Ambiguous", 103.7, 59.8, 16.6, 3.6)

    slide.notes_slide.notes_text_frame.text = (
        "Conceptual framework for component-level bridge defect localization. "
        "The image branch preserves the location of the suspected defect in the source crop. "
        "The contextual branch projects candidate components into the same view. "
        "A shared-view overlap check supports the association. Verified associations retain "
        "the component ID, defect location and source image. Ambiguous associations go to "
        "manual review. All views, masks and records are schematic illustrations."
    )
    deck.save(Path(__file__).with_name("figure.pptx"))


if __name__ == "__main__":
    main()
