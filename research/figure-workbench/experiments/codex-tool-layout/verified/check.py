import json
from pathlib import Path
import sys
import fitz

def measure(path):
    with fitz.open(path) as pdf:
        page=pdf[0]
        label,=page.search_for('Revise geometry')
        lines=[]
        for drawing in page.get_drawings():
            color=drawing['color']
            if not color or color[0]-max(color[1:]) < 0.20:
                continue
            for item in drawing['items']:
                if item[0]!='l':
                    continue
                _,a,b=item
                if abs(a.y-b.y)<0.1 and abs(a.x-b.x)>50 and min(a.x,b.x)<label.x0<label.x1<max(a.x,b.x):
                    lines.append((a.y, drawing['width']))
        y,width=min(lines,key=lambda line:abs(line[0]-label.y1))
        return round((y-width/2-label.y1)*25.4/72,3)

if __name__=='__main__':
    path=Path(sys.argv[1])
    gap=measure(path)
    limit=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
    print(json.dumps({'gap_mm':gap,'minimum_mm':limit,'pass':gap>=limit}))
    raise SystemExit(0 if gap>=limit else 1)
