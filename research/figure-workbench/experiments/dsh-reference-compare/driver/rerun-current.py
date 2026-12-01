import json
from run import ROOT, session, skill_section

p = ROOT/'images'
prompt = (
    '仅比较两张已附的实际成图。第一幅 A 是当前桥梁工程通用架构候选稿；第二幅 B 是整图布局验收样图 Latent Diffusion（CVPR 2022）图3；'
    '第三幅把 A、B 等宽并排。输出 20 条中文、可定位、互不重复的可观察差异。先布局和丰满度，再走线、对齐、样式；'
    '只在两图各有具体视觉证据时记录。每条说明 A 和 B 的对应部位及表现，再说明排版影响以及其是否能作为改 A 的依据。'
    '标明只源于主题和技术结构不同的视觉差异，避免以对象数量或形式差异直接判优劣。'
    '仅写当前目录 differences.json，顶层数组恰好20条，字段 location、a、b、impact 均为非空中文字符串。\n\n'
    +skill_section('交付前验收')
)
with session(p) as turn:
    turn('compare',prompt,[p/'A.png',p/'B.png',p/'comparison.png'])
data=json.loads((p/'differences.json').read_text())
fields=('location','a','b','impact')
if len(data)!=20 or any(not all(isinstance(x.get(key),str) and x[key].strip() for key in fields) for x in data):
    raise ValueError('Expected 20 comparisons with evidence')
if len({tuple(x[key] for key in fields[:3]) for x in data})!=20:
    raise ValueError('Expected distinct observations')
lines=['# 候选图与布局样图的 20 条差异','','A 为当前桥梁架构候选稿。B 为 Latent Diffusion（CVPR 2022）图 3。','']
for i,x in enumerate(data,1):
    lines.append(f"{i}. **{x['location']}**。A {x['a']} B {x['b']} {x['impact']}")
(ROOT/'候选图与样图差异.md').write_text('\n'.join(lines)+'\n')
(ROOT/'result.json').write_text(json.dumps({'count':len(data)}))
