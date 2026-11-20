import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify", ROOT / "verifier" / "verify.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "task" / "result.example.json").read_text())

    def test_reference_example_passes(self):
        self.assertTrue(verify.validate(self.data))

    def test_pressure_outside_tolerance_fails(self):
        self.data["results"]["pressure_drop_Pa"] = 5.0
        with self.assertRaises(verify.ValidationError):
            verify.validate(self.data)

    def test_mass_imbalance_fails(self):
        self.data["results"]["outlet_mass_flow_kg_s"] = 0.0007
        with self.assertRaises(verify.ValidationError):
            verify.validate(self.data)

    def test_nonfinite_value_fails(self):
        self.data["results"]["reynolds_number"] = float("nan")
        with self.assertRaises(verify.ValidationError):
            verify.validate(self.data)

if __name__ == "__main__":
    unittest.main()
