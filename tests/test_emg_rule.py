"""Implant-blind EMG bound selection (kneemsfe.msk.gc_emg.rule_selection) on synthetic data."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kneemsfe.msk import gc_emg  # noqa: E402


def _write_sto(path, t, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    names = ["time"] + list(cols)
    lines = ["Static Optimization", "version=1", f"nRows={len(t)}", f"nColumns={len(names)}", "inDegrees=no", "endheader",
             "\t".join(names)]
    for i, ti in enumerate(t):
        lines.append("\t".join([f"{ti:.5f}"] + [f"{cols[c][i]:.6f}" for c in cols]))
    path.write_text("\n".join(lines) + "\n")


@pytest.fixture
def fake(monkeypatch, tmp_path):
    t = np.linspace(0, 1, 101)
    env = {ch: np.full_like(t, 0.2) for ch in gc_emg.EMG2MODEL}
    monkeypatch.setattr(gc_emg, "normalized_envelopes", lambda z, tr, n, times: {k: np.interp(times, t, v) for k, v in env.items()})
    cols = {f"{m}_r": np.full_like(t, 0.1) for mus in gc_emg.EMG2MODEL.values() for m in mus}
    return t, cols, tmp_path


def test_task_of():
    assert gc_emg.task_of("DM_chairrise1") == "chairrise"
    assert gc_emg.task_of("jw_ngait_og1") == "gait"


def test_selection_majority(fake):
    t, cols, d = fake
    # rect_fem exceeds the envelope (0.2) by 0.3 in 50 % of frames in two of three trials; med_gas in one trial only
    for k, tr in enumerate(["x_ngait1", "x_ngait2", "x_ngait3"]):
        c = {kk: v.copy() for kk, v in cols.items()}
        if k < 2:
            c["rect_fem_r"][:51] = 0.5
        if k == 2:
            c["med_gas_r"][:] = 0.9
        _write_sto(d / f"so_{tr}" / f"{tr}_StaticOptimization_activation.sto", t, c)
    rs = gc_emg.rule_selection(d, ["x_ngait1", "x_ngait2", "x_ngait3"], "z", {}, "r")
    assert rs["selected"] == ["rf"]
    assert rs["per_trial"]["x_ngait3"]["medgas"]["flagged"]


def test_multi_muscle_channel_uses_max(fake):
    t, cols, d = fake
    c = {kk: v.copy() for kk, v in cols.items()}
    c["glut_med2_r"][:] = 0.6                      # one of three gluteus medius parts above the envelope
    _write_sto(d / "so_y_ngait1" / "y_ngait1_StaticOptimization_activation.sto", t, c)
    rs = gc_emg.rule_selection(d, ["y_ngait1"], "z", {}, "r")
    assert rs["selected"] == ["gmed"]


def test_threshold_not_reached(fake):
    t, cols, d = fake
    c = {kk: v.copy() for kk, v in cols.items()}
    c["soleus_r"][:5] = 0.9                        # 5 % of frames < 10 %
    _write_sto(d / "so_z_ngait1" / "z_ngait1_StaticOptimization_activation.sto", t, c)
    assert gc_emg.rule_selection(d, ["z_ngait1"], "z", {}, "r")["selected"] == []
