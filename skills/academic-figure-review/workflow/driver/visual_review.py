import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

VISUAL_CHECKS = {
    'fullness': '首先独立判定整图主体分布、视觉重心及留白，再核对主体外缘与给定版心边界',
    'module_alignment': '同排同列主体模块彼此对齐、共同边线或轴线、模块整体居中',
    'inside_alignment': '框内及相邻模块间的对应内件上沿、下沿和基线，必要时共轴居中或以均衡留白解决',
    'spacing': '页边距、框内边距和组间距',
    'module_connections': '相连模块的相对位置与端口净空',
    'arrow_flow': '箭头读序、起终点、方向、跨线、折返与箭头标签的必要性',
    'color': '底色、边框与内部图示是否落实样图的颜色分工，同类箭头用色是否一致',
    'style': '样式、字号、边框，及自绘素材占位、线重层级、轮廓与缩印辨识度',
    'text_economy': '整图必要标签与解释文字的比例，核对重复说明能否用同形分组、短标签或技术示意表达',
    'fill_hierarchy': '区域底色、框体层数及父子模块填充关系，与同类样图的对照',
}

def read_keys(path, expected):
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict) or set(payload) != set(expected):
        raise ValueError(f'{path.name} 缺项或字段不符合要求')
    return payload

def region(box):
    if (not isinstance(box, list) or len(box) != 4
            or not all(type(n) in (float, int) and 0 <= n <= 1 for n in box)):
        raise ValueError('坐标须为四项 0 至 1 的归一化值')
    left, top, right, bottom = box
    if right-left < 0.03 or bottom-top < 0.03:
        raise ValueError('对照区域过小或坐标方向有误')
    return box

def open_preview(path, width=590):
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    return image.resize((width, max(1, round(image.height*width/image.width))), Image.Resampling.LANCZOS)

def crop(image, box):
    left, top, right, bottom = region(box)
    result = image.crop((int(left*image.width), int(top*image.height),
                         round(right*image.width), round(bottom*image.height)))
    if all(lo == hi for lo, hi in result.getextrema()):
        raise ValueError('区域是单一底色，请带上邻近的模块边缘或图形作为上下文')
    return result

def prepare_comparisons(mapping, candidate, refs, directory):
    by_name = {p.name: p for p in refs}
    candidate_image = open_preview(candidate)
    sample_images = {name: open_preview(path) for name, path in by_name.items()}
    attachments = []
    rows = []
    for key in VISUAL_CHECKS:
        area = mapping[key]
        if not isinstance(area, dict) or not isinstance(area.get('reference'), str):
            raise ValueError(f'{key}: 必须指定库内参考图')
        name = area['reference']
        if name not in by_name:
            raise ValueError(f'{key}: 不存在的库内参考图 {name}')
        candidate_box = area.get('candidate_box')
        reference_box = area.get('reference_box')
        if key in ('fullness', 'color', 'text_economy'):
            candidate_box = reference_box = [0, 0, 1, 1]
        try:
            left = crop(candidate_image, candidate_box)
            right = crop(sample_images[name], reference_box)
        except ValueError as error:
            raise ValueError(f'{key}: {error}') from error
        panel = Image.new('RGB', (1210, max(left.height, right.height)+56), 'white')
        draw = ImageDraw.Draw(panel)
        draw.text((10, 8), f'{key} | CANDIDATE', fill='black', font_size=17)
        draw.text((610, 8), f'REFERENCE | {name}', fill='black', font_size=15)
        panel.paste(left, (10, 40))
        panel.paste(right, (610, 40))
        path = directory/f'{key}.png'
        panel.save(path)
        attachments.append(path)
        rows.append({
            'id': key, 'reference': name, 'comparison_file': path.name,
            'candidate_box': candidate_box, 'reference_box': reference_box,
            'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
            'reference_sha256': hashlib.sha256(by_name[name].read_bytes()).hexdigest(),
        })
    (directory/'comparisons.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')
    return attachments, rows

def validate_visual(reports, rows):
    output = []
    for row in rows:
        key = row['id']
        report = reports[key]
        if not isinstance(report, dict) or report.get('status') not in ('pass', 'revise', 'unverified'):
            raise ValueError(f'{key}: 缺少逐项视觉判定')
        for field in ('reference_observation', 'candidate_observation', 'difference', 'test'):
            if not isinstance(report.get(field), str) or not report[field].strip():
                raise ValueError(f'{key}: 缺少 {field}')
        if key == 'fullness':
            overall = report.get('overall_balance')
            evidence = report.get('overall_evidence')
            if overall not in ('pass', 'revise', 'unverified') or not isinstance(evidence, str) or not evidence.strip():
                raise ValueError('fullness: 缺少整图平衡的独立判定或图上证据')
            if overall == 'revise' or (overall == 'unverified' and report['status'] == 'pass'):
                report = {**report, 'model_status': report['status'], 'status': overall}
        if key == 'fill_hierarchy':
            if 'unsupported_difference' not in report or type(report['unsupported_difference']) not in (bool, type(None)):
                raise ValueError('fill_hierarchy: 缺少样图与当前图的层级比较结论')
            finding = report['unsupported_difference']
            if finding is not False:
                report = {**report, 'model_status': report['status'],
                          'status': 'revise' if finding else 'unverified'}
        output.append({**report, **row})
    return output

