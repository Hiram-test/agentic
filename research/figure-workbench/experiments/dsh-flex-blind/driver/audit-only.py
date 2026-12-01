import json
from run import ROOT, REFS, session, skill_section
from visual_review import review_visual

with session(ROOT/'audit') as turn:
    result=review_visual(turn,ROOT/'candidate/figure.png',REFS,ROOT/'audit',skill_section('交付前验收'))
(ROOT/'result.json').write_text(json.dumps({'accepted':all(i['status']=='pass' for i in result),'visual_checks':result},ensure_ascii=False,indent=2)+'\n')
