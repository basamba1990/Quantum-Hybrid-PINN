from pathlib import Path
from CoolProp.CoolProp import PropsSI

out = Path(__file__).parent
Tmin, Tmax, dT = 14.0, 32.0, 0.25
rows = []
T = Tmin
while T <= Tmax + 1e-12:
    P = PropsSI('P', 'T', T, 'Q', 0, 'ParaHydrogen')
    vals = [T, P]
    for phase in (0, 1):
        for key in ('D', 'H', 'U', 'C', 'L', 'V'):
            vals.append(PropsSI(key, 'T', T, 'Q', phase, 'ParaHydrogen'))
    rows.append(vals)
    T += dT
header = 'T_K P_Pa rhoL_kg_m3 hL_J_kg uL_J_kg CpL_J_kgK kL_W_mK muL_Pa_s rhoV_kg_m3 hV_J_kg uV_J_kg CpV_J_kgK kV_W_mK muV_Pa_s'
with (out / 'para_hydrogen_sat.dat').open('w') as f:
    f.write('# CoolProp=ParaHydrogen; saturation; T range 14..32 K; SI units\n')
    f.write('# ' + header + '\n')
    for row in rows:
        f.write(' '.join(f'{v:.16e}' for v in row) + '\n')
with (out / 'para_hydrogen_sat.csv').open('w') as f:
    f.write(header + '\n')
    for row in rows:
        f.write(','.join(f'{v:.16e}' for v in row) + '\n')
print(f'rows={len(rows)}')
print(f'Tmin={rows[0][0]} Tmax={rows[-1][0]}')
print(f'Pmin_Pa={rows[0][1]} Pmax_Pa={rows[-1][1]}')
