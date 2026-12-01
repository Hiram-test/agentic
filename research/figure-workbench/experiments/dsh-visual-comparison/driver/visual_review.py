import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

VISUAL_CHECKS = {
    'fullness': '整图丰满度、主体占位、功能留白与空带',
    'module_alignment': '模块边界对齐及模块整体居中',
    'inside_alignment': '框内同级元素的边界对齐、图文组居中',
    'spacing': '页边距、框内边距和组间距',
    'module_connections': '相连模块的相对位置与端口净空',
    'arrow_flow': '箭头读序、起终点、方向、跨线和折返',
    'color': '颜色用量、语义和视觉层级',
    'style': '样式、字号、边框及缩印可读性',
    'inset_fill': '有色父框内白色子模块：核对是否形成挖空、嵌套背景或多余卡片，记录样图是否有同样的层级与用途',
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
        try:
            left = crop(candidate_image, area.get('candidate_box'))
            right = crop(sample_images[name], area.get('reference_box'))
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
            'candidate_box': area['candidate_box'], 'reference_box': area['reference_box'],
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
        if key == 'inset_fill':
            if 'white_cutout' not in report or report['white_cutout'] not in (True, False, None) or type(report['white_cutout']) not in (bool, type(None)):
                raise ValueError('inset_fill: 缺少白底挖空的专项观察')
            if report['white_cutout'] is not False:
                status = 'revise' if report['white_cutout'] else 'unverified'
                report = {**report, 'model_status': report['status'], 'status': status}
        output.append({**report, **row})
    return output

def review_visual(turn, candidate, refs, directory, skill):
    checks = json.dumps(VISUAL_CHECKS, ensure_ascii=False)
    base_images = [candidate, *refs]
    locate = (
        '本轮先定位视觉证据，第一张是当轮已渲染成图，其余是样图库实图。'
        '参照图顺序：'+ '、'.join(p.name for p in refs)+'。逐项在当前图和最相关的真实样图上圈出可比较区域。'
        '输出 visual-map.json，JSON 须以如下九项 ID 为键，每项为 '
        '{"reference":"库内图片完整文件名","candidate_box":[x0,y0,x1,y1],"reference_box":[x0,y0,x1,y1]}。'
        '坐标相对于各自整图左上角，0–1 归一化，两个点为左上与右下。丰满度要带上整图或足以看出空带、占位的边缘。'
        '颜色、样式和箭头要定位具体对象。inset_fill 优先圈有色大框和白色子块，若样图没有对应做法，圈同类父模块作为对照。'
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
        '本轮必须看整图以及随后九张实际同尺度局部对照图，每张左边是成图，右边是具名样图。'
        '先验布局，再验箭头的顺畅度与连接，再验颜色和样式。逐项读图，比较模块边界、净空、箭头、颜色与底框。'
        'inset_fill 必须明确样图有无同样的做法，并观察当前图是否在有色父框中用白色子框切断父框底色，形成挖空。'
        '有色父框内白底子框挖空禁止使用。一旦本图出现即判 revise。整图的白底、无填充对象、外部白色走线留白均不计入该项。inset_fill 另填 white_cutout，已见为 true、确认未见为 false、不能核验为 null。'
        '图或差异看不清时填 unverified。输出 visual-review.json，以九个 ID 为键，每项含 '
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
