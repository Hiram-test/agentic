import json
from pathlib import Path

from run import ROOT, SKILL, session

paths = [ROOT/'images'/name for name in ('A.png','B.png','comparison.png')]
prompt = (
    '按所附科研作图 Skill，审查图 A 的风格达标情况。A 为当前稿，B 为已选风格比较参照 Latent Diffusion（CVPR 2022）图3，第三幅为同宽对照。'
    '请自主提取验收依据，逐项写下两图直接观察到的证据和你如何判断达标，并给出有理由的样式结论。'
    '请用中文回答。\n'
)
previous = Path('/workspace/scratch/dsh-skill-acceptance.lKZj5F')
with session(ROOT/'audit') as turn:
    turn('style-review', prompt+'\n【现行 Skill】\n'+SKILL, paths)
    report = json.loads((previous/'audit-b'/'verdict.json').read_text())
    evidence = {
        'overall_delivery': report['accepted'],
        'stage_reviews': [r for r in report['checks'] if r['stage']=='style'],
        'visual_checks': [r for r in report['visual_checks'] if r['id'] in ('color','style','inside_alignment','fill_hierarchy')],
    }
    logic = (previous/'driver'/'run.py').read_text().split('def review_result',1)[1].split('def build',1)[0]
    mechanism = (previous/'driver'/'visual_review.py').read_text().split('def review_visual',1)[1]
    style_map = (previous/'audit-b'/'comparisons.json').read_text()
    previous_style_crop = previous/'audit-b'/'style.png'
    turn('diagnosis',
         '现在复盘上一轮已经发生的风格审查。核对现行 Skill 原句、上轮裁定、视觉取样和程序对汇总的实际作用。'
         '区分已确认的事实与尚待验证的原因。若本轮与上一轮结论有差别，解释什么地方允许不同读法。'
         '分别判断：Skill 是否明确给出了风格达标的必要条件，上一轮是否执行了现有要求，程序有没有把视觉未核验误算为整图通过。'
         '指出哪一处最可能导致局部风格判为通过。提出一小段可独立复测的通用文案，只写通用规则，不带当前两图名称、现状、结论或修图指令。'
         '把通用文案单独保存为当前目录 proposed-rule.txt，并在最终回复说明你的依据。无须改动 Skill 文件。'
         '\n【上轮实际记录】\n'+json.dumps(evidence, ensure_ascii=False)+
         '\n【上轮取样】\n'+style_map+'\n【上轮样式对照截取】\n附件最后一张。'
         '\n【程序汇总】\ndef review_result'+logic+'\n【视觉审查程序】\ndef review_visual'+mechanism,
         [*paths,previous_style_crop])
rule = (ROOT/'audit'/'proposed-rule.txt').read_text().strip()
if not (25 < len(rule) < 2500):
    raise ValueError('Expected a short reusable rule')
with session(ROOT/'probe') as turn:
    turn('style-review', prompt+'\n【对照测试用 Skill】\n'+SKILL+'\n\n【追加验收规则】\n'+rule, paths)
for location in ('audit/style-review','audit/diagnosis','probe/style-review'):
    reply = ROOT/f'{location}-reply.txt'
    if not reply.read_text().strip():
        raise ValueError(f'Missing response: {reply}')
(ROOT/'result.json').write_text(json.dumps({'current_rule_review':'audit/style-review-reply.txt',
                                           'diagnosis':'audit/diagnosis-reply.txt',
                                           'added_rule_review':'probe/style-review-reply.txt'}))
