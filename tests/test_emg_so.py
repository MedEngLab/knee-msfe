import unittest

import numpy as np

from kneemsfe.msk.emg_so import solve_frame
from kneemsfe.msk.gc_emg import envelope


class TestSolveFrame(unittest.TestCase):
    def test_minimum_norm_solution(self):
        # min |a|^2 s.t. a1 + a2 = 1 -> a = (0.5, 0.5)
        x, ok, viol = solve_frame(np.array([[1.0, 1.0]]), np.array([1.0]), np.zeros(2), np.ones(2))
        self.assertTrue(ok)
        np.testing.assert_allclose(x, [0.5, 0.5], atol=1e-6)
        self.assertLess(viol, 1e-8)

    def test_upper_bound_redistributes(self):
        # bound a1 <= 0.2: load moves to a2 (the EMG-bound mechanism)
        x, ok, _ = solve_frame(np.array([[1.0, 1.0]]), np.array([1.0]), np.zeros(2), np.array([0.2, 1.0]))
        np.testing.assert_allclose(x, [0.2, 0.8], atol=1e-6)

    def test_zero_rows_dropped(self):
        A = np.array([[1.0, 2.0], [0.0, 0.0]])
        x, ok, viol = solve_frame(A, np.array([1.0, 0.0]), -np.ones(2), np.ones(2))
        np.testing.assert_allclose(x, [0.2, 0.4], atol=1e-6)


class TestEnvelope(unittest.TestCase):
    def test_amplitude_modulation_is_recovered(self):
        fs = 1200.0
        t = np.arange(0, 4, 1 / fs)
        rng = np.random.default_rng(1)
        amp = 1 + 0.8 * np.sin(2 * np.pi * 1.0 * t)          # 1 Hz activation pattern
        x = amp * rng.standard_normal(len(t))
        e = envelope(t, x)
        k = (t > 0.5) & (t < 3.5)
        self.assertGreater(np.corrcoef(e[k], amp[k])[0, 1], 0.95)


if __name__ == "__main__":
    unittest.main()
