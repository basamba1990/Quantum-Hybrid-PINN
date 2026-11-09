module eos_table
  implicit none
  integer, parameter :: ntmax=100, nrmax=200
  integer :: nt=0, nr=0
  real(8) :: tg(ntmax), rg(nrmax), prop(7,ntmax,nrmax)
  integer :: phase(ntmax,nrmax)
contains
  subroutine load_eos(path,nt_in,nr_in)
    character(len=*), intent(in) :: path
    integer, intent(in) :: nt_in,nr_in
    integer :: u, ios, it, ir, code
    character(len=512) :: line
    real(8) :: tval,rval,q
    nt=nt_in; nr=nr_in
    if (nt<2 .or. nt>ntmax .or. nr<2 .or. nr>nrmax) error stop 'invalid EOS dimensions'
    open(newunit=u,file=path,status='old',action='read',iostat=ios)
    if (ios/=0) error stop 'cannot open EOS table'
    read(u,'(A)',iostat=ios) line
    read(u,'(A)',iostat=ios) line
    read(u,'(A)',iostat=ios) line
    if (ios/=0) error stop 'missing EOS header'
    do it=1,nt
       do ir=1,nr
          read(u,*,iostat=ios) tval,rval,prop(1,it,ir),prop(2,it,ir), &
               prop(3,it,ir),prop(4,it,ir),prop(5,it,ir),prop(6,it,ir),q,code
          if (ios/=0) error stop 'invalid EOS data row'
          if (it==1) rg(ir)=rval
          if (ir==1) tg(it)=tval
          if (abs(tval-tg(it))>1.0d-10 .or. abs(rval-rg(ir))>1.0d-10) &
               error stop 'EOS grid is not rectangular'
          phase(it,ir)=code
       end do
    end do
    close(u)
  end subroutine load_eos

  subroutine interp_eos(T,rho,p,e,h,cp,k,mu,phase_out)
    real(8), intent(in) :: T,rho
    real(8), intent(out) :: p,e,h,cp,k,mu
    integer, intent(out) :: phase_out
    integer :: it,ir
    real(8) :: wt,wr
    if (T<tg(1) .or. T>tg(nt) .or. rho<rg(1) .or. rho>rg(nr)) &
         error stop 'T or rho outside EOS table; no extrapolation'
    it=1
    do while (it<nt-1 .and. T>tg(it+1)); it=it+1; end do
    ir=1
    do while (ir<nr-1 .and. rho>rg(ir+1)); ir=ir+1; end do
    wt=(T-tg(it))/(tg(it+1)-tg(it))
    wr=(rho-rg(ir))/(rg(ir+1)-rg(ir))
    p=bilinear(1,it,ir,wt,wr); e=bilinear(2,it,ir,wt,wr)
    h=bilinear(3,it,ir,wt,wr); cp=bilinear(4,it,ir,wt,wr)
    k=bilinear(5,it,ir,wt,wr); mu=bilinear(6,it,ir,wt,wr)
    phase_out=phase(it,ir)
  end subroutine interp_eos

  function bilinear(ip,it,ir,wt,wr) result(v)
    integer, intent(in) :: ip,it,ir
    real(8), intent(in) :: wt,wr
    real(8) :: v
    v=(1.0d0-wt)*(1.0d0-wr)*prop(ip,it,ir) &
      +wt*(1.0d0-wr)*prop(ip,it+1,ir) &
      +(1.0d0-wt)*wr*prop(ip,it,ir+1) &
      +wt*wr*prop(ip,it+1,ir+1)
  end function bilinear
end module eos_table
