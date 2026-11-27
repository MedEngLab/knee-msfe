import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from _paths import ROOT  # noqa: F401
from kneemsfe import materials, viz
from kneemsfe.calibration import calibrate, laxity_cost, rmse_by_activity
from kneemsfe.coupling.osim_xml import get_vector, perturb
from kneemsfe.denver import envelope, read_table, within_envelope
from kneemsfe.fe.contact_models import (constrained_modulus, elastic_foundation_pressure,
                                        fit_piecewise_linear, PiecewiseLinearOverclosure)
from kneemsfe.fe.febio_import import read_feb_materials
from kneemsfe.fe.meshing import extrude_tets, signed_volumes, tet_quality, vertex_normals
from kneemsfe.shape.morph import RBFMorph
from kneemsfe.shape.ssm import SSM, generalized_procrustes, procrustes
from kneemsfe.uq.sampling import Param, latin_hypercube, rank_correlation, saltelli, sobol_indices


def ishigami(X, a=7.0, b=0.1):
    return np.sin(X[:, 0]) + a * np.sin(X[:, 1]) ** 2 + b * X[:, 2] ** 4 * np.sin(X[:, 0])


class TestUQ(unittest.TestCase):
    def test_lhs_stratified(self):
        p = [Param("u", "uniform", 0.0, 1.0)]
        x = latin_hypercube(p, 100, seed=3)[:, 0]
        self.assertEqual(sorted(np.floor(x * 100).astype(int)), list(range(100)))

    def test_ishigami_sobol(self):
        # analytical: S1 = (0.3139, 0.4424, 0), ST = (0.5576, 0.4424, 0.2437)
        params = [Param(f"x{i}", "uniform", -np.pi, np.pi) for i in range(3)]
        d = saltelli(params, 2 ** 14, seed=1)
        y = ishigami(d.stacked())
        S = sobol_indices(*d.split(y))
        np.testing.assert_allclose(S["S1"], [0.3139, 0.4424, 0.0], atol=0.03)
        np.testing.assert_allclose(S["ST"], [0.5576, 0.4424, 0.2437], atol=0.03)

    def test_rank_correlation_and_truncnormal(self):
        p = [Param("a", "truncnormal", 0.0, 1.0, lo=-1.0, hi=1.0), Param("b", "uniform", 0, 1)]
        X = latin_hypercube(p, 500, seed=0)
        self.assertTrue(np.all(np.abs(X[:, 0]) <= 1.0))
        rc = rank_correlation(X, 3 * X[:, 0] + 0.01 * X[:, 1])
        self.assertGreater(rc[0], 0.95)


class TestShape(unittest.TestCase):
    @staticmethod
    def ellipsoids(n=40, seed=0):
        rng = np.random.default_rng(seed)
        u, v = np.meshgrid(np.linspace(0, np.pi, 12), np.linspace(0, 2 * np.pi, 16))
        base = np.c_[np.sin(u).ravel() * np.cos(v).ravel(), np.sin(u).ravel() * np.sin(v).ravel(), np.cos(u).ravel()]
        axes = np.c_[30 + 4 * rng.standard_normal(n), 20 + 3 * rng.standard_normal(n), 10 + 1.5 * rng.standard_normal(n)]
        return np.array([base * a for a in axes]), base

    def test_procrustes_recovers_rigid(self):
        rng = np.random.default_rng(0)
        X = rng.normal(size=(50, 3))
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        q *= np.sign(np.linalg.det(q))
        Y = (X - 2.0) @ q
        s, R, t = procrustes(X, Y)
        np.testing.assert_allclose(s * Y @ R.T + t, X, atol=1e-10)

    def test_ssm_and_partial_fit(self):
        shapes, _ = self.ellipsoids()
        aligned, _ = generalized_procrustes(shapes)
        ssm = SSM.build(aligned, n_modes=3)
        self.assertGreater(ssm.explained[:3].sum(), 0.99)
        # unseen subject observed only on half of its points, in another pose
        test, _ = self.ellipsoids(n=1, seed=99)
        test = test[0]
        rng = np.random.default_rng(5)
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        q *= np.sign(np.linalg.det(q))
        obs_all = test @ q.T + [10.0, -5.0, 3.0]
        idx = np.flatnonzero(test[:, 2] > 0)               # upper half only
        fit = ssm.fit_points(obs_all[idx], idx, noise_sd=0.1)
        hidden = np.setdiff1d(np.arange(len(test)), idx)
        err = np.linalg.norm(fit.points[hidden] - obs_all[hidden], axis=1)
        self.assertLess(err.mean(), 1.0)                    # mm-level prediction of unobserved half
        self.assertTrue(np.all(fit.point_sd() >= 0))

    def test_rbf_morph(self):
        rng = np.random.default_rng(0)
        src = rng.uniform(-10, 10, (30, 3))
        A = np.array([[1.1, 0.1, 0], [0, 0.9, 0.05], [0, 0, 1.0]])
        m = RBFMorph.fit(src, src @ A.T + 2.0)
        x = rng.uniform(-10, 10, (100, 3))
        np.testing.assert_allclose(m(x), x @ A.T + 2.0, atol=1e-8)   # affine reproduced exactly
        dst = src + rng.normal(scale=0.5, size=src.shape)
        np.testing.assert_allclose(RBFMorph.fit(src, dst)(src), dst, atol=1e-8)


