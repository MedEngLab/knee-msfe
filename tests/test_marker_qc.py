import tempfile
import unittest
from pathlib import Path

import numpy as np

from _paths import ROOT  # noqa: F401
from kneemsfe.gc import marker_qc


class TestMarkerQC(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        base = {"A": [0, 0, 0], "B": [100, 0, 0], "C": [0, 150, 0], "D": [80, 90, 40]}
        self.static = {k: np.tile(v, (50, 1)).astype(float) + rng.normal(0, 1, (50, 3)) for k, v in base.items()}
        n = 200
        shift = np.c_[np.linspace(0, 500, n), np.zeros(n), np.zeros(n)]      # rigid translation
        self.trial = {k: np.tile(v, (n, 1)).astype(float) + shift + rng.normal(0, 5, (n, 3)) for k, v in base.items()}
        self.groups = {"seg": ["A", "B", "C", "D"]}

    def test_rigid_motion_passes(self):
        _, s = marker_qc.apply(self.static, self.trial, self.groups)
        self.assertEqual(s, {})

    def test_swapped_marker_frames_rejected(self):
        tr = {k: v.copy() for k, v in self.trial.items()}
        tr["D"][150:] += [0, 0, 800]                                          # 25 % of frames mislabeled
        cleaned, s = marker_qc.apply(self.static, tr, self.groups)
        self.assertEqual(list(s), ["D"])
        self.assertEqual(s["D"]["removed"], "whole trial")
        self.assertTrue(np.isnan(cleaned["D"]).all())
        self.assertFalse(np.isnan(cleaned["A"]).any())
        tr["D"][150:] -= [0, 0, 800]
        tr["D"][190:] += [0, 0, 800]                                          # 5 % of frames
        cleaned, s = marker_qc.apply(self.static, tr, self.groups)
        self.assertEqual(s["D"]["removed"], "frames")
        self.assertEqual(int(np.isnan(cleaned["D"][:, 0]).sum()), 10)

    def test_groups_from_model(self):
        xml = ('<Marker name="R.Heel"><body> calcn_r </body></Marker><Marker name="R.Toe"><body> toes_r </body></Marker>'
               '<Marker name="R.Mid"><body> calcn_r </body></Marker><Marker name="Neck"><body> torso </body></Marker>'
               '<Marker name="X"><socket_parent_frame>/bodyset/torso</socket_parent_frame></Marker>'
               '<Marker name="Y"><body> torso </body></Marker>')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.osim"
            p.write_text(xml)
            g = marker_qc.marker_groups(p)
        self.assertEqual(g, {"calcn_r": ["R.Heel", "R.Toe", "R.Mid"], "torso": ["Neck", "X", "Y"]})

    def test_swap_corrected(self):
        tr = {k: v.copy() for k, v in self.trial.items()}
        tr["A"], tr["D"] = self.trial["D"].copy(), self.trial["A"].copy()   # labels swapped in all frames
        cleaned, s = marker_qc.apply(self.static, tr, self.groups)
        self.assertEqual(list(s), ["A<->D"])
        self.assertEqual(s["A<->D"]["removed"], "swap corrected")
        self.assertGreater(s["A<->D"]["fraction"], 0.95)       # 5 mm noise, two partners: a few frames stay
        ok = np.all(np.isclose(cleaned["A"], self.trial["A"]), axis=1)
        self.assertGreater(ok.mean(), 0.95)


if __name__ == "__main__":
    unittest.main()
