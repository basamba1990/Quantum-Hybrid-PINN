from pathlib import Path
import csv, json, math
root=Path(__file__).parent/'results'; r=next(csv.DictReader((root/'interface_temperature.csv').open()))
assert 20.20<float(r['T_interface_K'])<20.30
assert abs(float(r['residual_W_m2']))<1e-6
assert math.isfinite(float(r['mdot_kg_m2_s']))
assert (root/'interface_temperature_residual.png').exists() and (root/'sidecar.json').exists()
print('STATUS=PASS'); print('TEMPERATURE_BRACKET=PASS'); print('ENERGY_BALANCE_RESIDUAL=PASS'); print('VISUALIZATION=PASS')
