import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

WORKSPACE = Path(__file__).resolve().parent.parent
LOOP = WORKSPACE / "review-loop"
MODEL = "gpt-6.2-sol"
TIER = "ultrafast"
MAX_EDITS = 2


def note(**event):
    with (LOOP / "status.jsonl").open("a") as log:
        print(json.dumps(event, ensure_ascii=False), file=log)
    print(json.dumps(event, ensure_ascii=False), flush=True)


def codex_turn(role, round_number, prompt, grant):
    with tempfile.TemporaryDirectory(prefix="dsh-codex-role-") as home:
        proc = subprocess.Popen(
            ["codex", "app-server"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True,
            env=dict(os.environ, CODEX_HOME=home),
        )
        sequence = 0

        def receive():
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Codex App Server closed unexpectedly")
            return json.loads(line)

        def send(method, params, notification=False):
            nonlocal sequence
            event = {"method": method, "params": params}
            if not notification:
                sequence += 1
                event["id"] = sequence
            proc.stdin.write(json.dumps(event) + "\n")
            proc.stdin.flush()
            if notification:
                return
            while True:
                reply = receive()
                if reply.get("id") == sequence:
                    if "error" in reply:
                        raise RuntimeError(f"{method}: {reply['error'].get('message')}")
                    return reply["result"]

        try:
            send("initialize", {"clientInfo": {"name": "dsh_bridge_review_loop", "version": "1.0"}, "capabilities": {"experimentalApi": True}})
            send("initialized", {}, notification=True)
            send("account/login/start", {"type": "chatgptAuthTokens", "accessToken": grant["access"], "chatgptAccountId": grant["accountId"]})
            catalog = send("model/list", {"limit": 100})
            model = next((m for m in catalog["data"] if m.get("model") == MODEL), {})
            if TIER not in {t["id"] for t in model.get("serviceTiers", [])}:
                raise RuntimeError(f"Codex did not advertise {TIER} for {MODEL}")
            thread = send("thread/start", {"model": MODEL, "serviceTier": TIER, "cwd": str(WORKSPACE), "sandbox": "workspace-write", "approvalPolicy": "never", "ephemeral": True})
            if thread.get("serviceTier") != TIER:
                raise RuntimeError("Codex thread did not accept the requested tier")
            note(role=role, round=round_number, phase="started", model=MODEL, tier=thread["serviceTier"])
            send("turn/start", {"threadId": thread["thread"]["id"], "serviceTierForTurn": TIER, "input": [{"type": "text", "text": prompt, "textElements": []}]})
            while True:
                event = receive()
                if event.get("method") != "turn/completed":
                    continue
                status = event["params"]["turn"]["status"]
                note(role=role, round=round_number, phase="finished", status=status)
                if status != "completed":
                    raise RuntimeError(f"Codex {role} turn ended with {status}")
                return
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def main():
    grant = json.loads((Path(os.environ["DSH_HOME"]) / ".credentials.yaml").read_text())["records"]["llm-pi-ai/openai-codex"]["payload"]
    common = (
        "先实际读取 task.txt 的原始用户要求、input/writing-skill-v5.txt 全文、"
        "input/exemplar-notes.txt、input/published-exemplar.txt 对应正文，"
        "再从 input/manuscript.docx 提取原始 Word 批注和锚点。"
        "涉及批注17时核对 input/pan-2024-fulltext.txt。保留原稿英文学术语体及 IABMAS 格式。"
        "缺录音或报告时按批注明文处理并说明证据范围。不要调用其他 agent。"
        "原始文件、前轮稿和前轮报告均只读。本轮只写指定路径。"
    )
    candidate = WORKSPACE / "output/manuscript-dsh.docx"
    edit_report = WORKSPACE / "output/dsh-review.md"
    for round_number in range(MAX_EDITS + 1):
        reviewer_path = LOOP / f"review-{round_number}.json"
        reviewer_prompt = (
            f"你是独立审阅角色。{common}\n"
            f"审阅稿：{candidate.relative_to(WORKSPACE)}。修改方说明：{edit_report.relative_to(WORKSPACE)}。"
            "把审阅稿与原始 Word 核对，逐项判断批注01–27实际落实情况，检查22条改意见和5条保留意见。"
            "重点核对摘要八句和词数、指标与引文口径、证据边界以及非修改范围、批注、图及原生字段是否保留。"
            "只把能定位且有依据的实质问题列为 issues。每个问题写清批注号、实际问题和验收条件。"
            "无实质问题时才标 pass。证据原文未提供、且稿件已经按可得证据正确处理的局限另放 limitations。"
            f"只生成 {reviewer_path.relative_to(WORKSPACE)}，UTF-8 严格 JSON 对象，"
            '包含 status（pass 或 revise）、issues（数组，每项含 comment、problem、required_change）、'
            'checks（按批注号列出 01–27 的核查结论）和 limitations（数组）。不要修改 Word。'
        )
        codex_turn("reviewer", round_number, reviewer_prompt, grant)
        review = json.loads(reviewer_path.read_text())
        status = review.get("status")
        issues = review.get("issues")
        if status not in {"pass", "revise"} or not isinstance(issues, list) or (status == "pass") != (not issues):
            raise RuntimeError(f"Reviewer returned inconsistent results in {reviewer_path.name}")
        note(role="reviewer", round=round_number, result=status, issue_count=len(issues))
        if status == "pass" or round_number == MAX_EDITS:
            shutil.copyfile(candidate, LOOP / "manuscript-final.docx")
            shutil.copyfile(edit_report, LOOP / "editor-report.md")
            shutil.copyfile(reviewer_path, LOOP / "review-final.json")
            note(phase="complete", result=status, edits=round_number)
            return
        next_candidate = LOOP / f"manuscript-revision-{round_number + 1}.docx"
        next_report = LOOP / f"editor-report-{round_number + 1}.md"
        editor_prompt = (
            f"你是修改角色。{common}\n"
            f"基于 {candidate.relative_to(WORKSPACE)} 做定点修订。"
            f"读取前轮修改说明 {edit_report.relative_to(WORKSPACE)} 和本轮审阅 {reviewer_path.relative_to(WORKSPACE)}。"
            "逐项按审阅提出的实质问题改 Word。若审阅与原始用户要求或原始批注明文冲突，"
            "按用户要求处理并在说明里给出依据。保留基线稿中已合格的批注、文字、图、题注、版式和引用。"
            f"保存新的 DOCX 为 {next_candidate.relative_to(WORKSPACE)}，"
            f"完整的累计批注处理记录为 {next_report.relative_to(WORKSPACE)}。"
            "不要直接在聊天回复稿件。结束前确认两个文件已生成。"
        )
        codex_turn("editor", round_number + 1, editor_prompt, grant)
        if not next_candidate.is_file() or not next_report.is_file():
            raise RuntimeError("Editor did not produce both output files")
        candidate, edit_report = next_candidate, next_report


if __name__ == "__main__":
    main()
