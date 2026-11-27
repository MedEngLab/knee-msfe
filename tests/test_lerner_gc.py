import base64
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np

from _paths import ROOT  # noqa: F401
from kneemsfe.osimio.scale_check import implied_factors, model_positions
from kneemsfe.osimio.vtp import read_vtp_points
from kneemsfe.osimio.lerner_gc import MarkerDef, mirror

MODEL_ZIP = Path(__file__).resolve().parents[1] / "models" / "Med-LatKneeModel-latest.zip"


def _vtp(points: np.ndarray, compressed: bool) -> str:
    raw = points.astype("<f4").tobytes()
    if compressed:
        c = zlib.compress(raw)
        header = struct.pack("<4I", 1, len(raw), len(raw), len(c))
        payload = base64.b64encode(header).decode() + base64.b64encode(c).decode()
        comp = ' compressor="vtkZLibDataCompressor"'
    else:
        payload = base64.b64encode(struct.pack("<I", len(raw)) + raw).decode()
        comp = ""
    return (f'<?xml version="1.0"?><VTKFile type="PolyData" version="0.1" byte_order="LittleEndian"{comp}>'
            f'<PolyData><Piece NumberOfPoints="{len(points)}"><Points><DataArray type="Float32" '
            f'NumberOfComponents="3" format="binary">{payload}</DataArray></Points></Piece></PolyData></VTKFile>')


class TestVTP(unittest.TestCase):
    def test_binary_and_compressed(self):
        pts = np.arange(30, dtype=float).reshape(10, 3) / 7.0
        with tempfile.TemporaryDirectory() as d:
            for comp in (False, True):
                p = Path(d) / f"x{comp}.vtp"
                p.write_text(_vtp(pts, comp))
                np.testing.assert_allclose(read_vtp_points(p), pts, rtol=1e-6)


class TestMarkers(unittest.TestCase):
    def test_mirror_names_and_sides(self):
        m = mirror([MarkerDef("RankleMedial", "tibia_r", (0.0, -0.4, -0.03), "anatomical", "r"),
                    MarkerDef("R.Heel", "calcn_r", (-0.02, 0.0, -0.006), "anatomical", "r")])
        self.assertEqual([x.name for x in m], ["L.Ankle.Medial", "L.Heel"])
        self.assertEqual([x.body for x in m], ["tibia_l", "calcn_l"])
        self.assertAlmostEqual(m[0].location[2], 0.03)

    def test_implied_factor(self):
        defs = [MarkerDef("A", "pelvis", (0, 0, 0.1), "anatomical", ""), MarkerDef("B", "pelvis", (0, 0, -0.1), "anatomical", "")]
        mp = model_positions(defs, {"pelvis": np.zeros(3)})
        exp = {"A": np.tile([0, 0, 110.0], (5, 1)), "B": np.tile([0, 0, -110.0], (5, 1))}
        f = implied_factors([{"name": "w", "pairs": [["A", "B"]]}], mp, exp)
        self.assertAlmostEqual(f[0]["factor"], 1.1)

    @unittest.skipUnless(MODEL_ZIP.exists(), "Lerner model zip not in models/")
    def test_build_on_distributed_model(self):
        import io
        import xml.etree.ElementTree as ET
        import zipfile
        from kneemsfe.osimio.lerner_gc import build
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(MODEL_ZIP) as outer:
                inner = next(n for n in outer.namelist() if n.endswith(".zip"))
                zipfile.ZipFile(io.BytesIO(outer.read(inner))).extractall(d)
            src = next(Path(d).rglob("MedLat_Knee_Model_Lerner_et_al.osim"))
            out = Path(d) / "gc.osim"
            defs = build(src, src.parent / "Geometry", out)
            r = ET.parse(out).getroot()
            names = [j.get("name") for j in r.iter("CustomJoint")]
            self.assertEqual(len(names), len(set(names)))
            self.assertIn("knee_l", names)
            self.assertEqual(len(list(r.iter("Marker"))), len(defs))
            loc = {m.get("name"): np.array(m.findtext("location").split(), float) for m in r.iter("Marker")}
            self.assertGreater(loc["R.Knee.Lateral"][2], 0)      # +Z is lateral on the right
            self.assertLess(loc["L.Knee.Lateral"][2], 0)


if __name__ == "__main__":
    unittest.main()
