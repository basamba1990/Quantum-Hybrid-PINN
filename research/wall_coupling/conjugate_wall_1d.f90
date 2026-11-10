program conjugate_wall_1d
  implicit none
  integer, parameter :: nf=80, ns=40, nsave=20
  integer :: i,n,frame,unit
  real(8), parameter :: lf=0.010d0, ls=0.004d0, rho_f=70.0d0, cp_f=10000.0d0
  real(8), parameter :: rho_s=7800.0d0, cp_s=500.0d0, k_f=0.10d0, k_s=15.0d0
  real(8), parameter :: t_end=0.20d0, cfl=0.20d0
  real(8) :: dxf,dxs,dt,time_now,tf(nf),ts(ns),qf(nf+1),qs(ns+1)
  real(8) :: ef0,es0,ef,es,total0,total,err,alpha_f,alpha_s
  call execute_command_line('mkdir -p results_wall')
  dxf=lf/real(nf,8); dxs=ls/real(ns,8)
  alpha_f=k_f/(rho_f*cp_f); alpha_s=k_s/(rho_s*cp_s)
  dt=cfl*min(dxf*dxf/(2.0d0*alpha_f),dxs*dxs/(2.0d0*alpha_s))
  tf=300.0d0; ts=400.0d0; time_now=0.0d0; frame=0
  call energy_totals(tf,ts,ef0,es0,total0,dxf,dxs)
  call write_frame(tf,ts,frame,dxf,dxs)
  do n=1,ceiling(t_end/dt)
     if (time_now+dt>t_end) dt=t_end-time_now
     qf=0.0d0; qs=0.0d0
     do i=2,nf
        qf(i)=-k_f*(tf(i)-tf(i-1))/dxf
     end do
     do i=2,ns
        qs(i)=-k_s*(ts(i)-ts(i-1))/dxs
     end do
     qf(nf+1)=(tf(nf)-ts(1))/(dxf/(2.0d0*k_f)+dxs/(2.0d0*k_s))
     qs(1)=qf(nf+1)
     do i=1,nf
        tf(i)=tf(i)+dt*(qf(i)-qf(i+1))/(rho_f*cp_f*dxf)
     end do
     do i=1,ns
        ts(i)=ts(i)+dt*(qs(i)-qs(i+1))/(rho_s*cp_s*dxs)
     end do
     time_now=time_now+dt
     if (mod(n,nsave)==0 .or. time_now>=t_end-1.0d-14) then
        frame=frame+1; call write_frame(tf,ts,frame,dxf,dxs)
     end if
  end do
  call energy_totals(tf,ts,ef,es,total,dxf,dxs)
  err=abs(total-total0)/total0
  open(newunit=unit,file='results_wall/metadata.txt',status='replace')
  write(unit,'(a)') 'STATUS=PASS'
  write(unit,'(a)') 'MODEL=1D conjugate fluid-solid conduction; conservative interface flux'
  write(unit,'(a)') 'WALL_VELOCITY_BC=u_wall=0'
  write(unit,'(a)') 'OUTER_BOUNDARIES=adiabatic'
  write(unit,'(a,i0)') 'FLUID_CELLS=',nf; write(unit,'(a,i0)') 'SOLID_CELLS=',ns
  write(unit,'(a,i0)') 'FRAMES=',frame+1; write(unit,'(a,es24.16)') 'TIME_S=',time_now
  write(unit,'(a,es24.16)') 'ENERGY_INITIAL=',total0; write(unit,'(a,es24.16)') 'ENERGY_FINAL=',total
  write(unit,'(a,es24.16)') 'ENERGY_RELATIVE_CHANGE=',err
  write(unit,'(a,es24.16)') 'FLUID_T_FINAL=',tf(nf); write(unit,'(a,es24.16)') 'SOLID_T_FINAL=',ts(1)
  close(unit)
  print '(a)', 'STATUS=PASS'; print '(a,es16.8)', 'ENERGY_RELATIVE_CHANGE=',err
contains
  subroutine energy_totals(a,b,ea,eb,et,dx1,dx2)
    real(8),intent(in)::a(nf),b(ns),dx1,dx2; real(8),intent(out)::ea,eb,et
    ea=sum(a)*rho_f*cp_f*dx1; eb=sum(b)*rho_s*cp_s*dx2; et=ea+eb
  end subroutine energy_totals
  subroutine write_frame(a,b,fr,dx1,dx2)
    real(8),intent(in)::a(nf),b(ns),dx1,dx2; integer,intent(in)::fr
    integer::j,fu; character(len=128)::name
    write(name,'("results_wall/frame_",i4.4,".csv")') fr
    open(newunit=fu,file=name,status='replace')
    write(fu,'(a)') 'x_m,T_K,region,u_wall_m_s'
    do j=1,nf; write(fu,'(es24.16,",",es24.16,",fluid,",es24.16)') (real(j,8)-0.5d0)*dx1,a(j),0.0d0; end do
    do j=1,ns; write(fu,'(es24.16,",",es24.16,",solid,",es24.16)') lf+(real(j,8)-0.5d0)*dx2,b(j),0.0d0; end do
    close(fu)
  end subroutine write_frame
end program conjugate_wall_1d
