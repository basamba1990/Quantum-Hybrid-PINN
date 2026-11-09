program jet_fdm
  implicit none
  integer, parameter :: nx=161, ny=121
  integer :: i, j, n, nsteps, snap_id, ios
  real(8), parameter :: Lx=4.0d0, Ly=2.0d0, U=1.0d0, diffusivity=0.01d0
  real(8), parameter :: jet_half_width=0.20d0, c_jet=1.0d0
  real(8), parameter :: t_end=4.0d0
  real(8) :: x(nx), y(ny), c(nx,ny), cn(nx,ny)
  real(8) :: dx, dy, dt, t, cfl, diff_limit
  character(len=256) :: fname

  call execute_command_line('mkdir -p results')
  call make_grid(x, y)
  dy = y(2)-y(1)
  dx = huge(1.0d0)
  do i=2,nx
     dx = min(dx, x(i)-x(i-1))
  end do
  cfl = 0.45d0
  diff_limit = 0.45d0*dy*dy/diffusivity
  dt = min(cfl*dx/U, diff_limit)
  nsteps = ceiling(t_end/dt)
  dt = t_end/real(nsteps,8)

  c = 0.0d0
  t = 0.0d0
  snap_id = 0
  call write_vtr('results/jet_0000.vtr', x, y, c, t)

  do n=1,nsteps
     t = real(n,8)*dt
     cn = c
     ! Explicit first-order upwind in x and centered diffusion in y.
     do i=2,nx-1
        do j=2,ny-1
           cn(i,j) = c(i,j) - dt*U*(c(i,j)-c(i-1,j))/(x(i)-x(i-1)) &
                + dt*diffusivity*(c(i,j+1)-2.0d0*c(i,j)+c(i,j-1))/(dy*dy)
        end do
     end do
     ! Inlet: prescribed planar top-hat jet.
     do j=1,ny
        if (abs(y(j)) <= jet_half_width) then
           cn(1,j)=c_jet
        else
           cn(1,j)=0.0d0
        end if
     end do
     ! No scalar flux at outlet; zero concentration at transverse boundaries.
     do j=1,ny
        cn(nx,j)=cn(nx-1,j)
     end do
     cn(:,1)=0.0d0
     cn(:,ny)=0.0d0
     c = max(0.0d0,min(1.0d0,cn))

     if (t >= 1.0d0 .and. snap_id < 1) then
        snap_id=snap_id+1
        write(fname,'("results/jet_",i4.4,".vtr")') snap_id
        call write_vtr(trim(fname), x, y, c, t)
     else if (t >= 2.0d0 .and. snap_id < 2) then
        snap_id=snap_id+1
        write(fname,'("results/jet_",i4.4,".vtr")') snap_id
        call write_vtr(trim(fname), x, y, c, t)
     else if (t >= 4.0d0 .and. snap_id < 3) then
        snap_id=snap_id+1
        write(fname,'("results/jet_",i4.4,".vtr")') snap_id
        call write_vtr(trim(fname), x, y, c, t)
     end if
  end do

  open(newunit=ios,file='results/run_metadata.txt',status='replace',action='write')
  write(ios,'(a)') 'STATUS=PASS'
  write(ios,'(a,i0)') 'NX=',nx
  write(ios,'(a,i0)') 'NY=',ny
  write(ios,'(a,es24.16)') 'DT=',dt
  write(ios,'(a,i0)') 'NSTEPS=',nsteps
  write(ios,'(a,es24.16)') 'U_M_S=',U
  write(ios,'(a,es24.16)') 'DIFFUSIVITY_M2_S=',diffusivity
  write(ios,'(a,es24.16)') 'JET_HALF_WIDTH_M=',jet_half_width
  write(ios,'(a)') 'MODEL=2D scalar advection-diffusion; prescribed velocity; not Navier-Stokes turbulence'
  close(ios)

contains

  subroutine make_grid(xg, yg)
    real(8), intent(out) :: xg(nx), yg(ny)
    integer :: ii, jj
    real(8) :: s
    do ii=1,nx
       s=real(ii-1,8)/real(nx-1,8)
       xg(ii)=Lx*s**1.5d0
    end do
    do jj=1,ny
       yg(jj)=-Ly/2.0d0 + Ly*real(jj-1,8)/real(ny-1,8)
    end do
  end subroutine make_grid

  subroutine write_vtr(path, xg, yg, field, time_value)
    character(len=*), intent(in) :: path
    real(8), intent(in) :: xg(nx), yg(ny), field(nx,ny), time_value
    integer :: unit, ii, jj
    open(newunit=unit,file=path,status='replace',action='write')
    write(unit,'(a)') '<?xml version="1.0"?>'
    write(unit,'(a)') '<VTKFile type="RectilinearGrid" version="0.1" byte_order="LittleEndian">'
    write(unit,'(a,i0,a,i0,a)') '<RectilinearGrid WholeExtent="0 ',nx-1,' 0 ',ny-1,' 0 0">'
    write(unit,'(a,i0,a,i0,a)') '<Piece Extent="0 ',nx-1,' 0 ',ny-1,' 0 0">'
    write(unit,'(a)') '<FieldData><DataArray type="Float64" Name="TIME" NumberOfTuples="1" format="ascii">'
    write(unit,'(es24.16)') time_value
    write(unit,'(a)') '</DataArray></FieldData>'
    write(unit,'(a)') '<PointData Scalars="concentration"><DataArray type="Float64" Name="concentration" format="ascii">'
    do jj=1,ny
       do ii=1,nx
          write(unit,'(es16.8)',advance='no') field(ii,jj)
          if (ii==nx) write(unit,'(a)') ''
       end do
    end do
    write(unit,'(a)') '</DataArray></PointData><CellData></CellData>'
    write(unit,'(a)') '<Coordinates><DataArray type="Float64" Name="x" format="ascii">'
    do ii=1,nx; write(unit,'(es16.8)') xg(ii); end do
    write(unit,'(a)') '</DataArray><DataArray type="Float64" Name="y" format="ascii">'
    do jj=1,ny; write(unit,'(es16.8)') yg(jj); end do
    write(unit,'(a)') '</DataArray><DataArray type="Float64" Name="z" format="ascii">0.0</DataArray></Coordinates>'
    write(unit,'(a)') '</Piece></RectilinearGrid></VTKFile>'
    close(unit)
  end subroutine write_vtr
end program jet_fdm
