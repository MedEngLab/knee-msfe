import tempfile
import unittest
from pathlib import Path

from kneemsfe.config import load_config


class TestConfigInheritance(unittest.TestCase):
    def test_base_config_merge(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "sub").mkdir()
            (d / "base.toml").write_text(
                '[project]\nwork_dir = "w/base"\n[model]\nknee_joint = "knee_r"\n'
                'static_marker_weights = { "R.Heel" = 10.0, "R.Asis" = 10.0 }\n'
                'locked = ["a", "b"]\n')
            (d / "sub" / "var.toml").write_text(
                'base_config_file = "../base.toml"\nvariant = "test"\n[project]\nwork_dir = "w/var"\n'
                '[model]\nlocked = ["c"]\n[model.static_marker_weights]\n"R.Heel" = 1.0\n')
            c = load_config(d / "sub" / "var.toml")
            self.assertEqual(c["project"]["work_dir"], (d / "sub" / "w" / "var").resolve())
            self.assertEqual(c["model"]["static_marker_weights"], {"R.Heel": 1.0, "R.Asis": 10.0})
            self.assertEqual(c["model"]["knee_joint"], "knee_r")
            self.assertEqual(c["model"]["locked"], ["c"])
            self.assertEqual(c["_base_config_path"], (d / "base.toml").resolve())
            self.assertEqual(c["variant"], "test")
            b = load_config(d / "base.toml")
            self.assertEqual(b["project"]["work_dir"], (d / "w" / "base").resolve())


if __name__ == "__main__":
    unittest.main()
