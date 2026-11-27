import unittest

import numpy as np

from kneemsfe.msk import lever_arm as la


def synthetic(lag_s=0.5, offset_n=100.0, lever_m=0.04, rest=True):
    fs = 120.0
    t = np.arange(0, 20, 1 / fs)
    effort = np.clip(np.sin(2 * np.pi * t / 5.0), 0, None) ** 2          # extension efforts, then rest
    if not rest:
        effort = 0.3 + 0.7 * effort
    torque = 80.0 * effort
    vl = 0.05 + 0.3 * effort
    force = torque / lever_m + offset_n                                     # axial force = moment / lever + offset
    # implant file clock is shifted by lag_s: sample k of the implant file is the event at t_k + lag_s
    t_imp = t - lag_s
    return {"t": t, "knee_deg": np.full_like(t, 90.0), "torque": torque, "vl": vl,
            "t_imp": t_imp, "axial_imp": force, "vl_imp": vl}


class TestLeverArm(unittest.TestCase):
    def test_recovers_lag_offset_lever(self):
        summ, bins = la.analyze_trial(synthetic())
        self.assertTrue(summ["accepted"], summ["reasons"])
        self.assertAlmostEqual(summ["lag_s"], 0.5, delta=1 / 120 + 1e-9)
        self.assertAlmostEqual(summ["rest_offset_N"], 100.0, delta=1.0)
        self.assertAlmostEqual(float(bins.implied_lever_arm_offset_corrected_mm.iloc[0]), 40.0, delta=0.5)
        self.assertLess(float(bins.implied_lever_arm_mm.iloc[0]), 40.0)       # uncorrected: offset lowers it

    def test_no_rest_period_is_rejected(self):
        summ, _ = la.analyze_trial(synthetic(rest=False))
        self.assertFalse(summ["accepted"])
        self.assertIn("rest offset not measurable", summ["reasons"])


if __name__ == "__main__":
    unittest.main()
