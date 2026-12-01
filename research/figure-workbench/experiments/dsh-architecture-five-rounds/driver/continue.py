import json
import re
import shutil
from pathlib import Path

from run import ROOT, INPUT, REFS, GUIDE, TEXT, build, digest, note, review_result, session

DIRECTION = (INPUT / 'figure-brief.txt').read_text()
RULES = '''图1展示桥梁工程智能通用架构。正文案例是检验架构的证据。保持可编辑单页和150 mm宽。严格依次检查布局、样式、内容。布局首项是丰满度，在实际出版宽度对照样图，分别说明主体是否占到足够空间、留白有什么作用。主要流程与必要间隙优先，空带要指出具体位置和改后怎么看。内容审查持续检查架构通用性和箭头端点。原稿只读，正文第12、14段的配套修改另记，区别于图件本身的判定。'''
SCHEMA = '''只写本目录 review.json，格式为 {"theme":"pass|revise","theme_evidence":"段号与依据","checks":[{"stage":"layout","status":"pass|revise|unverified","evidence":"当前图上具体证据，含丰满度","reference":"参照图上对应证据","test":"改哪个对象，以及可核对的前后差异"},{"stage":"style","status":"...","evidence":"...","reference":"...","test":"..."},{"stage":"content","status":"...","evidence":"...","reference":"...","test":"..."}],"manuscript_sync":"需要和原文同步的事项（不修改原稿）"}。布局、样式、内容恰好各一项，按此顺序。参考图顺序是 SAM、LDM、Depth Anything。审查证据可以直接从附带图像读，无需把图片转为命令行输出。'''

def read_json(path):
    return json.loads(path.read_text())

def append_context(theme):
    return '\n【当前主题】\n'+json.dumps(theme,ensure_ascii=False)+'\n【用户本轮要求】\n'+DIRECTION+'\n【Skill 与样式说明】\n'+GUIDE+'\n【原文】\n'+TEXT

def main():
    protected={p:digest(p) for p in (INPUT/'manuscript.docx',INPUT/'manuscript.txt',ROOT/'draft-02'/'figure.pptx')}
    theme=read_json(ROOT/'theme-seed.json')
    version=ROOT/'draft-02'
    for index in (3,4,5):
        workspace=ROOT/f'round-{index:02d}'
        workspace.mkdir()
        pending=workspace/'revision'
        pending.mkdir()
        shutil.copyfile(version/'draw.py',pending/'draw.py')
        with session(workspace) as turn:
            turn(f'review-{index:02d}',
                 f'第{index}/5轮。第一幅图是第{index-1}轮渲染成品，后面是三张样图。请严格审查当前版本。提炼本轮最有影响的1–2个改动。'+RULES+SCHEMA+append_context(theme),
                 [version/'figure.png',*REFS])
            report=review_result(workspace/'review.json')
            note(stage='before-edit',round=index,checks=[x['status'] for x in report['checks']],theme=report['theme'])
            turn(f'edit-{index:02d}',
                 f'同一会话中完成第{index}/5轮的一次修改。只改 revision/draw.py，改完后原样运行该脚本可从其目录生成 figure.pptx。\n{RULES}\n优先完成你报告里影响最大的布局改动，其次调整与之直接有关的对象。已有达标内容保住；没有证据支持修改时保留并说明。按你自己提出的验收指标记录对象及可量测的改前、改后证据，写在 revision/changes.json。只写 revision/，渲染由宿主程序统一做。\n【你刚才的审查】\n'+json.dumps(report,ensure_ascii=False),
                 [version/'figure.png',*REFS])
        next_version=ROOT/f'draft-{index:02d}'
        pending.rename(next_version)
        build(next_version)
        note(stage='round-complete',round=index,changed=digest(version/'draw.py')!=digest(next_version/'draw.py'))
        version=next_version
    audit=ROOT/'final-review'
    audit.mkdir()
    with session(audit) as turn:
        turn('review-final','这是第五轮修改后的独立终审。第一幅为最终成品，第二幅为本次续跑前的第二轮成品，后面三幅是样图。只审查。尤其确认丰满度有无实际改善，明确哪些变化是用同宽版本实测，给证据，不因完成规定轮数判通过。'+RULES+SCHEMA+append_context(theme),
             [version/'figure.png',ROOT/'draft-02'/'figure.png',*REFS])
    report=review_result(audit/'review.json')
    if any(digest(p)!=h for p,h in protected.items()):
        raise RuntimeError('Source or baseline changed')
    package=ROOT/('final' if report['accepted'] else 'candidate')
    package.mkdir()
    title=re.sub(r'[\\/:*?"<>|]',' ',theme['title']).strip()
    for suffix in ('pptx','pdf','png'):
        shutil.copyfile(version/f'figure.{suffix}',package/f'{title}.{suffix}')
    shutil.copyfile(version/'draw.py',package/'draw.py')
    (package/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (package/'theme.json').write_text(json.dumps(theme,ensure_ascii=False,indent=2)+'\n')
    result={'accepted':report['accepted'],'total_edits':5,'added_rounds':[3,4,5],'title':theme['title'],'package':str(package)}
    (ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    note(stage='complete',**result)

if __name__=='__main__':
    main()
