#!/usr/bin/env python
"""Convert an FEBio model (e.g. an Open Knee(s) .feb) to XDMF meshes readable by DOLFINx.

Usage:  python scripts/11_feb_to_xdmf.py path/to/model.feb work/openknee/oks003

Prints the element blocks (tissue parts) and surfaces, and writes one XDMF file per
volume element type (meshio required; available in the knee-fe environment).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import _common  # noqa: F401

from kneemsfe.fe.febio_import import read_feb, write_xdmf_per_type


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("feb")
    ap.add_argument("out_stem")
    args = ap.parse_args()
    mesh = read_feb(args.feb)
    print(f"{len(mesh.points)} nodes")
    print(json.dumps(mesh.block_summary(), indent=2))
    print("surfaces:", {k: [(t, len(c)) for t, c in v] for k, v in mesh.surfaces.items()})
    Path(args.out_stem).parent.mkdir(parents=True, exist_ok=True)
    for p in write_xdmf_per_type(mesh, args.out_stem):
        print("wrote", p)


if __name__ == "__main__":
    main()
