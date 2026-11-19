import unittest

from CoolProp.CoolProp import PropsSI

from interfacial_thermal import InterfacialThermalBalance


class InterfacialThermalTests(unittest.TestCase):
    def setUp(self):
        self.closure = InterfacialThermalBalance()

    def test_nonisothermal_local_balance_closes_with_consistent_units(self):
        fluid = self.closure.fluid
        Tv = 20.22
        pv = float(PropsSI("P", "T", Tv, "Q", 1, fluid))
        result = self.closure.evaluate(
            temperature_liquid=20.32,
            temperature_vapor=Tv,
            pressure_vapor=pv,
            distance_liquid=1e-5,
            distance_vapor=1e-5,
            area_density=2e4,
        )
        self.assertGreater(result.mass_transfer, 0.0)
        self.assertGreater(result.surface_mass_flux, 0.0)
        self.assertAlmostEqual(result.mass_transfer,
                               result.area_density * result.surface_mass_flux,
                               delta=1e-12 * max(abs(result.mass_transfer), 1.0))
        self.assertGreater(result.heat_liquid, 0.0)
        self.assertGreater(result.latent_heat, 0.0)
        self.assertAlmostEqual(result.latent_heat,
                               result.interface_enthalpy_vapor - result.interface_enthalpy_liquid,
                               places=8)
        scale = max(abs(result.heat_liquid), abs(result.heat_vapor),
                    abs(result.mass_transfer * result.latent_heat), 1.0)
        self.assertLess(abs(result.residual) / scale, 1e-9)
        self.assertGreater(result.interface_temperature, 20.22)
        self.assertLess(result.interface_temperature, 20.32)

    def test_condensation_sign_is_retained(self):
        fluid = self.closure.fluid
        Tv = 20.22
        pv = float(PropsSI("P", "T", Tv, "Q", 1, fluid)) * 1.02
        result = self.closure.evaluate(
            temperature_liquid=Tv,
            temperature_vapor=Tv,
            pressure_vapor=pv,
            distance_liquid=1e-5,
            distance_vapor=1e-5,
            area_density=2e4,
        )
        self.assertLess(result.surface_mass_flux, 0.0)
        self.assertLess(result.mass_transfer, 0.0)

    def test_zero_area_has_zero_exchange_sources(self):
        result = self.closure.evaluate(
            temperature_liquid=20.3,
            temperature_vapor=20.2,
            pressure_vapor=1e5,
            distance_liquid=1e-5,
            distance_vapor=1e-5,
            area_density=0.0,
        )
        self.assertEqual(result.heat_liquid, 0.0)
        self.assertEqual(result.heat_vapor, 0.0)
        self.assertEqual(result.surface_mass_flux, 0.0)
        self.assertEqual(result.mass_transfer, 0.0)
        self.assertEqual(result.interface_enthalpy_liquid, 0.0)
        self.assertEqual(result.interface_enthalpy_vapor, 0.0)
        self.assertEqual(result.residual, 0.0)


if __name__ == "__main__":
    unittest.main()
