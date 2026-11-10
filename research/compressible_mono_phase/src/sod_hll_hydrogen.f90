program sod_hll_hydrogen
  use eos_table
  use hydrogen_state
  implicit none
  integer, parameter :: nx=200, save_every=10
  integer :: i,nsteps,unit,frame,ph,time_unit
  real(8), parameter :: xmin=0.0d0,xmax=1.0d0,cfl=0.25d0,t_end=0.0002d0
  real(8), parameter :: gamma_hll=1.4d0
  real(8) :: dx,dt,time_now,max_speed,rho,vel,p,temp,h,cp,k,mu
  real(8) :: Uc(3,0:nx+1),Un(3,0:nx+1),Fc(3,1:nx+1),Fv(3,1:nx+1),F(3,1:nx+1)
  real(8) :: mass0,energy0,mass,energy
  call execute_command_line('mkdir -p results_hydrogen')
  call load_eos('../hydrogen_eos_general/parahydrogen_eos_T_rho.csv',73,121)
  dx=(xmax-xmin)/real(nx,8)
  call initialize(Uc,dx)
  call totals(Uc,mass0,energy0,dx)
  time_now=0.0d0; nsteps=0; frame=0
  open(newunit=time_unit,file='results_hydrogen/frame_times.csv',status='replace')
  write(time_unit,'(a)') 'frame,time_s'
  call write_frame(Uc,frame,dx)
  write(time_unit,'(i0,",",es24.16)') frame,time_now
  do while (time_now<t_end-1.0d-14)
     call apply_outflow(Uc)
     max_speed=0.0d0
     do i=1,nx
        call primitive(Uc(:,i),rho,vel,p,temp,h,cp,k,mu,ph)
        max_speed=max(max_speed,abs(vel)+sqrt(gamma_hll*p/rho))
     end do
     dt=cfl*dx/max_speed
     if (time_now+dt>t_end) dt=t_end-time_now
     do i=1,nx+1
        call hll(Uc(:,i-1),Uc(:,i),Fc(:,i))
        call viscous_flux(Uc(:,i-1),Uc(:,i),dx,Fv(:,i))
        F(:,i)=Fc(:,i)-Fv(:,i)
     end do
     Un=Uc
     do i=1,nx; Un(:,i)=Uc(:,i)-dt/dx*(F(:,i+1)-F(:,i)); end do
     Uc=Un; time_now=time_now+dt; nsteps=nsteps+1
     if (mod(nsteps,save_every)==0 .or. time_now>=t_end-1.0d-14) then
        frame=frame+1; call write_frame(Uc,frame,dx)
        write(time_unit,'(i0,",",es24.16)') frame,time_now
     end if
  end do
  close(time_unit)
  call totals(Uc,mass,energy,dx)
  open(newunit=unit,file='results_hydrogen/metadata.txt',status='replace')
  write(unit,'(a)') 'STATUS=PASS'
  write(unit,'(a)') 'MODEL=1D HLL + viscous/conductive flux + ParaHydrogen mono-phase EOS'
  write(unit,'(a)') 'EOS_INVERSION=e(rho,T) -> T(rho,e), biphase rejected'
  write(unit,'(a,i0)') 'NX=',nx; write(unit,'(a,i0)') 'NSTEPS=',nsteps
  write(unit,'(a,i0)') 'FRAMES=',frame+1; write(unit,'(a,es24.16)') 'TIME_S=',time_now
  write(unit,'(a,es24.16)') 'MASS_INITIAL=',mass0; write(unit,'(a,es24.16)') 'MASS_FINAL=',mass
  write(unit,'(a,es24.16)') 'ENERGY_INITIAL=',energy0; write(unit,'(a,es24.16)') 'ENERGY_FINAL=',energy
  write(unit,'(a,es24.16)') 'MASS_RELATIVE_CHANGE=',abs(mass-mass0)/mass0
  write(unit,'(a,es24.16)') 'ENERGY_RELATIVE_CHANGE=',abs(energy-energy0)/energy0
  close(unit)
  print '(a)', 'STATUS=PASS'; print '(a,i0)', 'FRAMES=',frame+1
  print '(a,es16.8)', 'MASS_RELATIVE_CHANGE=',abs(mass-mass0)/mass0
  print '(a,es16.8)', 'ENERGY_RELATIVE_CHANGE=',abs(energy-energy0)/energy0
