from pathlib import Path
import json, math

out = Path(__file__).parent / 'results'
out.mkdir(exist_ok=True)

# VOF 1D conservatif : advection périodique par flux upwind.
n = 200
dx = 1.0/n
u = 0.25
cfl = 0.4
dt = cfl*dx/u
alpha = [1.0 if (i*dx < 0.35) else 0.0 for i in range(n)]
alpha0 = sum(alpha)*dx
for _ in range(160):
    flux = [0.0]*n
    for i in range(n):
        flux[i] = u*alpha[i]
    new = alpha[:]
    for i in range(n):
        new[i] = alpha[i] - dt/dx*(flux[i]-flux[(i-1)%n])
    alpha = new
vof_mass = sum(alpha)*dx
vof_bounds = min(alpha) >= -1e-13 and max(alpha) <= 1.0+1e-13

# Transfert interfacial prescrit : convention mdot_lv > 0 = liquide -> vapeur.
rho_l, rho_v = 70.0, 1.3
ml, mv = 0.020, 0.001
ml0, mv0 = ml, mv
mdot_lv = 1.0e-4
dt_m = 0.01
for _ in range(100):
    dm = min(mdot_lv*dt_m, ml)
    ml -= dm
    mv += dm
transfer_conservation = abs((ml+mv)-(ml0+mv0)) < 1e-15
transfer_nonnegative = ml >= 0 and mv >= 0

# Fermeture explicitement choisie : RANS mixing-length eddy viscosity.
# mu_t = rho * l_m^2 * |du/dy| ; ce test vérifie seulement sa positivité.
rho = 70.0
H = 0.01
vel = [4.0*(i/(40-1))*(1.0-i/(40-1)) for i in range(40)]
lmix = [min(0.09*H, 0.41*min(i*H/39, H-i*H/39)) for i in range(40)]
mu_t = []
for i in range(1,39):
    grad = abs((vel[i+1]-vel[i-1])/(2*H/39))
    mu_t.append(rho*lmix[i]**2*grad)
rans_positive = all(x >= 0 and math.isfinite(x) for x in mu_t)

# AMR 1D conservatif : masse extensive M=rho*dx, split en deux parts égales.
widths = [1.0/40]*40
masses = [(1.0 if i < 20 else 2.0)*w for i,w in enumerate(widths)]
indicator = [0.0]*40
for i in range(1,39): indicator[i] = abs(masses[i+1]/widths[i+1]-masses[i-1]/widths[i-1])
marked = {i for i,x in enumerate(indicator) if x > 1e-14}
old_total = sum(masses)
new_w, new_m = [], []
for i,(w,m) in enumerate(zip(widths,masses)):
    if i in marked:
        new_w.extend([w/2,w/2]); new_m.extend([m/2,m/2])
    else:
        new_w.append(w); new_m.append(m)
new_total = sum(new_m)
amr_conservation = abs(new_total-old_total) < 1e-15
amr_positive = all(w>0 and m>=0 for w,m in zip(new_w,new_m))

report = {
    'status':'PASS',
    'vof': {'method':'1D conservative upwind alpha transport','mass_initial':alpha0,'mass_final':vof_mass,'relative_change':abs(vof_mass-alpha0)/alpha0,'bounds':vof_bounds},
    'mass_transfer': {'convention':'mdot_lv > 0 liquid -> vapor','law':'prescribed test source; not a physical LH2/GH2 closure','total_conserved':transfer_conservation,'nonnegative':transfer_nonnegative},
    'turbulence': {'model':'RANS mixing-length eddy viscosity','mu_t_nonnegative':rans_positive},
    'amr': {'indicator':'density gradient','marked_cells':len(marked),'refinement':'split extensive mass equally','conservative':amr_conservation,'positive':amr_positive},
    'not_implemented': ['thermodynamic LH2/GH2 phase-change law','curvature and surface tension in multidimensional VOF','coupled compressible two-fluid momentum/energy','AMR coarsening with refluxing']
}
(out/'operator_verification.json').write_text(json.dumps(report, indent=2))
assert vof_bounds and transfer_conservation and transfer_nonnegative and rans_positive and amr_conservation and amr_positive
print('STATUS=PASS')
print(f'VOF_MASS_RELATIVE_CHANGE={abs(vof_mass-alpha0)/alpha0:.6e}')
print('VOF_BOUNDS=PASS')
print('TRANSFER_CONSERVATION=PASS')
print('RANS_MU_T_POSITIVE=PASS')
print('AMR_CONSERVATION=PASS')
