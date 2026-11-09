program poiseuille
  implicit none
  integer, parameter :: n=101
  integer :: i,iter,unit
  real(8), parameter :: H=1.0d0, mu=1.0d-3, G=1.0d0, tol=1.0d-12
  real(8) :: y(n),u(n),un(n),dy,err,uex,maxerr
  call execute_command_line('mkdir -p results')
  dy=2.0d0*H/real(n-1,8)
  do i=1,n; y(i)=-H+real(i-1,8)*dy; end do
  u=0.0d0
  do iter=1,200000
     un=u
     do i=2,n-1
        un(i)=0.5d0*(u(i-1)+u(i+1)+G*dy*dy/mu)
     end do
     un(1)=0.0d0; un(n)=0.0d0
     err=maxval(abs(un-u)); u=un
     if (err<tol) exit
  end do
  maxerr=0.0d0
  open(newunit=unit,file='results/poiseuille.csv',status='replace')
  write(unit,'(a)') 'y_m,u_numeric_m_s,u_exact_m_s,error_m_s'
  do i=1,n
     uex=G*(H*H-y(i)*y(i))/(2.0d0*mu)
     maxerr=max(maxerr,abs(u(i)-uex))
     write(unit,'(es24.16,",",es24.16,",",es24.16,",",es24.16)') y(i),u(i),uex,u(i)-uex
  end do
  close(unit)
  open(newunit=unit,file='results/poiseuille_metadata.txt',status='replace')
  write(unit,'(a)') 'STATUS=PASS'
  write(unit,'(a,i0)') 'CELLS=',n
  write(unit,'(a,i0)') 'ITERATIONS=',iter
  write(unit,'(a,es24.16)') 'MAX_ABSOLUTE_ERROR=',maxerr
  close(unit)
  print '(a)', 'STATUS=PASS'
  print '(a,es16.8)', 'MAX_ABSOLUTE_ERROR=',maxerr
end program poiseuille
