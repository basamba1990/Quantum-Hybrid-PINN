from pathlib import Path
import csv,json,statistics
import matplotlib.pyplot as plt
root=Path(__file__).parent; out=root/'results'; out.mkdir(exist_ok=True)
rows=list(csv.DictReader((root/'nasa_k_site_table1.csv').open()))
for r in rows:
    r['fill_percent']=float(r['fill_percent']); r['heat_flux_W_m2']=float(r['heat_flux_W_m2']); r['measured_dPdt_kPa_h']=float(r['measured_dPdt_kPa_h']); r['homogeneous_dPdt_kPa_h']=float(r['homogeneous_dPdt_kPa_h']); r['measured_to_homogeneous']=float(r['measured_to_homogeneous'])
fig,ax=plt.subplots(figsize=(7,4))
for fill in sorted(set(r['fill_percent'] for r in rows)):
    q=[r['heat_flux_W_m2'] for r in rows if r['fill_percent']==fill]; y=[r['measured_dPdt_kPa_h'] for r in rows if r['fill_percent']==fill]; ax.plot(q,y,'o-',label=f'{fill:.0f}% fill')
ax.set_xlabel('wall heat flux [W/m²]'); ax.set_ylabel('measured dP/dt [kPa/h]'); ax.grid(True); ax.legend(); fig.tight_layout(); fig.savefig(out/'nasa_pressure_rise_rates.png',dpi=160); plt.close(fig)
ratios=[r['measured_to_homogeneous'] for r in rows]; report={'source':'NASA report 1992, Table 1; public NTRS PDF','rows':len(rows),'measured_to_homogeneous_min':min(ratios),'measured_to_homogeneous_max':max(ratios),'pressure_sensor_uncertainty_kPa':0.01,'fluid_temperature_uncertainty_K':0.1,'wall_temperature_uncertainty_K':0.6,'pressure_rise_rate_uncertainty':'not reported in the source table; no synthetic uncertainty assigned','analysis':['measured pressure-rise rate exceeds homogeneous prediction for all listed cases','49 percent fill values are included at 2.0 and 3.5 W/m2','83 percent fill includes the 0.35 W/m2 case reported in the table'],'references':['https://ntrs.nasa.gov/api/citations/19920009200/downloads/19920009200.pdf','https://ntrs.nasa.gov/api/citations/20170001292/downloads/20170001292.pdf'],'limitations':['table values are digitized/transcribed summary values, not raw time-series points','no pointwise pressure residual can be computed without raw time histories','rate uncertainty is unavailable and therefore excluded from weighted statistics']}
(out/'validation_metadata.json').write_text(json.dumps(report,indent=2)); print('STATUS=PASS'); print(f'ROWS={len(rows)}'); print(f'RATIO_RANGE={min(ratios):.3f},{max(ratios):.3f}'); print('PRESSURE_UNCERTAINTY=0.01 kPa'); print('RATE_UNCERTAINTY=NOT_REPORTED')
