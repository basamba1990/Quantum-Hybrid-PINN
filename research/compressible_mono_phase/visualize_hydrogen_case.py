from pathlib import Path
import csv, json, math
import matplotlib.pyplot as plt

root = Path(__file__).parent / 'results_hydrogen'
frames = sorted(p for p in root.glob('frame_*.csv') if p.stem.split('_')[-1].isdigit())
assert frames, 'no hydrogen frames'
times = {}
with (root/'frame_times.csv').open() as f:
    for r in csv.DictReader(f): times[int(r['frame'])] = float(r['time_s'])
sidecar = {'model':'1D HLL + viscous/conductive face flux + ParaHydrogen mono-phase table',
           'eos_inversion':'e(rho,T) -> T(rho,e) by mono-phase bracket and bisection',
           'biphase_policy':'reject phase_code=2', 'frames':[], 'validation':{}}
pvd=[]
all_last=None
for path in frames:
    idx=int(path.stem.split('_')[1]); rows=[]
    with path.open() as f:
        for r in csv.DictReader(f): rows.append({k:float(v) for k,v in r.items()})
    assert len(rows)==200
    assert all(math.isfinite(v) for r in rows for v in r.values())
    assert all(r['rho_kg_m3']>0 and r['T_K']>0 and r['p_Pa']>0 and r['phase_code']!=2 for r in rows)
    t=times[idx]
    sidecar['frames'].append({'frame':idx,'time_s':t,'csv':path.name,'cells':len(rows),
                              'rho_min':min(r['rho_kg_m3'] for r in rows),
                              'rho_max':max(r['rho_kg_m3'] for r in rows),
                              'T_min':min(r['T_K'] for r in rows),'T_max':max(r['T_K'] for r in rows)})
    vtk = root/f'frame_{idx:04d}.vtk'
    with vtk.open('w') as out:
        out.write('# vtk DataFile Version 3.0\nParaHydrogen compressible frame\nASCII\nDATASET STRUCTURED_POINTS\n')
        out.write('DIMENSIONS 200 1 1\nORIGIN 0 0 0\nSPACING 0.005 1 1\nPOINT_DATA 200\n')
        for key,label in [('rho_kg_m3','rho'),('u_m_s','u'),('T_K','T'),('p_Pa','p'),('E_J_m3','E')]:
            out.write(f'SCALARS {label} double 1\nLOOKUP_TABLE default\n')
            out.write('\n'.join(f"{r[key]:.16e}" for r in rows)+'\n')
    pvd.append((idx,t,vtk.name))
    all_last=rows
with (root/'hydrogen_case_sidecar.json').open('w') as f: json.dump(sidecar,f,indent=2)
with (root/'hydrogen_frames.pvd').open('w') as f:
    f.write('<?xml version="1.0"?>\n<VTKFile type="Collection" version="0.1" byte_order="LittleEndian"><Collection>\n')
    for idx,t,name in pvd: f.write(f' <DataSet timestep="{t:.16e}" group="" part="0" file="{name}"/>\n')
    f.write('</Collection></VTKFile>\n')
# plots from first/last frames
first=[]
with frames[0].open() as f:
    for r in csv.DictReader(f): first.append({k:float(v) for k,v in r.items()})
x=[r['x_m'] for r in first]
fig,axs=plt.subplots(2,1,figsize=(8,7),constrained_layout=True)
for rows,label in [(first,'initial'),(all_last,'final')]:
    axs[0].plot(x,[r['rho_kg_m3'] for r in rows],label=label)
    axs[1].plot(x,[r['T_K'] for r in rows],label=label)
axs[0].set_ylabel('rho [kg/m3]'); axs[1].set_ylabel('T [K]'); axs[1].set_xlabel('x [m]')
for ax in axs: ax.grid(True); ax.legend()
fig.savefig(root/'hydrogen_density_temperature.png',dpi=160); plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(8,7),constrained_layout=True)
for rows,label in [(first,'initial'),(all_last,'final')]:
    axs[0].plot(x,[r['u_m_s'] for r in rows],label=label)
    axs[1].plot(x,[r['p_Pa'] for r in rows],label=label)
axs[0].set_ylabel('u [m/s]'); axs[1].set_ylabel('p [Pa]'); axs[1].set_xlabel('x [m]')
for ax in axs: ax.grid(True); ax.legend()
fig.savefig(root/'hydrogen_velocity_pressure.png',dpi=160); plt.close(fig)
print('STATUS=PASS')
print(f'FRAMES={len(frames)}')
print('VTK=PRESENT')
print('PVD=PRESENT')
print('SIDECAR=PRESENT')
print('PLOTS=2')
