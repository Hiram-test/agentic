from concurrent.futures import ThreadPoolExecutor
import json

from run import ROOT, SKILL, session

rule = (
    '**整图视觉风格验收。** 将成图与同类样图等宽并排，独立核对框形与描边、字重层级、色彩用法和框内图形的组织如何共同形成整图观感；'
    '即使各项基础格式合规，若仍存在实质视觉风格差距且缺乏图种、信息结构或任务要求的依据，整图视觉风格判为「需改」。'
)
anchor = '## 交付前验收\n\n'
assert SKILL.count(anchor) == 1
variant = SKILL.replace(anchor, anchor+rule+'\n\n')
(ROOT/'追加的单句.txt').write_text(rule+'\n')
prompt = (
    '请按附带的科研作图 Skill，对图 A 做一次视觉风格验收。A 是待审成图，B 是选定的同类样图，第三张图是等宽并排。'
    '请自行从 Skill 提取判据，给出「通过」「需改」或「未核验」之一，列出两张图中可定位的证据。'
    '说明什么条件下你会要求改，什么条件下你会允许保留，并分别给出本图里可以保留和需要修改的内容；没有则写无。'
    '请区分技术内容、空间布局与视觉风格，只对风格给总判。不要修改图或 Skill。'
    '\n\n【本次使用的 Skill】\n'
)
images = [ROOT/'images'/name for name in ('A.png','B.png','comparison.png')]

def review(label, skill):
    directory = ROOT/label
    with session(directory) as turn:
        turn('style-review', prompt+skill, images)
    result = directory/'style-review-reply.txt'
    if not result.read_text().strip():
        raise ValueError('Empty result')
    return str(result.relative_to(ROOT))

with ThreadPoolExecutor(max_workers=2) as pool:
    jobs = {label: pool.submit(review,label,skill) for label,skill in [('control',SKILL),('variant',variant)]}
    results = {label:future.result() for label,future in jobs.items()}
(ROOT/'result.json').write_text(json.dumps(results,ensure_ascii=False))
