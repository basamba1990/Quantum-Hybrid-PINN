module hydrogen_state
  use eos_table
  implicit none
contains
  subroutine state_from_T_rho(T,rho,p,e,h,cp,k,mu,phase_out)
    real(8), intent(in) :: T,rho
    real(8), intent(out) :: p,e,h,cp,k,mu
    integer, intent(out) :: phase_out
    call interp_eos(T,rho,p,e,h,cp,k,mu,phase_out)
    if (phase_out == 2) error stop 'biphase state rejected by mono-phase EOS'
    if (p<=0.0d0 .or. cp<=0.0d0 .or. k<=0.0d0 .or. mu<=0.0d0) &
         error stop 'invalid mono-phase hydrogen state'
  end subroutine state_from_T_rho

  subroutine state_from_rho_e(rho,e_target,T,p,h,cp,k,mu,phase_out)
    real(8), intent(in) :: rho,e_target
    real(8), intent(out) :: T,p,h,cp,k,mu
    integer, intent(out) :: phase_out
    integer :: it,ph1,ph2,n
    real(8) :: lo,hi,emid,el,eh,pm,hm,cpm,km,mum
    logical :: found
    found=.false.
    if (rho<rg(1) .or. rho>rg(nr)) error stop 'rho outside EOS table; no extrapolation'
    do it=1,nt-1
       call interp_eos(tg(it),rho,pm,el,hm,cpm,km,mum,ph1)
       call interp_eos(tg(it+1),rho,pm,eh,hm,cpm,km,mum,ph2)
       if (ph1==ph2 .and. ph1/=2) then
          if ((e_target-el)*(e_target-eh)<=0.0d0) then
             lo=tg(it); hi=tg(it+1); found=.true.; exit
          end if
       end if
    end do
    if (.not.found) error stop 'specific energy outside mono-phase EOS domain'
    do n=1,70
       T=0.5d0*(lo+hi)
       call interp_eos(T,rho,pm,emid,hm,cpm,km,mum,phase_out)
       if (phase_out==2) error stop 'biphase bracket encountered during EOS inversion'
       if ((e_target-el)*(e_target-emid)<=0.0d0) then
          hi=T; eh=emid
       else
          lo=T; el=emid
       end if
    end do
    T=0.5d0*(lo+hi)
    call state_from_T_rho(T,rho,p,emid,h,cp,k,mu,phase_out)
  end subroutine state_from_rho_e
end module hydrogen_state