class TestMeshing(unittest.TestCase):
    def test_extrusion_conforming_positive(self):
        x, y = np.meshgrid(np.linspace(0, 10, 11), np.linspace(0, 8, 9))
        pts = np.c_[x.ravel(), y.ravel(), np.zeros(x.size)]
        tris = []
        for j in range(8):
            for i in range(10):
                a = j * 11 + i
                tris += [[a, a + 1, a + 12], [a, a + 12, a + 11]]
        tris = np.array(tris)
        nodes, tets, layer = extrude_tets(pts, tris, 2.0, n_layers=4, normals=np.tile([0, 0, 1.0], (len(pts), 1)))
        V = signed_volumes(nodes, tets)
        self.assertTrue(np.all(V > 0))
        self.assertAlmostEqual(V.sum(), 10 * 8 * 2.0, places=8)
        # conformity: every interior triangular face is shared by exactly two tets
        faces = np.sort(np.vstack([tets[:, [0, 1, 2]], tets[:, [0, 1, 3]], tets[:, [0, 2, 3]], tets[:, [1, 2, 3]]]), axis=1)
        _, counts = np.unique(faces, axis=0, return_counts=True)
        self.assertTrue(set(counts) <= {1, 2})
        self.assertEqual(tet_quality(nodes, tets)["n_inverted"], 0)

    def test_vertex_normals(self):
        pts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.0]])
        np.testing.assert_allclose(vertex_normals(pts, np.array([[0, 1, 2]])), np.tile([0, 0, 1.0], (3, 1)))


class TestContactAndMaterials(unittest.TestCase):
    def test_elastic_foundation(self):
        M = constrained_modulus(15.0, 0.475)
        self.assertAlmostEqual(float(elastic_foundation_pressure(0.1, 2.0, 15.0, 0.475)), M * 0.05)
        self.assertEqual(float(elastic_foundation_pressure(-0.1, 2.0, 15.0, 0.475)), 0.0)

    def test_piecewise_fit_recovers_trilinear(self):
        true = PiecewiseLinearOverclosure(np.array([0, 0.1, 0.3, 0.6]), np.array([0, 0.5, 3.0, 12.0]))
        d = np.linspace(0, 0.6, 200)
        fit = fit_piecewise_linear(d, true(d), [0.1, 0.3])
        np.testing.assert_allclose(fit(d), true(d), atol=1e-8)
        self.assertEqual(float(fit(-0.2)), 0.0)

    def test_blankevoort_continuity(self):
        e = np.array([-0.01, 0.0, 0.03, 0.06 - 1e-9, 0.06 + 1e-9, 0.1])
        f = materials.blankevoort_force(e, 100.0)
        self.assertEqual(f[0], 0.0)
        self.assertAlmostEqual(f[3], f[4], places=6)            # continuous at transition
        self.assertAlmostEqual(f[5], 100.0 * (0.1 - 0.03))       # k (e - eps_l), Haut Donahue 2002

    def test_feb_materials(self):
        feb = ("<febio_spec version='2.5'><Material><material id='1' name='cart' type='neo-Hookean'>"
               "<E>15</E><v>0.475</v></material><material id='2' name='men' type='trans iso Mooney-Rivlin'>"
               "<c1>0.1</c1><fiber type='local'>0,0</fiber></material></Material></febio_spec>")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "m.feb").write_text(feb)
            m = read_feb_materials(Path(d) / "m.feb")
        self.assertEqual(m["1"]["params"], {"E": 15.0, "v": 0.475})
        self.assertEqual(m["2"]["type"], "trans iso Mooney-Rivlin")
        self.assertEqual(m["2"]["params"]["fiber"], [0.0, 0.0])


