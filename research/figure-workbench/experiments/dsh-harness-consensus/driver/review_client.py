from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

CHECKS = (
    "布局丰满度", "布局合理性", "边距与间距",
    "配色", "框样式", "字体与标签", "内容完整性", "箭头与技术逻辑",
)
STATUSES = {"达标", "需改", "未核验"}
MODEL = "gpt-6.2-sol"
TIER = "ultrafast"
FILES = {
    "skill": "SKILL.md",
    "rules": "user-task.txt",
    "manuscript": "manuscript.txt",
    "index": "references/样式说明.md",
    "candidate": "candidate.png",
    "primary": "references/参考图/01-Segment-Anything-ICCV2023-Fig1.png",
    "secondary": "references/参考图/02-Latent-Diffusion-CVPR2022-Fig3.png",
}
IMAGE_LABELS = {
    "candidate": "待审图",
    "primary": "主参照实图，SAM 图 1",
    "secondary": "辅助参照实图，Latent Diffusion 图 3",
}


def preflight(job):
    configured_library = os.environ.get("DSH_FIGURE_REFERENCE_ROOT")
    library = Path(configured_library).expanduser().resolve() if configured_library else job / "references"
    files = {
        role: library / Path(rel).relative_to("references") if rel.startswith("references/") else job / rel
        for role, rel in FILES.items()
    }
    missing = [FILES[role] for role, path in files.items() if not path.is_file() or not path.stat().st_size]
    if missing:
        raise ValueError("PRECHECK_BLOCKED: 缺少 " + "、".join(missing))
    for role in IMAGE_LABELS:
        with Image.open(files[role]) as image:
            image.verify()
    return files


def validate(review):
    rows = review.get("checks") if isinstance(review, dict) else None
    if not isinstance(rows, list) or [row.get("name") if isinstance(row, dict) else None for row in rows] != list(CHECKS):
        raise ValueError("EVIDENCE_BLOCKED: 八个检查项须全部交付并按布局、样式、内容排序")
    for row in rows:
        if row.get("status") not in STATUSES:
            raise ValueError("EVIDENCE_BLOCKED: 无效判定 " + row["name"])
        for field in ("candidate_evidence", "reference_evidence", "judgment"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError("EVIDENCE_BLOCKED: 缺少 " + row["name"] + " 的 " + field)
        if row.get("reference") not in {"SAM 图 1", "Latent Diffusion 图 3"}:
            raise ValueError("EVIDENCE_BLOCKED: 缺少有效样图标识 " + row["name"])
    return rows


def text_input(value):
    return {"type": "text", "text": value, "textElements": []}


def ask(job, files, contract):
    grant_path = Path(os.environ["DSH_HOME"]) / ".credentials.yaml"
    grant = json.loads(grant_path.read_text())["records"]["llm-pi-ai/openai-codex"]["payload"]
    texts = [
        "只执行一次只读图件验收。按实际作图 Skill 和用户验收条件，先布局、再样式、最后内容。以下历史任务说明只提取验收标准，本次只审图，不改图也不循环。",
        "作图 Skill 原文：\n" + files["skill"].read_text(),
        "用户验收条件原文：\n" + files["rules"].read_text(),
        "参照库样式说明原文：\n" + files["index"].read_text(),
        "工程论文正文：\n" + files["manuscript"].read_text(),
        "同宽对照两图，评价实际视觉差异。每一项都分别指出待审图和参照图上的具体位置与依据。只回一个 JSON 对象，checks 是数组，依次覆盖：" + "、".join(CHECKS) + "。每个元素用 name、status（达标、需改或未核验）、candidate_evidence、reference（SAM 图 1 或 Latent Diffusion 图 3）、reference_evidence、judgment。",
    ]
    texts.append(
        "固定的验收标准如下。用户要求和作图 Skill 定义目标，本轮不更改下列标准、顺序或通过条件。"
        "对每项按标准判断，并新增 criterion_id（合同中的编号原样写入）与 countercheck（主动检查最可能推翻本项判定的证据，写出检查结果）。"
        "可见性、术语准确或局部功能不能替代标准中规定的整图比较。"
        "两张图的证据要能定位。资料支持不了判定时用未核验。"
        "\n" + json.dumps(contract, ensure_ascii=False)
    )
    inputs = [text_input(value) for value in texts]
    for role, label in IMAGE_LABELS.items():
        inputs.extend([text_input(label), {"type": "localImage", "path": str(files[role])}])

    with tempfile.TemporaryDirectory(prefix="dsh-figure-gate-") as home:
        proc = subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, env=dict(os.environ, CODEX_HOME=home))
        sequence = 0
        seen = set()
        expected_paths = {str(files[role]) for role in IMAGE_LABELS}
        answer = ""

        def receive():
            nonlocal answer
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Codex App Server closed")
            event = json.loads(line)
            item = event.get("params", {}).get("item", {})
            if item.get("type") == "userMessage":
                seen.update(str(value.get("path")) for value in item.get("content", []) if value.get("type") == "localImage")
            if event.get("method") == "item/completed" and item.get("type") == "agentMessage":
                answer = item.get("text", "")
            return event

        def send(method, params, notification=False):
            nonlocal sequence
            message = {"method": method, "params": params}
            if not notification:
                sequence += 1
                message["id"] = sequence
            proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            if notification:
                return
            while True:
                response = receive()
                if response.get("id") == sequence:
                    if "error" in response:
                        raise RuntimeError(f"Codex rejected {method}: {response['error'].get('message')}")
                    return response["result"]

        try:
            send("initialize", {"clientInfo": {"name": "required_figure_skill", "version": "1.0"}, "capabilities": {"experimentalApi": True}})
            send("initialized", {}, notification=True)
            send("account/login/start", {"type": "chatgptAuthTokens", "accessToken": grant["access"], "chatgptAccountId": grant["accountId"]})
            thread = send("thread/start", {"model": MODEL, "serviceTier": TIER, "cwd": str(job),
                                           "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": True})
            if thread.get("serviceTier") != TIER:
                raise RuntimeError("Codex did not accept the requested Ultrafast setting")
            send("turn/start", {"threadId": thread["thread"]["id"], "serviceTierForTurn": TIER, "input": inputs})
            while True:
                event = receive()
                if event.get("method") == "turn/completed":
                    if event["params"]["turn"]["status"] != "completed":
                        raise RuntimeError("Codex review did not complete")
                    break
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    if seen != expected_paths:
        raise ValueError("EVIDENCE_BLOCKED: App Server did not confirm all three image inputs")
    answer = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", answer.strip(), flags=re.I)
    review = json.loads(answer)
    return review, {"model": MODEL, "accepted_tier_setting": TIER, "thread": thread["thread"]["id"],
                    "confirmed_inputs": sorted(seen), "inline_text_sources": [str(files[key]) for key in ("skill", "rules", "index", "manuscript")]}


