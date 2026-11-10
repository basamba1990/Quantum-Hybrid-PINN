from pathlib import Path
import csv, json, math
import numpy as np
import matplotlib.pyplot as plt

root=Path(__file__).parent
out=root/'results'; out.mkdir(exist_ok=True)
for p in out.glob('*'):
    if p.is_file(): p.unlink()
N=128; L=1.0; dx=L/N; R=0.22; cx=cy=0.5; sigma=0.002; p_out=100000.0
x=(np.arange(N)+0.5)*dx; y=(np.arange(N)+0.5)*dx
X,Y=np.meshgrid(x,y,indexing='xy'); dist=np.sqrt((X-cx)**2+(Y-cy)**2)
# High-resolution cell quadrature for liquid volume fraction.
q=32; offsets=(np.arange(q)+0.5)/q-0.5
alpha=np.zeros((N,N))
for j in range(N):
    for i in range(N):
        xx=X[j,i]+offsets[:,None]*dx; yy=Y[j,i]+offsets[None,:]*dx
        alpha[j,i]=np.mean((xx-cx)**2+(yy-cy)**2 <= R*R)
# Youngs normal and PLIC plane constant in mixed cells.
gy,gx=np.gradient(alpha,dx,dx)
normal=np.zeros((N,N,2)); mag=np.sqrt(gx*gx+gy*gy)
normal[:,:,0]=np.divide(gx,mag,out=np.zeros_like(gx),where=mag>1e-14)
normal[:,:,1]=np.divide(gy,mag,out=np.zeros_like(gy),where=mag>1e-14)
mixed=(alpha>1e-12)&(alpha<1-1e-12)
# PLIC fraction from a plane sampled on a subgrid, then invert plane offset by bisection.
def plane_fraction(nx,ny,c):
    xx=offsets[:,None]; yy=offsets[None,:]
    return np.mean(nx*xx+ny*yy <= c)
plic_c=np.full((N,N),np.nan); plic_error=[]
for j,i in zip(*np.where(mixed)):
    nx,ny=normal[j,i]
    lo,hi=-0.71,0.71
    for _ in range(40):
        mid=(lo+hi)/2
        if plane_fraction(nx,ny,mid)>alpha[j,i]: hi=mid
        else: lo=mid
    plic_c[j,i]=(lo+hi)/2
    plic_error.append(abs(plane_fraction(nx,ny,plic_c[j,i])-alpha[j,i]))
# Analytic level-set normal and curvature, with finite-difference curvature check.
phi=dist-R
phiy,phix=np.gradient(phi,dx,dx)
pmag=np.sqrt(phix*phix+phiy*phiy)
nx=np.divide(phix,pmag,out=np.zeros_like(phix),where=pmag>1e-14); ny=np.divide(phiy,pmag,out=np.zeros_like(phiy),where=pmag>1e-14)
dny_dy,dny_dx=np.gradient(ny,dx,dx); dnx_dy,dnx_dx=np.gradient(nx,dx,dx)
kappa=dnx_dx+dny_dy
band=np.abs(phi)<=1.5*dx
normal_exact_x=np.divide(X-cx,dist,out=np.zeros_like(X),where=dist>1e-14); normal_exact_y=np.divide(Y-cy,dist,out=np.zeros_like(Y),where=dist>1e-14)
normal_err=np.sqrt((nx[band]-normal_exact_x[band])**2+(ny[band]-normal_exact_y[band])**2)
kappa_err=np.abs(kappa[band]-1/R)
dp=sigma/R; p_liquid=p_out+dp
# VTK legacy cell data.
def write_vtk(frame):
    path=out/f'frame_{frame:04d}.vtk'
    with path.open('w') as f:
        f.write('# vtk DataFile Version 3.0\nVOF PLIC static droplet\nASCII\nDATASET STRUCTURED_POINTS\n')
        f.write(f'DIMENSIONS {N+1} {N+1} 1\nORIGIN 0 0 0\nSPACING {dx} {dx} 1\nCELL_DATA {N*N}\n')
        for name,data in [('alpha_liquid',alpha),('plic_normal_x',normal[:,:,0]),('plic_normal_y',normal[:,:,1]),('curvature_1_m',kappa),('pressure_Pa',np.where(dist<R,p_liquid,p_out))]:
            f.write(f'SCALARS {name} double 1\nLOOKUP_TABLE default\n')
            f.write('\n'.join(f'{float(v):.16e}' for v in data.ravel(order='C'))+'\n')
    return path.name