class TestCalibration(unittest.TestCase):
    def test_two_phase_recovers_parameters(self):
        flex = np.array([0, 30, 60, 90.0])

        def model(x):   # toy laxity model: AP (mm) and IE (deg) responses
            return {"AP": 100.0 / x[0] * (1 + flex / 90), "IE": 50.0 / x[1] * (1 + 0.5 * flex / 90)}

        exp = model(np.array([80.0, 40.0]))
        res = calibrate(lambda x: laxity_cost(model(x), exp), [(50, 150), (20, 100)], global_maxiter=30, seed=1)
        np.testing.assert_allclose(res.x, [80.0, 40.0], rtol=1e-3)
        self.assertLess(max(rmse_by_activity(model(res.x), exp).values()), 1e-3)


class TestDenver(unittest.TestCase):
    def test_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            subjects = {}
            for k in range(4):
                f = np.linspace(0, 90, 50)
                p = Path(d) / f"S{k}.csv"
                pd.DataFrame({"Flexion (deg)": f, "TF_IE": 0.1 * f + k}).to_csv(p, index=False)
                subjects[p.stem] = read_table(p)
        env = envelope(subjects, ["TF_IE"], bin_width=10)
        self.assertEqual(int(env[("TF_IE", "count")].min()), 4)
        mid = env.loc[45.0]
        self.assertAlmostEqual(mid[("TF_IE", "mean")], np.mean([0.1 * 45 + k for k in range(4)]), delta=0.6)
        frac = within_envelope(np.array([45.0]), np.array([0.1 * 45 + 1.5]), env, "TF_IE")
        self.assertEqual(frac, 1.0)


class TestPerturbAndViz(unittest.TestCase):
    def test_perturb_markers_and_muscles(self):
        xml = ("<OpenSimDocument><Model><MarkerSet><objects><Marker name='RASI'><location>0.01 0.02 0.03</location>"
               "</Marker></objects></MarkerSet><ForceSet><objects>"
               "<Thelen2003Muscle name='m1'><max_isometric_force>1000</max_isometric_force></Thelen2003Muscle>"
               "<Thelen2003Muscle name='m2'><max_isometric_force>500</max_isometric_force></Thelen2003Muscle>"
               "</objects></ForceSet></Model></OpenSimDocument>")
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.osim", Path(d) / "b.osim"
            a.write_text(xml)
            perturb(a, b, [{"tag": "Marker", "name": "RASI", "property": "location", "mode": "add", "value": 0.005, "axis": 0},
                           {"tag": "Thelen2003Muscle", "name": "*", "property": "max_isometric_force", "mode": "scale", "value": 1.1}])
            np.testing.assert_allclose(get_vector(b, "Marker", "RASI", "location"), [0.015, 0.02, 0.03])
            self.assertAlmostEqual(get_vector(b, "Thelen2003Muscle", "m2", "max_isometric_force")[0], 550.0)

    def test_figures_render(self):
        with tempfile.TemporaryDirectory() as d:
            x = np.linspace(0, 100, 101)
            m = np.sin(x / 100 * np.pi)
            viz.band_plot(Path(d) / "b.png", x, {"F": {"mean": m, "lo": m - 0.1, "hi": m + 0.1}}, "Stance (%)", "BW")
            viz.sensitivity_bars(Path(d) / "s.png", ["a", "b"], [0.3, 0.1], [0.4, 0.2])
            pts = np.random.default_rng(0).uniform(0, 1, (30, 2))
            from scipy.spatial import Delaunay
            viz.pressure_map(Path(d) / "p.png", pts, Delaunay(pts).simplices, pts[:, 0])
            self.assertTrue(all((Path(d) / f).stat().st_size > 1000 for f in ("b.png", "s.png", "p.png")))


if __name__ == "__main__":
    unittest.main()
