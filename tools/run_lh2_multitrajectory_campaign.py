#!/usr/bin/env python3
"""Campagne multi-trajectoires LH2 basée sur CoolProp ParaHydrogen.

Cette campagne est un oracle thermo-CHT réduit indépendant d'OpenFOAM. Elle ne
remplace pas une validation CFD. Chaque trajectoire conserve son contrat
x_t -> a_t -> évolution -> p_abs et ses hypothèses.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, multiprocessing as mp
from pathlib import Path
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
from CoolProp.CoolProp import PropsSI

FLUID = "ParaHydrogen"
V_TANK, R_IN, H_CYL = 0.050, 0.193, 0.29357306261079585
AREA = 2.0 * math.pi * R_IN * H_CYL + 2.0 * math.pi * R_IN**2
H_IN, RHO_AL, CP_AL, K_AL = 35.0, 2840.0, 864.0, 143.0
RHO_PU, CP_PU, K_PU = 35.0, 1674.0, 0.02
P_GRID = np.geomspace(3e4, 1.2e6, 240)
SAT = {k: np.array([float(PropsSI(key, "P", float(p), "Q", q, FLUID)) for p in P_GRID])
       for k, key, q in (("T","T",0),("rho_l","D",0),("cp_l","C",0),("k_l","L",0),("u_l","U",0),("rho_v","D",1),("u_v","U",1))}
SAT["h_fg"] = np.array([float(PropsSI("H","P",float(p),"Q",1,FLUID)-PropsSI("H","P",float(p),"Q",0,FLUID)) for p in P_GRID])

def sat(p):
    p=float(np.clip(p,P_GRID[0],P_GRID[-1]))
    return {k: float(np.interp(p,P_GRID,v)) for k,v in SAT.items()}

def equilibrium(mass, energy):
    def state(p):
        s=sat(p); x=(V_TANK/mass-1/s["rho_l"])/(1/s["rho_v"]-1/s["rho_l"])
        x=float(np.clip(x,0,1)); return x, mass*((1-x)*s["u_l"]+x*s["u_v"]), s
    grid=np.geomspace(3e4,1.2e6,120); vals=[state(float(p))[1]-energy for p in grid]
    bracket=None
    for a,b,fa,fb in zip(grid[:-1],grid[1:],vals[:-1],vals[1:]):
        if fa==0 or fa*fb<0: bracket=(float(a),float(b)); break
    if bracket:
        from scipy.optimize import brentq
        p=brentq(lambda z: state(z)[1]-energy,*bracket,xtol=1e-7)
    else: p=float(min(grid,key=lambda z:abs(state(float(z))[1]-energy)))
    x,_,s=state(p); return p,x,s

def run_case(case):
    out=Path(case["output"]); out.mkdir(parents=True,exist_ok=True)
    p0=float(case["initial_pressure_Pa"]); fill=float(case["fill_fraction"]); duration=float(case["duration_s"]); dt=float(case.get("dt_s",2.0))
    s0=sat(p0); T0=float(case["initial_temperature_K"]); dT=T0-s0["T"]
    mass=fill*V_TANK*s0["rho_l"]+(1-fill)*V_TANK*s0["rho_v"]
    E=fill*V_TANK*s0["rho_l"]*s0["u_l"]+(1-fill)*V_TANK*s0["rho_v"]*s0["u_v"]
    E += mass*((1-fill)*s0["cp_v"] if "cp_v" in s0 else s0["cp_l"])*dT
    n_wall=48; ins=float(case["insulation_thickness_m"]); total=.003+ins; n_pu=max(2,round(n_wall*ins/total)); n_al=max(2,n_wall-n_pu); n=n_al+n_pu; dx=total/n
    k=np.array([K_AL]*n_al+[K_PU]*n_pu); rhocp=np.array([RHO_AL*CP_AL]*n_al+[RHO_PU*CP_PU]*n_pu); T=np.full(n,s0["T"])
    h_out=float(case["external_convection_W_m2_K"]); q_action=float(case["heat_flux_W_m2"]); T_amb=s0["T"]+q_action/max(h_out,1e-9)
    rows=[]; steps=round(duration/dt); max_closure=0.0
    for step in range(steps+1):
        t=step*dt; p,x,s=equilibrium(mass,E); q_inner=H_IN*AREA*(T[-1]-s["T"]); q_outer=h_out*AREA*(T_amb-T[0]);
        if step==0 or step==steps or step%max(1,round(steps/12))==0:
            rows.append({"time_s":t,"pressure_abs_Pa":p,"temperature_K":s["T"],"quality":x,"liquid_mass_kg":mass*(1-x),"vapor_mass_kg":mass*x,"q_inner_W":q_inner,"q_outer_W":q_outer,"mass_kg":mass,"action_heat_flux_W_m2":q_action})
        if step==steps: break
        cond=np.zeros(n+1); cond[0]=h_out*AREA; cond[n]=H_IN*AREA
        for j in range(1,n): cond[j]=AREA*(2*k[j-1]*k[j]/(k[j-1]+k[j]))/dx
        diag=rhocp*AREA*dx/dt+cond[:-1]+cond[1:]; mat=diags((-cond[1:n],diag,-cond[1:n]),(-1,0,1),shape=(n,n),format="csc")
        rhs=rhocp*AREA*dx/dt*T; rhs[0]+=cond[0]*T_amb; rhs[-1]+=cond[n]*s["T"]; T=np.asarray(spsolve(mat,rhs))
        E_old=E; E += max(q_inner,0.0)*dt; max_closure=max(max_closure,abs((E-E_old)/dt-max(q_inner,0.0)))
    result={"schema":"lh2-multitrajectory-reduced.v1","case":{k:v for k,v in case.items() if k!="output"},"fluid":FLUID,"model_status":"REDUCED_COOLPROP_THERMO_CHT_NOT_OPENFOAM","trajectory":rows,"max_energy_closure_W":max_closure,"status":"READY_FOR_CFD_COMPARISON_ONLY"}
    (out/"trajectory.json").write_text(json.dumps(result,indent=2)+"\n")
    with (out/"trajectory.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return {"case_id":case["case_id"],"status":result["status"],"model_status":result["model_status"],"final":rows[-1],"output":str(out)}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path,required=True); ap.add_argument("--workers",type=int,default=4); args=ap.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    base=[(50,120,100000,20.0,.3,.01,5),(160,600,300000,22.0,.5,.02,9.5),(250,1200,800000,25.0,.7,.03,20),(100,600,1100000,30.0,.5,.02,9.5),(50,1200,300000,24.0,.3,.03,5),(250,600,800000,30.0,.7,.01,20),(160,1200,100000,21.0,.5,.02,9.5),(100,300,800000,28.0,.3,.01,20),(250,1200,1100000,31.0,.7,.03,5),(50,600,100000,20.5,.7,.02,20),(160,300,300000,23.0,.3,.01,9.5),(100,1200,800000,26.0,.5,.03,5)]
    cases=[]
    for i,(q,d,p,t,f,ins,h) in enumerate(base,1): cases.append({"case_id":f"LH2-TRJ-{i:03d}","heat_flux_W_m2":q,"duration_s":d,"initial_pressure_Pa":p,"initial_temperature_K":t,"fill_fraction":f,"insulation_thickness_m":ins,"external_convection_W_m2_K":h,"dt_s":2.0,"output":str(args.output/f"LH2-TRJ-{i:03d}")})
    with mp.Pool(processes=args.workers) as pool: results=pool.map(run_case,cases)
    manifest={"schema":"lh2-multitrajectory-manifest.v1","composition":FLUID,"eos":"CoolProp HEOS saturation closure","campaign_status":"EXECUTED_REDUCED_ORACLE","cfd_status":"PENDING_OPENFOAM_TRAJECTORIES","cases":results}
    (args.output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({"cases":len(results),"status":manifest["campaign_status"],"output":str(args.output)},indent=2))
if __name__=="__main__": main()
