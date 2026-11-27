import tempfile
import unittest
from pathlib import Path

from _paths import ROOT  # noqa: F401
from kneemsfe.provenance import STATIC, Provenance, StaleResultError


class TestProvenance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wd = Path(self.tmp.name)
        self.p = Provenance(self.wd)
        w = self.wd
        for name, text in (("raw.csv", "raw"), ("static.trc", "static v1"), ("gait.trc", "gait"),
                           ("scaled.osim", "model v1"), ("ik.mot", "ik v1"), ("so.sto", "so"), ("jra.sto", "jra")):
            (w / name).write_text(text)
        fp = {"converter": "abc"}
        self.p.record("convert", STATIC, {"raw": w / "raw.csv"}, {"static": w / "static.trc"}, fingerprints=fp)
        self.p.record("convert", "gait", {"raw": w / "raw.csv"}, {"trc": w / "gait.trc"}, fingerprints=fp)
        self.p.record("scale", STATIC, {"static": w / "static.trc"}, {"model": w / "scaled.osim"})
        self.p.record("ik", "gait", {"model": w / "scaled.osim", "trc": w / "gait.trc"}, {"mot": w / "ik.mot"})
        self.p.record("so", "gait", {"model": w / "scaled.osim", "mot": w / "ik.mot"}, {"sto": w / "so.sto"})
        self.p.record("jra", "gait", {"so": w / "so.sto"}, {"sto": w / "jra.sto"})
        self.fp = {"convert": fp}

    def tearDown(self):
        self.tmp.cleanup()

    def test_fresh_chain_is_current(self):
        self.assertEqual(self.p.status("jra", "gait", self.fp)[0], "current")
        self.p.require("jra", "gait", self.fp)

    def test_regenerated_static_makes_scaled_model_and_everything_downstream_stale(self):
        # the incident of 10 Nov 2026: static.trc rewritten, scaled model not rebuilt
        (self.wd / "static.trc").write_text("static v2 (fixed frame numbers)")
        self.p.record("convert", STATIC, {"raw": self.wd / "raw.csv"}, {"static": self.wd / "static.trc"},
                      fingerprints=self.fp["convert"])
        state, why = self.p.status("scale", STATIC, self.fp)
        self.assertEqual(state, "stale")
        self.assertTrue(any("static" in w and "changed after" in w for w in why))
        for step in ("ik", "so", "jra"):
            self.assertEqual(self.p.status(step, "gait", self.fp)[0], "stale", step)
        with self.assertRaises(StaleResultError):
            self.p.require("ik", "gait", self.fp)
        self.p.require("ik", "gait", self.fp, allow_stale=True)     # explicit override only

    def test_rescaling_invalidates_trials_until_rerun(self):
        (self.wd / "scaled.osim").write_text("model v2")
        self.p.record("scale", STATIC, {"static": self.wd / "static.trc"}, {"model": self.wd / "scaled.osim"})
        self.assertEqual(self.p.status("scale", STATIC, self.fp)[0], "current")
        self.assertEqual(self.p.status("jra", "gait", self.fp)[0], "stale")
        (self.wd / "ik.mot").write_text("ik v2")
        w = self.wd
        self.p.record("ik", "gait", {"model": w / "scaled.osim", "trc": w / "gait.trc"}, {"mot": w / "ik.mot"})
        self.p.record("so", "gait", {"model": w / "scaled.osim", "mot": w / "ik.mot"}, {"sto": w / "so.sto"})
        self.p.record("jra", "gait", {"so": w / "so.sto"}, {"sto": w / "jra.sto"})
        self.assertEqual(self.p.status("jra", "gait", self.fp)[0], "current")

    def test_overwritten_output_missing_record_and_code_change(self):
        (self.wd / "jra.sto").write_text("edited by hand")
        state, why = self.p.status("jra", "gait", self.fp)
        self.assertEqual(state, "stale")
        self.assertTrue(any("overwritten" in w for w in why))
        self.assertEqual(self.p.status("compare", "gait", self.fp)[0], "missing")
        self.assertEqual(self.p.status("convert", "gait", {"convert": {"converter": "NEW CODE"}})[0], "stale")

    def test_identical_regeneration_stays_current(self):
        (self.wd / "static.trc").write_text("static v1")            # same bytes, new mtime
        self.assertEqual(self.p.status("jra", "gait", self.fp)[0], "current")


if __name__ == "__main__":
    unittest.main()
