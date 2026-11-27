#!/usr/bin/env python
"""Export a clean, data-free copy of this repository for public release (GitHub, Zenodo).

Usage (from the knee-msfe folder):
    python scripts/release/export_release.py [--dest ../../release/knee-msfe] [--work ../../work]

Copies code, configurations, tests, docs and environment files; leaves out caches, build
artefacts, models/ (third-party model, downloaded by the user) and any data. Copies the
paper's derived results from <work> (cross-subject reports GC_*.md/csv, figures and their
data, baseline manifest) into results/ and writes results/MANIFEST.sha256.
Refuses to export if a data-like file (c3d, trc, mot, sto, mat, xlsx, zip) is found in the
copied tree. The destination must not exist yet (nothing is overwritten).
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {"__pycache__", ".pytest_cache", "models", "work", "data", ".git", ".ipynb_checkpoints"}
SKIP_SUFFIX = {".pyc", ".log"}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
DATA_SUFFIX = {".c3d", ".trc", ".mot", ".sto", ".mat", ".xlsx", ".xls", ".zip", ".npy", ".h5", ".vtp", ".stl"}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=str(ROOT.parents[1] / "release" / "knee-msfe"))
    ap.add_argument("--work", default=str(ROOT.parents[1] / "work"))
    a = ap.parse_args()
    dest, work = Path(a.dest).resolve(), Path(a.work).resolve()
    if dest.exists():
        sys.exit(f"{dest} exists; choose another --dest (nothing is overwritten)")
    copied = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel.parts) or p.is_dir():
            continue
        if p.suffix in SKIP_SUFFIX or p.name in SKIP_NAMES:
            continue
        if p.suffix.lower() in DATA_SUFFIX:
            sys.exit(f"data-like file in the repository, not exported: {rel}")
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest / rel)
        copied.append(rel)
    (dest / "models").mkdir(exist_ok=True)
    shutil.copy2(ROOT / "models" / "README.txt", dest / "models" / "README.txt")
    res = dest / "results"
    res.mkdir()
    for f in sorted(work.glob("GC_*.md")) + sorted(work.glob("GC_*.csv")):
        shutil.copy2(f, res / f.name)
    figs = work / "figures"
    if figs.exists():
        (res / "figures").mkdir()
        for f in sorted(figs.glob("fig*")):
            if f.is_file():
                shutil.copy2(f, res / "figures" / f.name)
    base = sorted(work.glob("_baseline_*/MANIFEST.sha256"))
    if base:
        shutil.copy2(base[-1], res / f"baseline_{base[-1].parent.name.split('_', 2)[-1]}_MANIFEST.sha256")
    lines = [f"{sha(f)}  {f.relative_to(res)}" for f in sorted(res.rglob("*")) if f.is_file()]
    (res / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    print(f"exported {len(copied)} files and {len(lines)} result files to {dest}")


if __name__ == "__main__":
    main()
