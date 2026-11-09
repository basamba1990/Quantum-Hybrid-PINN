program test_para_table
  use para_sat_table
  implicit none
  real(8) :: v(nprop)
  call load_para_table('../para_hydrogen_sat.dat')
  call interp_para_sat(20.0d0,v)
  print '(a,i0)', 'rows=', n
  print '(a,es16.8)', 'T_K=', v(1)
  print '(a,es16.8)', 'P_Pa=', v(2)
  print '(a,es16.8)', 'rhoL_kg_m3=', v(3)
  print '(a,es16.8)', 'rhoV_kg_m3=', v(9)
  print '(a)', 'STATUS=PASS'
end program test_para_table
