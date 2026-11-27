import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from _paths import ROOT
from kneemsfe.msk import personalize as P

MODEL = Path(ROOT) / "models" / "MedLat_Knee_Model_Lerner_et_al" / "MedLat_Knee_Lerner_GC.osim"


def frame(root, joint, which="parent"):
    j = next(e for e in root.iter() if e.get("name") == joint and e.find("socket_parent_frame") is not None)
    return P._frame(j, which)


try:
    import opensim  # noqa: F401
    HAVE_OSIM = True
except ImportError:
    HAVE_OSIM = False


@unittest.skipUnless(MODEL.exists() and HAVE_OSIM, "needs the GC model and OpenSim (personalize works on 4.x XML)")
class TestPersonalize(unittest.TestCase):
    def run_side(self, side, sign):
        import opensim as osim
        with tempfile.TemporaryDirectory() as d:
            m4 = Path(d) / "m4.osim"
            osim.Model(str(MODEL)).printToXML(str(m4))          # 3.0 -> 4.x format, as written by ScaleTool
            out = Path(d) / "p.osim"
            P.personalize(m4, out, side=side, femoral_varus_deg=2.0, tibial_varus_deg=-1.0,
                          medial_contact_mm=22.0, lateral_contact_mm=18.0)
            r = ET.parse(out).getroot()
            import math
            self.assertAlmostEqual(P._vec(frame(r, f"femur_weld_{side}"), "orientation")[0], sign * math.radians(2.0), 6)
            self.assertAlmostEqual(P._vec(frame(r, f"tibial_plat_weld_{side}"), "orientation")[0], -sign * math.radians(1.0), 6)
            self.assertAlmostEqual(P._vec(frame(r, f"med_cond_joint_{side}"), "translation")[2], -sign * 0.022, 6)
            self.assertAlmostEqual(P._vec(frame(r, f"lat_cond_joint_{side}"), "translation")[2], sign * 0.018, 6)
            self.assertAlmostEqual(P._vec(frame(r, f"med_cond_weld_{side}"), "translation")[2], sign * 0.022, 6)
            other = "l" if side == "r" else "r"
            self.assertEqual(P._vec(frame(r, f"femur_weld_{other}"), "orientation"), [0.0, 0.0, 0.0])
            c = P.check(out, side)
            self.assertAlmostEqual(c["medial_contact_mm"], 22.0, 3)
            self.assertAlmostEqual(c["lateral_contact_mm"], 18.0, 3)
            self.assertAlmostEqual(c["hka_varus_deg"], 1.0, 0)

    def test_right(self):
        self.run_side("r", 1.0)

    def test_left(self):
        self.run_side("l", -1.0)


if __name__ == "__main__":
    unittest.main()