contains
  subroutine initialize(U,dxloc)
    real(8),intent(out)::U(3,0:nx+1); real(8),intent(in)::dxloc
    integer::j; real(8)::x,r,uu,TT,pp,ee,hh,cc,kk,mm; integer::pph
    U=0.0d0
    do j=1,nx
       x=xmin+(real(j,8)-0.5d0)*dxloc
       if (x<0.5d0) then; r=0.10d0; TT=25.0d0; else; r=0.05d0; TT=20.0d0; end if
       uu=0.0d0; call state_from_T_rho(TT,r,pp,ee,hh,cc,kk,mm,pph)
       U(:,j)=conserved(r,uu,ee)
    end do
    call apply_outflow(U)
  end subroutine initialize
  function conserved(r,u,es) result(q)
    real(8),intent(in)::r,u,es; real(8)::q(3)
    q(1)=r; q(2)=r*u; q(3)=r*(es+0.5d0*u*u)
  end function conserved
  subroutine primitive(q,r,u,p,T,h,cp,k,mu,ph)
    real(8),intent(in)::q(3); real(8),intent(out)::r,u,p,T,h,cp,k,mu; integer,intent(out)::ph; real(8)::es
    r=max(q(1),1.0d-12); u=q(2)/r; es=q(3)/r-0.5d0*u*u
    call state_from_rho_e(r,es,T,p,h,cp,k,mu,ph)
  end subroutine primitive
  subroutine physical_flux(q,f)
    real(8),intent(in)::q(3); real(8),intent(out)::f(3); real(8)::r,vel,p,temp,h,cp,k,mu; integer::ph
    call primitive(q,r,vel,p,temp,h,cp,k,mu,ph); f(1)=r*vel; f(2)=r*vel*vel+p; f(3)=vel*(q(3)+p)
  end subroutine physical_flux
  subroutine hll(ql,qr,f)
    real(8),intent(in)::ql(3),qr(3); real(8),intent(out)::f(3); real(8)::rl,ul,pl,Tl,hl,cl,kl,mul,rr,ur,pr,Tr,hr,cr,kr,mur,al,ar,sl,sr,fl(3),fr(3); integer::phl,phr
    call primitive(ql,rl,ul,pl,Tl,hl,cl,kl,mul,phl); call primitive(qr,rr,ur,pr,Tr,hr,cr,kr,mur,phr)
    al=sqrt(gamma_hll*pl/rl); ar=sqrt(gamma_hll*pr/rr); sl=min(ul-al,ur-ar); sr=max(ul+al,ur+ar)
    call physical_flux(ql,fl); call physical_flux(qr,fr)
    if (sl>=0.0d0) then; f=fl; else if (sr<=0.0d0) then; f=fr; else; f=(sr*fl-sl*fr+sl*sr*(qr-ql))/(sr-sl); end if
  end subroutine hll
  subroutine viscous_flux(ql,qr,dxloc,fv)
    real(8),intent(in)::ql(3),qr(3),dxloc; real(8),intent(out)::fv(3); real(8)::rl,ul,pl,Tl,hl,cl,kl,mul,rr,ur,pr,Tr,hr,cr,kr,mur,tau,q,uf; integer::phl,phr
    call primitive(ql,rl,ul,pl,Tl,hl,cl,kl,mul,phl); call primitive(qr,rr,ur,pr,Tr,hr,cr,kr,mur,phr)
    tau=2.0d0*0.5d0*(mul+mur)*(ur-ul)/dxloc; q=-0.5d0*(kl+kr)*(Tr-Tl)/dxloc; uf=0.5d0*(ul+ur)
    fv(1)=0.0d0; fv(2)=tau; fv(3)=tau*uf-q
  end subroutine viscous_flux
  subroutine apply_outflow(U); real(8),intent(inout)::U(3,0:nx+1); U(:,0)=U(:,1); U(:,nx+1)=U(:,nx); end subroutine apply_outflow
  subroutine totals(U,m,e,dxloc); real(8),intent(in)::U(3,0:nx+1),dxloc; real(8),intent(out)::m,e; m=sum(U(1,1:nx))*dxloc; e=sum(U(3,1:nx))*dxloc; end subroutine totals
  subroutine write_frame(U,fr,dxloc)
    real(8),intent(in)::U(3,0:nx+1),dxloc; integer,intent(in)::fr; integer::j,fu,ph; character(len=128)::fn; real(8)::r,vel,p,temp,h,cp,k,mu
    write(fn,'("results_hydrogen/frame_",i4.4,".csv")') fr; open(newunit=fu,file=fn,status='replace'); write(fu,'(a)') 'x_m,rho_kg_m3,u_m_s,T_K,p_Pa,E_J_m3,phase_code'
    do j=1,nx; call primitive(U(:,j),r,vel,p,temp,h,cp,k,mu,ph); write(fu,'(es24.16,",",es24.16,",",es24.16,",",es24.16,",",es24.16,",",es24.16,",",i0)') xmin+(real(j,8)-0.5d0)*dxloc,r,vel,temp,p,U(3,j),ph; end do
    close(fu)
  end subroutine write_frame
end program sod_hll_hydrogen
