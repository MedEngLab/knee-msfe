import unittest

import numpy as np

from _paths import ROOT  # noqa: F401
from kneemsfe.cams import frames
from kneemsfe.cams.subjects import SUBJECTS, T_jwi_to_ct, T_jwi_to_lmb, frontal_hka_deg


class TestTable3(unittest.TestCase):
    def test_example1_left_femur_mplus_origin(self):
        # Description v1.1, supplementary Ex. 1: origin of CSJWI in CSLMB = (-2.3724, -0.4520, 0)
        T = T_jwi_to_lmb("fem", "left", "M+")
        np.testing.assert_allclose(frames.transform_points(T, [0, 0, 0]), [-2.3724, -0.4520, 0.0])

    def test_mirroring_by_side(self):
        for comp, size in (("tib", None), ("fem", "M+")):
            self.assertEqual(frames.handedness(T_jwi_to_lmb(comp, "right", size)), 1.0)
            self.assertEqual(frames.handedness(T_jwi_to_lmb(comp, "left", size)), -1.0)
        self.assertEqual(frames.handedness(T_jwi_to_lmb("fem", "left", "M")), -1.0)

    def test_no_right_size_m(self):
        with self.assertRaises(KeyError):
            T_jwi_to_lmb("fem", "right", "M")

    def test_tibia_lmb_origin_is_distal(self):
        # CSLMB_TIB origin (distal stem tip) lies 72.11 mm below the CSJWI_TIB origin
        for side in ("left", "right"):
            p = frames.transform_points(frames.invert(T_jwi_to_lmb("tib", side)), [0, 0, 0])
            np.testing.assert_allclose(p, [0, 0, -72.11], atol=1e-9)


class TestTable4(unittest.TestCase):
    def test_orthonormal_and_handedness(self):
        for sid, s in SUBJECTS.items():
            for comp in ("tib", "fem"):
                R = T_jwi_to_ct(s, comp)[:3, :3]
                tol = 3e-3 if (sid, comp) == ("K3R", "tib") else 1e-3   # documented table inconsistency
                np.testing.assert_allclose(R.T @ R, np.eye(3), atol=tol, err_msg=f"{sid} {comp}")
                expected = -1.0 if s.implanted_side == "left" else 1.0
                self.assertAlmostEqual(np.sign(np.linalg.det(R)), expected, msg=f"{sid} {comp}")
                Ro = T_jwi_to_ct(s, comp, orthonormalize=True)[:3, :3]
                np.testing.assert_allclose(Ro.T @ Ro, np.eye(3), atol=1e-12)
                self.assertAlmostEqual(np.sign(np.linalg.det(Ro)), expected)

    def test_k3r_tibial_z_inconsistency_is_real(self):
        R = T_jwi_to_ct(SUBJECTS["K3R"], "tib")[:3, :3]
        self.assertAlmostEqual(R[:, 1] @ R[:, 2], -0.0026, delta=1e-4)

    def test_k8l_hka_computes(self):
        hka = frontal_hka_deg(SUBJECTS["K8L"])
        self.assertTrue(160 < hka <= 180)


class TestForceMoment(unittest.TestCase):
    def test_mirror_negates_moment(self):
        rng = np.random.default_rng(1)
        p, F = rng.normal(size=3), rng.normal(size=3)
        M = np.cross(p, F)
        T = np.eye(4)
        T[:3, :3] = np.diag([1.0, 1.0, -1.0])
        F2, M2 = frames.transform_force_moment(T, F, M)
        np.testing.assert_allclose(M2, np.cross(T[:3, :3] @ p, F2), atol=1e-12)

    def test_proper_rotation_keeps_moment_rule(self):
        rng = np.random.default_rng(2)
        p, F = rng.normal(size=3), rng.normal(size=3)
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        if np.linalg.det(q) < 0:
            q[:, 0] *= -1
        T = np.eye(4)
        T[:3, :3] = q
        F2, M2 = frames.transform_force_moment(T, F, np.cross(p, F))
        np.testing.assert_allclose(M2, np.cross(q @ p, F2), atol=1e-12)

    def test_shift_moment(self):
        F = np.array([0.0, 0.0, -1000.0])
        A = np.array([0.01, 0.0, 0.0])
        M_A = np.zeros(3)
        M_O = frames.shift_moment(M_A, F, A - 0.0)
        np.testing.assert_allclose(M_O, np.cross(A, F))


class TestLabToOpenSim(unittest.TestCase):
    def test_proper_rotation_and_axes(self):
        for s in (1, -1):
            R = frames.lab_to_opensim(s)
            self.assertAlmostEqual(np.linalg.det(R), 1.0)
            np.testing.assert_allclose(R @ [0, s, 0], [1, 0, 0])   # progression -> +X
            np.testing.assert_allclose(R @ [0, 0, 1], [0, 1, 0])   # up -> +Y


class TestFlexion(unittest.TestCase):
    def test_flexion_sign(self):
        def rotz(a):
            c, s = np.cos(a), np.sin(a)
            return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        Tf = np.eye(4)
        Tt = np.eye(4)
        # left implant: CSLMB X anterior; tilting the tibial Y axis toward +X is flexion
        Tt[:3, :3] = rotz(-np.radians(30))
        self.assertAlmostEqual(float(frames.sagittal_flexion_deg(Tf, Tt, "left")), 30.0, places=6)
        self.assertAlmostEqual(float(frames.sagittal_flexion_deg(Tf, Tt, "right")), -30.0, places=6)


if __name__ == "__main__":
    unittest.main()
