import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from _paths import ROOT  # noqa: F401
from kneemsfe.coupling.export import cases_from_cams, stance_keypoints
from kneemsfe.coupling.loop import ContactPoints, run_coupling
from kneemsfe.coupling.osim_xml import get_offset_translation, set_offset_translation
from kneemsfe.coupling.schema import (Compartment, CompartmentResult, FEResult, KneeLoadCase, jwi_to_tib,
                                      load_fe_results, load_load_cases, opensim_to_tib, save_fe_results,
                                      save_load_cases)
from kneemsfe.fe import hertz
from kneemsfe.fe.febio_import import read_feb
from kneemsfe.msk.emg import CAMS_EMG_DELAY_S, envelopes_for_trials
from kneemsfe.osimio.setups import external_loads, ik_setup
from kneemsfe.osimio.tables import read_storage, read_trc, write_storage, write_trc
from kneemsfe.validation import agreement


class TestFrames(unittest.TestCase):
    def test_jwi_to_tib_axes(self):
        # JWI: x lateral, y anterior, z superior -> TIB: x anterior, y proximal, z lateral
        F, _ = jwi_to_tib(np.array([1.0, 2.0, 3.0]), np.zeros(3))
        np.testing.assert_allclose(F, [2.0, 3.0, 1.0])

    def test_opensim_left_mirror(self):
        F, M = opensim_to_tib(np.array([1.0, -500.0, 20.0]), np.array([1.0, 2.0, 3.0]), "left")
        np.testing.assert_allclose(F, [1.0, -500.0, -20.0])
        np.testing.assert_allclose(M, [-1.0, -2.0, 3.0])


class TestSchema(unittest.TestCase):
    def test_round_trip(self):
        c = KneeLoadCase("id1", "K8L", "left", "gait", "cams-measured", 0.5, [1, -1000, 2], [0, 1, 0],
                         compartments={"medial": Compartment([0, -600, 0], [0, 0, -20])})
        r = FEResult("id1", {"medial": CompartmentResult([0, 0, -18], 600.0, 3.2, 150.0)})
        with tempfile.TemporaryDirectory() as d:
            cases, _ = load_load_cases(save_load_cases(Path(d) / "c.json", [c]))
            res, _ = load_fe_results(save_fe_results(Path(d) / "r.json", [r]))
        self.assertEqual(cases[0], c)
        self.assertEqual(res[0], r)


class TestCoupling(unittest.TestCase):
    def test_converges_to_fixed_point(self):
        W, zc = 2000.0, -5.0

        def ms_step(p: ContactPoints):
            fl = W * (zc - p.medial_z_mm) / (p.lateral_z_mm - p.medial_z_mm)
            fm = W - fl
            return [KneeLoadCase("c", "S", "right", "gait", "stub", 0.0, [0, -W, 0], [0, 0, 0], compartments={
                "medial": Compartment([0, -fm, 0], [0, 0, p.medial_z_mm]),
                "lateral": Compartment([0, -fl, 0], [0, 0, p.lateral_z_mm])})]

        def fe_step(cases):
            c = cases[0]
            fm = -c.compartments["medial"].force_N[1]
            fl = -c.compartments["lateral"].force_N[1]
            return [FEResult("c", {"medial": CompartmentResult([0, 0, -22 + 0.001 * fm], fm),
                                   "lateral": CompartmentResult([0, 0, 20 - 0.001 * fl], fl)})]

        h = run_coupling(ContactPoints(-25.0, 25.0), ms_step, fe_step, relaxation=0.5, tol_mm=0.01, max_iter=50)
        self.assertTrue(h.converged)
        p = h.points[-1]
        fe = fe_step(ms_step(p))[0]
        self.assertAlmostEqual(fe.compartments["medial"].cop_mm[2], p.medial_z_mm, delta=0.02)
        self.assertAlmostEqual(fe.compartments["lateral"].cop_mm[2], p.lateral_z_mm, delta=0.02)


class TestExport(unittest.TestCase):
    def test_keypoints_and_cams_cases(self):
        t = np.linspace(0, 1, 101)
        f = 1000 * (np.sin(np.pi * t) + 0.6 * np.sin(3 * np.pi * t))   # double hump
        k = stance_keypoints(t, f, 0.0, 1.0)
        self.assertLess(k["first_peak"], k["midstance"])
        self.assertLess(k["midstance"], k["second_peak"])
        il = pd.DataFrame({"time": t, "Fx": 0 * t, "Fy": 0 * t, "Fz": -f - 100, "Mx": 0.003 * (-f - 100),
                           "My": 0.005 * (-f - 100), "Mz": 0 * t, "Fres": f + 100, "Mres": 0 * t})
        cases = cases_from_cams(il, k, subject="K8L", side="left", trial="gait", x_medial_mm=-20, x_lateral_mm=20)
        c = cases[0]
        self.assertLess(c.force_N[1], 0)                                  # axial force on tibia distal
        tot = c.compartments["medial"].force_N[1] + c.compartments["lateral"].force_N[1]
        self.assertAlmostEqual(tot, c.force_N[1])
        self.assertGreater(abs(c.compartments["medial"].force_N[1]), abs(c.compartments["lateral"].force_N[1]))


