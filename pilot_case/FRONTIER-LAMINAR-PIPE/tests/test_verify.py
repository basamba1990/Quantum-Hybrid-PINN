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

    def test_measured_reference_run_passes(self):
        """Values archived from the real v2512 run must satisfy the gates."""
        measured = json.loads((ROOT / "submission" / "result.json").read_text())
        details = verify.validate(measured)
        self.assertTrue(any("delta_p" in line for line in details))

    def test_pressure_just_inside_calibrated_tolerance_passes(self):
        self.data["results"]["pressure_drop_Pa"] = 3.2 * 1.04
        self.assertTrue(verify.validate(self.data))

    def test_pressure_just_outside_calibrated_tolerance_fails(self):
        self.data["results"]["pressure_drop_Pa"] = 3.2 * 1.06
        with self.assertRaises(verify.ValidationError):
            verify.validate(self.data)

    def test_mass_flow_outside_calibrated_tolerance_fails(self):
        self.data["results"]["inlet_mass_flow_kg_s"] = 0.00078539816 * 1.03
        self.data["results"]["outlet_mass_flow_kg_s"] = 0.00078539816 * 1.03
        with self.assertRaises(verify.ValidationError):
            verify.validate(self.data)

if __name__ == "__main__":
    unittest.main()
