import json
from pathlib import Path

references = {
    1: ("01-Segment-Anything-ICCV2023-Fig1.png", (2008, 508)),
    2: ("02-Latent-Diffusion-CVPR2022-Fig3.png", (976, 488)),
}
regions = {
    "fullness": (2, (0, 0, 1359, 698), (0, 0, 976, 488)),
    "module_alignment": (1, (28, 94, 1331, 524), (680, 46, 1254, 415)),
    "inside_alignment": (2, (307, 209, 626, 524), (290, 107, 738, 368)),
    "spacing": (2, (982, 168, 1359, 698), (672, 0, 976, 488)),
    "module_connections": (2, (648, 94, 1333, 586), (670, 195, 961, 460)),
    "arrow_flow": (1, (397, 357, 1328, 666), (1340, 17, 1989, 447)),
    "color": (2, (28, 209, 1330, 524), (14, 12, 960, 371)),
    "style": (2, (651, 208, 1005, 524), (290, 108, 738, 370)),
    "fill_hierarchy": (2, (648, 92, 1332, 526), (168, 10, 793, 374)),
}

def normalize(box, size):
    width, height = size
    x0, y0, x1, y1 = box
    assert 0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height
    return [round(value / scale, 6) for value, scale in zip(box, (width, height, width, height))]

result = {}
for key, (reference_id, candidate, reference) in regions.items():
    name, size = references[reference_id]
    assert (Path("../input/references/参考图") / name).is_file()
    result[key] = {
        "reference": name,
        "candidate_box": normalize(candidate, (1359, 698)),
        "reference_box": normalize(reference, size),
    }
output = Path("visual-map.json")
output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
assert json.loads(output.read_text()) == result
assert len(result) == 9
assert result["fullness"]["candidate_box"] == result["fullness"]["reference_box"] == [0, 0, 1, 1]
