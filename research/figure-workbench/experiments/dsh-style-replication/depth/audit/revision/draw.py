from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt


OUTPUT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 150, 109
PANEL_WIDTH, PANEL_HEIGHT = 72, 21
INK, LINE = "222222", "454545"
NEAR, MID, FAR = "FFB63C", "AE3981", "34145A"
PAPER = "FBFAF6"

presentation = Presentation()
presentation.slide_width, presentation.slide_height = Mm(WIDTH), Mm(HEIGHT)
presentation.core_properties.title = "Stereo Depth and Clearance Assessment"
slide = presentation.slides.add_slide(presentation.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")


def group(parent, name):
    shape = parent.add_group_shape()
    shape.name = name
    return shape.shapes


def style(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    shape.line.fill.background()
    default = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if default is not None:
        shape._element.remove(default)
    return shape


def rect(parent, x, y, w, h, color):
    return style(parent.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h)), color)


def label(parent, value, x, y, w, h, size=8, left=False, fill=None):
    shape = parent.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = value.replace("\n", " ")
    if fill:
        style(shape, fill)
    frame = shape.text_frame
    frame.margin_left = Mm(0.8 if left else 0)
    frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    for index, row in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
        paragraph.space_before = paragraph.space_after = Pt(0)
        paragraph.line_spacing = Pt(size)
        run = paragraph.add_run()
        run.text = row
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = False
        run.font.color.rgb = RGBColor.from_string(INK)
    return shape


def polygon(parent, points, color):
    start, *rest = [(round(Mm(x)), round(Mm(y))) for x, y in points]
    path = parent.build_freeform(*start)
    path.add_line_segments(rest, close=True)
    return style(path.convert_to_shape(), color)


def wire(parent, name, points, width=0.65, arrow=True, color=LINE):
    for index, (start, end) in enumerate(zip(points, points[1:])):
        shape = parent.add_connector(MSO_CONNECTOR.STRAIGHT, *(Mm(v) for p in (start, end) for v in p))
        shape.name = name
        shape.line.color.rgb = RGBColor.from_string(color)
        shape.line.width = Pt(width)
        props = shape._element.spPr
        props.append(OxmlElement("a:effectLst"))
        inherited = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
        if inherited is not None:
            shape._element.remove(inherited)
        if arrow and index == len(points) - 2:
            tip = OxmlElement("a:tailEnd")
            tip.set("type", "triangle")
            tip.set("w", "sm")
            tip.set("len", "sm")
            props.get_or_add_ln().append(tip)
    return shape


def clip(points, axis, edge, sign):
    result = []
    for a, b in zip(points[-1:] + points[:-1], points):
        a_inside = sign * (a[axis] - edge) >= 0
        b_inside = sign * (b[axis] - edge) >= 0
        if a_inside != b_inside:
            t = (edge - a[axis]) / (b[axis] - a[axis])
            result.append(tuple(v + t * (w - v) for v, w in zip(a, b)))
        if b_inside:
            result.append(b)
    return result


