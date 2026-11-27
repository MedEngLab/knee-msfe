"""Edit OpenSim model files (.osim) without the OpenSim API.

Used by the coupling loop to move the compartment contact points of the MS model. Which
frames carry the medial and lateral contact points is model specific: for the Lerner et
al. (2015) model, identify them in the .osim file and enter them in the config
([coupling.ms_contact_frames]) before running the loop.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def _find_named(root, tag: str, name: str):
    hits = [el for el in root.iter(tag) if el.get("name") == name]
    if not hits:
        raise KeyError(f"no <{tag} name='{name}'> in model")
    if len(hits) > 1:
        raise KeyError(f"multiple <{tag} name='{name}'> elements in model")
    return hits[0]


def get_offset_translation(osim_path: str | Path, frame_name: str) -> list[float]:
    """Translation (m) of a PhysicalOffsetFrame (OpenSim 4 format)."""
    root = ET.parse(osim_path).getroot()
    el = _find_named(root, "PhysicalOffsetFrame", frame_name).find("translation")
    return [float(v) for v in el.text.split()]


def set_offset_translation(osim_in: str | Path, osim_out: str | Path, frame_name: str,
                           axis: int, value_m: float) -> Path:
    """Set one component (axis 0/1/2) of a PhysicalOffsetFrame translation and save a copy."""
    tree = ET.parse(osim_in)
    el = _find_named(tree.getroot(), "PhysicalOffsetFrame", frame_name).find("translation")
    if el is None:
        raise KeyError(f"frame '{frame_name}' has no <translation>")
    vals = [float(v) for v in el.text.split()]
    vals[axis] = float(value_m)
    el.text = " " + " ".join(f"{v:.10g}" for v in vals)
    tree.write(osim_out, encoding="UTF-8", xml_declaration=True)
    return Path(osim_out)


def _elements(root, tag: str, name: str):
    if name == "*":
        return list(root.iter(tag))
    return [_find_named(root, tag, name)]


def get_vector(osim_path: str | Path, tag: str, name: str, prop: str) -> list[float]:
    """Read a numeric property, e.g. ("Marker", "RASI", "location") or
    ("Millard2012EquilibriumMuscle", "vasmed_r", "max_isometric_force")."""
    el = _find_named(ET.parse(osim_path).getroot(), tag, name).find(prop)
    return [float(v) for v in el.text.split()]


def perturb(osim_in: str | Path, osim_out: str | Path, edits: list[dict]) -> Path:
    """Apply property edits and write a new model file.

    Each edit: {"tag", "name" (or "*" for all elements of that tag), "property",
    "mode": "add" | "scale" | "set", "value": float, "axis": int (optional, vector component)}.
    Used for uncertainty propagation: marker placement ("Marker"/"location", add, metres),
    muscle parameters (muscle class/"max_isometric_force", scale), contact-point frames
    ("PhysicalOffsetFrame"/"translation", add).
    """
    tree = ET.parse(osim_in)
    root = tree.getroot()
    for e in edits:
        for el in _elements(root, e["tag"], e["name"]):
            p = el.find(e["property"])
            if p is None:
                raise KeyError(f"<{e['tag']} name='{el.get('name')}'> has no <{e['property']}>")
            vals = [float(v) for v in p.text.split()]
            idx = [e["axis"]] if "axis" in e else range(len(vals))
            for i in idx:
                if e["mode"] == "add":
                    vals[i] += e["value"]
                elif e["mode"] == "scale":
                    vals[i] *= e["value"]
                elif e["mode"] == "set":
                    vals[i] = e["value"]
                else:
                    raise ValueError(f"unknown mode {e['mode']}")
            p.text = " " + " ".join(f"{v:.10g}" for v in vals)
    tree.write(osim_out, encoding="UTF-8", xml_declaration=True)
    return Path(osim_out)
