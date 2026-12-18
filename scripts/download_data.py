"""Download the Stromnetz Berlin publication files listed in data/MANIFEST.tsv.

Usage: python3 scripts/download_data.py [manifest] [target_dir]
Defaults: data/MANIFEST.tsv -> data/raw/stromnetz_berlin/

MANIFEST.tsv has one line per file: name <TAB> bytes <TAB> url.
Files that already exist with the listed size are skipped. A file whose size
differs from the manifest is kept but reported: Stromnetz Berlin sometimes
updates published files.
"""
import sys
import time
import urllib.request
from pathlib import Path

manifest = Path(sys.argv[1] if len(sys.argv) > 1 else "data/MANIFEST.tsv")
target = Path(sys.argv[2] if len(sys.argv) > 2 else "data/raw/stromnetz_berlin")
target.mkdir(parents=True, exist_ok=True)

rows = [line.rstrip("\n").split("\t") for line in manifest.read_text(encoding="utf-8").splitlines()
        if line.strip()]
changed, failed = [], []
for i, (name, size, url) in enumerate(rows, 1):
    dest = target / Path(name).name  # never write outside the target folder
    if dest.exists() and dest.stat().st_size == int(size):
        continue
    req = urllib.request.Request(url, headers={"User-Agent": "berlin-strompuls/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
    except Exception as exc:  # report and continue with the next file
        failed.append(f"{name}: {exc}")
        continue
    dest.write_bytes(data)
    if len(data) != int(size):
        changed.append(f"{name}: {len(data)} bytes (manifest: {size})")
    print(f"[{i}/{len(rows)}] {name}")
    time.sleep(0.2)  # be gentle with the server

print(f"done: {len(rows)} files in manifest, {len(failed)} failed, {len(changed)} changed size")
for line in failed + changed:
    print("  " + line)
