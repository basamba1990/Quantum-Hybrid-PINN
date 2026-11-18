import unittest

import numpy as np

from interface_velocity import InterfaceCompatibilityError, InterfaceVelocityClosure


class InterfaceVelocityTests(unittest.TestCase):
    def setUp(self):
        self.closure = InterfaceVelocityClosure()

    def check_common(self, result, ul, uv, rho_l, rho_v, weights):
        n = result.normal
        np.testing.assert_allclose(np.linalg.norm(n), 1.0, atol=1e-14)
        self.assertAlmostEqual(float(np.dot(result.velocity, n)), result.normal_speed, places=12)
        self.assertAlmostEqual(result.mass_flux_liquid, result.mass_flux_vapor, places=10)
        self.assertAlmostEqual(result.compatibility_residual, 0.0, places=10)
        # The tangential transport law is explicit and its output is tangent.
        ul_t = ul - np.dot(ul, n) * n
        uv_t = uv - np.dot(uv, n) * n
        np.testing.assert_allclose(result.tangential_velocity,
                                   weights[0] * ul_t + weights[1] * uv_t,
                                   rtol=1e-12, atol=1e-12)
        self.assertAlmostEqual(float(np.dot(result.tangential_velocity, n)), 0.0, places=12)
        self.assertGreater(rho_l, 0)
        self.assertGreater(rho_v, 0)

    def test_2d_distinct_normal_and_tangential_velocities_inferred_jump(self):
        # n=(1,0): normal speeds are 2 and -1 m/s; tangential speeds differ.
        ul = np.array([2.0, 4.0])
        uv = np.array([-1.0, -3.0])
        result = self.closure.evaluate(4.0, 2.0, ul, uv, [1.0, 0.0],
                                       tangential_weights=(0.25, 0.75))
        expected_ui_n = (4.0 * 2.0 - 2.0 * -1.0) / (4.0 - 2.0)
        self.assertAlmostEqual(result.normal_speed, expected_ui_n)
        self.check_common(result, ul, uv, 4.0, 2.0, (0.25, 0.75))

    def test_3d_distinct_normal_and_tangential_velocities_inferred_jump(self):
        n = np.array([1.0, 2.0, 2.0]) / 3.0
        # Build distinct normal and tangential components in 3D.
        t1 = np.array([2.0, -1.0, 0.0]); t1 -= t1.dot(n) * n
        t2 = np.cross(n, t1)
        ul = 3.0 * n + 2.0 * t1 - 0.5 * t2
        uv = -2.0 * n - 1.5 * t1 + 4.0 * t2
        result = self.closure.evaluate(8.0, 3.0, ul, uv, n,
                                       tangential_weights=(0.6, 0.4))
        expected_ui_n = (8.0 * 3.0 - 3.0 * -2.0) / 5.0
        self.assertAlmostEqual(result.normal_speed, expected_ui_n)
        self.check_common(result, ul, uv, 8.0, 3.0, (0.6, 0.4))

    def test_prescribed_mass_flux_checks_both_phase_jumps(self):
        # Both phase-side jump laws imply u_I.n=1.25 m/s and j=3 kg/m2/s.
        ul = np.array([2.0, 7.0])
        uv = np.array([1.5, -5.0])
        result = self.closure.evaluate(4.0, 12.0, ul, uv, [1.0, 0.0],
                                       tangential_weights=(0.5, 0.5), mass_flux=3.0)
        self.assertAlmostEqual(result.normal_speed, 1.25)
        self.assertAlmostEqual(result.mass_flux, 3.0)
        self.check_common(result, ul, uv, 4.0, 12.0, (0.5, 0.5))

    def test_rejects_prescribed_flux_incompatible_with_phase_velocities(self):
        with self.assertRaises(InterfaceCompatibilityError):
            self.closure.evaluate(4.0, 12.0, [2.0, 1.0], [1.0, -1.0], [1.0, 0.0],
                                  tangential_weights=(0.5, 0.5), mass_flux=3.0)

    def test_rejects_nearly_equal_density_without_separate_speed_law(self):
        with self.assertRaises(InterfaceCompatibilityError):
            self.closure.evaluate(1.0, 1.0 + 1e-12, [2.0, 0.0], [1.0, 0.0], [1.0, 0.0],
                                  tangential_weights=(0.5, 0.5))

    def test_rejects_invalid_normal_and_weights(self):
        with self.assertRaises(ValueError):
            self.closure.evaluate(4, 2, [1, 2], [3, 4], [0, 0], tangential_weights=(0.5, 0.5))
        with self.assertRaises(ValueError):
            self.closure.evaluate(4, 2, [1, 2], [3, 4], [1, 0], tangential_weights=(0.2, 0.2))

    def test_face_projection(self):
        self.assertAlmostEqual(InterfaceVelocityClosure.face_normal_speed([3, 4], [0, 2]), 4.0)


if __name__ == "__main__":
    unittest.main()
