"""Import FEBio (.feb) geometry, e.g. Open Knee(s) models, for use in DOLFINx.

Supports the <Geometry> (FEBio spec 2.0/2.5) and <Mesh> (spec 3.0+) layouts:
<Nodes><node id=..>x,y,z</node>, <Elements type=.. mat|part|name=..> with <elem> children
(spec 2.5+) or per-element tags such as <tet4> (spec 2.0), and <Surface> facets.
Material parameters are not converted; read them from the .feb and enter them in the
FE configuration so the FEBio and FEniCSx models share one documented parameter set.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# FEBio element name -> (meshio cell type, nodes per element)
ELEM_TYPES = {
    "tet4": ("tetra", 4), "tet10": ("tetra10", 10), "hex8": ("hexahedron", 8),
    "hex20": ("hexahedron20", 20), "penta6": ("wedge", 6), "tri3": ("triangle", 3),
    "quad4": ("quad", 4), "tri6": ("triangle6", 6),
}


@dataclass
class ElementBlock:
    name: str
    febio_type: str
    material: str | None
    ids: np.ndarray            # FEBio element ids
    cells: np.ndarray          # 0-based indices into FebMesh.points


@dataclass
class FebMesh:
    points: np.ndarray                     # (N, 3)
    node_ids: np.ndarray                   # FEBio node ids, aligned with points
    blocks: list[ElementBlock] = field(default_factory=list)
    surfaces: dict[str, list[tuple[str, np.ndarray]]] = field(default_factory=dict)

    def block_summary(self) -> list[dict]:
        return [{"name": b.name, "type": b.febio_type, "material": b.material, "n": len(b.cells)} for b in self.blocks]


def _ints(text: str) -> list[int]:
    return [int(v) for v in text.replace(",", " ").split()]


def read_feb(path: str | Path) -> FebMesh:
    root = ET.parse(path).getroot()
    geo = root.find("Geometry")
    if geo is None:
        geo = root.find("Mesh")
    if geo is None:
        raise ValueError("no <Geometry> or <Mesh> section")
    ids, pts = [], []
    for nodes in geo.findall("Nodes"):
        for n in nodes.findall("node"):
            ids.append(int(n.get("id")))
            pts.append([float(v) for v in n.text.replace(",", " ").split()])
    node_ids = np.array(ids)
    points = np.array(pts, float)
    index = {nid: i for i, nid in enumerate(node_ids)}

    def conn(text):
        return [index[v] for v in _ints(text)]

    blocks = []
    for k, els in enumerate(geo.findall("Elements")):
        etype = els.get("type")
        mat = els.get("mat") or els.get("part")
        name = els.get("name") or els.get("part") or f"block{k}"
        eids, cells = [], []
        for e in els:
            t = etype or e.tag
            if t not in ELEM_TYPES:
                raise ValueError(f"unsupported FEBio element type '{t}'")
            etype = t
            eids.append(int(e.get("id")))
            cells.append(conn(e.text))
            if mat is None and e.get("mat"):
                mat = e.get("mat")
        blocks.append(ElementBlock(name, etype, mat, np.array(eids), np.array(cells, int)))

    surfaces: dict[str, list[tuple[str, np.ndarray]]] = {}
    for s in geo.findall("Surface"):
        facets: dict[str, list] = {}
        for f in s:
            facets.setdefault(f.tag, []).append(conn(f.text))
        surfaces[s.get("name")] = [(t, np.array(c, int)) for t, c in facets.items()]
    return FebMesh(points, node_ids, blocks, surfaces)


def write_xdmf_per_type(mesh: FebMesh, out_stem: str | Path) -> list[Path]:
    """Write one XDMF file per volume element type (requires meshio; DOLFINx reads one
    cell type per mesh). Cell data 'block' holds the index of the source element block."""
    import meshio

    out = []
    by_type: dict[str, list[tuple[int, np.ndarray]]] = {}
    for i, b in enumerate(mesh.blocks):
        mtype = ELEM_TYPES[b.febio_type][0]
        if mtype in ("triangle", "quad", "triangle6"):
            continue
        by_type.setdefault(mtype, []).append((i, b.cells))
    for mtype, items in by_type.items():
        cells = np.vstack([c for _, c in items])
        tag = np.concatenate([np.full(len(c), i, dtype=np.int32) for i, c in items])
        used = np.unique(cells)
        remap = -np.ones(len(mesh.points), int)
        remap[used] = np.arange(len(used))
        m = meshio.Mesh(mesh.points[used], [(mtype, remap[cells])], cell_data={"block": [tag]})
        path = Path(f"{out_stem}_{mtype}.xdmf")
        meshio.write(path, m)
        out.append(path)
    return out


def read_feb_materials(path: str | Path) -> dict[str, dict]:
    """Material definitions of a .feb file: {id or name: {"name", "type", "params": {tag: value}}}.

    Numeric parameters are converted to float (comma-separated vectors to lists); nested
    elements (e.g. fiber definitions) are flattened with "parent/child" keys.
    """
    root = ET.parse(path).getroot()
    sec = root.find("Material")
    out: dict[str, dict] = {}
    if sec is None:
        return out

    def conv(text):
        if text is None:
            return None
        parts = text.replace(",", " ").split()
        try:
            vals = [float(v) for v in parts]
        except ValueError:
            return text.strip()
        return vals[0] if len(vals) == 1 else vals

    def walk(el, prefix=""):
        params = {}
        for c in el:
            key = f"{prefix}{c.tag}"
            if len(c):
                params.update(walk(c, key + "/"))
                if c.get("type"):
                    params[key + "/@type"] = c.get("type")
            else:
                params[key] = conv(c.text)
        return params

    for m in sec.findall("material"):
        key = m.get("id") or m.get("name")
        out[key] = {"name": m.get("name"), "type": m.get("type"), "params": walk(m)}
    return out
