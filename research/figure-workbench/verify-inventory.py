"""Verify the checked-in work files against the archive inventory."""
from collections import Counter
from pathlib import Path
import csv
import hashlib

directory = Path(__file__).resolve().parent
repository = directory.parents[1]
with (directory / "INVENTORY.tsv").open(encoding="utf-8", newline="") as manifest:
    inventory = list(csv.DictReader(manifest, delimiter="\t"))

counts = Counter(row["status"] for row in inventory)
files_by_status = {"archive", "adapted"}
for row in inventory:
    if row["status"] not in files_by_status:
        continue
    file = repository / row["repository_path"]
    content = file.read_bytes()
    if len(content) != int(row["bytes"]) or hashlib.sha256(content).hexdigest() != row["sha256"]:
        raise SystemExit(f"Inventory mismatch: {file.relative_to(repository)}")
print(f"Verified {sum(counts[status] for status in files_by_status)} archived records.")
