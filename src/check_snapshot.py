"""Verify previously recorded nvservices snapshots offline, without printing memory."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def header_digest(data, table):
    offset = int(table["offset"], 16)
    stride, count = table["stride"], table["records"]
    if offset < 0 or stride != 32 or count < 1 or offset + stride * count > len(data):
        raise ValueError("Invalid table span")
    if any(not 0 <= i < count for i in table["indices"]):
        raise ValueError("Index outside table")
    return sha(b"".join(data[p:p+12] for p in range(offset, offset + stride * count, stride)))


def verify(path):
    manifest = json.loads((ROOT / "data/nvservices.json").read_text(encoding="utf-8"))
    if path.stat().st_size not in {v["size"] for v in manifest.values()}:
        raise ValueError("Unknown snapshot length")
    data = path.read_bytes()
    digest = sha(data)
    for name, info in manifest.items():
        if digest != info["sha256"] or len(data) != info["size"]:
            continue
        for start in (0xF2A08, 0xF2B08):
            if data[start:start+40] != bytes(40):
                raise ValueError("Historical field range differs")
        for label, table in info.get("tables", {}).items():
            if header_digest(data, table) != table["headers_sha256"]:
                raise ValueError(f"{label} header mismatch")
        return name
    raise ValueError("Unknown SHA-256. No table offsets applied.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        print("Verified", verify(args.snapshot))
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
