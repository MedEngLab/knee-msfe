import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from _paths import ROOT  # noqa: F401
from kneemsfe.cams.implant import plateau_center_of_pressure, split_medial_lateral
from kneemsfe.cams.io import classify_columns, read_cams_csv, summarize
from kneemsfe.grf import assign_contacts, combine_foot_grf, gait_events
from kneemsfe.osimio.convert import convert_trial, progression_sign, stillest_window
from kneemsfe.osimio.tables import read_storage, read_trc
from synthetic import MARKERS, TRUE_COP_MM, make_csv


class SyntheticTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.csv = make_csv(Path(cls.tmp.name) / "K8L_synthetic.csv")
        cls.trial = read_cams_csv(cls.csv)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_classification(self):
        cm = self.trial.columns
        self.assertEqual(sorted(cm.markers), sorted(MARKERS))
        self.assertEqual(sorted(cm.plates), [1, 2, 3, 4, 5, 6])
        self.assertEqual(sorted(cm.implant), sorted(["Fx", "Fy", "Fz", "Fres", "Mx", "My", "Mz", "Mres"]))
        self.assertEqual(sorted(cm.poses), ["fem", "tib"])
        self.assertEqual(cm.emg, ["EMG_1", "EMG_2"])
        self.assertEqual(cm.unclassified, [])

    def test_rates_and_summary(self):
        s = summarize(self.trial)
        self.assertEqual(s["analog_rate_Hz"], 2000.0)
        self.assertEqual(s["marker_rate_Hz"], 100.0)
        self.assertEqual(s["implant_rate_Hz"], 100.0)
        self.assertEqual(s["plates_loaded"], [2, 3])
        self.assertEqual(s["pose_tib_samples"], 50)
        json.dumps(s, default=str)

    def test_implant_cop(self):
        il = self.trial.implant_loads()
        x, y = plateau_center_of_pressure(il[["Fx", "Fy", "Fz"]].to_numpy(), il[["Mx", "My", "Mz"]].to_numpy())
        ok = np.isfinite(x)
        self.assertGreater(ok.sum(), 10)
        np.testing.assert_allclose(x[ok], TRUE_COP_MM[0], atol=1e-6)
        np.testing.assert_allclose(y[ok], TRUE_COP_MM[1], atol=1e-6)

    def test_progression(self):
        tm, mk = self.trial.markers()
        self.assertEqual(progression_sign(tm, mk["SACR"]), -1)

    def test_plate_assignment_and_events(self):
        tm, mk = self.trial.markers()
        plates = {k: self.trial.plate(k) for k in self.trial.used_plates()}
        contacts = assign_contacts(plates, self.trial.time, {"left": mk["LHEE"], "right": mk["RHEE"]}, tm)
        self.assertEqual({(c.plate, c.foot) for c in contacts}, {(2, "left"), (3, "right")})
        feet = combine_foot_grf(plates, contacts, len(self.trial.time), 2000.0, fc=None)
        on = feet["left"]["F"][:, 2] > 100
        np.testing.assert_allclose(feet["left"]["P"][on, 0], plates[2]["COP"][on, 0], atol=1e-6)
        np.testing.assert_allclose(feet["left"]["P"][on, 1], plates[2]["COP"][on, 1], atol=1e-6)
        ev = gait_events(feet["left"]["F"][:, 2], self.trial.time)
        self.assertAlmostEqual(ev["heel_strike"][0], 0.3, delta=0.01)
        self.assertAlmostEqual(ev["toe_off"][0], 0.9, delta=0.01)

    def test_convert_trial_writes_opensim_inputs(self):
        out = Path(self.tmp.name) / "osim"
        meta = convert_trial(self.trial, out, stem="gait", pelvis_marker="SACR",
                             foot_markers={"left": "LHEE", "right": "RHEE"})
        self.assertEqual(meta["progression_sign"], -1)
        t, mk, units = read_trc(out / "gait.trc")
        self.assertEqual(units, "mm")
        self.assertEqual(len(t), 200)
        # LASI is on the subject's left: OpenSim +Z is the subject's right
        self.assertLess(np.nanmean(mk["LASI"][:, 2]), 0)
        self.assertGreater(np.nanmean(mk["RASI"][:, 2]), 0)
        # walking forward = +X in OpenSim
        self.assertGreater(mk["SACR"][-1, 0] - mk["SACR"][0, 0], 1000)
        # the 50 ms gap (<= 10 frames) is filled
        self.assertTrue(np.all(np.isfinite(mk["LKNE"])))
        grf = read_storage(out / "gait_grf.mot")
        self.assertIn("ground_force_l_vy", grf.columns)
        self.assertAlmostEqual(grf["ground_force_l_vy"].max(), 750.0, delta=5.0)
        self.assertAlmostEqual(meta["events"]["left"]["heel_strike"][0], 0.3, delta=0.01)

    def test_stillest_window(self):
        t = np.linspace(0, 2, 201)
        moving = np.column_stack([np.where(t < 1, 0, 200 * (t - 1)), np.zeros_like(t), np.zeros_like(t)])
        t0, t1, _ = stillest_window(t, {"m": moving}, 0.5)
        self.assertLess(t1, 1.0)


class TestHeaderVariants(unittest.TestCase):
    def test_semicolon_units_row_and_preamble(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            p.write_text("Subject;K8L\nHeel-strike;0.31\n"
                         "Time;frame_a;frame_v;A_X;A_Y;A_Z;Fx;Fy;Fz\n"
                         "s;-;-;mm;mm;mm;N;N;N\n"
                         "0;0;0;1;2;3;;;\n0.0005;1;;;;;1;2;-3\n")
            tr = read_cams_csv(p)
            self.assertEqual(list(tr.columns.markers), ["A"])
            self.assertEqual(len(tr.preamble), 2)
            self.assertEqual(len(tr.data), 2)

    def test_marker_named_like_toe_is_marker(self):
        cm = classify_columns(["Time", "LTOE_X", "LTOE_Y", "LTOE_Z", "HS_left"])
        self.assertIn("LTOE", cm.markers)
        self.assertEqual(cm.events, ["HS_left"])


class TestSplit(unittest.TestCase):
    def test_lever_split(self):
        fm, fl = split_medial_lateral(-1000.0, -10.0, -20.0, 20.0)
        self.assertAlmostEqual(fm, -750.0)
        self.assertAlmostEqual(fl, -250.0)
        with self.assertRaises(ValueError):
            split_medial_lateral(1.0, 0.0, 10.0, -10.0)


if __name__ == "__main__":
    unittest.main()
