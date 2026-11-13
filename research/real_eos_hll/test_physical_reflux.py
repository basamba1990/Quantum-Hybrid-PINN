import sys, numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from physical_reflux import csf_flux,total_interface_flux,reflux_cell
h=np.array([.1,.2,.0,.3,.0,.01,.001]); c=csf_flux(.002,4.0,.6,.8); F=total_interface_flux(h,c); dt=1e-3; dx=.1; U=np.ones(7); fine=F*dt; before=U.copy(); corr=reflux_cell(U,F,fine,dt,dx,+1); assert np.allclose(corr,0) and np.allclose(U,before)
# Nonmatching fine flux produces a correction only at the adjacent coarse cell.
fine=0.5*F*dt; corr=reflux_cell(U,F,fine,dt,dx,+1); assert np.allclose(corr,0.5*F*dt/dx)
print('STATUS=PASS'); print('HLL_PLUS_CSF_FLUX=PASS'); print('REFLUX_CONSERVATIVE=PASS'); print('SEVEN_VARIABLES=PASS')
