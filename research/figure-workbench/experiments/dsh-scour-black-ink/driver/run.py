from zipfile import ZipFile
from PIL import Image, ImageChops
from workflow_run import ROOT, REFS, STYLE_STANCE, TEXT, build, session, write_json

version = ROOT/'drawing'
with session(version, developer_instructions=STYLE_STANCE) as turn:
    turn('draw',
         '从空白画布设计并完成一张新的英文科研 framework 主图。正文见下，主题为洪水期间桥墩冲刷的多证据筛查与巡检决策。'
         '本轮硬性要求是白底纯黑。文字、图形、线条和所有箭头均为 #000000。白色可用于纸底、留白和挖空。'
         '请用线重、黑白面积、虚实、留白及图形组织建立层级。主动决定整图的读序、布局、占位与小图画法。'
         '图形表达可写实可信或灵动简洁，同一物体要读成完整轮廓，实体之间的区别依靠结构而非配色。'
         '每个模块仅保留必要的短标题或标签。按正文画清共同入口、三路并行证据、共同校核、分流及必要的回路。'
         '图示不暗示实测结果或数值。按约 150 mm 出版宽度设计可编辑 PowerPoint。'
         '输出当前目录的 draw.py，运行时输出同目录的 figure.pptx，另可写英文图注 caption.txt。'
         '附件为学术样图，只参照适合本题的排版和表达，配色执行本轮纯黑要求。尽量渲染并检查实际成图。'
         '\n【正文】\n' + TEXT, REFS)
build(version)
with Image.open(version/'figure.png') as source:
    red, green, blue = source.convert('RGB').split()
    if ImageChops.difference(red, green).getbbox() or ImageChops.difference(red, blue).getbbox():
        raise RuntimeError('Rendered slide contains chromatic pixels')
with ZipFile(version/'figure.pptx') as deck:
    assert deck.testzip() is None
    assert not any(path.startswith('ppt/media/') for path in deck.namelist())
write_json(ROOT/'result.json', {'figure': str(version/'figure.png'), 'editable': str(version/'figure.pptx'), 'black_ink': True})