def review_visual(turn, candidate, refs, directory, skill):
    checks = json.dumps(VISUAL_CHECKS, ensure_ascii=False)
    base_images = [candidate, *refs]
    locate = (
        '本轮先定位视觉证据，第一张是当轮已渲染成图，其余是样图库实图。'
        '参照图顺序：'+ '、'.join(p.name for p in refs)+'。逐项在当前图和最相关的真实样图上圈出可比较区域。'
        '输出 visual-map.json，JSON 须以如下各项 ID 为键，每项为 '
        '{"reference":"库内图片完整文件名","candidate_box":[x0,y0,x1,y1],"reference_box":[x0,y0,x1,y1]}。'
        '坐标相对于各自整图左上角，0–1 归一化，两个点为左上与右下。fullness、color 和 text_economy 使用两张完整图，保留四周边界。'
        '颜色、样式和箭头要定位具体对象。fill_hierarchy 同时选取可见的模块整体与内部层级，并圈出样图中的同类区域。'
        '带上目标附近框边或相邻对象。此步没有总通过结论。\n'+checks+'\n'+skill
    )
    for attempt in range(2):
        turn('visual-map', locate, base_images)
        try:
            mapping = read_keys(directory/'visual-map.json', VISUAL_CHECKS)
            images, rows = prepare_comparisons(mapping, candidate, refs, directory)
            break
        except (ValueError, TypeError, FileNotFoundError) as error:
            if attempt:
                raise
            locate += f'\n上一份不能生成有效的对照图。需要修正：{error}。请重写文件。'
    prompt = (
        '本轮必须看整图以及随后各张实际同尺度对照图，每张左边是成图，右边是具名样图。'
        '先在 fullness 的两张完整图上独立判整图空间分配，再验模块对齐和净空、箭头、颜色与样式。fullness 额外填写 overall_balance（pass、revise 或 unverified）与 overall_evidence（两图的整体主体分布、视觉重心、留白用途和差距）。允许功能留白。整体失衡时 overall_balance 为 revise，并把整图重排列为第一优先。module_alignment 在整图上列全同排同列主要模块，也列出跨排、跨列及关联上下游的框；逐组说明所覆盖模块、应对齐的边或轴，以及成图实际偏移。其余各项仍逐项记录。'
        'inside_alignment 要同时查框内及跨相邻模块的对应内件，说明哪些组可同齐上、下沿，哪些该共轴居中或靠均衡留白。'
        'color 分别标明样图和成图中底色、边框及内部图形的颜色角色。举出被合并或遗漏的有意义区分，以及多出的装饰用色。颜色合并使类别、状态、材质或数据难以辨认时判 revise。另查同一关系类型的箭头笔色是否一致，并说明有额外语义的箭线用色。'
        'text_economy 指出成图上具体的解释句、同义短词或重复标签，说明可省、可移到图注、可用图示或短标签替代的部分，同时指出必须保留的信息。逐框比较标题、图示和图下文字的语义。图下文字只重复标题或图示已表达的信息时，标明可删除；仅对确需区分的内部对象保留短标签。箭头上的文字须交代端点和线型无法表达的条件或额外作用。'
        '检查自绘素材时，从缩印图指出有效占位、主次线重、可见轮廓或对象识别的问题。'
        'fill_hierarchy 分别描述成图和样图的背景、填充、外框与内层分组，指出影响视觉层级的可见差异。'
        'fill_hierarchy 另填 unsupported_difference。存在影响层级且样图与任务均无依据的差异为 true，已核验没有为 false，看不清为 null。'
        '图或差异看不清时填 unverified。输出 visual-review.json，以所列 ID 为键，每项含 '
        'status（pass、revise 或 unverified）、reference_observation、candidate_observation、difference、test 四段文字。'
        'pass 也要具体写出对应位置和看到的证据。\n'+json.dumps(rows, ensure_ascii=False)+'\n'+skill
    )
    for attempt in range(2):
        turn('visual-review', prompt, [*base_images, *images])
        try:
            return validate_visual(read_keys(directory/'visual-review.json', VISUAL_CHECKS), rows)
        except (ValueError, TypeError, FileNotFoundError) as error:
            if attempt:
                raise
            prompt += f'\n上一份缺少有效的视觉对照证据：{error}。请重写文件。'
