from pathlib import Path
import sys, numpy as np
sys.path.insert(0,str(Path(__file__).parent)); sys.path.insert(0,str(Path(__file__).parents[1]/'real_hydrogen_eos')); from real_eos_hll import RealEOSHLL, TwoPhaseHLLStateError
from real_eos import EOSDomainError
from CoolProp.CoolProp import PropsSI
m=RealEOSHLL(); T=20.277; rv=PropsSI('D','T',T,'Q',1,'ParaHydrogen'); rl=PropsSI('D','T',T,'Q',0,'ParaHydrogen')
def U(rho,T,uvel):
 s=m.eos.state(T,rho); return np.array([rho,rho*uvel,0,rho*(s.u+.5*uvel*uvel)])
UL=U(.8*rv,T,.1); UR=U(.9*rv,T,.0); pl=m.primitive(UL); pr=m.primitive(UR); f=m.hll_x(UL,UR); assert abs(pl[4]-T)<1e-5 and abs(pr[4]-T)<1e-5 and np.all(np.isfinite(f)) and pl[3]>0
rho=1/(.5/rl+.5/rv); s=m.eos.state(T,rho); U2=np.array([rho,0,0,rho*s.u])
try: m.primitive(U2); raise AssertionError('two-phase state accepted')
except (TwoPhaseHLLStateError, EOSDomainError): pass
print('STATUS=PASS'); print('REAL_EOS_INVERSION=PASS'); print('HLL_FLUX_FINITE=PASS'); print('SINGLE_PHASE_GUARD=PASS')
ref=m.biphase.at_T_quality(T,.5); U7=np.array([ref.rho,0,0,ref.rho*ref.e,ref.alpha_l,ref.rho*1e-3,ref.rho*1e-4]); f7=m.hll_x7(U7,U7); assert f7.shape==(7,) and np.all(np.isfinite(f7))
print('BIPHASE_RHO_E_ALPHA=PASS'); print('HLL7_FLUX_FINITE=PASS')
