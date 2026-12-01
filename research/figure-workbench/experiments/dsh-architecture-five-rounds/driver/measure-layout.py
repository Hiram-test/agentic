import json
from pathlib import Path
import fitz

root = Path(__file__).resolve().parents[1]

def mm(points):
    return round(points * 25.4 / 72, 2)

def extents(path):
    with fitz.open(path) as doc:
        page = doc[0]
        headers = []
        for label in ('Engineering information', 'Engineering representations', 'Models and computation', 'Evaluation and decisions'):
            boxes = page.search_for(label)
            if boxes:
                headers.append((label, min(box.y0 for box in boxes)))
        groups = []
        for drawing in page.get_drawings():
            rect = drawing['rect']
            if drawing['fill'] and 20 < mm(rect.width) < 50 and 23 < mm(rect.height) < 60:
                groups.append(rect)
        top = min(rect.y0 for rect in groups) if len(groups) == 4 else None
        bottom = max(rect.y1 for rect in groups) if len(groups) == 4 else None
        return {
            'page_width_mm': mm(page.rect.width),
            'page_height_mm': mm(page.rect.height),
            'panel_top_mm': mm(top) if top is not None else None,
            'panel_bottom_mm': mm(bottom) if bottom is not None else None,
            'panel_height_share_pct': round((bottom-top)/page.rect.height*100,1) if top is not None else None,
            'header_offsets_mm': {label: mm(y) for label,y in headers},
        }

if __name__ == '__main__':
    print(json.dumps({path.parent.name:extents(path) for path in sorted(root.glob('draft-*/figure.pdf'))},indent=2))
