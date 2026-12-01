from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
pdf = root / "figure-knowledge-base-v4.pdf"
tmp = pdf.with_suffix(".pdf.tmp")
checksum = sha256()
total = 0
try:
    with tmp.open("wb") as target:
        for i in range(54):
            data = (root / f"figure-knowledge-base-v4.pdf.part{i:02d}").read_bytes()
            expected_size = 720000 if i < 53 else 689368
            if len(data) != expected_size:
                raise ValueError(f"Incorrect size for part {i:02d}")
            total += len(data)
            checksum.update(data)
            target.write(data)
    if total != 38849368 or checksum.hexdigest() != "7f83bea6dc635152c44a02025f949558c2760300fc7129bd89b6afc5688f8a15":
        raise ValueError("PDF integrity check failed")
    tmp.replace(pdf)
    print(pdf)
finally:
    tmp.unlink(missing_ok=True)
