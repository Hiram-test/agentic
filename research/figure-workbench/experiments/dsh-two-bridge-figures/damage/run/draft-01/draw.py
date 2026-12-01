"""Build the redesigned, editable bridge localization framework."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


WIDTH, HEIGHT = 150, 55
INK, LINE = "222222", "454545"
ROSE, REGION = "B85A70", "76518A"

# Three zones at final publication scale, in millimetres.
VIEW_W = 20
VIEW_H = VIEW_W * 13 / 21
SOURCE_X, EVIDENCE_X = 3, 29
IMAGE_Y, MODEL_Y = 9, 31
SHARED = (58, 11, 45, 45 * 13 / 21)
RECORD = (120, 8, 27, 34)
REVIEW = (120, 45, 27, 7)
FOLD_X = 106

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


def xml(parent, tag, **attributes):
    element = OxmlElement(tag)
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


def box(shapes, x, y, w, h, fill=None, stroke=None, weight=.6, radius=0):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = shapes.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h))
    if radius:
        shape.adjustments[0] = radius / min(w, h)
    return paint(shape, fill, stroke, weight)


def label(shapes, content, x, y, w, h, size=8):
    box = shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    frame = box.text_frame
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    lines = [[(line, False)] for line in content.split("\n")] if isinstance(content, str) else [content]
    for index, runs in enumerate(lines):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.line_spacing = Pt(size + .6)
        for wording, bold in runs:
            run = paragraph.add_run()
            run.text = wording
            run.font.name = "Times New Roman"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color(INK)
    return box


def path(shapes, points, fill=None, stroke=None, weight=.55, closed=True):
    units = [(Mm(x), Mm(y)) for x, y in points]
    builder = shapes.build_freeform(*units[0])
    builder.add_line_segments(units[1:], close=closed)
    return paint(builder.convert_to_shape(), fill, stroke, weight)


def group(shapes, name):
    result = shapes.add_group_shape()
    result.name = name
    return result.shapes


def crop(shapes, x, y, w, h, mode, border=.60):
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
    return box(shapes, x, y, w, h, None, LINE, border)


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
    return box(shapes, x, y, VIEW_W, VIEW_H, None, LINE, .60)


def endpoint(shape, index, x, y):
    return shape, index, x, y


def window_port(shapes, x, y, side, name):
    """Place a native connection site directly on the shared window border."""
    west = side == "west"
    anchor = box(shapes, x if west else x - .3, y - .2, .3, .4)
    anchor.name = name
    return endpoint(anchor, 1 if west else 3, x, y)


def connect(shapes, name, source, target, width=.65, fold_x=None):
    start_shape, start_site, x0, y0 = source
    end_shape, end_site, x1, y1 = target
    kind = MSO_CONNECTOR.STRAIGHT if fold_x is None else MSO_CONNECTOR.ELBOW
    connector = shapes.add_connector(kind, Mm(x0), Mm(y0), Mm(x1), Mm(y1))
    connector.name = name
    connector.line.color.rgb = color(LINE)
    connector.line.width = Pt(width)
    stroke = connector._element.spPr.get_or_add_ln()
    xml(stroke, "a:prstDash", val="solid")
    xml(stroke, "a:tailEnd", type="stealth", w="med", len="med")
    if fold_x is not None:
        geometry = connector._element.xpath("./p:spPr/a:prstGeom")[0]
        adjustment = geometry.xpath("./a:avLst")[0]
        xml(adjustment, "a:gd", name="adj1",
            fmla=f"val {round(100000 * (fold_x - x0) / (x1 - x0))}")
    refs = connector._element.nvCxnSpPr.cNvCxnSpPr
    xml(refs, "a:stCxn", id=start_shape.shape_id, idx=start_site)
    xml(refs, "a:endCxn", id=end_shape.shape_id, idx=end_site)
    for effect in connector._element.xpath("./p:style/a:effectRef"):
        effect.set("idx", "0")


def evidence_row(shapes, y, name, source_name, result_name, mode, accent):
    row = group(shapes, name)
    source = group(row, source_name.replace("\n", " "))
    result = group(row, result_name.replace("\n", " "))
    if mode == "mask":
        source_frame = crop(source, SOURCE_X, y, VIEW_W, VIEW_H, "source")
    else:
        source_frame = model_view(source, SOURCE_X, y)
    box(result, EVIDENCE_X - 1.2, y - 1.2, VIEW_W + 2.4, VIEW_H + 2.4, accent)
    result_frame = crop(result, EVIDENCE_X, y, VIEW_W, VIEW_H, mode)
    for panel, x, wording in ((source, SOURCE_X, source_name),
                               (result, EVIDENCE_X, result_name)):
        label(panel, wording, x - 1, y + VIEW_H + 2.0, VIEW_W + 2,
              6.1 if "\n" in wording else 3.4)

    axis = y + VIEW_H / 2
    connect(row, f"{name}: local transformation",
            endpoint(source_frame, 3, SOURCE_X + VIEW_W, axis),
            endpoint(result_frame, 1, EVIDENCE_X, axis))
    if mode == "regions":
        crop_top = y + .20 * VIEW_H
        path(row, [(SOURCE_X + VIEW_W, crop_top), (EVIDENCE_X, crop_top)],
             stroke=REGION, weight=.45, closed=False).name = "Crop correspondence"
    return endpoint(result_frame, 3, EVIDENCE_X + VIEW_W, axis)


def main():
    theme = json.loads(Path(__file__).with_name("theme-update.json").read_text())
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(WIDTH), Mm(HEIGHT)
    deck.core_properties.title = theme["title"]
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color("FFFFFF")
    canvas = slide.shapes

    mask = evidence_row(canvas, IMAGE_Y, "Image evidence", "Inspection image",
                        "Defect mask", "mask", "D3E5D0")
    candidates = evidence_row(canvas, MODEL_Y, "Component context",
                              "Registered\ncomponent model",
                              "Candidate\ncomponent regions", "regions", "DFD2E6")
    check = group(canvas, "Spatial overlap check")
    box(check, 55.5, 8, 48.8, 38.5, "FFF1CC", "E9CB7E", .50)
    x, y, w, h = SHARED
    overlay = group(check, "Shared view")
    crop(overlay, x, y, w, h, "overlap", border=.70)
    label(overlay, "Shared view", x, y + h + 1.1, w, 4.5, 8.5)
    mask_in = window_port(overlay, x, mask[3], "west", "Mask inlet")
    regions_in = window_port(overlay, x, candidates[3], "west", "Candidates inlet")

    record = group(canvas, "Component-linked defect record")
    rx, ry, rw, rh = RECORD
    record_frame = box(record, *RECORD, "D9E2F2", "A5B9DA", .65, radius=3)
    label(record, "Component-linked\ndefect record", rx + 1, ry + 1.7, rw - 2, 6.8, 8.5)
    label(record, [("Component ID ", True), ("G-02", False)], rx, ry + 9.1, rw, 3.6)
    label(record, "Defect location\nGirder web", rx, ry + 13.0, rw, 6.2)
    thumb = group(record, "Source image")
    crop(thumb, rx + 5.5, ry + 20, 16, 16 * 13 / 21, "source", border=.45)
    label(thumb, "Source image", rx, ry + 30.0, rw, 3.5)
    review = group(canvas, "Manual review")
    review_frame = box(review, *REVIEW, "F2F2F0", "AAABA8", .50, radius=1.8)
    label(review, "Manual review", *REVIEW, size=8.5)

    verified_y = ry + rh / 2
    ambiguous_y = y + h - 3.0
    review_y = REVIEW[1] + REVIEW[3] / 2
    verified = window_port(overlay, x + w, verified_y, "east", "Verified outlet")
    ambiguous = window_port(overlay, x + w, ambiguous_y, "east", "Ambiguous outlet")
    connect(canvas, "Mask to shared view", mask, mask_in)
    connect(canvas, "Candidates to shared view", candidates, regions_in)
    connect(canvas, "Verified association", verified,
            endpoint(record_frame, 1, rx, verified_y))
    connect(canvas, "Ambiguous association", ambiguous,
            endpoint(review_frame, 1, REVIEW[0], review_y), width=.60, fold_x=FOLD_X)
    label(canvas, "Verified", x + w, verified_y - 5.1, rx - x - w, 3.6)
    label(canvas, "Ambiguous", FOLD_X, review_y - 5.1, rx - FOLD_X, 3.6)

    label(canvas, [("Evidence", True)], 3, 2, 46, 4.5, 10)
    label(canvas, [("Spatial overlap ", False), ("check", True)], 55.5, 2, 48.8, 4.5, 10)
    label(canvas, [("Disposition", True)], rx, 2, rw, 4.5, 10)
    slide.notes_slide.notes_text_frame.text = theme["caption"]
    deck.save(Path(__file__).with_name("figure.pptx"))


if __name__ == "__main__":
    main()
