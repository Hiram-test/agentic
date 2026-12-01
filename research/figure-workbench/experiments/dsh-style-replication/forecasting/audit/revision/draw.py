"""Build the editable forecast diagram. Coordinates are in millimetres."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

INK = "222222"
PINK, RED = "F6CCCA", "B74642"
GREEN, LEAF = "D2E6D1", "7FAF61"
BLUE, STEEL = "D7E4F8", "6489BD"
DARK_BLUE = "254F81"
GRAY, GRAPHITE = "F2F2F2", "666666"


def rgb(value):
    return RGBColor.from_string(value)


def disable_effects(shape):
    for reference in shape._element.xpath("./p:style/a:effectRef"):
        reference.set("idx", "0")
    shape._element.spPr.append(OxmlElement("a:effectLst"))


def box(parent, name, x, y, w, h, fill, border=None, radius=0, weight=.70):
    preset = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = parent.add_shape(preset, Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = name
    disable_effects(shape)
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


def label(parent, name, x, y, w, h, size=9, bold=False, align=PP_ALIGN.CENTER):
    shape = parent.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    shape.name = name
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = name
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(INK)
    return shape


def path(parent, name, points, stroke=None, width=.65, fill=None):
    builder = parent.build_freeform(*map(Mm, points[0]))
    builder.add_line_segments([tuple(map(Mm, p)) for p in points[1:]], close=fill is not None)
    shape = builder.convert_to_shape()
    shape.name = name
    disable_effects(shape)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if stroke:
        shape.line.color.rgb = rgb(stroke)
        shape.line.width = Pt(width)
    else:
        shape.line.fill.background()
    return shape


def dot(parent, name, x, y, radius, color):
    shape = parent.add_shape(MSO_SHAPE.OVAL, Mm(x-radius), Mm(y-radius),
                             Mm(2*radius), Mm(2*radius))
    shape.name = name
    disable_effects(shape)
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()


def group(parent, name):
    shape = parent.add_group_shape()
    shape.name = name
    return shape.shapes


def port(parent, name, x, y, side):
    """An invisible editable anchor at the edge of a grouped semantic object."""
    # Rectangle connection indices are top, left, bottom, right.
    offset = {0: (-.05, 0), 1: (0, -.05), 2: (-.05, -.1), 3: (-.1, -.05)}
    dx, dy = offset[side]
    anchor = box(parent, name, x+dx, y+dy, .1, .1, "FFFFFF")
    anchor.fill.background()
    return (anchor, side, x, y)


def element(tag, **attrs):
    node = OxmlElement("a:" + tag)
    for key, value in attrs.items():
        node.set(key, str(value))
    return node


def connect(parent, name, source, target, weight, curved=False):
    start, start_side, x1, y1 = source
    end, end_side, x2, y2 = target
    kind = MSO_CONNECTOR.CURVE if curved else MSO_CONNECTOR.STRAIGHT
    arrow = parent.add_connector(kind, Mm(x1), Mm(y1), Mm(x2), Mm(y2))
    arrow.name = name
    disable_effects(arrow)
    properties = arrow._element.xpath("./p:nvCxnSpPr/p:cNvCxnSpPr")[0]
    properties.append(element("stCxn", id=start.shape_id, idx=start_side))
    properties.append(element("endCxn", id=end.shape_id, idx=end_side))
    arrow.line.color.rgb = rgb(INK)
    arrow.line.width = Pt(weight)
    arrow.line.dash_style = MSO_LINE_DASH_STYLE.SOLID
    arrow.line._get_or_add_ln().append(element("tailEnd", type="stealth", w="med", len="med"))

def make_figure():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Mm(150), Mm(65)
    title = "Short-Term Building Energy Forecasting"
    deck.core_properties.title = title
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide._element.cSld.set("name", title)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb("FFFFFF")
    shapes = slide.shapes

    history = group(shapes, "Meter History region")
    forecast = group(shapes, "Forecasting region")
    outlook = group(shapes, "24-hour Outlook region")
    for region, name, x, width, fill, border in [
        (history, "Meter History", 3, 38, PINK, RED),
        (forecast, "Forecasting", 44, 61, GREEN, LEAF),
        (outlook, "24-hour Outlook", 108, 39, BLUE, STEEL),
    ]:
        box(region, name + " boundary", x, 3, width, 59, fill, border, 2, .85)
        label(region, name, x, 4.8, width, 5, 9.5, True)

    meter = group(history, "Meter Window")
    box(meter, "Rolling sample window", 5.6, 16, 18.4, 18, "FBE5E4", RED, 1)
    label(meter, "Meter", 5.6, 17.2, 18.4, 4)
    label(meter, "Window", 5.6, 21, 18.4, 4)
    samples = [(8,30.7), (11.4,28.3), (14.8,29.4), (18.2,26.5), (21.6,27.8)]
    path(meter, "Historical meter samples", samples, RED, .8)
    for x, y in samples:
        dot(meter, "Meter sample", x, y, .40, RED)
    meter_out = port(meter, "Historical sample output", 24, 25, 3)
    meter_update = port(meter, "Window update input", 14.8, 34, 2)

    encoder = group(history, "State Encoder")
    path(encoder, "Encoding transformation", [(26.8, 16), (39.7, 19), (39.7, 31), (26.8, 34)],
         STEEL, .85, BLUE)
    label(encoder, "State", 25.9, 19.8, 14, 4.2)
    label(encoder, "Encoder", 25.9, 24.6, 14, 4.2)
    encoder_in = port(encoder, "Encoder input", 26.8, 25, 1)
    encoder_out = port(encoder, "Encoder output", 39.7, 25, 3)

    observation = group(history, "Actual Load")
    box(observation, "Actual Load boundary", 21, 45, 18.4, 12.6, "FBE5E4", RED, 1)
    label(observation, "Actual Load", 21, 45.9, 18.4, 4.5)
    path(observation, "Recent samples", [(24.5,54.8), (28.1,52.4), (31.8,53.5), (35.5,51.8)], RED)
    dot(observation, "New meter sample", 35.5, 51.8, .7, RED)
    actual_out = port(observation, "Actual sample output", 21, 51.3, 1)
    label(history, "Update Window", 16.5, 38.7, 23.8, 4.5)

    state = group(forecast, "Load State")
    box(state, "Encoded load state", 48, 17.2, 4, 15.6, "507554", LEAF, .6)
    label(state, "Load", 44.3, 33.4, 11.4, 4)
    label(state, "State", 44.3, 37.2, 11.4, 4)
    state_in = port(state, "State input", 48, 25, 1)
    state_out = port(state, "State output", 52, 25, 3)

    predictor = group(forecast, "Conditional Forecaster")
    box(predictor, "Forecaster boundary", 57, 16, 44, 18, "E4F0E1", LEAF, 1.7, .85)
    label(predictor, "Conditional Forecaster", 57, 22.2, 44, 5.6)
    predictor_in = port(predictor, "History state input", 57, 25, 1)
    predictor_out = port(predictor, "Forecast output", 101, 25, 3)
    weather_in = port(predictor, "Weather input", 68.5, 34, 2)
    calendar_in = port(predictor, "Calendar input", 89.5, 34, 2)

    conditions = group(forecast, "Future Conditions")
    box(conditions, "Conditioning boundary", 57, 40.5, 44, 18, GRAY, GRAPHITE, 1)
    weather = group(conditions, "Weather Forecast")
    box(weather, "Weather data", 58.6, 43, 19.8, 12.4, "FFF0CD", "BD943B", 1)
    label(weather, "Weather", 58.6, 43.5, 19.8, 4)
    label(weather, "Forecast", 58.6, 47.1, 19.8, 4)
    path(weather, "Forecast weather profile", [(61,53.9), (64,52.8), (67,53.2),
         (70,51.9), (73,52), (76,53.4)], "936714", .8)
    weather_out = port(weather, "Weather output", 68.5, 43, 0)
    calendar = group(conditions, "Calendar")
    box(calendar, "Calendar data", 79.6, 43, 19.8, 12.4, "E8DDF3", "8C6CA8", 1)
    label(calendar, "Calendar", 79.6, 43.6, 19.8, 4.6)
    for index, day in enumerate("MTWTFSS"):
        x = 80.75 + index*2.5
        fill = "FBF7FE" if index < 5 else "CBB6DF"
        box(calendar, "Calendar day cell", x, 49.8, 2.5, 3.4, fill, "8C6CA8", weight=.35)
        label(calendar, day, x, 49.8, 2.5, 3.4, 7.5)
    calendar_out = port(calendar, "Calendar output", 89.5, 43, 0)

    chart = group(outlook, "24-hour load chart and legend")
    box(chart, "Forecast chart surface", 111, 13.6, 33, 43.8, "F4F8FE", STEEL, 1)
    chart_in = port(chart, "Forecast chart input", 111, 25, 1)
    label(chart, "Load", 114.2, 15.7, 9, 4, 8, align=PP_ALIGN.LEFT)
    path(chart, "Plot axes", [(115.1, 21), (115.1, 41.6), (141, 41.6)], GRAPHITE)
    xs = [115.1, 117.6, 120.2, 122.8, 125.4, 128, 130.6, 133.2, 135.8, 138.4, 141]
    ys = [34.1, 35.8, 34.8, 29.8, 27.7, 30.1, 31.6, 29, 26.7, 30, 33.3]
    spread = [1.4, 1.5, 1.6, 1.75, 1.9, 2.05, 2.2, 2.35, 2.5, 2.65, 2.8]
    upper = [(x, y-d) for x,y,d in zip(xs, ys, spread)]
    lower = [(x, y+d) for x,y,d in zip(xs, ys, spread)]
    path(chart, "Conceptual prediction interval", upper + lower[::-1], fill="B9D2F2")
    path(chart, "Conceptual load forecast", list(zip(xs, ys)), DARK_BLUE, 1)
    for x, name in [(115.1, "0 h"), (141, "24 h")]:
        path(chart, "Time tick " + name, [(x,41.6), (x,42.4)], GRAPHITE)
        label(chart, name, x-3, 42.4, 6, 4, 8)
    path(chart, "Forecast legend swatch", [(113,48.1), (116.8,48.1)], DARK_BLUE, 1)
    label(chart, "Forecast load", 117.8, 46.3, 25.7, 3.6, 8, align=PP_ALIGN.LEFT)
    box(chart, "Interval legend swatch", 113, 51, 3.8, 2, "B9D2F2")
    label(chart, "Prediction Interval", 117.8, 50.2, 25.7, 3.6, 8, align=PP_ALIGN.LEFT)
    label(chart, "(Schematic)", 117.8, 53.5, 25.7, 3.3, 8, align=PP_ALIGN.LEFT)

    for name, source, target in [
        ("Meter Window to State Encoder", meter_out, encoder_in),
        ("State Encoder to Load State", encoder_out, state_in),
        ("Load State to Conditional Forecaster", state_out, predictor_in),
        ("Conditional Forecaster to 24-hour Outlook", predictor_out, chart_in),
    ]:
        connect(shapes, name, source, target, .75)
    connect(shapes, "Weather Forecast to Conditional Forecaster", weather_out, weather_in, .65)
    connect(shapes, "Calendar to Conditional Forecaster", calendar_out, calendar_in, .65)
    connect(shapes, "Actual Load updates Meter Window", actual_out, meter_update, .65, curved=True)
    deck.save(Path(__file__).with_name("figure.pptx"))


if __name__ == "__main__":
    make_figure()
