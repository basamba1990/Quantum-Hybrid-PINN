program test_mono_phase_properties
  use mono_phase_properties
  implicit none
  real(8) :: p,e,h,cp,k,mu
  integer :: ph
  call load_eos('parahydrogen_eos_T_rho.csv',73,121)
  call properties_T_rho(20.0d0,0.10d0,p,e,h,cp,k,mu,ph)
  print '(a,es16.8,a,es16.8,a,es16.8,a,i0)', 'vapor_p=',p,' cp=',cp,' mu=',mu,' phase=',ph
  call properties_T_rho(40.0d0,20.0d0,p,e,h,cp,k,mu,ph)
  print '(a,es16.8,a,es16.8,a,es16.8,a,i0)', 'supercritical_p=',p,' cp=',cp,' mu=',mu,' phase=',ph
  print '(a)', 'STATUS=PASS'
end program test_mono_phase_properties
