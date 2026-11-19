import unittest

import numpy as np

from interface_alpha_transport import InterfacialAlphaTransport
from interface_velocity import InterfaceCompatibilityError


class InterfacialAlphaTransportTests(unittest.TestCase):
    def setUp(self):
        self.transport = InterfacialAlphaTransport(tangential_weights=(0.4, 0.6))

    @staticmethod
    def make_compatible_state(shape, spacing=1.0 / 12.0, j0=0.25):
        ndim = len(shape)
        coordinates = [np.arange(n) * spacing for n in shape]
        grids = np.meshgrid(*coordinates, indexing="ij")
        alpha = 0.5 + 0.20 * np.sin(2.0 * np.pi * grids[0])
        if ndim >= 2:
            alpha += 0.10 * np.sin(2.0 * np.pi * grids[1])
        if ndim == 3:
            alpha += 0.05 * np.sin(2.0 * np.pi * grids[2])
        alpha = np.clip(alpha, 0.1, 0.9)
        dx = (spacing,) * ndim
        grad = InterfacialAlphaTransport._periodic_gradient(alpha, dx)
        area = np.linalg.norm(grad, axis=0)
        active = area > 1.0e-12
        normal = np.zeros_like(grad)
        normal[:, active] = -grad[:, active] / area[active]
        surface_flux = np.where(active, j0, 0.0)
        base_velocity = np.linspace(0.12, -0.08, ndim).reshape((ndim,) + (1,) * ndim)
        base_velocity = np.broadcast_to(base_velocity, (ndim,) + shape).copy()
        rhol, rhov = np.full(shape, 8.0), np.full(shape, 2.0)
        ul = base_velocity + (j0 / rhol)[None, ...] * normal
        uv = base_velocity + (j0 / rhov)[None, ...] * normal
        return alpha, rhol, rhov, ul, uv, surface_flux, dx, base_velocity

    def check_compatible_case(self, shape, spacing=1.0 / 12.0):
        alpha, rhol, rhov, ul, uv, j, dx, base = self.make_compatible_state(shape, spacing=spacing)
        area = np.linalg.norm(InterfacialAlphaTransport._periodic_gradient(alpha, dx), axis=0)
        gamma = area * j
        ql, qv = gamma * 200.0, np.zeros_like(gamma)
        hl, hv = np.full(shape, 100.0), np.full(shape, 300.0)
        state = self.transport.evaluate(
            alpha, rhol, rhov, ul, uv, j, dx,
            heat_liquid=ql, heat_vapor=qv,
            enthalpy_liquid_interface=hl, enthalpy_vapor_interface=hv,
        )
        active = state.active_interface
        self.assertGreater(int(active.sum()), 0)
        np.testing.assert_allclose(state.surface_mass_flux[active], 0.25, rtol=1e-10, atol=1e-12)
        np.testing.assert_allclose(state.gamma_lv, gamma, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(state.interface_velocity[:, active], base[:, active], rtol=1e-11, atol=1e-11)
        self.assertLess(state.max_jump_residual, 1.0e-10)
        np.testing.assert_allclose(state.mass_source_liquid + state.mass_source_vapor, 0.0, atol=0.0)
        np.testing.assert_allclose(state.momentum_source_liquid + state.momentum_source_vapor, 0.0, atol=0.0)
        np.testing.assert_allclose(state.energy_source_liquid + state.energy_source_vapor, 0.0, atol=1.0e-10)
        self.assertLess(float(np.max(np.abs(state.thermal_balance_residual))), 1.0e-10)

    def test_2d_schrage_jump_sources_and_energy_couple(self):
        self.check_compatible_case((12, 12))

    def test_3d_schrage_jump_sources_and_energy_couple(self):
        self.check_compatible_case((8, 8, 8), spacing=1.0 / 8.0)

    def test_alpha_advects_with_interface_velocity_and_preserves_periodic_volume(self):
        n, dx = 24, 1.0 / 24
        x = np.arange(n) * dx
        X, Y = np.meshgrid(x, x, indexing="ij")
        alpha = 0.5 + 0.30 * np.sin(2.0 * np.pi * X) + 0.10 * np.cos(2.0 * np.pi * Y)
        rho_l, rho_v = np.full((n, n), 8.0), np.full((n, n), 2.0)
        velocity = np.zeros((2, n, n)); velocity[0] = 0.12; velocity[1] = -0.07
        j = np.zeros((n, n))
        state = self.transport.advance(alpha, rho_l, rho_v, velocity, velocity, j, dt=0.005, spacing=(dx, dx))
        self.assertIsNotNone(state.alpha_next)
        self.assertLessEqual(state.max_cfl, self.transport.max_cfl)
        self.assertGreaterEqual(float(state.alpha_next.min()), 0.0)
        self.assertLessEqual(float(state.alpha_next.max()), 1.0)
        self.assertAlmostEqual(float(state.alpha_next.mean()), float(alpha.mean()), places=12)
        np.testing.assert_allclose(state.interface_velocity, velocity, atol=1e-12)

    def test_multistep_multimesh_smooth_advection_converges(self):
        errors = []
        final_time = 0.15
        velocity = np.array([0.13, -0.07])
        speed_sum = float(np.abs(velocity).sum())
        for n in (16, 32, 64):
            dx = 1.0 / n
            x = np.arange(n) * dx
            X, Y = np.meshgrid(x, x, indexing="ij")
            alpha = 0.5 + 0.3 * np.sin(2.0 * np.pi * X)
            rho_l, rho_v = np.full((n, n), 8.0), np.full((n, n), 2.0)
            phase_velocity = np.broadcast_to(velocity.reshape(2, 1, 1), (2, n, n)).copy()
            j = np.zeros((n, n))
            dt_nominal = 0.4 * dx / speed_sum
            nsteps = int(np.ceil(final_time / dt_nominal))
            dt = final_time / nsteps
            for _ in range(nsteps):
                state = self.transport.advance(alpha, rho_l, rho_v, phase_velocity,
                                              phase_velocity, j, dt, dx)
                alpha = state.alpha_next
            exact = 0.5 + 0.3 * np.sin(2.0 * np.pi * (X - velocity[0] * final_time))
            errors.append(float(np.mean(np.abs(alpha - exact))))
            self.assertAlmostEqual(float(alpha.mean()), 0.5, places=11)
        self.assertGreater(errors[0], errors[1])
        self.assertGreater(errors[1], errors[2])
        self.assertGreater(errors[0] / errors[2], 2.0)

    def test_rejects_phase_velocities_incompatible_with_zero_schrage_flux(self):
        n, dx = 12, 1.0 / 12
        x = np.arange(n) * dx
        alpha = np.broadcast_to(0.5 + 0.25 * np.sin(2.0 * np.pi * x)[:, None], (n, n)).copy()
        rho_l, rho_v = np.full((n, n), 8.0), np.full((n, n), 2.0)
        ul, uv = np.zeros((2, n, n)), np.zeros((2, n, n)); uv[0] = 0.3
        with self.assertRaises(InterfaceCompatibilityError):
            self.transport.evaluate(alpha, rho_l, rho_v, ul, uv, np.zeros((n, n)), dx)

    def test_rejects_schrage_flux_where_no_interface_is_resolved(self):
        shape = (8, 8); alpha = np.full(shape, 0.5)
        rho_l, rho_v = np.full(shape, 8.0), np.full(shape, 2.0)
        velocity = np.zeros((2,) + shape)
        with self.assertRaisesRegex(ValueError, "surface flux"):
            self.transport.evaluate(alpha, rho_l, rho_v, velocity, velocity, np.full(shape, 1e-3), 0.1)

    def test_rejects_thermal_energy_sources_that_do_not_close(self):
        alpha, rhol, rhov, ul, uv, j, dx, _ = self.make_compatible_state((12, 12))
        shape = alpha.shape
        zeros = np.zeros(shape); hl = np.full(shape, 100.0); hv = np.full(shape, 300.0)
        with self.assertRaisesRegex(ValueError, "local energy transfer"):
            self.transport.evaluate(alpha, rhol, rhov, ul, uv, j, dx,
                                    heat_liquid=zeros, heat_vapor=zeros,
                                    enthalpy_liquid_interface=hl,
                                    enthalpy_vapor_interface=hv)

    def test_rejects_excessive_cfl(self):
        n, dx = 12, 1.0 / 12
        x = np.arange(n) * dx
        alpha = np.broadcast_to(0.5 + 0.2 * np.sin(2.0 * np.pi * x)[:, None], (n, n)).copy()
        rho_l, rho_v = np.full((n, n), 8.0), np.full((n, n), 2.0)
        velocity = np.zeros((2, n, n)); velocity[0] = 1.0
        with self.assertRaisesRegex(ValueError, "CFL"):
            self.transport.advance(alpha, rho_l, rho_v, velocity, velocity,
                                  np.zeros((n, n)), dt=0.1, spacing=dx)


if __name__ == "__main__":
    unittest.main()
