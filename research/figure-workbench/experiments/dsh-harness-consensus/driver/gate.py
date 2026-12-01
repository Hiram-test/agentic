from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

from review_client import CHECKS, ask, preflight, validate

CONTRACT_PATH = Path(__file__).with_name("criteria.json")


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_contract(contract):
    if [entry["name"] for entry in contract] != list(CHECKS):
        raise ValueError("Frozen rubric does not match the review phases")
    if len({entry["id"] for entry in contract}) != len(contract):
        raise ValueError("Duplicate rubric identifiers")


def validate_review(review, contract):
    rows = validate(review)
    for row, criterion in zip(rows, contract, strict=True):
        if row.get("criterion_id") != criterion["id"]:
            raise ValueError(f"Wrong rubric ID for {criterion['name']}")
        text = row.get("countercheck")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Missing countercheck for {criterion['name']}")
    return rows


def decide(review_a, review_b):
    left, right = validate(review_a), validate(review_b)
    rows = []
    for a, b in zip(left, right, strict=True):
        status = a["status"] if a["status"] == b["status"] else "有分歧"
        rows.append({"name": a["name"], "status": status, "first": a["status"], "second": b["status"]})
    statuses = {row["status"] for row in rows}
    if "需改" in statuses:
        overall = "需改"
    elif "有分歧" in statuses:
        overall = "待裁决"
    elif "未核验" in statuses:
        overall = "未核验"
    else:
        overall = "达标"
    return overall, rows


def save_json(path, content):
    staging = path.with_suffix(".tmp")
    staging.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
    staging.replace(path)


def main(job):
    files = preflight(job)
    tracked = files | {"criteria": CONTRACT_PATH}
    hashes = {key: fingerprint(path) for key, path in tracked.items()}
    contract = json.loads(CONTRACT_PATH.read_text())
    validate_contract(contract)
    with ThreadPoolExecutor(max_workers=2) as worker:
        a = worker.submit(ask, job, files, contract)
        b = worker.submit(ask, job, files, contract)
        review_a, receipt_a = a.result()
        review_b, receipt_b = b.result()
    validate_review(review_a, contract)
    validate_review(review_b, contract)
    if receipt_a["thread"] == receipt_b["thread"]:
        raise ValueError("Review sessions must be distinct")
    if hashes != {key: fingerprint(path) for key, path in tracked.items()}:
        raise ValueError("The frozen rubric or review inputs changed during the run")
    overall, rows = decide(review_a, review_b)
    save_json(job / "review-a.json", review_a | {"runtime": receipt_a})
    save_json(job / "review-b.json", review_b | {"runtime": receipt_b})
    notes = ["# 双审验收", "", f"**结论：{overall}**", "", "| 项目 | 审阅一 | 审阅二 | 归并结论 |", "|---|---|---|---|"]
    notes.extend(f"| {row['name']} | {row['first']} | {row['second']} | {row['status']} |" for row in rows)
    notes.extend(["", "有分歧的项目需要裁决。逐项证据见两份独立报告。"])
    (job / "review.md").write_text("\n".join(notes) + "\n")
    save_json(job / "validated-review.json", {"overall": overall,
        "decision": "available_for_delivery" if overall == "达标" else "withhold_figure",
        "checks": rows, "input_hashes": hashes, "threads": [receipt_a["thread"], receipt_b["thread"]]})
    print(f"Both reviews validated. Figure decision: {overall}.", flush=True)


if __name__ == "__main__":
    try:
        main(Path.cwd())
    except (ValueError, RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
