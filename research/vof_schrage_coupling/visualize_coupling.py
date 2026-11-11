from pathlib import Path
import csv, json
import numpy as np
import matplotlib.pyplot as plt

root=Path(__file__).parent; out=root/'results'
frames=sorted(p for p in out.glob('frame_*.csv') if p.stem.split('_')[-1].isdigit())
N=48; vtk_names=[]; updated=[]
for p in frames:
    rows=list(csv.DictReader(p.open())); frame=int(p.stem.split('_')[-1]);
    fields={k:np.array([float(r[k]) for r in rows]).reshape(N,N) for k in ['alpha_liquid','rho_kg_m3','E_total_bookkeeping_J_m3','mdot_kg_m2_s']}
    t=float(rows[0]['y_m'])*0.0 # time is carried by the sidecar
    vtk=out/f'frame_{frame:04d}.vtk'
    with vtk.open('w') as f:
        f.write('# vtk DataFile Version 3.0\nVOF Schrage coupling\nASCII\nDATASET STRUCTURED_POINTS\n')
        f.write(f'DIMENSIONS {N+1} {N+1} 1\nORIGIN 0 0 0\nSPACING {1/N} {1/N} 1\nCELL_DATA {N*N}\n')
        for name,data in fields.items():
            f.write(f'SCALARS {name} double 1\nLOOKUP_TABLE default\n'+'\n'.join(f'{v:.16e}' for v in data.ravel(order='C'))+'\n')
    vtk_names.append(vtk.name)
    fig,axs=plt.subplots(1,2,figsize=(9,4),constrained_layout=True)
    im=axs[0].imshow(fields['alpha_liquid'],origin='lower',vmin=0,vmax=1); axs[0].set_title(f'alpha, frame {frame}'); fig.colorbar(im,ax=axs[0])
    im=axs[1].imshow(fields['mdot_kg_m2_s'],origin='lower'); axs[1].set_title('Schrage mdot [kg/m²/s]'); fig.colorbar(im,ax=axs[1])
    fig.savefig(out/f'frame_{frame:04d}.png',dpi=140); plt.close(fig)
    updated.append({'frame':frame,'vtk':vtk.name,'png':f'frame_{frame:04d}.png'})
with (out/'frames.pvd').open('w') as f:
    f.write('<?xml version="1.0"?><VTKFile type="Collection" version="0.1" byte_order="LittleEndian"><Collection>\n')
    side=json.loads((out/'sidecar.json').read_text())
    for item,fr in zip(updated,side['frames']): f.write(f' <DataSet timestep="{fr["time_s"]:.16e}" group="" part="0" file="{item["vtk"]}"/>\n')
    f.write('</Collection></VTKFile>\n')
fig,axs=plt.subplots(3,3,figsize=(10,10),constrained_layout=True)
for ax,item,fr in zip(axs.flat,updated,side['frames']):
    rows=list(csv.DictReader((out/fr['source']).open())); a=np.array([float(r['alpha_liquid']) for r in rows]).reshape(N,N); ax.imshow(a,origin='lower',vmin=0,vmax=1); ax.set_title(f"frame {item['frame']} | t={fr['time_s']:.3g}s"); ax.axis('off')
fig.savefig(out/'contact_sheet.png',dpi=150); plt.close(fig)
side['visualizations']={'frames_pvd':'frames.pvd','individual_png':len(updated),'contact_sheet':'contact_sheet.png'}
(out/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print('VTK_PVD=PASS'); print('INDIVIDUAL_PNG=PASS'); print('CONTACT_SHEET=PASS')
