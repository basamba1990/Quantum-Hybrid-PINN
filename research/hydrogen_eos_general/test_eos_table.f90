program test_eos_table
  use eos_table
  implicit none
  real(8) :: p,e,h,cp,k,mu
  integer :: ph
  call load_eos('parahydrogen_eos_T_rho.csv',73,121)
  call interp_eos(20.0d0,0.10d0,p,e,h,cp,k,mu,ph)
  print '(a,es16.8,a,i0)', 'vapor_or_two_phase_p=',p,' phase=',ph
  call interp_eos(20.0d0,70.0d0,p,e,h,cp,k,mu,ph)
  print '(a,es16.8,a,i0)', 'liquid_or_two_phase_p=',p,' phase=',ph
  call interp_eos(40.0d0,20.0d0,p,e,h,cp,k,mu,ph)
  print '(a,es16.8,a,i0)', 'supercritical_p=',p,' phase=',ph
  if (p<=0.0d0 .or. cp<=0.0d0 .or. k<=0.0d0 .or. mu<=0.0d0) &
       error stop 'invalid interpolated EOS state'
  print '(a)', 'STATUS=PASS'
end program test_eos_table
