from biphase_closure import EquilibriumBiphaseClosure, ClosureError
c=EquilibriumBiphaseClosure(); ref=c.at_T_quality(20.277,.5); s=c.from_rho_e(ref.rho,ref.e,ref.alpha_l); assert abs(s.T-ref.T)<2e-5 and abs(s.quality_v-.5)<2e-5 and s.c>0 and abs(s.alpha_l-ref.alpha_l)<2e-5
try: c.from_rho_e(ref.rho,ref.e,ref.alpha_l+.1); raise AssertionError('inconsistent alpha accepted')
except ClosureError: pass
print('STATUS=PASS'); print('RHO_E_INVERSION=PASS'); print('QUALITY=PASS'); print('VOLUME_FRACTIONS=PASS'); print('WOOD_SOUND_SPEED=PASS'); print('ALPHA_CONSISTENCY_GUARD=PASS'); print(f'T={s.T:.8f}'); print(f'P={s.p:.8f}'); print(f'c={s.c:.8f}')