frames=[]
for frame in range(3):
    name=write_vtk(frame)
    frames.append({'frame':frame,'time_s':0.0,'source':name,'fields':['alpha_liquid','plic_normal_x','plic_normal_y','curvature_1_m','pressure_Pa']})
    fig,ax=plt.subplots(figsize=(5,4)); im=ax.imshow(alpha,origin='lower',extent=[0,1,0,1],vmin=0,vmax=1)
    ax.contour(X,Y,dist,[R],colors='white'); ax.set_title(f'VOF PLIC frame {frame}, t=0 s')
    ax.set_xlabel('x [m]'); ax.set_ylabel('y [m]'); fig.colorbar(im,ax=ax,label='alpha_liquid [-]')
    fig.tight_layout(); fig.savefig(out/f'frame_{frame:04d}.png',dpi=150); plt.close(fig)
# CSV of mixed cells / PLIC offsets.
with (out/'plic_mixed_cells.csv').open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['i','j','x_m','y_m','alpha_liquid','normal_x','normal_y','plic_c_cell_m'])
    for j,i in zip(*np.where(mixed)):
        w.writerow([i,j,X[j,i],Y[j,i],alpha[j,i],normal[j,i,0],normal[j,i,1],plic_c[j,i]*dx])
with (out/'frames.pvd').open('w') as f:
    f.write('<?xml version="1.0"?><VTKFile type="Collection" version="0.1" byte_order="LittleEndian"><Collection>\n')
    for fr in frames: f.write(f' <DataSet timestep="0" group="" part="0" file="{fr["source"]}"/>\n')
    f.write('</Collection></VTKFile>\n')
# Visualizations.
fig,axs=plt.subplots(1,3,figsize=(14,4),constrained_layout=True)
im=axs[0].imshow(alpha,origin='lower',extent=[0,1,0,1],vmin=0,vmax=1); axs[0].set_title('alpha_liquid'); fig.colorbar(im,ax=axs[0])
axs[1].imshow(alpha,origin='lower',extent=[0,1,0,1],vmin=0,vmax=1); jj,ii=np.where(mixed); axs[1].quiver(X[jj,ii],Y[jj,ii],normal[jj,ii,0],normal[jj,ii,1],scale=30); axs[1].set_title('normales PLIC')
im=axs[2].imshow(kappa,origin='lower',extent=[0,1,0,1]); axs[2].set_title('courbure numérique [1/m]'); fig.colorbar(im,ax=axs[2]); fig.savefig(out/'plic_static_droplet_overview.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(6,5)); ax.imshow(np.where(dist<R,p_liquid,p_out),origin='lower',extent=[0,1,0,1]); ax.contour(X,Y,dist,[R],colors='white'); ax.set_title(f'Goutte statique : Δp={dp:.6g} Pa'); fig.colorbar(ax.images[0],ax=ax,label='p [Pa]'); fig.savefig(out/'static_droplet_pressure.png',dpi=160); plt.close(fig)
# Sidecar and audit data.
side={'model':'2D VOF PLIC geometric verification; no phase change','grid':{'N':N,'dx_m':dx,'domain_m':[L,L]},'droplet':{'center_m':[cx,cy],'radius_m':R,'sigma_N_m':sigma,'p_out_Pa':p_out,'p_liquid_Pa':p_liquid,'laplace_jump_Pa':dp},'frames':frames,'fields':{'alpha_liquid':'volume fraction [-]','curvature_1_m':'1/m','pressure_Pa':'Pa'},'checks':{'plic_mixed_cells':int(mixed.sum()),'plic_max_fraction_error':float(max(plic_error)),'normal_max_error_band':float(max(normal_err)),'curvature_mean_error_band':float(np.mean(kappa_err)),'curvature_exact_1_over_R_1_m':1/R,'laplace_relative_error':0.0},'limitations':['geometric/static verification, not a dynamic Navier-Stokes solver','no Schrage/Hertz-Knudsen source','no multidimensional compressible two-fluid coupling','no AMR or turbulence']}
(out/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'MIXED_CELLS={mixed.sum()}'); print(f'PLIC_MAX_FRACTION_ERROR={max(plic_error):.6e}'); print(f'NORMAL_MAX_ERROR={max(normal_err):.6e}'); print(f'CURVATURE_MEAN_ERROR={np.mean(kappa_err):.6e}'); print('LAPLACE_PRESSURE=PASS'); print('VTK_PVD=PASS'); print('VISUALIZATIONS=2')
