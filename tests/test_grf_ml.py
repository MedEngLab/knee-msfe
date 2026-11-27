"""Mediolateral GRF consistency check and the plate-force sign correction (kneemsfe.gc)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kneemsfe.gc import grf  # noqa: E402


def _walk(n=600, flip=False):
    t = np.linspace(0, 1, n)
    # one plate loaded at a time; pelvis at Y = 0, COP of plate 1 at Y = +0.1 m, plate 2 at Y = -0.1 m
    load1 = t < 0.5
    plates = {}
    for k, (on, cop_y) in {1: (load1, 0.1), 2: (~load1, -0.1)}.items():
        F = np.zeros((n, 3)); P = np.zeros((n, 3))
        F[on, 2] = 700.0
        F[on, 1] = -40.0 * np.sign(cop_y)            # towards the pelvis
        if flip:
            F[:, 1] *= -1
        P[:, 1] = cop_y * 1000
        plates[k] = {"F": F, "COP": P, "Tz": np.zeros(n)}
    mk = {m: np.zeros((n, 3)) for m in ("R.Asis", "L.Asis", "R.Psis", "L.Psis")}
    return t, plates, mk


def test_consistent_and_reversed():
    t, plates, mk = _walk()
    c = grf.ml_consistency(t, plates, t, mk)
    assert c["fraction_all"] == 1.0 and set(c) >= {"1", "2"}
    t, plates, mk = _walk(flip=True)
    assert grf.ml_consistency(t, plates, t, mk)["fraction_all"] == 0.0


def test_sign_correction_keeps_cop():
    t, plates, mk = _walk(flip=True)
    for p in plates.values():
        p["F"] = p["F"] * np.array([1.0, -1.0, 1.0])
    assert grf.ml_consistency(t, plates, t, mk)["fraction_all"] == 1.0
    assert np.allclose(plates[1]["COP"][:, 1], 100.0)
