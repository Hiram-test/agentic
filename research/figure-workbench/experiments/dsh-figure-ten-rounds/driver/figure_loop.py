from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
from zipfile import ZipFile

from PIL import Image
from codex_session import WORKSPACE, codex_turn, note

ROOT = WORKSPACE
ROUNDS = 10
INPUT = ROOT / "input"
RUN_OUTPUT = ROOT / "review-loop"
COMMON = """实际读取 input/user-task.txt、input/SKILL.md、input/references/样式说明.md。
打开相关实际参考图（至少两个合适的参照）以及本轮稿图。参考图作为成图完成度的标准，具体内容依 input/manuscript.txt 及原始稿件。只做单张英文科研论文图。主题仍为桥梁工程智能四范式，按现稿组织，同时用正文支持的具体桥梁对象、操作和结果把四个面板画出来。共同输入及已完成轮次均只读。参考的样式和完成度可借鉴，项目图用自绘工程对象。不要改 DOCX，不要委托其他会话。"""


def relative(path):
    return str(path.relative_to(ROOT))


def require(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Missing output: {relative(path)}")


def render(directory):
    pptx = directory / "figure.pptx"
    require(pptx)
    with ZipFile(pptx) as archive:
        xml = archive.read("ppt/slides/slide1.xml")
        if xml.count(b"<p:sp>") + xml.count(b"<p:cxnSp>") < 12:
            raise RuntimeError("The PowerPoint does not contain enough native figure objects")
    subprocess.run(
        ["soffice", f"-env:UserInstallation={directory.as_uri()}/lo-profile",
         "--headless", "--convert-to", "pdf", "--outdir", str(directory), str(pptx)],
        check=True, capture_output=True, text=True, timeout=45,
    )
    pdf = directory / "figure.pdf"
    require(pdf)
    subprocess.run(
        ["pdftoppm", "-f", "1", "-l", "1", "-r", "230", "-png", "-singlefile",
         str(pdf), str(directory / "figure")],
        check=True, capture_output=True, text=True, timeout=30,
    )
    with Image.open(directory / "figure.png") as image:
        if image.width < 850 or any(lo == hi for lo, hi in image.convert("RGB").getextrema()):
            raise RuntimeError("Figure render is blank or too small")


def main():
    grant = json.loads((Path(os.environ["DSH_HOME"]) / ".credentials.yaml").read_text())["records"]["llm-pi-ai/openai-codex"]["payload"]
    source_hash = hashlib.sha256((INPUT / "manuscript.docx").read_bytes()).digest()
    previous = None
    for number in range(1, ROUNDS + 1):
        directory = ROOT / f"round-{number:02d}"
        directory.mkdir(exist_ok=True)
        current = INPUT / "original.png" if previous is None else previous / "figure.png"
        report = directory / "review.md"
        review_prompt = f"""第 {number}/{ROUNDS} 轮。你是新开的独立审阅会话。{COMMON}
当前图为 {relative(current)}。以约 150 mm 终稿宽度判断整图是否达到参照图的完成度。先判断整体信息量、工程对象的可辨认性、视觉层级及交付状态，再查各面板、箭头、英文标签、留白和具体技术准确性。
把有充分依据且影响交付的最重要 1–3 个发现写入 {relative(report)}，说明图上位置、参考依据、具体改法和验收判据。若已达标，请明确确认并说明证据。审阅内容简明，使连续审改能收敛。不要修改图稿或脚本。"""
        if not report.is_file():
            codex_turn("reviewer", number, review_prompt, grant)
        require(report)
        edit_prompt = f"""第 {number}/{ROUNDS} 轮。你是新开的制图会话。{COMMON}
打开上一版图 {relative(current)}，读取审阅 {relative(report)}，落实有依据的优先问题。
在 {relative(directory)} 交付可独立运行的 draw.py、单页 figure.pptx 和简明 changes.md。使用 python-pptx 原生形状、文字、连接线或自由曲线绘制，保留逐对象可编辑性。用约 150 mm 成图宽；各面板可采用不同画法，减少大空框和无信息留白。文本使用简短英文标签，按用户的 Skill。说明采用了哪张参照、对哪处做了什么。仅一幅图，无封面或其他幻灯片。
运行你的脚本让它在同一目录写出 figure.pptx。后续程序统一渲染 PNG。已达标的内容保留，如没有可证实的修订，交接可保留上一版但在 changes.md 说明依据。不要保存临时预览到共同输入。"""
        if previous is not None:
            edit_prompt += f" 源脚本可从 {relative(previous / 'draw.py')} 复制到本轮再修改；上一版 PowerPoint 和变更记录也在 {relative(previous)}。"
        deck = directory / "figure.pptx"
        edit_complete = all((directory / name).is_file() for name in ("draw.py", "changes.md", "figure.pptx"))
        if not edit_complete:
            codex_turn("editor", number, edit_prompt, grant)
        for name in ("draw.py", "changes.md", "figure.pptx"):
            require(directory / name)
        if not (directory / "figure.png").is_file():
            render(directory)
        require(directory / "figure.png")
        note(phase="round_complete", round=number, preview=relative(directory / "figure.png"))
        previous = directory
    if hashlib.sha256((INPUT / "manuscript.docx").read_bytes()).digest() != source_hash:
        raise RuntimeError("The original manuscript changed")
    final = ROOT / "final"
    final.mkdir(exist_ok=True)
    for name in ("figure.png", "figure.pdf", "figure.pptx", "draw.py", "changes.md"):
        shutil.copyfile(previous / name, final / name)
    note(phase="complete", rounds=ROUNDS, preview="final/figure.png", source="final/figure.pptx")


if __name__ == "__main__":
    main()
