import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kneemsfe.gc import chair, grf, implant, io, lab  # noqa: E402
from kneemsfe.gc.subjects import INLB_TO_NMM, LB_TO_N, SUBJECTS  # noqa: E402


class TestImplant(unittest.TestCase):
    def test_eknee_sum_and_split(self):
        df = pd.DataFrame({"Time(sec)": [0.0], "PM": [100.0], "AM": [50.0], "AL": [30.0], "PL": [20.0]})
        out = implant.implant_loads(df, SUBJECTS["JW"])
        self.assertAlmostEqual(out.total_N[0], 200 * LB_TO_N, places=6)
        self.assertAlmostEqual(out.medial_N[0] + out.lateral_N[0], out.total_N[0], places=6)
        exp_med = (0.9871 * 50 + 0.9683 * 100 + 0.0387 * 30 + 0.0211 * 20) * LB_TO_N
        self.assertAlmostEqual(out.medial_N[0], exp_med, places=6)

    def test_etibia_regression(self):
        df = pd.DataFrame({"Time(sec)": [0.0], "Fx": [10.0], "Fy": [0.0], "Fz": [300.0],
                           "Tx": [0.0], "Ty": [50.0], "Tz": [0.0]})
        out = implant.implant_loads(df, SUBJECTS["SC"])
        Fx, Fz, Ty = 10 * LB_TO_N, 300 * LB_TO_N, 50 * INLB_TO_NMM
        self.assertAlmostEqual(out.medial_N[0], 0.942 * Fx + 0.497 * Fz + 0.0184 * Ty, places=6)
        self.assertAlmostEqual(out.medial_N[0] + out.lateral_N[0], Fz, places=6)


class TestLab(unittest.TestCase):
    def test_walking_minus_x(self):
        R = lab.lab_to_opensim(180.0)
        np.testing.assert_allclose(R @ [-1, 0, 0], [1, 0, 0], atol=1e-12)   # forward
        np.testing.assert_allclose(R @ [0, 0, 1], [0, 1, 0], atol=1e-12)    # up
        np.testing.assert_allclose(R @ [0, 1, 0], [0, 0, 1], atol=1e-12)    # +Y_lab is the right side
        self.assertAlmostEqual(np.linalg.det(R), 1.0)

    def test_heading_from_pelvis(self):
        n = 5
        mk = {"R.Asis": np.tile([-50, 120, 900], (n, 1)), "L.Asis": np.tile([-50, -120, 900], (n, 1)),
              "R.Psis": np.tile([100, 50, 950], (n, 1)), "L.Psis": np.tile([100, -50, 950], (n, 1))}
        self.assertAlmostEqual(abs(lab.facing_angle(mk)), 180.0)
        R = lab.lab_to_opensim(lab.facing_angle(mk))
        self.assertGreater(lab.check_right_side(mk, R), 0)


class TestGRF(unittest.TestCase):
    def test_assign_and_combine(self):
        fs, n = 1200.0, 1200
        t = np.arange(n) / fs
        fz = np.where((t > 0.2) & (t < 0.8), 700.0, 0.0)
        plates = {1: {"F": np.column_stack([np.zeros(n), np.zeros(n), fz]),
                      "COP": np.tile([100.0, 200.0, 0.0], (n, 1)), "Tz": np.zeros(n)}}
        tm = np.arange(0, 1, 1 / 120)
        mk = {"R.Heel": np.tile([40.0, 200.0, 30.0], (len(tm), 1)), "R.Toe": np.tile([160.0, 200.0, 30.0], (len(tm), 1)),
              "L.Heel": np.tile([40.0, 0.0, 30.0], (len(tm), 1)), "L.Toe": np.tile([160.0, 0.0, 30.0], (len(tm), 1))}
        c = grf.assign_contacts(t, plates, tm, mk)
        self.assertEqual([(x.plate, x.foot) for x in c], [(1, "right")])
        feet = grf.combine(t, plates, c, fc=None)
        on = feet["right"]["F"][:, 2] > 0
        np.testing.assert_allclose(feet["right"]["P"][on, :2], np.tile([100.0, 200.0], (on.sum(), 1)))


class TestChair(unittest.TestCase):
    def test_seat_load_static(self):
        m, n = 70.0, 600
        tm = np.arange(n) / 120.0
        tg = np.arange(n * 10) / 1200.0
        seated = tg < 2.5
        fz = np.where(seated, 0.3, 1.0) * m * chair.G
        plates = {1: {"F": np.column_stack([np.zeros_like(tg), np.zeros_like(tg), fz]),
                      "COP": np.zeros((len(tg), 3)), "Tz": np.zeros_like(tg)}}
        mk = {k: np.tile([0.0, 0.0, 900.0], (n, 1)) for k in chair.PELVIS}
        f = chair.seat_load(tm, mk, tg, plates, m)
        self.assertAlmostEqual(np.median(f[tm < 2.0]), 0.7 * m * chair.G, delta=5)
        ev = chair.seat_events(tm, f, m)
        self.assertAlmostEqual(ev["seat_off"][0], 2.5, delta=0.1)


