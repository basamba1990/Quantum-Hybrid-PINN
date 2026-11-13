from pathlib import Path
import sys, math
import numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'real_hydrogen_eos'))
from real_eos import RealHydrogenEOS, EOSDomainError
from biphase_closure import EquilibriumBiphaseClosure, ClosureError

class TwoPhaseHLLStateError(ValueError): pass

class RealEOSHLL:
    def __init__(self,fluid='ParaHydrogen'):
        self.eos=RealHydrogenEOS(fluid); self.biphase=EquilibriumBiphaseClosure(fluid); self.R=8.314462618/(2.01588e-3)
    def temperature_from_rho_u(self,rho,u):
        if rho<=0: raise EOSDomainError('rho must be positive')
        lo=self.eos.Ttriple+1e-6; hi=self.eos.Tcrit+20.0
        grid=np.linspace(lo,hi,96); samples=[]
        for T in grid:
            try:
                s=self.eos.state(float(T),rho)
                if s.phase_code==2: continue
                samples.append((T,s.u,s))
            except EOSDomainError: continue
        for (a,ua,_),(b,ub,_) in zip(samples[:-1],samples[1:]):
            if (ua-u)*(ub-u)<=0:
                for _ in range(55):
                    m=.5*(a+b); sm=self.eos.state(m,rho)
                    if sm.phase_code==2: break
                    if (ua-u)*(sm.u-u)<=0: b=m; ub=sm.u
                    else: a=m; ua=sm.u
                s=self.eos.state(.5*(a+b),rho)
                if s.phase_code==2: raise TwoPhaseHLLStateError('inversion entered coexistence')
                return s
        raise EOSDomainError(f'no single-phase T inversion for rho={rho}, u={u}')
    def primitive(self,U):
        rho=float(U[0]); ux=float(U[1]/rho); uy=float(U[2]/rho); u=float(U[3]/rho-.5*(ux*ux+uy*uy)); s=self.temperature_from_rho_u(rho,u)
        if s.phase_code==2: raise TwoPhaseHLLStateError('HLL single-fluid closure refuses two-phase state')
        # Isothermal numerical derivative is only a wave-speed safeguard; it is not a replacement for a full adiabatic sound-speed EOS.
        dr=max(rho*1e-6,1e-7)
        try: dp=(self.eos.pressure(s.T,rho+dr)-self.eos.pressure(s.T,max(rho-dr,1e-10)))/(2*dr); cs=math.sqrt(max(dp,1e-12))
        except EOSDomainError: cs=math.sqrt(max(s.p/rho,1e-12))
        return rho,ux,uy,s.p,s.T,u,cs,s
    def hll_x(self,UL,UR):
        rl,ul,vl,pl,Tl,_,cl,sl=self.primitive(UL); rr,ur,vr,pr,Tr,_,cr,sr=self.primitive(UR)
        FL=np.array([rl*ul,rl*ul*ul+pl,rl*ul*vl,(UL[3]+pl)*ul]); FR=np.array([rr*ur,rr*ur*ur+pr,rr*ur*vr,(UR[3]+pr)*ur])
        a=min(ul-cl,ur-cr); b=max(ul+cl,ur+cr)
        return FL if a>=0 else FR if b<=0 else (b*FL-a*FR+a*b*(UR-UL))/(b-a)

    def primitive7(self,U):
        rho=float(U[0]); ux=float(U[1]/rho); uy=float(U[2]/rho); e=float(U[3]/rho-.5*(ux*ux+uy*uy)); alpha=float(U[4])
        if 0.0 < alpha < 1.0:
            s=self.biphase.from_rho_e(rho,e,alpha)
            return rho,ux,uy,s.p,s.T,e,s.c,s
        rho_,ux_,uy_,p,T,e_,c,s=self.primitive(U[:4]); return rho_,ux_,uy_,p,T,e_,c,s

    def hll_x7(self,UL,UR):
        rl,ul,vl,pl,Tl,_,cl,sl=self.primitive7(UL); rr,ur,vr,pr,Tr,_,cr,sr=self.primitive7(UR)
        FL=np.array([rl*ul,rl*ul*ul+pl,rl*ul*vl,(UL[3]+pl)*ul,UL[4]*ul,UL[5]*ul,UL[6]*ul])
        FR=np.array([rr*ur,rr*ur*ur+pr,rr*ur*vr,(UR[3]+pr)*ur,UR[4]*ur,UR[5]*ur,UR[6]*ur])
        a=min(ul-cl,ur-cr); b=max(ul+cl,ur+cr)
        return FL if a>=0 else FR if b<=0 else (b*FL-a*FR+a*b*(UR-UL))/(b-a)
