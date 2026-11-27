"""Seat (stool) load handling for CAMS-Knee Sit Down and Stand Up trials."""
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from _paths import ROOT  # noqa: F401
from kneemsfe.cams.io import read_cams_csv
from kneemsfe.grf import split_load, tare_plate
from kneemsfe.osimio.convert import convert_trial
from kneemsfe.osimio.setups import external_loads
from kneemsfe.osimio.tables import read_storage
from synthetic import SIT_STAND, make_sit_stand_csv

FEET = {"left": "LHEE", "right": "RHEE"}


class SitStand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.trial = read_cams_csv(make_sit_stand_csv(d / "sts.csv"))
        cls.trial0 = read_cams_csv(make_sit_stand_csv(d / "sts0.csv", stool_weight_N=0.0))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _convert(self, trial, stem, seat):
        return convert_trial(trial, Path(self.tmp.name) / "osim", stem=stem, pelvis_marker="SACR",
                             foot_markers=FEET, progression=-1, grf_fc=None, grf_decimate=1, seat=seat)

    def test_fixed_plate_with_tare(self):
        meta = self._convert(self.trial, "sts", {"plate": 1, "height_mm": 450.0, "tare": "min"})
        self.assertAlmostEqual(meta["seat"]["tare_offset_N"][2], 50.0, delta=1e-6)
        ev = meta["events"]["seat"]
        self.assertAlmostEqual(ev["seat_off"][0], SIT_STAND["seat_off"], delta=0.02)
        self.assertAlmostEqual(ev["seat_on"][0], SIT_STAND["seat_on"], delta=0.02)
        self.assertEqual(meta["load_bodies"], {"seat_pelvis": "pelvis"})
        g = read_storage(Path(meta["grf_mot"]))
        # OpenSim Y is vertical; total vertical load equals body weight, except that a body
        # carrying less than the contact threshold (20 N) near seat-off/seat-on is set to zero
        tot = g["ground_force_l_vy"] + g["ground_force_r_vy"] + g["ground_force_seat_pelvis_vy"]
        np.testing.assert_allclose(tot, SIT_STAND["weight_N"], atol=20.0)
        self.assertGreater(np.mean(np.isclose(tot, SIT_STAND["weight_N"], atol=1e-6)), 0.99)
        seated = g["ground_force_seat_pelvis_vy"] > 100
        np.testing.assert_allclose(g.loc[seated, "ground_force_seat_pelvis_py"], 0.45, atol=1e-9)

    def test_untared_stool_is_flagged(self):
        meta = self._convert(self.trial, "sts_raw", {"plate": 1})
        self.assertIn("warning", meta["seat"])

    def test_automatic_detection(self):
        meta = self._convert(self.trial0, "sts_auto", {"plate": None, "marker": "SACR"})
        self.assertEqual(meta["seat"]["plates_assigned"], [SIT_STAND["seat_plate"]])
        feet = {(c["plate"], c["foot"]) for c in meta["contacts"] if c["foot"] != "seat"}
        self.assertEqual(feet, {(2, "left"), (3, "right")})

    def test_split_and_external_loads(self):
        meta = self._convert(self.trial0, "sts_split",
                             {"plate": 1, "bodies": {"pelvis": 0.5, "femur_l": 0.25, "femur_r": 0.25}})
        g = read_storage(Path(meta["grf_mot"]))
        s = sum(g[f"ground_force_seat_{b}_vy"] for b in ("pelvis", "femur_l", "femur_r"))
        self.assertAlmostEqual(s.max(), 0.75 * SIT_STAND["weight_N"], delta=1e-6)
        xml = external_loads(Path(self.tmp.name) / "el.xml", datafile=meta["grf_mot"],
                             feet_bodies={"left": "calcn_l", "right": "calcn_r"}, extra_bodies=meta["load_bodies"])
        efs = {e.get("name"): e for e in ET.parse(xml).getroot().iter("ExternalForce")}
        self.assertEqual(efs["seat_femur_l_grf"].find("applied_to_body").text, "femur_l")
        self.assertEqual(efs["seat_femur_l_grf"].find("force_identifier").text, "ground_force_seat_femur_l_v")
        self.assertEqual(efs["left_grf"].find("force_identifier").text, "ground_force_l_v")
        with self.assertRaises(ValueError):
            split_load({"F": np.zeros((2, 3)), "P": np.zeros((2, 3)), "T": np.zeros((2, 3))}, {"pelvis": 0.9})

    def test_tare_plate_recovers_cop(self):
        n = 1000
        fz = np.r_[np.zeros(500), np.full(500, 400.0)] + 50.0
        F = np.column_stack([np.zeros(n), np.zeros(n), fz])
        # stool weight acts at (0, 0); subject load at (20, -30) mm
        M = np.zeros((n, 3))
        M[500:, 0] = -30.0 * 400.0
        M[500:, 1] = -20.0 * 400.0
        with np.errstate(divide="ignore", invalid="ignore"):
            cop = np.column_stack([-M[:, 1] / fz, M[:, 0] / fz, np.zeros(n)])
        p, off = tare_plate({"F": F, "COP": cop, "Tz": np.zeros(n)}, fs=1000.0, window_s=0.2)
        self.assertAlmostEqual(off["F_N"][2], 50.0)
        np.testing.assert_allclose(p["COP"][600:, :2], np.tile([20.0, -30.0], (400, 1)), atol=1e-9)


if __name__ == "__main__":
    unittest.main()
