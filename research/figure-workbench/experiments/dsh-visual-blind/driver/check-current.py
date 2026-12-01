import json

from run import ROOT, REFS, session, skill_section
from visual_review import review_visual

figure = ROOT/'candidate'/'figure.png'
with session(ROOT/'audit') as turn:
    reports = review_visual(turn, figure, REFS, ROOT/'audit', skill_section('交付前验收'))
result = {'accepted': all(x['status']=='pass' for x in reports), 'visual_checks':reports}
(ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
