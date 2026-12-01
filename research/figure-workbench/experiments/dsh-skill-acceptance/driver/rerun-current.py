import json
import shutil

from run import GUIDE, INPUT, REFS, ROOT, TEXT, build, digest, note, review_result, session, skill_section
from visual_review import VISUAL_CHECKS, read_keys, review_visual, validate_visual

theme = json.loads((ROOT/'theme.json').read_text())
material = ('\n【图件要求】\n'+(INPUT/'figure-brief.txt').read_text()+
            '\n【主题】\n'+json.dumps(theme, ensure_ascii=False)+
            '\n【Skill 和样式说明】\n'+GUIDE+'\n【正文】\n'+TEXT+
            '\n【参照图顺序】\n'+'、'.join(p.name for p in REFS))
immutable = {p: digest(p) for p in INPUT.rglob('*') if p.is_file()}
before, after = ROOT/'before', ROOT/'after'

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')

def audit(turn, version, directory):
    images = [version/'figure.png', *REFS]
    visual = review_visual(turn, images[0], REFS, directory, skill_section('交付前验收'))
    prompt = (
        '请按新版 Skill 和参考实图验收当前图。第一张为当前图，其余为样图，当前图的 PDF 和可编辑源件与图片同目录。'
        '按布局、样式、内容顺序。先看整图，再逐组逐线核验并引用样图位置。'
        '写 review.json，字段 theme: pass|revise，theme_evidence，checks 按 layout、style、content 顺序，每阶段恰好一行。'
        '每项包括 stage、status（pass|revise|unverified）、evidence、reference、test。'
        '另写 alignment_groups 和 connections 两个列表，每行分别记录组内模块/箭头两端、可见证据、参照、判定。'
        '只写真正看到的东西，只写当前工作目录。\n'+material
    )
    turn('review', prompt, images)
    return score(version, directory, visual)

def score(version, directory, visual):
    raw = json.loads((directory/'review.json').read_text())
    stages = ('layout', 'style', 'content')
    rows = raw['checks']
    if list(dict.fromkeys(row['stage'] for row in rows)) != list(stages):
        raise ValueError('Invalid report stage order')
    precedence = {'pass': 0, 'unverified': 1, 'revise': 2}
    rollups = []
    for stage in stages:
        group = [row for row in rows if row['stage'] == stage]
        if any(not all(isinstance(row[key], str) and row[key].strip() for key in ('evidence', 'reference', 'test')) for row in group):
            raise ValueError('Incomplete subcheck evidence')
        rollups.append({'stage': stage, 'status': max((row['status'] for row in group), key=precedence.get),
                        **{key: '\n'.join(row[key] for row in group) for key in ('evidence', 'reference', 'test')}})
    normalized = directory/'gate-input.json'
    write_json(normalized, {**raw, 'checks': rollups})
    result = review_result(normalized, visual)
    write_json(directory/'verdict.json', result)
    note(stage='acceptance', version=version.name, accepted=result['accepted'],
         overall=result['overall_balance'], checks={x['stage']: x['status'] for x in result['checks']})
    return result

before_audit = ROOT/'audit-a'
after_audit = ROOT/'audit-b'
for directory in (before_audit, after_audit):
    directory.mkdir(exist_ok=True)
baseline_visual = validate_visual(read_keys(before_audit/'visual-review.json', VISUAL_CHECKS),
                                  json.loads((before_audit/'comparisons.json').read_text()))
before_result = score(before, before_audit, baseline_visual)
with session(after) as turn:
    turn('revise',
         '依据你自己刚完成的验收和新版 Skill，只改一轮。先处理布局和走线，再处理样式与内容。'
         '按审查结论决定是否重排模块框与连接，保留原文支持的主题与关系。'
         f'只修改 {after}/draw.py，令其生成同目录的单页可编辑 figure.pptx。'
         '完成后运行 draw.py。\n【你的验收】\n'+json.dumps(before_result, ensure_ascii=False)+material,
         [before/'figure.png', *REFS])
build(after)
with session(after_audit) as turn:
    after_result = audit(turn, after, after_audit)
if any(digest(p) != value for p, value in immutable.items()):
    raise ValueError('Inputs changed')
package = ROOT/('final' if after_result['accepted'] else 'candidate')
package.mkdir()
for extension in ('png','pdf','pptx'):
    shutil.copyfile(after/f'figure.{extension}', package/f'figure.{extension}')
write_json(ROOT/'result.json', {'before_accepted': before_result['accepted'],
                                'accepted': after_result['accepted'], 'package': str(package)})
