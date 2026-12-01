import json
from run import ROOT, session

p = ROOT/'images'
prompt = (
    '请以新版科研作图 Skill 的观察顺序，仅比较这两张科研架构图的实际成图，'
    '第一幅为 A（改前），第二幅为 B（改后），第三幅为同宽并排。A.pdf、B.pdf 可用于复核。'
    '请用中文总结恰好 20 条可观察、可定位、互不重复的差异，先版面与对齐，再箭头与样式，最后标签与内容。'
    '每条给出涉及的模块、箭头或区域，具体说清 A 的表现和 B 的表现。'
    '能够可靠量测时给实际尺寸或位置。视觉差别与逻辑含义分别表述，带不来明显改进的变化如实描述。'
    '不要输出两图相同项、达标总判或未观察到的细节。只在当前目录写 differences.json。'
    '输出 JSON 数组恰好20个对象，每个含 location、a、b 三个非空字符串，可另含 impact。'
)
with session(p) as turn:
    turn('compare',prompt,[p/'A.png',p/'B.png',p/'comparison.png'])
data=json.loads((p/'differences.json').read_text())
required=('location','a','b')
if len(data)!=20 or any(not all(isinstance(x.get(key),str) and x[key].strip() for key in required) for x in data):
    raise ValueError('Expected 20 comparisons with location and observations on each side')
if len({tuple(x[key] for key in required) for x in data})!=20:
    raise ValueError('Expected distinct observations')
lines=['# 两张架构图的 20 条差异', '', 'A 为改前图，B 为改后图。', '']
for i,item in enumerate(data,1):
    lines.append(f"{i}. **{item['location']}**。A {item['a']} B {item['b']}" + (f" {item['impact']}" if item.get('impact') else ''))
(ROOT/'图件差异.md').write_text('\n'.join(lines)+'\n')
(ROOT/'result.json').write_text(json.dumps({'count':len(data)}))
