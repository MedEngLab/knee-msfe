"""Provenance: every pipeline step records the SHA-256 of what it read and what it wrote.

A result is *current* only if
  1. a record exists for the step,
  2. every recorded input still has the recorded hash (nothing upstream was regenerated),
  3. every recorded output still has the recorded hash (nothing overwrote the result), and
  4. every upstream step is itself current (checked recursively).
Anything else is *stale* or *missing*, and downstream steps refuse to use it.

Records are one small JSON file per step and trial in <work_dir>/provenance/, written
atomically, so parallel runs of different trials cannot overwrite each other's entries.

Code that shapes an output without appearing in it as a file (the converter, the comparison
script) enters as a pseudo-input: a fingerprint of its source files. OpenSim steps hash their
setup XML instead, which carries every setting of the run.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import platform
import tempfile
from pathlib import Path

SCHEMA = "kneemsfe/provenance/1"
STATIC = "static"

# step -> upstream (step, trial); trial None = same trial, STATIC = the static/scaling stage
UPSTREAM = {
    "convert": [],
    "scale": [("convert", STATIC)],
    "ik": [("scale", STATIC), ("convert", None)],
    "id": [("ik", None)],
    "so": [("ik", None)],
    "jra": [("so", None)],
    "compare": [("jra", None)],
    "checks": [("jra", None), ("id", None)],
    "rra": [("jra", None), ("id", None)],
}


class StaleResultError(SystemExit):
    """Raised (as a clean exit with message) when a step would build on stale or missing results."""


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def code_fingerprint(paths) -> str:
    """One hash over several source files (order-independent; line endings normalized)."""
    h = hashlib.sha256()
    for p in sorted(Path(x) for x in paths):
        h.update(p.name.encode())
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def current_fingerprints() -> dict[str, dict[str, str]]:
    """Fingerprints of the code that shapes outputs without being a file input, per step."""
    pkg = Path(__file__).resolve().parent
    scripts = pkg.parents[1] / "scripts"
    conv = [*sorted((pkg / "gc").glob("*.py")), *sorted((pkg / "cams").glob("*.py")),
            pkg / "osimio" / "tables.py", pkg / "osimio" / "convert.py", pkg / "grf.py", pkg / "signal.py",
            *[f for f in (scripts / "01_gc_to_opensim.py",) if f.exists()]]
    comp = [pkg / "validation.py", pkg / "coupling" / "schema.py",
            *[f for f in (scripts / "04_gc_compare_contact_force.py", scripts / "04_compare_contact_force.py") if f.exists()]]
    return {"convert": {"converter": code_fingerprint(conv)}, "compare": {"comparison": code_fingerprint(comp)}}


def _versions() -> dict:
    from . import __version__
    v = {"kneemsfe": __version__, "python": platform.python_version()}
    try:
        import opensim  # noqa: WPS433 - optional
        v["opensim"] = opensim.GetVersion()
    except Exception:  # pragma: no cover - environment dependent
        v["opensim"] = None
    return v


class Provenance:
    def __init__(self, work_dir: str | Path):
        self.root = Path(work_dir).resolve()
        self.dir = self.root / "provenance"

    # ------------------------------------------------------------------ paths
    def _rel(self, p: str | Path) -> str:
        return os.path.relpath(Path(p).resolve(), self.root).replace(os.sep, "/")

    def _abs(self, rel: str) -> Path:
        return (self.root / rel).resolve()

    def record_path(self, step: str, trial: str | None) -> Path:
        return self.dir / f"{step}__{trial or STATIC}.json"

    # ------------------------------------------------------------------ write
    def record(self, step: str, trial: str | None, inputs: dict, outputs: dict, params: dict | None = None,
               fingerprints: dict[str, str] | None = None) -> dict:
        """inputs/outputs: {role: path}; fingerprints: {role: hash}, default current_fingerprints()[step]."""
        if fingerprints is None:
            fingerprints = current_fingerprints().get(step, {})
        rec = {
            "schema": SCHEMA, "step": step, "trial": trial or STATIC,
            "created_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
            "software": _versions(),
            "inputs": {k: {"path": self._rel(p), "sha256": sha256_file(p)} for k, p in inputs.items()},
            "fingerprints": dict(fingerprints or {}),
            "outputs": {k: {"path": self._rel(p), "sha256": sha256_file(p)} for k, p in outputs.items()},
            "params": params or {},
        }
        self.dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
        with os.fdopen(fd, "w") as fh:
            json.dump(rec, fh, indent=1, default=str)
        os.replace(tmp, self.record_path(step, trial))
        return rec

    # ------------------------------------------------------------------ read
    def load(self, step: str, trial: str | None) -> dict | None:
        p = self.record_path(step, trial)
        return json.loads(p.read_text()) if p.exists() else None

    def own_status(self, step: str, trial: str | None, fingerprints: dict[str, str] | None = None):
        """("current" | "stale" | "missing", [reasons]) for this record alone (no recursion)."""
        rec = self.load(step, trial)
        tag = f"{step}[{trial or STATIC}]"
        if rec is None:
            return "missing", [f"{tag}: no provenance record (step not run with this version)"]
        why = []
        for kind in ("inputs", "outputs"):
            for role, e in rec[kind].items():
                p = self._abs(e["path"])
                if not p.exists():
                    why.append(f"{tag}: {kind[:-1]} '{role}' is gone ({e['path']})")
                elif sha256_file(p) != e["sha256"]:
                    verb = "changed after this step ran" if kind == "inputs" else "was overwritten after this step ran"
                    why.append(f"{tag}: {kind[:-1]} '{role}' {verb} ({e['path']})")
        for role, h in (fingerprints or {}).items():
            if rec.get("fingerprints", {}).get(role) != h:
                why.append(f"{tag}: code '{role}' changed after this step ran")
        return ("stale" if why else "current"), why

    def status(self, step: str, trial: str | None, fingerprints: dict | None = None, _seen=None):
        """Status including all upstream steps. fingerprints: {step: {role: hash}} to compare."""
        _seen = _seen if _seen is not None else {}
        if fingerprints is None:
            fingerprints = current_fingerprints()
        key = (step, trial or STATIC)
        if key in _seen:
            return _seen[key]
        state, why = self.own_status(step, trial, (fingerprints or {}).get(step))
        for up_step, up_trial in UPSTREAM.get(step, []):
            ut = trial if up_trial is None else up_trial
            s, w = self.status(up_step, ut, fingerprints, _seen)
            if s != "current":
                why += w
                state = "stale" if state == "current" else state
        _seen[key] = (state, why)
        return state, why

    def require(self, step: str, trial: str | None, fingerprints: dict | None = None, allow_stale: bool = False,
                hint: str = "") -> None:
        state, why = self.status(step, trial, fingerprints)
        if state == "current":
            return
        msg = (f"\nSTALE RESULT: {step}[{trial or STATIC}] is {state} and must not be used.\n  - "
               + "\n  - ".join(dict.fromkeys(why)) + (f"\n{hint}" if hint else ""))
        if allow_stale:
            print(msg + "\n  (continuing because --allow-stale was given; the output inherits this status)")
            return
        raise StaleResultError(msg)

    def lineage(self, step: str, trial: str | None) -> dict:
        """Short hashes of the key upstream artifacts, for stamping tables and figures."""
        out = {}
        for s, t in (("scale", STATIC), ("ik", trial), ("so", trial), ("jra", trial), (step, trial)):
            rec = self.load(s, t)
            if rec and rec["outputs"]:
                first = next(iter(rec["outputs"].values()))
                out[s] = first["sha256"][:12]
        return out
