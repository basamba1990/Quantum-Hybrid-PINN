module mono_phase_properties
  use eos_table
  implicit none
contains
  subroutine properties_T_rho(T,rho,p,e,h,cp,k,mu,phase_out)
    real(8), intent(in) :: T,rho
    real(8), intent(out) :: p,e,h,cp,k,mu
    integer, intent(out) :: phase_out
    call interp_eos(T,rho,p,e,h,cp,k,mu,phase_out)
    if (phase_out == 2) error stop 'biphase state rejected by mono-phase interface'
    if (p<=0.0d0 .or. cp<=0.0d0 .or. k<=0.0d0 .or. mu<=0.0d0) &
         error stop 'invalid mono-phase transport properties'
  end subroutine properties_T_rho
end module mono_phase_properties