def scene(parent, origin, view, variant):
    ox, oy = origin
    depth = view == "Depth"
    camera = 0.23 if view == "Rectified right" else 0
    vanishing = 39 if variant == "A" else 33
    rect(parent, ox, oy, PANEL_WIDTH, PANEL_HEIGHT, FAR if depth else "515957")

    def surface(vertices, material, depth_color):
        points = [(vanishing + 25 * (x - camera) / z, 8.2 + 25 * (1.55 - y) / z)
                  for x, y, z in vertices]
        for axis, edge, sign in ((0, 0, 1), (0, PANEL_WIDTH, -1),
                                 (1, 0, 1), (1, PANEL_HEIGHT, -1)):
            points = clip(points, axis, edge, sign)
            if len(points) < 3:
                return
        polygon(parent, [(ox + x, oy + y) for x, y in points],
                depth_color if depth else material)

    def front(left, right, low, high, distance, material, depth_color):
        surface([(left, low, distance), (right, low, distance),
                 (right, high, distance), (left, high, distance)], material, depth_color)

    def strip(x1, x2, y, near, far, material, depth_color):
        surface([(x1, y, near), (x2, y, near), (x2, y, far), (x1, y, far)],
                material, depth_color)

    def wall(x, high, near, far, material, depth_color, low=0):
        surface([(x, low, near), (x, low, far), (x, high, far), (x, high, near)],
                material, depth_color)

    def obstacle(left, right, high, near, far, colors, depth_color):
        strip(left, right, high, near, far, colors[0], depth_color)
        side = right if right < 0 else left
        wall(side, high, near, far, colors[1], depth_color)
        front(left, right, 0, high, near, colors[2], depth_color)

    walls = ("A8AAA0", "777C76") if variant == "A" else ("B5A18B", "8B7866")
    front(-3.6, 3.6, 0, 3.5, 16, "69736E", FAR)
    front(-1.4, 1.4, 0, 2.6, 15.9, "323C3D", FAR)
    front(-1.12, 1.12, 0, 2.36, 15.8, "526F70", "200D3C")
    bands = [(8, 16, FAR), (3.4, 8, MID), (0.75, 3.4, NEAR)]
    for start, end, shade in bands:
        floor = {FAR: "49226C", MID: "C34C81", NEAR: "EB9233"}[shade]
        ceiling = {FAR: "391957", MID: "902C79", NEAR: "E79B42"}[shade]
        strip(-3.6, 3.6, 0, start, end, "676A62" if variant == "A" else "746B63", floor)
        strip(-3.6, 3.6, 3.5, start, end, "8C8E84" if variant == "A" else "89786D", ceiling)
        wall(-3.6, 3.5, start, end, walls[0], shade)
        wall(3.6, 3.5, start, end, walls[1], shade)
        for edge in (-2.5, 2.5):
            strip(edge, edge + 0.08, 0.007, start, end,
                  "C0AD7E" if variant == "A" else "D0C7AA", shade)
        for edge in (-1.55, 1.55):
            strip(edge, edge + 0.072, 3.485, start, end, "D6D6C6", shade)
        for edge in (-3.595, 3.595):
            wall(edge, 0.28, start, end, "52584F", shade, 0.11)

    if variant == "A":
        for distance in (10.8, 6.9, 4.8):
            shade = FAR if distance >= 8 else MID
            front(-3.59, -3.37, 0, 3.5, distance, "6D7971", "642975" if shade == FAR else "9B327F")
            front(3.34, 3.59, 0, 3.5, distance, "53605A", shade)
            front(-3.59, 3.59, 3.22, 3.50, distance, "676F67", shade)
        for distance in (7.7, 5.7, 3.9):
            wall(-3.56, 2.35, distance, distance + 0.61, "4F6762", "8F2D77", 1.06)
            wall(-3.55, 2.13, distance + 0.10, distance + 0.50, "94AAA0", MID, 1.35)
        obstacle(1.9, 2.63, 0.97, 3.1, 4.1, ("B39A75", "6D6654", "8A7354"), NEAR)
        obstacle(2.74, 3.32, 1.32, 2.58, 3.42, ("C4AD87", "847355", "AA8A60"), NEAR)
        front(2.82, 3.23, 0.75, 0.91, 2.575, "D8C9AC", NEAR)
    else:
        for distance, shade in ((10, FAR), (7.2, MID), (4.5, MID)):
            front(-3.58, -2.98, 0, 3.5, distance, "796659", "54236C" if shade == FAR else "932B77")
            front(2.98, 3.58, 0, 3.5, distance, "6F6155", "54236C" if shade == FAR else "932B77")
            front(-2.98, 2.98, 2.98, 3.5, distance, "817163", "54236C" if shade == FAR else "932B77")
            front(-3.03, -2.98, 0, 2.98, distance, "C0A48A", shade)
        for distance in (7.6, 5.9):
            wall(3.585, 2.48, distance, distance + 0.95, "685954", MID, 0.97)
        obstacle(-2.7, -1.1, 0.54, 2.25, 3.65, ("B18263", "794E3A", "936247"), NEAR)
        obstacle(-2.45, -1.42, 0.96, 2.75, 3.43, ("D1A87C", "946C4E", "A87A54"), NEAR)
        obstacle(1.98, 2.51, 1.13, 3.85, 4.32, ("A7A694", "697163", "808372"), "D05A8D")
    label(parent, view, ox + 0.8, oy + 0.75, 19, 3.6, left=True, fill=PAPER)


for case, x in (("A", 2), ("B", 76)):
    column = group(slide.shapes, f"Scene {case}")
    label(column, f"Scene {case}", x, 1.0, PANEL_WIDTH, 4, size=9)
    for row, view in enumerate(("Rectified left", "Rectified right", "Depth")):
        scene(group(column, view), (x, 6 + row * 22), view, case)

auxiliary = group(slide.shapes, "Per-scene stereo and clearance processing")
rect(auxiliary, 2, 73, 146, 34, "F8F8F6")
legend = group(auxiliary, "Qualitative depth legend")
for x, color, value in ((113, NEAR, "Near"), (125, MID, "Mid"), (136, FAR, "Far")):
    rect(legend, x, 75.5, 2.1, 2.1, color)
    label(legend, value, x + 2.6, 74.5, 9, 4, left=True)
label(auxiliary, "Camera calibration", 42, 74.4, 29, 4)

inputs = group(auxiliary, "Left and right rectification")
label(inputs, "Left", 3.7, 86, 9, 4)
label(inputs, "Right", 2.7, 94.5, 9, 4)
label(inputs, "Rectify", 15, 86, 11, 4, fill="EDEFEA")
label(inputs, "Rectify", 26, 94.5, 11, 4, fill="EDEFEA")
wire(inputs, "Left image to left rectification", [(12.7, 88), (15, 88)])
wire(inputs, "Right image to right rectification", [(11.7, 96.5), (26, 96.5)])

