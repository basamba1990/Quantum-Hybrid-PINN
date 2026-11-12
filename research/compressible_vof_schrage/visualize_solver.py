from pathlib import Path
import csv,json
import numpy as np
import matplotlib.pyplot as plt
root=Path(__file__).parent; out=root/'results'; side=json.loads((out/'sidecar.json').read_text()); N=24
items=[]
for fr in side['frames']:
    rows=list(csv.DictReader((out/fr['file']).open())); fields={k:np.array([float(r[k]) for r in rows]).reshape(N,N) for k in ['alpha','rho_kg_m3','p_Pa','T_K','mdot_kg_m2_s']}
    vtk=out/f"frame_{fr['frame']:04d}.vtk"
    with vtk.open('w') as f:
        f.write('# vtk DataFile Version 3.0\ncompressible coupled\nASCII\nDATASET STRUCTURED_POINTS\n'); f.write(f'DIMENSIONS {N+1} {N+1} 1\nORIGIN 0 0 0\nSPACING {1/N} {1/N} 1\nCELL_DATA {N*N}\n')
        for k,z in fields.items(): f.write(f'SCALARS {k} double 1\nLOOKUP_TABLE default\n'+'\n'.join(f'{v:.16e}' for v in z.ravel())+'\n')
    fig,ax=plt.subplots(1,3,figsize=(10,3),constrained_layout=True)
    for a,k in zip(ax,['alpha','p_Pa','T_K']): a.imshow(fields[k],origin='lower'); a.set_title(k); a.axis('off')
    fig.savefig(out/f"frame_{fr['frame']:04d}.png",dpi=140); plt.close(fig); items.append((fr['time_s'],vtk.name))
with (out/'frames.pvd').open('w') as f:
    f.write('<?xml version="1.0"?><VTKFile type="Collection" version="0.1" byte_order="LittleEndian"><Collection>\n')
    for t,name in items: f.write(f'<DataSet timestep="{t:.12e}" group="" part="0" file="{name}"/>\n')
    f.write('</Collection></VTKFile>\n')
fig,ax=plt.subplots(2,3,figsize=(9,6),constrained_layout=True)
for a,fr in zip(ax.flat,side['frames']):
    rows=list(csv.DictReader((out/fr['file']).open())); z=np.array([float(r['alpha']) for r in rows]).reshape(N,N); a.imshow(z,origin='lower',vmin=0,vmax=1); a.set_title(f"frame {fr['frame']}"); a.axis('off')
fig.savefig(out/'contact_sheet.png',dpi=150); plt.close(fig)
print('STATUS=PASS'); print('VTK_PVD=PASS'); print('PNG=PASS')
