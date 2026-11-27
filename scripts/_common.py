"""Shared helpers for the numbered scripts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:      # allow running without `pip install -e .`
    sys.path.insert(0, str(ROOT / "src"))

from kneemsfe.cams.subjects import SUBJECTS  # noqa: E402
from kneemsfe.config import load_config  # noqa: E402


def todo_check(cfg: dict, keys: list[str]) -> None:
    """Stop with a clear message if required config entries are still TODO."""
    missing = []
    for k in keys:
        node = cfg
        for part in k.split("."):
            node = node.get(part, None) if isinstance(node, dict) else None
        if node is None or (isinstance(node, (str, Path)) and str(node).endswith("TODO")):
            missing.append(k)
    if missing:
        sys.exit("Fill these config entries first: " + ", ".join(missing))


def work_dir(cfg: dict) -> Path:
    p = Path(cfg["project"]["work_dir"])
    p.mkdir(parents=True, exist_ok=True)
    return p


def subject(cfg: dict):
    """CAMS-Knee subject by default; Grand Challenge subject if [subject] dataset = "grand_challenge".

    Both expose sid, height_cm, body_mass_kg and implanted_side.
    """
    sc = cfg["subject"]
    if sc.get("dataset", "cams_knee") == "grand_challenge":
        from types import SimpleNamespace
        from kneemsfe.gc.subjects import SUBJECTS as GC
        g = GC[sc["id"]]
        mass_source = "competition data description"
        if sc.get("body_mass_kg") is not None:
            # measured override (e.g. from force plates, scripts/16_gc_body_mass.py); used everywhere the
            # subject mass is used: scaling, BW normalization, seat detection, residual checks
            from dataclasses import replace
            if not sc.get("body_mass_source"):
                raise SystemExit("[subject] body_mass_kg needs body_mass_source (where the value comes from)")
            g = replace(g, mass_kg=float(sc["body_mass_kg"]))
            mass_source = sc["body_mass_source"]
        return SimpleNamespace(sid=g.sid, height_cm=g.height_cm, body_mass_kg=g.mass_kg,
                               implanted_side=g.side, gc=g, body_mass_source=mass_source)
    return SUBJECTS[sc["id"]]


def dump(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str))
    return path
