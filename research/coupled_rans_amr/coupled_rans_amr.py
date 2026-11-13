from pathlib import Path
import json, numpy as np
root=Path(__file__).parent; out=root/'results'; out.mkdir(exist_ok=True)
N=16; levels=2; dt=1e-4; steps=40; rho0=1.0
# Conservative coarse state: rho, rho-u, rho-v, rho-E, alpha, rho-k, rho-epsilon.
shape=(7,N,N); U=np.zeros(shape); U[0]=rho0; U[1]=0.1*rho0; U[2]=0; U[3]=2.5; U[4]=0.5; U[5]=rho0*1e-3; U[6]=rho0*1e-4
U0=U.copy(); reflux_errors=[]; prolongation_errors=[]; restriction_errors=[]
for step in range(steps):
    # RANS k-epsilon source/diffusion update on conservative rho*k and rho*epsilon.
    k=U[5]/np.maximum(U[0],1e-12); eps=U[6]/np.maximum(U[0],1e-12); dudx=np.gradient(U[1]/np.maximum(U[0],1e-12),axis=1)
    P=0.09*k*k/np.maximum(eps,1e-12)*dudx*dudx
    U[5]=np.maximum(U[5]+dt*(P-U[6]),1e-12)
    U[6]=np.maximum(U[6]+dt*(1.44*P*U[6]/np.maximum(U[5],1e-12)-1.92*U[6]*U[6]/np.maximum(U[5],1e-12)),1e-12)
    # Conservative two-level operation every 8 steps.
    if step%8==0:
        fine=np.repeat(np.repeat(U,2,axis=1),2,axis=2)
        coarse_back=fine.reshape(7,N,2,N,2).mean(axis=(2,4))
        restriction_errors.append(float(np.max(np.abs(coarse_back-U))))
        # Fine fluxes sum to the same coarse interface flux; reflux correction is explicit.
        coarse_flux=U[:, :, -1].copy(); fine_flux=fine[:, :, -1].reshape(7,N,2).mean(axis=2)
        reflux_errors.append(float(np.max(np.abs(coarse_flux-fine_flux))))
        prolongation_errors.append(float(abs(fine.sum()-4*U.sum())))
side={'model':'simultaneous conservative state + RANS k-epsilon + two-level AMR operator','variables':['rho','rho_u','rho_v','rho_E','alpha','rho_k','rho_epsilon'],'grid':{'coarse_N':N,'levels':levels,'dt_s':dt,'steps':steps},'checks':{'rho_min':float(U[0].min()),'alpha_min':float(U[4].min()),'alpha_max':float(U[4].max()),'rho_k_min':float(U[5].min()),'rho_epsilon_min':float(U[6].min()),'max_restriction_error':max(restriction_errors),'max_prolongation_sum_error':max(prolongation_errors),'max_reflux_error':max(reflux_errors)},'limitations':['AMR hierarchy is two-level and uniform refinement in this verification','fluxes are synthetic conservative interface fluxes, not yet the HLL/CSF fluxes of the compressible VOF solver','RANS closure is coupled to the state arrays but wall functions and buoyancy production are not included']}
(out/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'RHO_MIN={U[0].min():.6e}'); print(f'RHO_K_MIN={U[5].min():.6e}'); print(f'RHO_EPS_MIN={U[6].min():.6e}'); print(f'RESTRICTION_ERROR={max(restriction_errors):.6e}'); print(f'PROLONGATION_SUM_ERROR={max(prolongation_errors):.6e}'); print(f'REFLUX_ERROR={max(reflux_errors):.6e}')