class TestIO(unittest.TestCase):
    def test_cr_line_endings_and_trailing_commas(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x_knee_forces.csv"
            p.write_bytes(b"Time(sec),PM,AM\r0.0,1.0,2.0,\r0.1,3.0,4.0,\r")
            df = io.read_csv(p)
            self.assertEqual(list(df.columns), ["Time(sec)", "PM", "AM"])
            self.assertEqual(df.shape, (2, 3))
            self.assertEqual(df.PM.tolist(), [1.0, 3.0])


if __name__ == "__main__":
    unittest.main()


class TestConvertTrial(unittest.TestCase):
    """Small trial in the competition file formats: walking toward -X, right foot on plate 1."""

    def test_end_to_end(self):
        import json
        import tempfile
        from kneemsfe.gc.convert import convert_trial
        from kneemsfe.osimio.tables import read_storage, read_trc
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "Overground Gait Trials"
            (root / "Video Motion Data").mkdir(parents=True)
            (root / "eKnee Data").mkdir()
            tm = np.arange(0, 1.0, 1 / 120)
            x0 = 500 - 1200 * tm
            base = {"R.Asis": (-60, 120, 950), "L.Asis": (-60, -120, 950), "R.Psis": (90, 50, 1000),
                    "L.Psis": (90, -50, 1000), "R.Heel": (40, 100, 30), "R.Toe": (-160, 100, 30),
                    "L.Heel": (40, -100, 30), "L.Toe": (-160, -100, 30)}
            names = list(base)
            lines = ["PathFileType\t3\t(X/Y/Z)\tx.trc", "DataRate\tCameraRate\tNumFrames\tNumMarkers\tUnits",
                     f"120\t120\t{len(tm)}\t{len(names)}\tmm", "Frame#\tTime\t" + "\t\t\t".join(names),
                     "\t\t" + "\t".join(f"X{i+1}\tY{i+1}\tZ{i+1}" for i in range(len(names))), ""]
            for i, t in enumerate(tm):
                vals = []
                for n in names:
                    bx, by, bz = base[n]
                    xx = bx + (x0[i] if n not in ("R.Heel", "R.Toe") else 0.0)  # right foot planted at plate
                    vals += [xx, by, bz]
                lines.append("\t".join([str(i + 1), f"{t:.6f}"] + [f"{v:.3f}" for v in vals]))
            (root / "Video Motion Data" / "s_ngait1_new.trc").write_text("\n".join(lines))
            tg = np.arange(0, 1.0, 1 / 1200)
            fz = np.where((tg > 0.2) & (tg < 0.8), 650.0, 0.0)
            g = pd.DataFrame({"time(sec)": tg, "Fx1": 0.0, "Fy1": 0.0, "Fz1": fz, "COPx1": -60.0, "COPy1": 100.0,
                              "COPz1": 0.0, "Tz1": 0.0})
            (root / "Video Motion Data" / "s_ngait1_grf.csv").write_text(
                "\n".join(",".join(map(str, r)) + "," for r in [g.columns] + g.values.tolist()))
            k = pd.DataFrame({"Time(sec)": tm, "PM": 100.0, "AM": 50.0, "AL": 30.0, "PL": 20.0, "GON": 0.0})
            (root / "eKnee Data" / "s_ngait1_knee_forces.csv").write_text(
                "\r".join(",".join(map(str, r)) + "," for r in [k.columns] + k.values.tolist()))
            out = Path(d) / "out"
            m = convert_trial(d, "s_ngait1", SUBJECTS["JW"], out, grf_fc=None)
            self.assertAlmostEqual(abs(m["heading_deg"]), 180.0, delta=1)
            self.assertGreater(m["checks"]["right_asis_minus_left_asis_z_mm"], 0)
            self.assertEqual([c["foot"] for c in m["contacts"]], ["right"])
            t, mk, _ = read_trc(out / "s_ngait1.trc")
            self.assertGreater(mk["R.Asis"][-1, 0] - mk["R.Asis"][0, 0], 1000)  # forward = +X_os
            grf_df = read_storage(out / "s_ngait1_grf.mot")
            self.assertAlmostEqual(grf_df["ground_force_r_vy"].max(), 650.0, delta=1)
            il = read_storage(out / "s_ngait1_implant.sto")
            self.assertAlmostEqual(il["total_N"].iloc[0], 200 * LB_TO_N, places=3)
            self.assertTrue(json.loads((out / "s_ngait1_meta.json").read_text())["implanted_stance_covered"])


class TestZeroMarkers(unittest.TestCase):
    def test_zero_triplets_become_nan(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x_new.trc"
            p.write_text("PathFileType\t3\t(X/Y/Z)\tx\nh\n120\t120\t2\t2\tmm\nFrame#\tTime\tA\t\t\tB\n\t\tX1\tY1\tZ1\tX2\tY2\tZ2\n\n"
                         "1\t0.0\t1\t2\t3\t0\t0\t0\n2\t0.0083\t1\t2\t3\t4\t5\t6\n")
            t, mk, _ = io.read_trc(p)
            self.assertTrue(np.isnan(mk["B"][0]).all())
            self.assertEqual(mk["B"][1].tolist(), [4, 5, 6])


class TestTrcForOpenSim(unittest.TestCase):
    def test_integer_frame_numbers(self):
        import tempfile
        from kneemsfe.gc.convert import write_trc
        with tempfile.TemporaryDirectory() as d:
            p = write_trc(Path(d) / "x.trc", np.array([0.0, 1 / 120]), {"A": np.ones((2, 3))}, 120.0)
            rows = [r for r in p.read_text().splitlines()[6:] if r.strip()]
            self.assertEqual([r.split("\t")[0] for r in rows], ["1", "2"])
