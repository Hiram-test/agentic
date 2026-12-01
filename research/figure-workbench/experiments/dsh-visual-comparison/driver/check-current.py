import json

from run import ROOT, REFS, GUIDE, session, skill_section
from visual_review import VISUAL_CHECKS, prepare_comparisons, read_keys, validate_visual

candidate = ROOT/'candidate'/'figure.png'
audit = ROOT/'audit'
mapping = read_keys(audit/'source-map.json', VISUAL_CHECKS)
pairs, rows = prepare_comparisons(mapping, candidate, REFS, audit)
prompt = (
    '你是独立审图模型，用户只要求实际视觉检查并对照样图找差距。'
    '第一幅是当前完整成图，随后是三幅真实样图，再后是九张按同等整图宽度裁切的对应区域。'
    '每个对应图左边是成图，右边是具名样图。先核对丰满度与排版，然后是箭头是否理顺，最后核对颜色和样式。'
    '每项要给出图上位置与可见差异，明确哪些达标、哪些和样图有差距。不要改图。'
    '特别查白底挖空（inset_fill）：有色父框内用白底子框挖空父框，出现即判 revise。'
    '分别说成图和对应样图里有没有此做法。全图的白色背景、无填充对象及外部走线白色留空均不计入。'
    '写当前目录 visual-review.json。顶层精确为九个 ID；每项含 status（pass|revise|unverified）、'
    'reference_observation、candidate_observation、difference、test。inset_fill 额外填 white_cutout，'
    '可见 true、确认没有 false、不可核验 null。其他项目不能代替该判定。用中文。只写当前目录。\n'
    +json.dumps(VISUAL_CHECKS,ensure_ascii=False)+'\n'+json.dumps(rows,ensure_ascii=False)+'\n'+GUIDE+'\n'+skill_section('交付前验收')
)
with session(audit) as turn:
    for attempt in range(2):
        turn('visual-review', prompt, [candidate, *REFS, *pairs])
        try:
            reports = validate_visual(read_keys(audit/'visual-review.json', VISUAL_CHECKS), rows)
            break
        except (ValueError,TypeError,FileNotFoundError) as e:
            if attempt:
                raise
            prompt+=f'\n上次输出验证失败：{e}。请重写有效 JSON。'
result={'accepted':all(row['status']=='pass' for row in reports),'visual_checks':reports}
(ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
