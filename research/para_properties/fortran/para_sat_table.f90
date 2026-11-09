module para_sat_table
  implicit none
  integer, parameter :: nmax=1000, nprop=14
  integer :: n=0
  real(8) :: tab(nmax,nprop)
contains
  subroutine load_para_table(path)
    character(len=*), intent(in) :: path
    integer :: u, ios
    character(len=512) :: line
    open(newunit=u,file=path,status='old',action='read',iostat=ios)
    if (ios /= 0) error stop 'cannot open ParaHydrogen table'
    n=0
    do
      read(u,'(A)',iostat=ios) line
      if (ios /= 0) exit
      if (len_trim(line)==0 .or. line(1:1)=='#') cycle
      n=n+1
      if (n > nmax) error stop 'table exceeds nmax'
      read(line,*,iostat=ios) tab(n,1:nprop)
      if (ios /= 0) error stop 'invalid ParaHydrogen row'
    end do
    close(u)
    if (n < 2) error stop 'not enough table rows'
  end subroutine load_para_table

  subroutine interp_para_sat(T, values)
    real(8), intent(in) :: T
    real(8), intent(out) :: values(nprop)
    integer :: k
    real(8) :: w
    if (T < tab(1,1) .or. T > tab(n,1)) error stop 'T outside ParaHydrogen table; no extrapolation'
    k=1
    do while (k < n .and. T > tab(k+1,1))
      k=k+1
    end do
    w=(T-tab(k,1))/(tab(k+1,1)-tab(k,1))
    values = (1.0d0-w)*tab(k,:) + w*tab(k+1,:)
  end subroutine interp_para_sat
end module para_sat_table
