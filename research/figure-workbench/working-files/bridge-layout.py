def region(shapes, name, x, y, w, h, palette):
    parts = group(shapes, name)
    face = box(parts, x, y, w, h, palette[0], palette[1])
    return parts, face


def node(shapes, name, x, y, w, h, palette, title, subtitle=None):
    parts, face = region(shapes, name, x, y, w, h, palette)
    if subtitle:
        label(parts, x + 1, y + 1, w - 2, 5, title, 9, True)
        label(parts, x + 1, y + 6, w - 2, h - 7, subtitle)
    else:
        label(parts, x + 1, y, w - 2, h, title, 8.5)
    return face


def build(shapes):
    info, _ = region(shapes, "Engineering information", 8, 3, 59, 14, BLUE)
    label(info, 8, 4, 59, 5, "Engineering information", 9.5, True)
    label(info, 9, 9, 57, 6, "Observations, drawings and project records")

    req, _ = region(shapes, "Objectives and requirements", 77, 3, 69, 14, GRAY)
    label(req, 77, 4, 69, 5, "Objectives and requirements", 9.5, True)
    label(req, 78, 9, 67, 6, "Specifications, code provisions and assessment criteria")

    rep, _ = region(shapes, "Engineering representations", 8, 24, 59, 43, GREEN)
    label(rep, 8, 25, 59, 5, "Engineering representations", 9.5, True)
    pale_green = (WHITE, GREEN[1], GREEN[2])
    color = GREEN[2]
    records, _ = region(rep, "Structured records and graphs", 11, 32, 53, 9, pale_green)
    path(records, [(16, 36.5), (31, 36.5)], color)
    for x, identifier in ((16, "D1"), (23.5, "B1"), (31, "P1")):
        box(records, x - 2.8, 34.3, 5.6, 4.4, WHITE, GREEN[1])
        label(records, x - 2.8, 34.3, 5.6, 4.4, identifier)
    label(records, 35, 32, 28, 9, "Records and graphs")

    geometry, _ = region(rep, "Geometry and scenarios", 11, 43, 53, 12, pale_green)
    bridge(geometry, 13.5, 45, color, mesh=True)
    label(geometry, 34, 43, 29, 12, "Geometry and\nscenarios")

    signal, _ = region(rep, "Signals and features", 11, 57, 53, 8, pale_green)
    path(signal, [(14, 58.4), (14, 63.4), (33, 63.4)], color, 0.5)
    path(signal, [(14, 61.5), (17, 61.5), (19, 60), (21, 62.3),
                  (23, 58.9), (25, 62.2), (28, 60.2), (33, 61.2)], color)
    label(signal, 34, 57, 29, 8, "Signals and features")

    compute, _ = region(shapes, "Models and computation", 82, 24, 56, 43, VIOLET)
    label(compute, 82, 25, 56, 5, "Models and computation", 9.5, True)
    pale_violet = (WHITE, VIOLET[1], VIOLET[2])
    node(compute, "Shared computation inlet", 87, 32, 46, 6, pale_violet,
         "Task-specific model inputs")
    color = VIOLET[2]
    for y, title in ((40, "Structural analysis"), (49, "Estimation and prediction"),
                     (58, "Candidate or scenario synthesis")):
        parts, _ = region(compute, title, 92, y, 40, 7, pale_violet)
        label(parts, 99, y, 32, 7, title if y != 58 else "Candidate or\nscenario synthesis", 8)
        if y == 40:
            path(parts, [(93.3, y + 5), (98, y + 5), (95.65, y + 6.1), (93.3, y + 5)], color)
            for x in (94, 95.65, 97.3):
                path(parts, [(x, y + 1.2), (x, y + 4.2)], color, 0.55, arrow=True)
        elif y == 49:
            path(parts, [(93.5, y + 5.5), (98, y + 1.5)], color)
            for x, dy in ((94, 3.9), (95, 5.1), (96.6, 2), (97.8, 2.8)):
                dot(parts, x, y + dy, color, 0.8)
        else:
            path(parts, [(93.5, y + 3), (94.5, y + 1.5), (96.5, y + 1.5),
                         (98, y + 3), (93.5, y + 3)], color)
            path(parts, [(93.5, y + 5.8), (95.7, y + 4.1), (98, y + 5.8),
                         (93.5, y + 5.8)], color)

    node(shapes, "Engineering checks", 56, 77, 55, 12, GOLD,
         "Engineering checks", "Assessment result")
    node(shapes, "Decision support", 117, 77, 25, 12, GOLD,
         "Decision support", "Recommended\naction")

    path(group(shapes, "Encode engineering information"), [(37.5, 17), (37.5, 24)], arrow=True)
    block_arrow(group(shapes, "Representations supply model inputs"), 67, 87, 35)
    setup = group(shapes, "Requirements guide model setup")
    # Enter the inlet at its right edge below the computation heading.
    path(setup, [(109, 17), (109, 21), (140, 21), (140, 33), (133, 33)], arrow=True)
    label(setup, 110, 16.9, 26, 4, "Model setup")
    inlet = group(shapes, "Select computation as required")
    path(inlet, [(89, 38), (89, 61.5)])
    for y in (43.5, 52.5, 61.5):
        path(inlet, [(89, y), (92, y)], arrow=True)
    for y in (43.5, 52.5):
        dot(inlet, 89, y, FLOW, 0.8)

    generated = group(shapes, "Generated inputs")
    path(generated, [(101, 65), (101, 70), (72, 70), (72, 47), (64, 47)], arrow=True)
    label(generated, 73, 67, 27, 3, "Generated inputs")

    results = group(shapes, "Calculated and predicted results to checks")
    path(results, [(132, 43.5), (135, 43.5), (135, 72), (98, 72), (98, 77)], arrow=True)
    path(results, [(132, 52.5), (135, 52.5)])
    dot(results, 135, 52.5, FLOW, 0.95)

    direct = group(shapes, "Direct indicators to checks")
    path(direct, [(19, 65), (19, 82), (56, 82)], arrow=True)
    label(direct, 21, 77, 30, 4, "Direct indicators")

    repeat = group(shapes, "Conditional repeat or select another calculation")
    path(repeat, [(105, 89), (105, 93.5), (143, 93.5), (143, 37), (133, 37)],
         RETURN, arrow=True, dashed=True)
    label(repeat, 106, 89.5, 34, 3.8, "Repeat calculation")

    criteria = group(shapes, "Requirements supply assessment criteria")
    path(criteria, [(145, 17), (145, 74)])
    # A continuous solid overpass crosses the dashed return without a junction.
    jump = [(145, 74), (144.3, 73.1), (143, 72.7), (141.7, 73.1), (141, 74)]
    path(criteria, jump, WHITE, 2.3)
    path(criteria, jump)
    path(criteria, [(141, 74), (108, 74), (108, 77)], arrow=True)

    revised = group(shapes, "Conditional model revision")
    path(revised, [(61, 89), (61, 93.5), (4, 93.5), (4, 51), (11, 51)],
         RETURN, arrow=True, dashed=True)
    label(revised, 13, 89.5, 24, 3.8, "Revise model")

    block_arrow(group(shapes, "Checks inform decision support"), 111, 117, 83)
    legend = group(shapes, "Connector key")
    path(legend, [(65, 93.5), (71, 93.5)], RETURN, arrow=True, dashed=True)
    label(legend, 72, 91.5, 29, 4, "Conditional return")


