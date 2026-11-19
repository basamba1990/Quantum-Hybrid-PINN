import unittest
import numpy as np

from conservation_audit import audit_periodic_step


class ConservationAuditTests(unittest.TestCase):
    def run_case(self, shape):
        ndim = len(shape)
        grid_shape = shape
        dt, volume = 1.0e-4, 0.2
        gamma = np.full(grid_shape, 0.03)
        ui = np.zeros((ndim,) + grid_shape)
        for d in range(ndim):
            ui[d] = 0.1 * (d + 1)
        sm_l, sm_v = -gamma, gamma
        sp_l, sp_v = -gamma[None, ...] * ui, gamma[None, ...] * ui
        hl, hv = np.full(grid_shape, 1.0e5), np.full(grid_shape, 2.0e5)
        ql_heat, qv_heat = gamma * (hv - hl), np.zeros(grid_shape)
        kinetic = 0.5 * np.sum(ui * ui, axis=0)
        se_l = -ql_heat - gamma * (hl + kinetic)
        se_v = qv_heat + gamma * (hv + kinetic)
        before_l = np.zeros((ndim + 2,) + grid_shape)
        before_v = np.zeros_like(before_l)
        before_l[0] = 5.0; before_v[0] = 2.0
        before_l[-1] = 1.0e6; before_v[-1] = 2.0e6
        after_l = before_l + dt * np.concatenate((sm_l[None, ...], sp_l, se_l[None, ...]), axis=0)
        after_v = before_v + dt * np.concatenate((sm_v[None, ...], sp_v, se_v[None, ...]), axis=0)
        alpha = np.full(grid_shape, 0.4)
        result = audit_periodic_step(
            before_l, before_v, after_l, after_v, sm_l, sm_v, sp_l, sp_v,
            se_l, se_v, alpha, dt=dt, cell_volume=volume,
            max_jump_residual=1.0e-12,
        )
        self.assertAlmostEqual(result.liquid_mass_residual, 0.0, places=14)
        self.assertAlmostEqual(result.vapor_mass_residual, 0.0, places=14)
        self.assertAlmostEqual(result.total_mass_residual, 0.0, places=14)
        for residual in result.total_momentum_residual:
            self.assertAlmostEqual(residual, 0.0, places=14)
        self.assertAlmostEqual(result.total_energy_residual, 0.0, places=8)
        self.assertAlmostEqual(result.mass_source_net, 0.0, places=14)
        self.assertTrue(result.alpha_in_bounds)
        self.assertEqual(result.max_jump_residual, 1.0e-12)
        return before_l, before_v, after_l, after_v, sm_l, sm_v, sp_l, sp_v, se_l, se_v, alpha

    def test_2d_balances_close_and_detect_mass_error(self):
        values = self.run_case((4, 4))
        before_l, before_v, after_l, after_v, sm_l, sm_v, sp_l, sp_v, se_l, se_v, alpha = values
        after_v = after_v.copy(); after_v[0, 0, 0] += 1.0e-3
        result = audit_periodic_step(before_l, before_v, after_l, after_v, sm_l, sm_v,
                                     sp_l, sp_v, se_l, se_v, alpha, dt=1e-4,
                                     cell_volume=0.2, max_jump_residual=0.0)
        self.assertNotAlmostEqual(result.vapor_mass_residual, 0.0, places=10)

    def test_3d_balances_close_and_bounds_are_reported(self):
        values = self.run_case((3, 3, 3))
        before_l, before_v, after_l, after_v, sm_l, sm_v, sp_l, sp_v, se_l, se_v, alpha = values
        alpha = alpha.copy(); alpha[0, 0, 0] = 1.01
        result = audit_periodic_step(before_l, before_v, after_l, after_v, sm_l, sm_v,
                                     sp_l, sp_v, se_l, se_v, alpha, dt=1e-4,
                                     cell_volume=0.2, max_jump_residual=0.0)
        self.assertFalse(result.alpha_in_bounds)


if __name__ == "__main__":
    unittest.main()
