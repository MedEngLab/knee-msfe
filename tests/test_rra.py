import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from _paths import ROOT  # noqa: F401
from kneemsfe.msk import rra
from kneemsfe.osimio.tables import read_storage, write_storage


class TestRRAHelpers(unittest.TestCase):
    def test_mass_change_parsed_from_log(self):
        log = "* Recommended mass adjustments:\n*  Total mass change: -0.478143\n"
        self.assertAlmostEqual(rra.recommended_mass_change(log), -0.478143)
        self.assertIsNone(rra.recommended_mass_change("no recommendation"))

    def test_reference_weights_cover_both_sides(self):
        for c in ("hip_flexion_r", "mtp_angle_l", "pelvis_tilt", "lumbar_rotation"):
            w, _ = rra._ref(c)
            self.assertGreater(w, 0)
        self.assertEqual(rra._ref("pelvis_tilt")[0], 1000)
        with self.assertRaises(KeyError):
            rra._ref("med_cond_adduction_r")

    def test_resample_to_reference_grid(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            t_irr = np.sort(np.r_[0.10, np.random.default_rng(0).uniform(0.10, 0.50, 400), 0.50])
            q = pd.DataFrame({"time": t_irr, "knee_angle_r": 100 * t_irr})
            write_storage(d / "q.sto", pd.concat([q, q.iloc[[5]]]).sort_values("time"), in_degrees=True)
            t_ref = np.arange(0, 0.6, 1 / 120)
            write_storage(d / "ik.mot", pd.DataFrame({"time": t_ref, "knee_angle_r": 0 * t_ref}), in_degrees=True)
            out = read_storage(rra.resample_kinematics(d / "q.sto", d / "ik.mot", d / "r.mot"))
            self.assertGreaterEqual(out.time.min(), 0.10 - 1e-9)
            self.assertLessEqual(out.time.max(), 0.50 + 1e-9)
            np.testing.assert_allclose(np.diff(out.time), 1 / 120, atol=1e-6)
            np.testing.assert_allclose(out.knee_angle_r, 100 * out.time, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
