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


def codex_round(round_number, review_prompt, edit_prompt, review_path, grant):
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
            thread_id = thread["thread"]["id"]
            for stage, prompt in (("review", review_prompt), ("edit", edit_prompt)):
                note(round=round_number, phase=stage+"_started", model=MODEL, tier=thread["serviceTier"], thread=thread_id)
                send("turn/start", {"threadId": thread_id, "serviceTierForTurn": TIER, "input": [{"type": "text", "text": prompt, "textElements": []}]})
                while True:
                    event = receive()
                    if event.get("method") != "turn/completed":
                        continue
                    data = event["params"]
                    if data.get("threadId") not in (None, thread_id):
                        continue
                    status = data["turn"]["status"]
                    note(round=round_number, phase=stage+"_finished", status=status, thread=thread_id)
                    if status != "completed":
                        raise RuntimeError(f"Codex {stage} turn ended with {status}")
                    break
                if stage == "review" and (not review_path.is_file() or not review_path.stat().st_size):
                    raise RuntimeError("The review turn did not save its findings")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


