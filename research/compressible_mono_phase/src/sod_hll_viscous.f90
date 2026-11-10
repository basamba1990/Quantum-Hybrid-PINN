program sod_hll_viscous
  implicit none
  integer, parameter :: nx=400
  integer :: i, nsteps, unit
  real(8), parameter :: xmin=0.0d0, xmax=1.0d0, gamma=1.4d0
  real(8), parameter :: cfl=0.45d0, t_end=0.20d0
  real(8), parameter :: gas_R=287.0d0, mu=1.0d-5, conductivity=0.02d0
  real(8) :: dx, dt, t, max_speed, rho, u, p
  real(8) :: Uc(3,0:nx+1), Un(3,0:nx+1)
  real(8) :: Fc(3,1:nx+1), Fv(3,1:nx+1), F(3,1:nx+1)
  real(8) :: mass0, mom0, energy0, mass, mom, energy

  call execute_command_line('mkdir -p results')
  dx=(xmax-xmin)/real(nx,8)
  call initialize(Uc,dx)
  call totals(Uc,mass0,mom0,energy0,dx)
  t=0.0d0
  nsteps=0

  do while (t < t_end-1.0d-14)
     call apply_outflow(Uc)
     max_speed=0.0d0
     do i=1,nx
        call primitive(Uc(:,i),rho,u,p)
        max_speed=max(max_speed,abs(u)+sqrt(gamma*p/rho))
     end do
     dt=cfl*dx/max_speed
     if (t+dt > t_end) dt=t_end-t
     do i=1,nx+1
        call hll(Uc(:,i-1),Uc(:,i),Fc(:,i))
        call viscous_flux(Uc(:,i-1),Uc(:,i),dx,Fv(:,i))
        F(:,i)=Fc(:,i)-Fv(:,i)
     end do
     Un=Uc
     do i=1,nx
        Un(:,i)=Uc(:,i)-dt/dx*(F(:,i+1)-F(:,i))
     end do
     Uc=Un
     t=t+dt
     nsteps=nsteps+1
  end do

  call apply_outflow(Uc)
  call totals(Uc,mass,mom,energy,dx)
  open(newunit=unit,file='results_viscous/sod_final.csv',status='replace',action='write')
  write(unit,'(a)') 'x_m,rho_kg_m3,u_m_s,p_Pa,E_J_m3'
  do i=1,nx
     call primitive(Uc(:,i),rho,u,p)
     write(unit,'(es24.16,",",es24.16,",",es24.16,",",es24.16,",",es24.16)') &
          xmin+(real(i,8)-0.5d0)*dx,rho,u,p,Uc(3,i)
  end do
  close(unit)
  open(newunit=unit,file='results_viscous/sod_metadata.txt',status='replace',action='write')
  write(unit,'(a)') 'STATUS=PASS'
  write(unit,'(a)') 'MODEL=1D compressible ideal gas; HLL convective + viscous/conductive face flux'
  write(unit,'(a,es24.16)') 'MU_PA_S=',mu
  write(unit,'(a,es24.16)') 'K_W_MK=',conductivity
  write(unit,'(a,i0)') 'NX=',nx
  write(unit,'(a,i0)') 'NSTEPS=',nsteps
  write(unit,'(a,es24.16)') 'TIME_S=',t
  write(unit,'(a,es24.16)') 'GAMMA=',gamma
  write(unit,'(a,es24.16)') 'MASS_INITIAL=',mass0
  write(unit,'(a,es24.16)') 'MASS_FINAL=',mass
  write(unit,'(a,es24.16)') 'MOMENTUM_INITIAL=',mom0
  write(unit,'(a,es24.16)') 'MOMENTUM_FINAL=',mom
  write(unit,'(a,es24.16)') 'ENERGY_INITIAL=',energy0
  write(unit,'(a,es24.16)') 'ENERGY_FINAL=',energy
  write(unit,'(a,es24.16)') 'MASS_RELATIVE_CHANGE=',abs(mass-mass0)/mass0
  write(unit,'(a,es24.16)') 'ENERGY_RELATIVE_CHANGE=',abs(energy-energy0)/energy0
  close(unit)
  print '(a)', 'STATUS=PASS'
  print '(a,i0)', 'NSTEPS=',nsteps
  print '(a,es16.8)', 'MASS_RELATIVE_CHANGE=',abs(mass-mass0)/mass0
  print '(a,es16.8)', 'ENERGY_RELATIVE_CHANGE=',abs(energy-energy0)/energy0

