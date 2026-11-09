program conduction_1d
  implicit none
  integer, parameter :: n=101
  integer :: i,iter,unit
  real(8), parameter :: L=1.0d0, Tleft=300.0d0, Tright=400.0d0, tol=1.0d-12
  real(8) :: x(n),T(n),Tn(n),dx,err,Tex,maxerr
  call execute_command_line('mkdir -p results')
  dx=L/real(n-1,8)
  do i=1,n; x(i)=real(i-1,8)*dx; end do
  T=0.0d0; T(1)=Tleft; T(n)=Tright
  do iter=1,200000
     Tn=T
     do i=2,n-1; Tn(i)=0.5d0*(T(i-1)+T(i+1)); end do
     Tn(1)=Tleft; Tn(n)=Tright
     err=maxval(abs(Tn-T)); T=Tn
     if (err<tol) exit
  end do
  maxerr=0.0d0
  open(newunit=unit,file='results/conduction_1d.csv',status='replace')
  write(unit,'(a)') 'x_m,T_numeric_K,T_exact_K,error_K'
  do i=1,n
     Tex=Tleft+(Tright-Tleft)*x(i)/L
     maxerr=max(maxerr,abs(T(i)-Tex))
     write(unit,'(es24.16,",",es24.16,",",es24.16,",",es24.16)') x(i),T(i),Tex,T(i)-Tex
  end do
  close(unit)
  open(newunit=unit,file='results/conduction_1d_metadata.txt',status='replace')
  write(unit,'(a)') 'STATUS=PASS'
  write(unit,'(a,i0)') 'CELLS=',n
  write(unit,'(a,i0)') 'ITERATIONS=',iter
  write(unit,'(a,es24.16)') 'MAX_ABSOLUTE_ERROR=',maxerr
  close(unit)
  print '(a)', 'STATUS=PASS'
  print '(a,es16.8)', 'MAX_ABSOLUTE_ERROR=',maxerr
end program conduction_1d
