#!/usr/bin/env python3
"""Repo hygiene checks for Stamp-S3B: relative Markdown links resolve, the pin map CSV is
well formed, and no unexpectedly large files are committed. Stdlib only; run from the repo root."""
import csv, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_BYTES = 10 * 1024 * 1024            # GitHub warns at 50 MB; keep the repo lean
ALLOW_LARGE = (".step", ".stl", ".wrl")  # 3D models may be big
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
errors = []

def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.splitlines() if p]

files = tracked()
for rel in files:
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        continue
    size = os.path.getsize(path)
    if size > MAX_BYTES and not rel.lower().endswith(ALLOW_LARGE):
        errors.append(f"{rel}: {size} bytes exceeds {MAX_BYTES}")
    if rel.endswith(".md"):
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                for target in LINK.findall(line):
                    if re.match(r"^[a-z]+://|^mailto:", target):
                        continue
                    dest = os.path.normpath(os.path.join(os.path.dirname(path), target))
                    if not os.path.exists(dest):
                        errors.append(f"{rel}:{n}: broken link -> {target}")

pinmap = os.path.join(ROOT, "docs", "Stamp-S3B_pinmap.csv")
if os.path.exists(pinmap):
    with open(pinmap, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    width = len(rows[0]) if rows else 0
    for n, row in enumerate(rows[1:], 2):
        if row and len(row) != width:
            errors.append(f"docs/Stamp-S3B_pinmap.csv:{n}: {len(row)} columns, expected {width}")

if errors:
    print("check_repo: FAIL")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print(f"check_repo: OK ({len(files)} tracked files)")