class TestTables(unittest.TestCase):
    def test_trc_and_storage_round_trip(self):
        t = np.arange(5) / 100
        mk = {"A": np.arange(15, dtype=float).reshape(5, 3), "B": np.ones((5, 3))}
        mk["B"][2] = np.nan
        df = pd.DataFrame({"time": t, "x": t * 2})
        with tempfile.TemporaryDirectory() as d:
            t2, mk2, units = read_trc(write_trc(Path(d) / "m.trc", t, mk))
            df2 = read_storage(write_storage(Path(d) / "s.sto", df))
            p = ik_setup(Path(d) / "ik.xml", model="m.osim", trc="m.trc", time_range=(0, 1),
                         tasks={"A": 1.0}, out_mot="ik.mot", results_dir=d)
            ext = external_loads(Path(d) / "ext.xml", datafile="g.mot", feet_bodies={"left": "calcn_l"})
            txt = p.read_text() + ext.read_text()
        np.testing.assert_allclose(t2, t)
        np.testing.assert_allclose(mk2["A"], mk["A"])
        self.assertTrue(np.isnan(mk2["B"][2]).all())
        np.testing.assert_allclose(df2["x"], df["x"])
        self.assertIn("<IKMarkerTask name=\"A\">", txt)
        self.assertIn("ground_force_l_v", txt)


class TestOsimXml(unittest.TestCase):
    def test_offset_edit(self):
        xml = ("<OpenSimDocument Version='40000'><Model name='m'><JointSet><objects><CustomJoint name='knee_l'>"
               "<frames><PhysicalOffsetFrame name='med_cond_offset'><translation>0 -0.4 -0.02</translation>"
               "</PhysicalOffsetFrame></frames></CustomJoint></objects></JointSet></Model></OpenSimDocument>")
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "a.osim", Path(d) / "b.osim"
            src.write_text(xml)
            set_offset_translation(src, dst, "med_cond_offset", 2, -0.025)
            self.assertEqual(get_offset_translation(dst, "med_cond_offset"), [0.0, -0.4, -0.025])


class TestFebio(unittest.TestCase):
    def test_spec25_and_spec20(self):
        feb25 = ("<febio_spec version='2.5'><Geometry><Nodes name='o'>"
                 "<node id='10'>0,0,0</node><node id='11'>1,0,0</node><node id='12'>0,1,0</node><node id='13'>0,0,1</node>"
                 "</Nodes><Elements type='tet4' mat='1' name='cart'><elem id='1'>10,11,12,13</elem></Elements>"
                 "<Surface name='top'><tri3 id='1'>10,11,12</tri3></Surface></Geometry></febio_spec>")
        feb20 = ("<febio_spec version='2.0'><Geometry><Nodes><node id='1'>0,0,0</node><node id='2'>1,0,0</node>"
                 "<node id='3'>0,1,0</node><node id='4'>0,0,1</node></Nodes>"
                 "<Elements><tet4 id='1' mat='2'>1,2,3,4</tet4></Elements></Geometry></febio_spec>")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.feb").write_text(feb25)
            (Path(d) / "b.feb").write_text(feb20)
            a, b = read_feb(Path(d) / "a.feb"), read_feb(Path(d) / "b.feb")
        self.assertEqual(a.blocks[0].cells.tolist(), [[0, 1, 2, 3]])
        self.assertEqual(a.surfaces["top"][0][1].tolist(), [[0, 1, 2]])
        self.assertEqual(b.blocks[0].febio_type, "tet4")
        self.assertEqual(b.blocks[0].material, "2")


class TestHertz(unittest.TestCase):
    def test_consistency(self):
        R, E, nu = 10.0, 10.0, 0.3
        P = hertz.load_for_halfwidth(1.0, R, E, nu)
        sol = hertz.line_contact(P, R, E, nu)
        self.assertAlmostEqual(sol["a"], 1.0, places=12)
        # load equilibrium: integral of the elliptical pressure = P
        x = np.linspace(-sol["a"], sol["a"], 200001)
        self.assertAlmostEqual(np.trapezoid(hertz.line_pressure(x, sol["a"], sol["p0"]), x), P, places=4)


class TestEmg(unittest.TestCase):
    def test_delay_and_normalisation(self):
        fs = 2000.0
        t = np.arange(4000) / fs
        rng = np.random.default_rng(0)
        burst = (t > 0.8) & (t < 1.2)
        trials = {"a": pd.DataFrame({"time": t, "ch": rng.normal(size=t.size) * (0.1 + burst)}),
                  "b": pd.DataFrame({"time": t, "ch": rng.normal(size=t.size) * 0.1})}
        env = envelopes_for_trials(trials, fs)
        self.assertAlmostEqual(env["a"]["ch"].max(), 1.0)
        self.assertLess(env["b"]["ch"].max(), 0.5)
        self.assertAlmostEqual(env["a"]["time"].iloc[0], -CAMS_EMG_DELAY_S)


class TestValidation(unittest.TestCase):
    def test_agreement(self):
        m = np.sin(np.linspace(0, np.pi, 101)) * 2000
        r = agreement(m, m + 100, body_weight_N=1000)
        self.assertAlmostEqual(r["rmse_N"], 100)
        self.assertAlmostEqual(r["bias_BW"], 0.1)
        self.assertAlmostEqual(r["pearson_r"], 1.0)


if __name__ == "__main__":
    unittest.main()