pair = group(auxiliary, "Rectified stereo pair")
rect(pair, 40, 85, 10, 14, "EDEFEA")
label(pair, "Pair", 40, 89.5, 10, 5)
wire(auxiliary, "Left rectified image to pair", [(26, 88), (40, 88)])
wire(auxiliary, "Right rectified image to pair", [(37, 96.5), (40, 96.5)])

match = group(auxiliary, "Stereo match and disparity")
label(match, "Stereo match", 54, 100.4, 19, 4)
rect(match, 55, 87, 17, 10, "EDEFEA")
for offset, dot in ((0, 3.0), (8.8, 1.6)):
    rect(match, 56 + offset, 90, 6.3, 4, "CFD8D3")
    rect(match, 56 + offset + dot, 91.4, 1.05, 1.05, "536B62")
wire(match, "Corresponding epipolar row", [(56, 91.92), (71.1, 91.92)], 0.45, False, "88968D")

conversion = group(auxiliary, "Disparity to depth")
label(conversion, "Depth conversion", 83, 100.4, 23, 4)
rect(conversion, 86.5, 87, 16, 10, "EDEFEA")
rect(conversion, 88, 88.7, 13, 6.6, FAR)
polygon(conversion, [(88, 88.7), (93.1, 90.8), (93.1, 93.1), (88, 95.3)], MID)
polygon(conversion, [(101, 88.7), (95.9, 90.8), (95.9, 93.1), (101, 95.3)], MID)
polygon(conversion, [(88, 95.3), (93.1, 93.1), (95.9, 93.1), (101, 95.3)], NEAR)
label(auxiliary, "Disparity", 71.5, 94, 15, 4)

projection = group(auxiliary, "Valid pixels and 3D points")
label(projection, "Back-project\nvalid pixels", 107, 99.7, 22, 6.5)
rect(projection, 109, 87, 17, 10, "EDEFEA")
for x, y in ((110.5, 90.0), (112, 91.5), (113.5, 93.0)):
    rect(projection, x, y, 1, 1, "667870")
wire(projection, "Valid pixel to corresponding point", [(115, 92), (119, 92)], 0.65)
for x, y in ((120.3, 90.0), (123.0, 89.4), (121.6, 92.0), (123.5, 92.7), (120.0, 94.0)):
    dot = projection.add_shape(MSO_SHAPE.OVAL, Mm(x), Mm(y), Mm(0.9), Mm(0.9))
    style(dot, "52695E")
label(auxiliary, "Depth", 101.5, 94, 9, 4)
label(auxiliary, "3D points", 124.8, 82.3, 14, 4)

section = group(auxiliary, "Channel section and clearance")
label(section, "Channel section", 126.8, 100.4, 21.2, 4)
polygon(section, [(135, 94), (135, 86), (147, 86), (147, 94),
                  (145.8, 94), (145.8, 87.2), (136.2, 87.2), (136.2, 94)], "809088")
rect(section, 135, 94, 12, 0.65, "809088")
rect(section, 144.7, 91.2, 1.2, 2.9, "9E7963")
wire(section, "Clearance dimension", [(136.25, 92), (144.55, 92)], 0.55, False)
for x in (136.25, 144.55):
    wire(section, "Clearance dimension tick", [(x, 91.4), (x, 92.6)], 0.55, False)
label(section, "Clearance", 131.7, 95, 16.3, 4)

for name, start, end in (
    ("Pair to stereo match", 50, 55),
    ("Disparity to depth conversion", 72, 86.5),
    ("Depth to valid-pixel back-projection", 102.5, 109),
    ("3D points to channel section", 126, 135),
):
    wire(auxiliary, name, [(start, 92), (end, 92)])

calibration = group(auxiliary, "Calibration constraints")
wire(calibration, "Calibration to distribution line", [(56.5, 78.4), (56.5, 81)], 0.5, False)
wire(calibration, "Calibration distribution line", [(3, 81), (117.5, 81)], 0.5, False)
for name, x, y in (("left rectification", 21, 86),
                   ("depth conversion", 94.5, 87), ("back-projection", 117.5, 87)):
    wire(calibration, f"Calibration to {name}", [(x, 81), (x, y)], 0.5)
wire(calibration, "Calibration to right rectification",
     [(3, 81), (3, 92.2), (31.5, 92.2), (31.5, 94.5)], 0.5)

slide.notes_slide.notes_text_frame.text = (
    "Stereo Depth and Clearance Assessment. Two fictional channels illustrate how calibrated "
    "stereo pairs yield depth in the left rectified image coordinates. Depth colors indicate "
    "qualitative near, mid and far regions. Valid pixels are back-projected with camera "
    "calibration, then used to assess clearance in a channel section."
)
presentation.save(OUTPUT / "figure.pptx")
