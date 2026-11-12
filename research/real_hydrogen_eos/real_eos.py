from dataclasses import dataclass
from CoolProp.CoolProp import PropsSI

class EOSDomainError(ValueError): pass

@dataclass
class State:
    T: float; rho: float; p: float; u: float; h: float; phase: str; phase_code: int; quality: float|None
    cp: float|None; conductivity: float|None; viscosity: float|None

class RealHydrogenEOS:
    def __init__(self, fluid='ParaHydrogen'):
        if fluid not in ('ParaHydrogen','OrthoHydrogen'): raise ValueError('unsupported fluid')
        self.fluid=fluid; self.Ttriple=float(PropsSI('Ttriple',fluid)); self.Tcrit=float(PropsSI('Tcrit',fluid)); self.rhocrit=float(PropsSI('D','T',self.Tcrit,'P',PropsSI('Pcrit',fluid),fluid))
    def _check_T(self,T):
        if not self.Ttriple <= T <= self.Tcrit+20.0: raise EOSDomainError(f'T={T} K outside declared EOS range [{self.Ttriple},{self.Tcrit+20}] K')
    def state(self,T,rho):
        self._check_T(T)
        if rho<=0: raise EOSDomainError('rho must be positive')
        if T < self.Tcrit:
            try:
                rhol=float(PropsSI('D','T',T,'Q',0,self.fluid)); rhov=float(PropsSI('D','T',T,'Q',1,self.fluid)); ps=float(PropsSI('P','T',T,'Q',0,self.fluid))
            except Exception as e: raise EOSDomainError(f'saturation unavailable at T={T}: {e}')
            if rhov < rho < rhol:
                invrho=1.0/rho; x=(invrho-1.0/rhol)/(1.0/rhov-1.0/rhol)
                ul=float(PropsSI('U','T',T,'Q',0,self.fluid)); uv=float(PropsSI('U','T',T,'Q',1,self.fluid)); hl=float(PropsSI('H','T',T,'Q',0,self.fluid)); hv=float(PropsSI('H','T',T,'Q',1,self.fluid))
                return State(T,rho,ps,(1-x)*ul+x*uv,(1-x)*hl+x*hv,'twophase',2,x,None,None,None)
        try:
            p=float(PropsSI('P','T',T,'D',rho,self.fluid)); u=float(PropsSI('U','T',T,'D',rho,self.fluid)); h=float(PropsSI('H','T',T,'D',rho,self.fluid)); cp=float(PropsSI('C','T',T,'D',rho,self.fluid)); k=float(PropsSI('L','T',T,'D',rho,self.fluid)); mu=float(PropsSI('V','T',T,'D',rho,self.fluid)); phase=str(PropsSI('Phase','T',T,'D',rho,self.fluid))
        except Exception as e: raise EOSDomainError(f'(T,rho)=({T},{rho}) outside CoolProp domain: {e}')
        if T >= self.Tcrit: code=3; name='supercritical'
        elif rho <= rhov: code=0; name='vapor'
        elif rho >= rhol: code=1; name='liquid'
        else: code=3 if 'supercritical' in phase.lower() else 0
        if code==3 and T < self.Tcrit: name='single_phase'
        return State(T,rho,p,u,h,name,code,None,cp,k,mu)
    def pressure(self,T,rho): return self.state(T,rho).p
