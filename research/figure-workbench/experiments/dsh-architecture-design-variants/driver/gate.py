import hashlib
import json
from pathlib import Path
import re
import shutil

from PIL import Image
from run import ROOT, INPUT, REFS, GUIDE, TEXT, build, note, session

CHECKS = {
    'layout': ['fullness', 'reading_order', 'spacing'],
    'style': ['visual_hierarchy', 'type_legibility', 'editable_original_shapes'],
    'content': ['manuscript_alignment', 'connection_logic', 'asset_provenance'],
}
REQUIRED = INPUT/'figure-brief.txt'
REVIEW_SHAPE = '''仅写当前目录的 review.json。格式 {"checks":[{"stage":"layout","id":"fullness","status":"pass|revise|unverified","evidence":"落实到成图实际位置","reference":"所选真实样图及图上的对应特征","test":"为什么达到可交付，或未达标时应如何改变和复验"}],"next_edit":"未过时说明主要阻碍和优先修改对象，明确整图重排还是局部修改"}。按下列顺序填写九项，每项独立判定。允许明确指出局部可改善而已经可交付；存在遮挡、无法追读或无证据时不得判通过。无需为技术指标虚构阈值。式样和丰满度在实际 150 mm 页面上判，正式纸样未做可以注明，但可使用同尺寸 PDF 核查。'''
GUIDELINE = '''保留论文的通用架构职责和正文支持的工程含义。具体工程案例只用于检验框架。审查顺序为布局（丰满度、阅读顺序、间隔），样式（配色与视觉层级、实际字号和清晰度、原生可编辑性），内容（正文段落和图注、逐条箭头起终点、图形素材来源）。读真实样图并指出它的具体做法。不可因整体更紧凑或修改轮数增加就判通过。出现空带与拥挤并存且旧骨架已经反复局部修补时，改整图空间分配，包括模块摆位、比例和反馈路径。保留有明确功能的留白。'''

def load(path):
    return json.loads(path.read_text())

def read_required():
    paths=[INPUT/'SKILL.md', INPUT/'references'/'样式说明.md',REQUIRED]
    if len(REFS)<2 or any(not path.read_text().strip() for path in paths):
        raise ValueError('缺少用户要求、Skill、知识库说明或参考图')
    for ref in REFS:
        with Image.open(ref) as image:
            image.verify()
    return '\n【用户图件要求】\n'+REQUIRED.read_text()+'\n【科研作图 Skill 和知识库说明】\n'+GUIDE+'\n【参考图实际附件顺序】\n'+'\n'.join(p.name for p in REFS)+'\n【带段号正文】\n'+TEXT+'\n【选题与图注】\n'+json.dumps(load(ROOT/'theme.json'),ensure_ascii=False)

def audit(path):
    report=load(path)
    expected=[(stage,key) for stage,keys in CHECKS.items() for key in keys]
    found=[(item['stage'],item['id']) for item in report['checks']]
    if found!=expected:
        raise ValueError('验收明细缺项或顺序不符合 Skill')
    for item in report['checks']:
        if item['status'] not in ('pass','revise','unverified') or not all(isinstance(item[k],str) and item[k].strip() for k in ('evidence','reference','test')):
            raise ValueError('验收结果缺证据')
    report['accepted']=all(item['status']=='pass' for item in report['checks'])
    return report

def main():
    initial={path:hashlib.sha256(path.read_bytes()).digest() for path in INPUT.rglob('*') if path.is_file()}
    version=ROOT/'baseline'
    report=load(version/'review.json')
    accepted=False
    old_artifact=version/'figure.png'
    for index in range(1,3):
        folder=ROOT/f'reflow-{index:02d}'
        folder.mkdir()
        shutil.copyfile(version/'draw.py',folder/'draw.py')
        context=read_required()
        with session(folder) as turn:
            mode=('本轮从空白画布做第二种整图构图。现有 draw.py 只供复用图形原语，必须重写高层布局。上轮反复出现一侧空、一侧挤，这轮先为校核设一个能同时就近接收直接指标和计算结果的中心落点，再为决定和反馈各安排明确空间。比较至少两种候选，例如以校核为汇合点的横向架构与两路从上部汇合的紧凑架构，选你认为最符合实际样图的。不要让回线绕着大片空地，也不要以没有信息的底框填满留白。以可读性和整图空间分布定形，正文含义照旧。' if index==1 else '先看上一轮未通过项的影响范围。修订必要区域，若同一整体问题仍未解决，重新分配版面而非只压画布。')
            turn('layout-edit',
                 '第一张是第四版审查未通过的成品，余下是样图库。凡明确写为通过的语义和连接关系应保留，可改其走线或空间位置。'+mode+' 只编辑当前目录 draw.py。运行后必须在同目录输出标准单页 figure.pptx，宽约150 mm。可重用低层绘图函数，重新安排高层结构。用 python-pptx 原生可编辑工程图示；稿件只供取证。交付前自行运行脚本，尽可能在150 mm预览检查碰撞与箭头。写 changes.json 记录构图方案、样图特征和修改证据。'+GUIDELINE+'\n【上轮验收】\n'+json.dumps(report,ensure_ascii=False)+context,
                 [version/'figure.png',*REFS])
        build(folder)
        reviewer=ROOT/f'audit-{index:02d}'
        reviewer.mkdir()
        with session(reviewer) as turn:
            turn('delivery-review',
                 '第一张是本轮已渲染的候选图，第二张是开始本次重排前的对照，后面三张是实际样图。独立终审，只按候选本身与 Skill 评价。审查时可检查前一级目录对应 PDF 源对象。直接用附带的图片，不要往日志写 base64。逐项看完后再判是否可交付。要单独确认整图丰满度，不可只复述面积变化。对所有粗箭头、主要细线和反馈回路检查端点、走线及其与文字的间隔。图注在主题 JSON，原稿正文与新图尚未同步只需记录，不是图件本身的对应关系失误。'+GUIDELINE+REVIEW_SHAPE+json.dumps(CHECKS,ensure_ascii=False)+context,
                 [folder/'figure.png',old_artifact,*REFS])
        report=audit(reviewer/'review.json')
        version=folder
        accepted=report['accepted']
        note(stage='skill-gate',revision=index,accepted=accepted,checks=[(x['id'],x['status']) for x in report['checks']])
        if accepted:
            break
    if any(hashlib.sha256(path.read_bytes()).digest()!=sha for path,sha in initial.items()):
        raise ValueError('输入资料被修改')
    package=ROOT/('final' if accepted else 'candidate')
    package.mkdir()
    theme=load(ROOT/'theme.json')
    title=re.sub(r'[\\/:*?"<>|]',' ',theme['title']).strip()
    for ext in ('pdf','png','pptx'):
        shutil.copyfile(version/f'figure.{ext}',package/f'{title}.{ext}')
    for src in (version/'draw.py',ROOT/'theme.json'):
        shutil.copyfile(src,package/src.name)
    (package/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    result={'accepted':accepted,'revision':index,'version':version.name,'package':str(package),'title':title}
    (ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    note(stage='complete',**result)

if __name__=='__main__':
    main()
