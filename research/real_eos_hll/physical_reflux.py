import numpy as np

def csf_flux(sigma,kappa,nx,ny,nvar=7):
    """Capillary stress contribution represented as an interface flux vector.
    Components: rho,rho-u,rho-v,rho-E,alpha,rho-k,rho-epsilon.
    The CSF contribution is momentum stress; energy power is u·stress and must
    be supplied by the caller through ux,uy.
    """
    f=np.zeros(nvar); f[1]=-sigma*kappa*nx; f[2]=-sigma*kappa*ny; return f

def total_interface_flux(hll,csf):
    hll=np.asarray(hll,float); csf=np.asarray(csf,float)
    if hll.shape!=csf.shape: raise ValueError('flux vectors must have same shape')
    return hll+csf

def reflux_cell(Uc, coarse_flux, fine_flux_time_integrated, dt, dx_coarse, side):
    """Apply the Berger-Colella correction at one coarse/fine interface.
    fine_flux_time_integrated is sum(dt_f * F_f) over substeps/fine faces.
    side=+1 for right face, -1 for left face.
    """
    Fc=np.asarray(coarse_flux,float); If=np.asarray(fine_flux_time_integrated,float)
    correction=side*dt/dx_coarse*(Fc-If/dt)
    Uc[:]=Uc+correction
    return correction
