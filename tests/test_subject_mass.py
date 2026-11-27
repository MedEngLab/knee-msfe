import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _common  # noqa: E402


class TestSubjectMassOverride(unittest.TestCase):
    def test_documented_mass(self):
        s = _common.subject({"subject": {"dataset": "grand_challenge", "id": "PS"}})
        self.assertEqual(s.body_mass_kg, 75.0)
        self.assertEqual(s.gc.mass_kg, 75.0)
        self.assertEqual(s.body_mass_source, "competition data description")

    def test_override_reaches_converter_subject(self):
        s = _common.subject({"subject": {"dataset": "grand_challenge", "id": "PS", "body_mass_kg": 82.7,
                                         "body_mass_source": "force plates"}})
        self.assertEqual(s.body_mass_kg, 82.7)
        self.assertEqual(s.gc.mass_kg, 82.7)          # used by the converter (seat detection, BW checks)
        self.assertEqual(s.body_mass_source, "force plates")

    def test_override_needs_source(self):
        with self.assertRaises(SystemExit):
            _common.subject({"subject": {"dataset": "grand_challenge", "id": "PS", "body_mass_kg": 82.7}})


if __name__ == "__main__":
    unittest.main()
