from pathlib import Path
import csv, json
import matplotlib.pyplot as plt

root=Path(__file__).parent/'results_wall'
frames=sorted(p for p in root.glob('frame_*.csv') if p.stem.split('_')[-1].isdigit())
all_data=[]
for p in frames:
    with p.open() as f: rows=list(csv.DictReader(f))
    all_data.append((int(p.stem.split('_')[-1]),rows))
side={'model':'1D conjugate fluid-solid conduction','interface':'single conservative heat flux, equal and opposite updates','wall_velocity_bc':'u_wall=0','outer_boundaries':'adiabatic','frames':[]}
for idx,rows in all_data:
    side['frames'].append({'frame':idx,'cells':len(rows),'T_min_K':min(float(r['T_K']) for r in rows),'T_max_K':max(float(r['T_K']) for r in rows),'csv':f'frame_{idx:04d}.csv'})
json.dump(side,(root/'wall_case_sidecar.json').open('w'),indent=2)
fig,ax=plt.subplots(figsize=(8,4.5))
for idx,rows in [all_data[0],all_data[-1]]:
    x=[float(r['x_m']) for r in rows]; temp=[float(r['T_K']) for r in rows]
    ax.plot(x,temp,label=f'frame {idx}')
ax.axvline(0.010,color='k',ls='--',label='fluid/solid interface')
ax.set_xlabel('x [m]'); ax.set_ylabel('T [K]'); ax.grid(True); ax.legend()
fig.tight_layout(); fig.savefig(root/'wall_temperature.png',dpi=160); plt.close(fig)
print('STATUS=PASS')
print(f'FRAMES={len(frames)}')
print('SIDECAR=PRESENT')
print('PLOT=PRESENT')
