from pathlib import Path
import argparse
import csv
import math
from CoolProp.CoolProp import PropsSI, PhaseSI

parser = argparse.ArgumentParser()
parser.add_argument('--fluid', choices=['ParaHydrogen', 'OrthoHydrogen'], default='ParaHydrogen')
parser.add_argument('--tmin', type=float, default=14.0)
parser.add_argument('--tmax', type=float, default=50.0)
parser.add_argument('--dt', type=float, default=0.5)
parser.add_argument('--rmin', type=float, default=0.05)
parser.add_argument('--rmax', type=float, default=80.0)
parser.add_argument('--nr', type=int, default=121)
args = parser.parse_args()
if args.tmin >= args.tmax or args.rmin <= 0 or args.rmin >= args.rmax:
    raise SystemExit('invalid bounds')
nt = int(round((args.tmax - args.tmin) / args.dt)) + 1
Ts = [args.tmin + i * args.dt for i in range(nt)]
rhos = [args.rmin + i * (args.rmax - args.rmin) / (args.nr - 1) for i in range(args.nr)]
out = Path(__file__).parent
name = args.fluid.lower()
path = out / f'{name}_eos_T_rho.csv'
fields = ['T_K','rho_kg_m3','p_Pa','e_J_kg','h_J_kg','cp_J_kgK','k_W_mK','mu_Pa_s','quality','phase_code']
phase_map = {'gas': 0, 'liquid': 1, 'twophase': 2, 'supercritical_gas': 3,
             'supercritical_liquid': 3, 'supercritical': 3}
with path.open('w', newline='') as f:
    f.write(f'# CoolProp={args.fluid}; independent variables T_K,rho_kg_m3; SI units\n')
    f.write(f'# bounds T=[{args.tmin},{args.tmax}] K rho=[{args.rmin},{args.rmax}] kg/m3; no extrapolation\n')
    w = csv.writer(f)
    w.writerow(fields)
    for T in Ts:
        for rho in rhos:
            vals = [PropsSI(key, 'T', T, 'D', rho, args.fluid) for key in ('P','U','H','C','L','V')]
            try:
                q = PropsSI('Q', 'T', T, 'D', rho, args.fluid)
            except Exception:
                q = -1.0
            phase = PhaseSI('T', T, 'D', rho, args.fluid).lower()
            code = phase_map.get(phase, 3 if T >= PropsSI('Tcrit', args.fluid) else 0)
            w.writerow([f'{T:.16e}', f'{rho:.16e}', *(f'{v:.16e}' for v in vals), f'{q:.16e}', code])
print(f'fluid={args.fluid}')
print(f'rows={nt*args.nr}')
print(f'Tmin_K={Ts[0]} Tmax_K={Ts[-1]}')
print(f'rhomin_kg_m3={rhos[0]} rhomax_kg_m3={rhos[-1]}')
print(f'Tcrit_K={PropsSI("Tcrit", args.fluid)} Pcrit_Pa={PropsSI("Pcrit", args.fluid)}')
print(path)
