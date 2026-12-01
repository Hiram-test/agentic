import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import find_objects, label

import review_client

NAMES = {"a": "candidate-a.png", "b": "candidate-b.png", "reference": "reference.png"}
LABELS = {"a": "候选 A", "b": "候选 B", "reference": "主参照：SAM 图 1"}


def measure(path):
    """Inventory large pale uniform regions. The caller interprets visual function."""
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"))
    height, width, _ = rgb.shape
    total = width * height
    codes = rgb[:, :, 0].astype(np.int32) * 65536 + rgb[:, :, 1].astype(np.int32) * 256 + rgb[:, :, 2]
    colors, counts = np.unique(codes, return_counts=True)
    cutoff = 0.004 * total
    regions = []
    for code in colors[counts >= cutoff]:
        color = (int(code) >> 16, (int(code) >> 8) & 255, int(code) & 255)
        if min(color) < 175 or max(color) < 220 or min(color) >= 250:
            continue
        components, _ = label(codes == code)
        areas = np.bincount(components.ravel())
        for index, box in enumerate(find_objects(components), 1):
            if box is None or areas[index] < cutoff:
                continue
            ys, xs = box
            if xs.stop - xs.start < .05 * width or ys.stop - ys.start < .045 * height:
                continue
            regions.append((code, areas[index], (xs.start, ys.start, xs.stop, ys.stop)))
    results = []
    for i, (color, area, (x1,y1,x2,y2)) in enumerate(sorted(regions,key=lambda r:r[1],reverse=True),1):
        results.append({"id": f"r{i}", "rgb": f"#{int(color):06x}",
                        "pixel_share_pct": round(100*int(area)/total, 2),
                        "bbox_pct_xyxy": [round(100*x1/width,1),round(100*y1/height,1),round(100*x2/width,1),round(100*y2/height,1)]})
    return {"size": [width,height], "largest_region_pct": results[0]["pixel_share_pct"] if results else 0,
            "regions": results[:16]}


def main():
    job = Path.cwd()
    files = {key: job / name for key,name in NAMES.items()}
    facts = {key:measure(file) for key,file in files.items()}
    (job/"measured-evidence.json").write_text(json.dumps(facts,ensure_ascii=False,indent=2)+"\n")
    assert all(row["regions"] for row in facts.values())
    review_client.IMAGE_LABELS = LABELS
    instructions = """只判断一个验收问题：相对于 SAM 图1，候选图的大面积浅底或多层填充有没有掩盖工程对象、破坏视觉主次。以同图宽比较。不要做综合审图，不看其他报告，不猜候选版本顺序。不能因为某个颜色有含义就跳过整图比较。下面是程序从非纯白浅色的连续同色像素计算的观测，bbox 指外接矩形，实际覆盖率为该连通区域像素占比，数值并非美学阈值。请实际看三张图，给出 A、B 各自的结论（达标、需改或未核验），逐项说出具体区域、分组用途、与 SAM 的差别，以及是否影响工程图形作为主体。明确区分 ICCV 样图的局部浅底与候选中重复的整组底色，前提是实际观察支持。输出 JSON，对象含 a、b、reference_largest_pct。a、b 均含 verdict、largest_pct（使用程序证据原值）、visible_area、reference_comparison、judgment，后三项分别写可定位事实、样图对照、交付理由。图件只读。证据如下：
""" + json.dumps(facts,ensure_ascii=False)
    review, receipt = review_client.ask(job, files, instructions)
    if review.get("reference_largest_pct") != facts["reference"]["largest_region_pct"]:
        raise ValueError("Do not accept the diagnostic without the reference measurement")
    sections = ["# 单项样式诊断", "", "范围：大面积底色与工程图形的视觉主次。"]
    for key in ("a","b"):
        row = review[key]
        if row.get("verdict") not in {"达标","需改","未核验"} or row.get("largest_pct") != facts[key]["largest_region_pct"]:
            raise ValueError(f"Candidate {key} lacks a verdict anchored to the supplied measurement")
        for field in ("visible_area","reference_comparison","judgment"):
            if not isinstance(row.get(field),str) or not row[field].strip():
                raise ValueError(f"Candidate {key} lacks {field}")
        sections.extend(["",f"## 候选 {key.upper()}：{row['verdict']}",row["visible_area"],row["reference_comparison"],row["judgment"]])
    (job/"review.md").write_text("\n".join(sections)+"\n")
    (job/"validated-review.json").write_text(json.dumps({"overall":f"A {review['a']['verdict']}；B {review['b']['verdict']}",
          "review":review,"runtime":receipt},ensure_ascii=False,indent=2)+"\n")
    print("Measured image evidence and targeted review were validated.",flush=True)


if __name__=="__main__":
    try:
        main()
    except (ValueError,RuntimeError,KeyError,OSError) as error:
        print(str(error),file=sys.stderr)
        sys.exit(1)
