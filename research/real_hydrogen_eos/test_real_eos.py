from real_eos import RealHydrogenEOS, EOSDomainError

eos=RealHydrogenEOS('ParaHydrogen'); T=20.277
rhol=__import__('CoolProp.CoolProp',fromlist=['PropsSI']).PropsSI('D','T',T,'Q',0,'ParaHydrogen'); rhov=__import__('CoolProp.CoolProp',fromlist=['PropsSI']).PropsSI('D','T',T,'Q',1,'ParaHydrogen')
rho_x05=1/(0.5/rhol+0.5/rhov)
cases=[('vapor',T,0.8*rhov,0),('twophase',T,rho_x05,2),('liquid',T,1.05*rhol,1),('supercritical',float(eos.Tcrit+1.0),float(eos.rhocrit),3)]
for name,t,r,code in cases:
    s=eos.state(t,r); assert s.phase_code==code, (name,s); assert s.p>0 and s.u==s.u and s.h==s.h
    if code==2: assert 0<=s.quality<=1 and s.cp is None and s.conductivity is None and s.viscosity is None
try: eos.state(eos.Ttriple-0.01,1.0); raise AssertionError('outside-T accepted')
except EOSDomainError: pass
print('STATUS=PASS'); print('VAPOR=PASS'); print('TWOPHASE=PASS'); print('LIQUID=PASS'); print('SUPERCRITICAL=PASS'); print('NO_EXTRAPOLATION=PASS')
print(f'TTRIPLE_K={eos.Ttriple:.8f}'); print(f'TCRIT_K={eos.Tcrit:.8f}'); print(f'RHOV_KG_M3={rhov:.8e}'); print(f'RHOL_KG_M3={rhol:.8e}')