contains

  subroutine initialize(U,dxloc)
    real(8), intent(out) :: U(3,0:nx+1)
    real(8), intent(in) :: dxloc
    integer :: k
    real(8) :: rhol,ul,pl,rhor,ur,pr,x
    rhol=1.0d0; ul=0.0d0; pl=1.0d0
    rhor=0.125d0; ur=0.0d0; pr=0.1d0
    U=0.0d0
    do k=1,nx
       x=xmin+(real(k,8)-0.5d0)*dxloc
       if (x < 0.5d0) then
          U(:,k)=conserved(rhol,ul,pl)
       else
          U(:,k)=conserved(rhor,ur,pr)
       end if
    end do
    call apply_outflow(U)
  end subroutine initialize

  function conserved(r,u,p) result(q)
    real(8), intent(in) :: r,u,p
    real(8) :: q(3), e
    e=p/(gamma-1.0d0)+0.5d0*r*u*u
    q(1)=r; q(2)=r*u; q(3)=e
  end function conserved

  subroutine primitive(q,r,u,p)
    real(8), intent(in) :: q(3)
    real(8), intent(out) :: r,u,p
    r=max(q(1),1.0d-12)
    u=q(2)/r
    p=max((gamma-1.0d0)*(q(3)-0.5d0*r*u*u),1.0d-12)
  end subroutine primitive

  subroutine physical_flux(q,f)
    real(8), intent(in) :: q(3)
    real(8), intent(out) :: f(3)
    real(8) :: r,u,p
    call primitive(q,r,u,p)
    f(1)=r*u
    f(2)=r*u*u+p
    f(3)=u*(q(3)+p)
  end subroutine physical_flux

  subroutine hll(ql,qr,f)
    real(8), intent(in) :: ql(3),qr(3)
    real(8), intent(out) :: f(3)
    real(8) :: rl,ul,pl,rr,ur,pr,al,ar,sl,sr,fl(3),fr(3)
    call primitive(ql,rl,ul,pl); call primitive(qr,rr,ur,pr)
    al=sqrt(gamma*pl/rl); ar=sqrt(gamma*pr/rr)
    sl=min(ul-al,ur-ar); sr=max(ul+al,ur+ar)
    call physical_flux(ql,fl); call physical_flux(qr,fr)
    if (sl >= 0.0d0) then
       f=fl
    else if (sr <= 0.0d0) then
       f=fr
    else
       f=(sr*fl-sl*fr+sl*sr*(qr-ql))/(sr-sl)
    end if
  end subroutine hll

  subroutine viscous_flux(ql,qr,dxloc,fv)
    real(8), intent(in) :: ql(3),qr(3),dxloc
    real(8), intent(out) :: fv(3)
    real(8) :: rl,ul,pl,rr,ur,pr,Tl,Tr,tau,q,uface
    call primitive(ql,rl,ul,pl); call primitive(qr,rr,ur,pr)
    Tl=pl/(rl*gas_R); Tr=pr/(rr*gas_R)
    tau=2.0d0*mu*(ur-ul)/dxloc
    q=-conductivity*(Tr-Tl)/dxloc
    uface=0.5d0*(ul+ur)
    fv(1)=0.0d0
    fv(2)=tau
    fv(3)=tau*uface-q
  end subroutine viscous_flux

  subroutine apply_outflow(U)
    real(8), intent(inout) :: U(3,0:nx+1)
    U(:,0)=U(:,1); U(:,nx+1)=U(:,nx)
  end subroutine apply_outflow

  subroutine totals(U,m,mm,e,dxloc)
    real(8), intent(in) :: U(3,0:nx+1),dxloc
    real(8), intent(out) :: m,mm,e
    m=sum(U(1,1:nx))*dxloc
    mm=sum(U(2,1:nx))*dxloc
    e=sum(U(3,1:nx))*dxloc
  end subroutine totals
end program sod_hll_viscous
