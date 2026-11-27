"""Meshing utilities: layered cartilage meshes, element quality, STL-to-tetrahedra (gmsh).

Layered meshes give direct control over elements through the cartilage thickness, the
property the Denver models control with hexahedral cartilage elements (C3D8R, 0.5-1 mm
target length; Andreassen et al., Front Bioeng Biotechnol 2025,
doi:10.3389/fbioe.2025.1554836). Here prisms are split into tetrahedra with a
vertex-index rule that keeps neighbouring elements conforming, for use with DOLFINx and
dolfinx-contact.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def vertex_normals(points: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """Area-weighted unit vertex normals of a triangulated surface."""
    p = np.asarray(points, float)
    t = np.asarray(tris, int)
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])   # length = 2 * area
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, t[:, k], fn)
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def layer_thickness(base: np.ndarray, outer: np.ndarray) -> np.ndarray:
    """Nearest-point distance from each base-surface node (e.g. bone interface) to the outer surface."""
    d, _ = cKDTree(np.asarray(outer, float)).query(np.asarray(base, float))
    return d


def extrude_tets(points: np.ndarray, tris: np.ndarray, thickness, n_layers: int,
                 normals: np.ndarray | None = None):
    """Extrude a triangulated surface into n_layers of prisms split into tetrahedra.

    thickness: scalar or (N,) per node; extrusion along ``normals`` (default: vertex normals).
    Returns (nodes (N*(n_layers+1), 3), tets (M, 4), layer_of_tet (M,)).
    Each lateral quad face takes the diagonal from its lower-index bottom vertex to the top
    vertex above the higher-index one, which makes neighbouring prisms conforming.
    """
    p = np.asarray(points, float)
    t = np.asarray(tris, int)
    N = len(p)
    nrm = vertex_normals(p, t) if normals is None else np.asarray(normals, float)
    h = np.broadcast_to(np.asarray(thickness, float), (N,))
    nodes = np.vstack([p + nrm * (h * k / n_layers)[:, None] for k in range(n_layers + 1)])
    tets, layer = [], []
    srt = np.sort(t, axis=1)
    for k in range(n_layers):
        a, b, c = (srt[:, i] + k * N for i in range(3))
        A, B, C = a + N, b + N, c + N
        for tet in (np.c_[a, b, c, C], np.c_[a, b, B, C], np.c_[a, A, B, C]):
            tets.append(tet)
            layer.append(np.full(len(tet), k))
    tets = np.vstack(tets)
    layer = np.concatenate(layer)
    vol = signed_volumes(nodes, tets)
    neg = vol < 0
    tets[neg] = tets[neg][:, [0, 2, 1, 3]]
    return nodes, tets, layer


def signed_volumes(points: np.ndarray, tets: np.ndarray) -> np.ndarray:
    p = np.asarray(points, float)
    t = np.asarray(tets, int)
    a, b, c, d = (p[t[:, i]] for i in range(4))
    return np.einsum("ij,ij->i", b - a, np.cross(c - a, d - a)) / 6.0


def tet_quality(points: np.ndarray, tets: np.ndarray) -> dict:
    """Volume-based shape quality q = 6*sqrt(2)*V / l_rms^3 (1 = regular tetrahedron, <= 0 inverted)."""
    p = np.asarray(points, float)
    t = np.asarray(tets, int)
    V = signed_volumes(p, t)
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    l2 = np.mean([np.sum((p[t[:, i]] - p[t[:, j]]) ** 2, axis=1) for i, j in edges], axis=0)
    q = 6.0 * np.sqrt(2.0) * V / l2 ** 1.5
    return {"q": q, "q_min": float(q.min()), "q_p05": float(np.percentile(q, 5)),
            "n_inverted": int((V <= 0).sum()), "volume_total": float(V.sum())}


def stl_to_tets(stl_files: list[str | Path], out_file: str | Path, h: float, angle_deg: float = 40.0) -> Path:
    """Volume tetrahedral mesh of the closed region bounded by STL surface(s), via gmsh.

    Requires gmsh (knee-fe environment). One volume per STL file (each must be watertight),
    physical volume tag = index + 1. Written as gmsh .msh for dolfinx.io.gmsh.read_from_msh.
    """
    import gmsh

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("stl_volume")
    vols = []
    for i, f in enumerate(stl_files):
        before = {tag for _, tag in gmsh.model.getEntities(2)}
        gmsh.merge(str(f))
        gmsh.model.mesh.classifySurfaces(np.radians(angle_deg), True, True, np.pi)
        gmsh.model.mesh.createGeometry()
        new = [tag for _, tag in gmsh.model.getEntities(2) if tag not in before]
        loop = gmsh.model.geo.addSurfaceLoop(new)
        vols.append(gmsh.model.geo.addVolume([loop]))
    gmsh.model.geo.synchronize()
    for i, v in enumerate(vols):
        gmsh.model.addPhysicalGroup(3, [v], i + 1)
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.25 * h)
    gmsh.model.mesh.generate(3)
    gmsh.model.mesh.optimize("Netgen")
    gmsh.write(str(out_file))
    gmsh.finalize()
    return Path(out_file)
