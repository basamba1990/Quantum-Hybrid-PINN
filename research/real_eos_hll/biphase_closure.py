from dataclasses import dataclass
import numpy as np
from CoolProp.CoolProp import PropsSI
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[1]/'real_hydrogen_eos'))
from real_eos import RealHydrogenEOS, EOSDomainError

class ClosureError(ValueError): pass
@dataclass
class MixtureState:
    T: float; p: float; rho: float; e: float; quality_v: float; alpha_l: float; alpha_v: float; c: float; rhol: float; rhov: float; cl: float; cv: float

class EquilibriumBiphaseClosure:
    """Saturation-equilibrium closure. alpha_l is liquid volume fraction.
    rho and e determine T and quality; alpha is checked, not used to invent a
    thermodynamic state. This avoids an overdetermined rho-E-alpha inversion.
    """
    def __init__(self,fluid='ParaHydrogen'):
        self.eos=RealHydrogenEOS(fluid); self.fluid=fluid
    def at_T_quality(self,T,x):
        if not self.eos.Ttriple<T<self.eos.Tcrit: raise ClosureError('equilibrium mixture requires T below critical')
        rl=float(PropsSI('D','T',T,'Q',0,self.fluid)); rv=float(PropsSI('D','T',T,'Q',1,self.fluid)); p=float(PropsSI('P','T',T,'Q',0,self.fluid)); ul=float(PropsSI('U','T',T,'Q',0,self.fluid)); uv=float(PropsSI('U','T',T,'Q',1,self.fluid)); cl=float(PropsSI('A','T',T,'Q',0,self.fluid)); cv=float(PropsSI('A','T',T,'Q',1,self.fluid)); rho=1/((1-x)/rl+x/rv); e=(1-x)*ul+x*uv; al=(1-x)*rho/rl; av=x*rho/rv; c=1/np.sqrt(al/(rl*cl*cl)+av/(rv*cv*cv)); return MixtureState(T,p,rho,e,x,al,av,float(c),rl,rv,cl,cv)
    def from_rho_e(self,rho,e,alpha_l=None,tol_alpha=5e-4):
        if rho<=0: raise ClosureError('rho must be positive')
        lo=self.eos.Ttriple+1e-5; hi=self.eos.Tcrit-1e-5; grid=np.linspace(lo,hi,180); brackets=[]
        for a,b in zip(grid[:-1],grid[1:]):
            try:
                sa=self._at_rho_T(rho,a); sb=self._at_rho_T(rho,b)
                if (sa.e-e)*(sb.e-e)<=0: brackets.append((a,b,sa,sb))
            except ClosureError: pass
        if not brackets: raise ClosureError('rho,e has no equilibrium two-phase solution in the declared domain')
        a,b,sa,sb=brackets[0]
        for _ in range(60):
            m=.5*(a+b); sm=self._at_rho_T(rho,m)
            if (sa.e-e)*(sm.e-e)<=0: b=m; sb=sm
            else: a=m; sa=sm
        s=self._at_rho_T(rho,.5*(a+b))
        if alpha_l is not None and abs(s.alpha_l-alpha_l)>tol_alpha: raise ClosureError(f'alpha inconsistency: input={alpha_l}, equilibrium={s.alpha_l}')
        return s
    def _at_rho_T(self,rho,T):
        if not self.eos.Ttriple<T<self.eos.Tcrit: raise ClosureError('T outside coexistence')
        rl=float(PropsSI('D','T',T,'Q',0,self.fluid)); rv=float(PropsSI('D','T',T,'Q',1,self.fluid))
        if not rv<rho<rl: raise ClosureError('rho outside saturated density interval')
        x=(1/rho-1/rl)/(1/rv-1/rl); return self.at_T_quality(T,x)
