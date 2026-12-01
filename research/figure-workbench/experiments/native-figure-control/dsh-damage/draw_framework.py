"""Build a single-slide, all-native figure at 180 mm publication width."""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu

OUT = Path(__file__).resolve().parent
W, H = 1120, 374
U = 180 * 36000 / W
ink, line = '222222', '585858'
Y, YS = 'FFF2CC', 'FFE699'
G, GS = 'D5E8D4', '8EBA76'
P, PS = 'E0D5E7', 'C091D4'
O, OS = 'FBD497', 'F5A748'
B, BS = 'DAE3F3', 'B1C4E6'
MASK, MASK_EDGE = '4889BD', '285A88'
REGION, REGION_EDGE = 'DDD0E8', '8663A0'

p = Presentation()
p.slide_width, p.slide_height = Emu(W * U), Emu(H * U)
p.core_properties.title = 'Component-level defect localization'
p.core_properties.subject = 'Conceptual framework; all views are schematic'
s = p.slides.add_slide(p.slide_layouts[6])
s.background.fill.solid()
s.background.fill.fore_color.rgb = RGBColor.from_string('FFFFFF')


def em(x):
    return Emu(round(x * U))


def color(h):
    return RGBColor.from_string(h)


def remove_theme_effect(sh):
    # Default shape styles can add drop shadows, including on freeforms.
    for ref in sh._element.xpath('./p:style/a:effectRef'):
        ref.set('idx', '0')


def paint(sh, fill, stroke, wt):
    remove_theme_effect(sh)
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = color(fill)
    else:
        sh.fill.background()
    if stroke:
        sh.line.color.rgb = color(stroke)
        sh.line.width = em(wt)
    else:
        sh.line.fill.background()
    return sh


def rect(g, x, y, w, h, fill, stroke=None, wt=1.4, name='Frame'):
    sh = g.add_shape(MSO_SHAPE.RECTANGLE, em(x), em(y), em(w), em(h))
    sh.name = name
    return paint(sh, fill, stroke, wt)


def text(g, x, y, w, h, value, size=20, bold=False, align='center'):
    sh = g.add_textbox(em(x), em(y), em(w), em(h))
    sh.name = value.replace('\n', ' ')
    tf = sh.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(value.split('\n')):
        pp = tf.paragraphs[0] if not i else tf.add_paragraph()
        pp.alignment = {'left': PP_ALIGN.LEFT, 'right': PP_ALIGN.RIGHT, 'center': PP_ALIGN.CENTER}[align]
        pp.line_spacing = em(size * 1.04)
        pp.space_before = pp.space_after = 0
        r = pp.add_run()
        r.text = ln
        r.font.name = 'Liberation Serif'
        r.font.size = em(size)
        r.font.bold = bold
        r.font.color.rgb = color(ink)
    return sh


def group(g, name):
    sh = g.add_group_shape()
    sh.name = name
    return sh.shapes


def poly(g, coords, fill, stroke=None, wt=1, name='Contour', close=True):
    a, *b = [(round(x * U), round(y * U)) for x, y in coords]
    ff = g.build_freeform(*a)
    ff.add_line_segments(b, close=close)
    sh = ff.convert_to_shape()
    sh.name = name
    return paint(sh, fill, stroke, wt)


# One projection and one exact defect outline, shared across all six viewports.
PIER = [(65,76), (107,77.5), (107,100), (65,100)]
PIER_SIDE = [(107,77.5), (122,66), (122,100), (107,100)]
CAP_TOP = [(10,33), (27,21), (142,23), (128,35)]
CAP_FACE = [(10,33), (128,35), (128,76), (10,74)]
CAP_END = [(128,35), (142,23), (142,65), (128,76)]
MASK_OUTLINE = [(81,44),(88,46),(91,45),(94,50),(100,52),(97,55),(99,59),
                (94,61),(92,66),(86,63),(83,66),(80,61),(75,61),(77,56),
                (74,53),(79,49)]


