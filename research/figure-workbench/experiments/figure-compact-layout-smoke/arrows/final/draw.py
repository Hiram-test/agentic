"""Editable bridge segmentation schematic. Coordinates are in millimetres."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

TITLE = "Bridge Surface Defect Segmentation"
INK, MODULE, WIRE = "222222", "444444", "555555"
YELLOW = ("FFF1CC", "FFE38C")
GREEN = ("D2E5D0", "8BBE74")
PURPLE = ("DDD3E5", "C38AD8")
ORANGE = ("FAD49A", "F6A543")
CRACK, SPALL = "315F9C", "D58546"

deck = Presentation()
deck.slide_width, deck.slide_height = Mm(150), Mm(53)
deck.core_properties.title = TITLE
deck.core_properties.subject = "Editable schematic with original vector artwork"
slide = deck.slides.add_slide(deck.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
root = slide.shapes


def suppress_effects(shape):
    shape._element.spPr.append(OxmlElement("a:effectLst"))
    theme_style = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if theme_style is not None:
        theme_style.find("{http://schemas.openxmlformats.org/drawingml/2006/main}effectRef").set("idx", "0")


def style(shape, fill=None, stroke=None, width=0.6):
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    else:
        shape.fill.background()
    if stroke:
        shape.line.color.rgb = RGBColor.from_string(stroke)
        shape.line.width = Pt(width)
    else:
        shape.line.fill.background()
    suppress_effects(shape)
    return shape


def box(where, x, y, w, h, fill=None, stroke=None, width=0.6, kind=MSO_SHAPE.RECTANGLE):
    return style(where.add_shape(kind, Mm(x), Mm(y), Mm(w), Mm(h)), fill, stroke, width)


def label(where, words, x, y, w, h, size=8, bold=False, color=INK):
    shape = where.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = words
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    shape.name = words
    return shape


def group(where, name):
    shape = where.add_group_shape()
    shape.name = name
    return shape.shapes


def path(where, vertices, fill=None, stroke=None, width=0.6):
    points = [(int(Mm(x)), int(Mm(y))) for x, y in vertices]
    shape = where.build_freeform(*points[0]).add_line_segments(
        points[1:], close=fill is not None
    ).convert_to_shape()
    return style(shape, fill, stroke, width)


def arrow(name, start, end, width, source=None, target=None, head=True, where=root):
    shape = where.add_connector(
        MSO_CONNECTOR.STRAIGHT, *(Mm(v) for v in (*start, *end))
    )
    shape.name = name
    shape.line.color.rgb = RGBColor.from_string(WIRE)
    shape.line.width = Pt(width)
    line = shape._element.spPr.get_or_add_ln()
    if head:
        cap = OxmlElement("a:tailEnd")
        cap.set("type", "stealth")
        cap.set("w", "sm")
        cap.set("len", "sm")
        line.append(cap)
    suppress_effects(shape)
    props = shape._element.nvCxnSpPr.cNvCxnSpPr
    for tag, port in (("stCxn", source), ("endCxn", target)):
        if port:
            node = OxmlElement(f"a:{tag}")
            node.set("id", str(port[0].shape_id))
            node.set("idx", str(port[1]))
            props.append(node)


def bridge(where, x, y, overlay=False):
    scene = group(where, "Bridge deck vector artwork")
    box(scene, x, y, 27, 14, "DEE5E2")
    def local(vertices, fill=None, stroke=None, width=0.6):
        return path(scene, [(x + dx, y + dy) for dx, dy in vertices], fill, stroke, width)

    # Oblique view showing the pavement, the bridge edge and the parapets.
    local([(0, 11), (11, 0), (25, 0), (17, 14), (0, 14)], "A8A49C")
    local([(0, 11), (12.5, 0), (23.5, 0), (15.8, 14), (0, 14)], "C3BEB3")
    local([(17, 14), (25, 0), (26, 0), (18.6, 14)], "797E7C")
    local([(0, 9.4), (10.3, 0), (12.5, 0), (0, 11)], "EFEBE1")
    local([(1, 14), (14.3, 0)], stroke="B0AB9F", width=0.45)
    local([(3.8, 11.8), (5.9, 9.6), (8.4, 9.1), (10.1, 6.9),
           (12.6, 6.3), (13.3, 4.8)], stroke="827F76", width=0.43)
    local([(12.3, 9.9), (13.2, 8.4), (15.2, 8.3), (16.1, 9.2),
           (15.6, 10.5), (13.7, 11.2), (12.4, 10.8)], "A39E92")
    if overlay:
        masks = group(where, "Candidate mask layers")
        def mask(vertices, fill=None, stroke=None, width=1):
            path(masks, [(x + dx, y + dy) for dx, dy in vertices], fill, stroke, width)

        mask([(3.8, 11.8), (5.9, 9.6), (8.4, 9.1), (10.1, 6.9),
              (12.6, 6.3), (13.3, 4.8)], stroke=CRACK, width=1.35)
        mask([(8.4, 9.1), (9.4, 10.1), (10.2, 10.4)], stroke=CRACK, width=0.9)
        mask([(12.3, 9.9), (13.2, 8.4), (15.2, 8.3), (16.1, 9.2),
              (15.6, 10.5), (13.7, 11.2), (12.4, 10.8)], SPALL)
    return box(where, x, y, 27, 14, stroke="474747")


model = group(root, "Model and its components")
box(model, 37, 4, 64, 35, *YELLOW).name = "Segmentation model boundary"

rgb = group(root, "RGB input")
label(rgb, "Bridge-deck RGB", 4, 2.1, 27, 4, 7.5)
rgb_port = bridge(rgb, 4, 7)

prompts = group(root, "Inspector point or box input")
prompt_port = box(prompts, 4, 25, 27, 14, "FFFFFF", "474747")
for x in (7.4, 19.6):
    box(prompts, x, 26.5, 8, 7.1, "F1EEF3", "C5B8CC", 0.42)
box(prompts, 10.55, 29.2, 1.7, 1.7, "805594", kind=MSO_SHAPE.OVAL)
box(prompts, 21.25, 28, 4.7, 4.1, stroke="805594", width=0.68)
label(prompts, "Point or box", 4, 34.2, 27, 3.8, 7.5)

image = group(model, "One-time image encoding")
image_port = box(image, 40, 8, 19, 12, *GREEN)
label(image, "Image encoder", 40, 9.3, 19, 4, color=MODULE)
label(image, "Encode once", 40, 13.8, 19, 4)

cache = group(model, "Cached image features")
cache_port = box(cache, 65, 10.2, 12, 7.6, *GREEN)
for row in range(2):
    for col, color in enumerate(("8FBA84", "BCD8B5", "9EC698", "C6DDBE")):
        box(cache, 66.65 + col * 2.25, 11.9 + row * 2.25, 1.9, 1.9, color)
label(cache, "Cached image", 60, 18.1, 22, 3.65, 7.5)
label(cache, "features", 60, 21.1, 22, 3.65, 7.5)

prompt = group(model, "Prompt encoding")
prompt_encoder = box(prompt, 40, 26, 19, 12, *PURPLE)
label(prompt, "Prompt encoder", 40, 30, 19, 4, color=MODULE)

decoder = group(model, "Mask decoding")
# Custom connection sites keep both input arrows attached to distinct inlets.
decoder_port = path(decoder, [(83, 8), (98, 8), (98, 38), (83, 38)], *ORANGE)
geometry = decoder_port._element.spPr.find(
    "{http://schemas.openxmlformats.org/drawingml/2006/main}custGeom"
)
sites = OxmlElement("a:cxnLst")
for angle, x, y in (("10800000", "l", "upper"), ("10800000", "l", "lower"),
                    ("0", "r", "upper")):
    site = OxmlElement("a:cxn")
    site.set("ang", angle)
    pos = OxmlElement("a:pos")
    pos.set("x", x)
    pos.set("y", y)
    site.append(pos)
    sites.append(site)
guides = OxmlElement("a:gdLst")
for name, proportion in (("upper", 20000), ("lower", 80000)):
    guide = OxmlElement("a:gd")
    guide.set("name", name)
    guide.set("fmla", f"*/ h {proportion} 100000")
    guides.append(guide)
geometry.replace(geometry.find(guides.tag), guides)
geometry.replace(geometry.find(sites.tag), sites)
label(decoder, "Mask", 83, 19, 15, 4, color=MODULE)
label(decoder, "decoder", 83, 23, 15, 4, color=MODULE)

result = group(root, "Candidate overlay and mask legend")
label(result, "Candidate mask overlay", 107, 2.1, 39, 4, 7.5)
overlay_port = bridge(result, 113, 7, overlay=True)
legend = group(result, "Crack and spall mask key")
path(legend, [(111.5, 24), (113, 23.2), (114.5, 24)], stroke=CRACK, width=1)
label(legend, "Crack", 115, 22, 8, 4, 7.5)
path(legend, [(132, 23.1), (134, 23.4), (134.4, 24.7), (132.3, 24.8)], SPALL)
label(legend, "Spall", 135, 22, 7, 4, 7.5)

review = group(root, "Inspector review and confirmation")
review_port = box(review, 107, 29, 39, 10, "F0F3F8", "ABBAD1")
label(review, "Inspector review", 107, 29.7, 39, 4)
label(review, "Confirm", 131.5, 34.1, 13, 4)
# The central review exit is shared by the confirmation and revision choices.
arrow("Review decision stem", (126.5, 33.8), (126.5, 39), .60, head=False, where=review)
arrow("Review to confirmation", (126.5, 36.1), (131.5, 36.1), .60, where=review)

# Rectangle connection sites are top, left, bottom, right.
arrow("RGB to image encoder", (31, 14), (40, 14), .70, (rgb_port, 3), (image_port, 1))
arrow("Image encoder to cache", (59, 14), (65, 14), .70, (image_port, 3), (cache_port, 1))
arrow("Cached features to decoder", (77, 14), (83, 14), .70, (cache_port, 3), (decoder_port, 0))
arrow("Candidate masks to overlay", (98, 14), (113, 14), .70, (decoder_port, 2), (overlay_port, 1))
arrow("Overlay to inspector", (126.5, 21), (126.5, 29), .70, (overlay_port, 2), (review_port, 0))
arrow("Point or box to prompt encoder", (31, 32), (40, 32), .60, (prompt_port, 3), (prompt_encoder, 1))
arrow("Encoded prompt to decoder", (59, 32), (83, 32), .60, (prompt_encoder, 3), (decoder_port, 1))

feedback = (
    ("Review exit", (126.5, 39), (126.5, 44.5), (review_port, 2), None, False),
    ("Feedback to operation", (126.5, 44.5), (82.8, 44.5), None, None, False),
    ("Feedback from operation", (60.2, 44.5), (17.5, 44.5), None, None, False),
    ("Feedback to point or box", (17.5, 44.5), (17.5, 39), None, (prompt_port, 2), True),
)
for name, start, end, source, target, head in feedback:
    arrow(name, start, end, .60, source, target, head)
label(root, "Revise prompt", 60.2, 42.5, 22.6, 4)
for name, x, w in (("Inputs", 4, 27), ("Model", 37, 64), ("Review", 107, 39)):
    label(root, name, x, 47.9, w, 4.2, 10, True)

deck.save(Path(__file__).with_name("figure.pptx"))