def viewport(g, x, y, w, h, mode):
    v = group(g, f'{mode}: same registered crop')
    k = w / 150
    l = h / 100
    scene = mode == 'Inspection scene'
    context = mode in {'Candidate regions', 'Overlap overlay', 'Linked defect'}
    combined = mode in {'Overlap overlay', 'Linked defect'}
    shaded = mode == 'Linked defect'
    silhouette = mode == 'Defect mask'
    def geom(coords, fill, stroke=None, wt=0.95, name='Model face', close=True):
        return poly(v, [(x+a*k, y+b*l) for a,b in coords], fill, stroke, wt*k, name, close)
    def tag(u, vv, value):
        return text(v, x+u*k-18, y+vv*l-11, 36, 22, value, 18, True)
    rect(v, x, y, w, h, 'EFF2F1' if scene else 'FCFCFB', name='Shared viewport extent')
    if scene:
        geom([(0,12),(150,14),(150,25),(112,25),(15,22),(0,25)], 'BAC1BE', name='Deck underside')
        geom([(0,0),(150,0),(150,14),(0,12)], 'D6DBD7', name='Deck fascia')
    edge = '77766F' if scene else ('BFC6C8' if silhouette else '838B8E')
    geom(PIER_SIDE, 'A0A39E' if scene else ('FBFBFA' if silhouette else 'D8DEE0'), edge, name='C2 return face')
    geom(PIER, ('BFC1B8' if scene else ('F7F8F7' if silhouette else 'ECEEEE')) if not context or shaded else 'F0E9F5',
         REGION_EDGE if context and not shaded else edge, name='C2 pier face')
    geom(CAP_TOP, 'D4D2C8' if scene else ('F7F8F7' if silhouette else 'ECEFF0'), edge, name='C1 cap top')
    geom(CAP_END, '969B97' if scene else ('F3F5F5' if silhouette else 'D4DADC'), edge, name='C1 return face')
    geom(CAP_FACE, 'BAB8AE' if scene else (REGION if context else ('FCFCFB' if silhouette else 'F2F4F4')),
         REGION_EDGE if context else edge, 1.35 if context else 0.95, 'C1 cap face')
    if scene:
        geom([(10,66),(23,66),(49,68),(67,67),(78,70),(99,69),(128,71),(128,76),(10,74)], 'A6A59B', name='Lower face shading')
        geom([(15,39),(39,40),(55,39),(63,41),(49,42),(25,41)], 'C8C5BB', name='Concrete tonal facet')
        geom([(16,61),(29,63),(52,62),(66,64),(61,65),(31,64)], 'B2B0A5', name='Concrete tonal facet')
        geom([(109,42),(118,43),(125,42),(125,44),(110,44)], 'AAA99E', name='Concrete tonal facet')
        geom([(69,82),(75,82),(77,99),(72,99)], 'C9C9C0', name='Pier tonal facet')
        geom(MASK_OUTLINE, '6D665D', '514D45', 0.95, 'Suspected spall footprint')
        geom([(79,51),(83,47),(89,49),(87,53),(90,56),(86,59),(81,56),(77,56)], '897F72', name='Spall inner facet')
        geom([(92,53),(98,52),(95,56),(97,59),(92,62),(91,59)], 'B1A38F', name='Spall exposed edge')
    elif silhouette or combined:
        geom(MASK_OUTLINE, MASK, MASK_EDGE, 1.2, 'Defect mask footprint')
    if context:
        tag(37, 54, 'C1')
        if not shaded:
            tag(87, 88, 'C2')
    rect(v, x, y, w, h, None, '626766', 1.45, 'Viewport perimeter')


root = s.shapes
left = group(root, 'Evidence extraction: image and component branches')
rect(left, 16, 14, 485, 346, Y, YS, 1.65, 'Evidence stage boundary')
text(left, 34, 25, 449, 32, 'Defect and component evidence', 24, True, 'left')

for is_img, y in [(True, 77), (False, 225)]:
    r = group(left, 'Image branch' if is_img else 'Context branch')
    inp = group(r, 'Inspection image and source ID' if is_img else 'Registered component model')
    viewport(inp, 34, y, 150, 100, 'Inspection scene' if is_img else 'Model view')
    text(inp, 28, y+107, 162, 25, 'Inspection image I1' if is_img else 'Registered model', 19.5)
    op = group(r, 'Segmentation operation' if is_img else 'Candidate identification operation')
    rect(op, 205, y+20, 115, 60, G if is_img else P, GS if is_img else PS, 1.65)
    text(op, 210, y+22, 105, 56, 'Segment\ndefect' if is_img else 'Identify\ncandidates', 20.5)
    ev = group(r, 'Defect mask and caption' if is_img else 'Candidate regions and caption')
    viewport(ev, 341, y, 150, 100, 'Defect mask' if is_img else 'Candidate regions')
    text(ev, 334, y+107, 164, 25, 'Defect mask' if is_img else 'Candidate regions', 19.5)

mid = group(root, 'Spatial association in shared view')
text(mid, 525, 25, 265, 32, 'Spatial association', 24, True)
rect(mid, 525, 77, 265, 248, O, OS, 1.7, 'Overlap check boundary')
text(mid, 536, 88, 243, 30, 'Check spatial overlap', 22)
viewport(mid, 560, 129, 195, 130, 'Overlap overlay')
text(mid, 540, 268, 235, 31, 'Shared view', 19.5)

dest = group(root, 'Association outcomes')
text(dest, 884, 25, 220, 32, 'Association outcomes', 24, True)
rec = group(dest, 'Verified record: component, location and source')
rect(rec, 884, 62, 220, 191, B, BS, 1.75, 'Verified record boundary')
text(rec, 896, 69, 196, 27, 'Verified record', 22, True)
viewport(rec, 931, 101, 126, 84, 'Linked defect')
for j, (key, value) in enumerate([('Component ID','C1'), ('Defect location','Cap face'), ('Source image','I1')]):
    yy = 187 + j * 20
    text(rec, 897, yy, 119, 22, key, 19, align='left')
    text(rec, 1019, yy, 72, 22, value, 19, align='right')
review = group(dest, 'Manual review outcome')
rect(review, 884, 267, 220, 60, 'F2F2F0', 'C3C4C2', 1.55, 'Manual review boundary')
text(review, 894, 276, 200, 42, 'Manual review', 22)


def flow(x0, y, x1, name):
    sh = root.add_connector(MSO_CONNECTOR.STRAIGHT, em(x0), em(y), em(x1), em(y))
    sh.name = name
    remove_theme_effect(sh)
    sh.line.color.rgb = color(line)
    sh.line.width = em(1.55)
    e = OxmlElement('a:tailEnd')
    e.set('type', 'stealth')
    e.set('w', 'med')
    e.set('len', 'med')
    sh.line._get_or_add_ln().append(e)


for idx, (y, typ) in enumerate([(127, 'Image'), (275, 'Context')]):
    flow(184, y, 205, typ+' input to operation')
    flow(320, y, 341, typ+' operation to evidence view')
    flow(491, y, 525, typ+' evidence to independent overlap inlet')
flow(790, 127, 884, 'Verified association to record')
flow(790, 297, 884, 'Ambiguous association to review')
text(root, 790, 99, 94, 25, 'Verified', 18.5)
text(root, 790, 269, 94, 25, 'Ambiguous', 18.5)

p.save(OUT / 'framework.pptx')
