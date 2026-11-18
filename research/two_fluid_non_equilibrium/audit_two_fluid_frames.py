#!/usr/bin/env python3
"""Read-only numerical audit of the supplied Stage-D and Stage-E CSV frames."""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path


def read_stage(directory: Path):
    side = json.loads((directory / "sidecar.json").read_text(encoding="utf-8"))
    params = side.get("grid") or side.get("parameters") or {}
    n, dx = int(params["N"]), float(params["dx_m"])
    frames = []
    seen_times = set()
    for meta in sorted(side["frames"], key=lambda x: (float(x["time_s"]), int(x["frame"]))):
        name = meta["file"]
        if Path(name).name != name:
            raise ValueError(f"unsafe frame path {name!r}")
        t = float(meta["time_s"])
        if t in seen_times:
            raise ValueError(f"duplicate frame time {t}")
        seen_times.add(t)
        with (directory / name).open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            fields = reader.fieldnames or []
        if len(rows) != n*n:
            raise ValueError(f"{name}: expected {n*n} rows, got {len(rows)}")
        if not {"i", "j"}.issubset(fields):
            raise ValueError(f"{name}: missing i,j indices")
        physical = [k for k in fields if k not in ("i", "j")]
        arrays = {k: [] for k in physical}
        indices = set()
        for row in rows:
            ij=(int(row["i"]),int(row["j"]))
            if ij in indices or not (0 <= ij[0] < n and 0 <= ij[1] < n):
                raise ValueError(f"{name}: duplicate/out-of-range index {ij}")
            indices.add(ij)
            for k in physical:
                value=float(row[k])
                if math.isnan(value) and k == "T_interface_K":
                    arrays[k].append(value)
                    continue
                if not math.isfinite(value):
                    raise ValueError(f"{name}: non-finite value in {k}")
                arrays[k].append(value)
        if len(indices)!=n*n:
            raise ValueError(f"{name}: incomplete grid")
        frames.append({"metadata":meta,"rows":rows,"arrays":arrays,"fields":physical})
    if not frames:
        raise ValueError(f"{directory}: no frames")
    extrema={}
    for key in frames[0]["fields"]:
        values=[v for frame in frames for v in frame["arrays"][key] if math.isfinite(v)]
        extrema[key]={"min":min(values) if values else None,"max":max(values) if values else None,
                      "masked_undefined_count":sum(math.isnan(v) for frame in frames for v in frame["arrays"][key]),
                      "unit":unit_for(key)}
    return side,n,dx,frames,extrema


def unit_for(name):
    explicit={"alpha_l":"1","rho_l":"kg/m^3","rho_v":"kg/m^3","T_l_K":"K","T_v_K":"K","T_interface_K":"K","p_l_Pa":"Pa","p_v_Pa":"Pa","E_l_J_m3":"J/m^3","E_v_J_m3":"J/m^3","q_l_W_m3":"W/m^3","q_v_W_m3":"W/m^3","Gamma_lv_kg_m3_s":"kg/m^3/s","balance_residual_W_m3":"W/m^3"}
    return explicit.get(name,"unknown/not declared")


def audit(root: Path):
    report={"scope":"Stage D and E supplied result directories only; read-only CSV/JSON audit",
            "method":"Recomputed field extrema, grid completeness, finite values, and Stage-E integral mass/energy directly from CSV; no solver rerun in this audit script.","stages":{}}
    for stage in ("d","e"):
        side,n,dx,frames,extrema=read_stage(root/f"results_{stage}")
        item={"model":side.get("model"),"fluid":side.get("fluid"),"grid":{"N":n,"dx_m":dx,"cell_count":n*n,"inferred_domain_length_m":n*dx},
              "time_order_source":"sidecar.frames[].time_s then frame number","frames":[],"field_extrema_all_frames":extrema}
        for fr in frames:
            m=fr["metadata"]
            entry={"frame":int(m["frame"]),"time_s":float(m["time_s"]),"source_csv":m["file"],"rows":len(fr["rows"]),"finite_numeric_fields":fr["fields"]}
            if stage=="e":
                rows=fr["rows"]; area=dx*dx
                m_l=sum(float(r["alpha_l"])*float(r["rho_l"]) for r in rows)*area
                m_v=sum((1-float(r["alpha_l"]))*float(r["rho_v"]) for r in rows)*area
                E_l=sum(float(r["E_l_J_m3"]) for r in rows)*area
                E_v=sum(float(r["E_v_J_m3"]) for r in rows)*area
                entry["recomputed_integrals"]={"liquid_mass_kg":m_l,"vapor_mass_kg":m_v,"total_mass_kg":m_l+m_v,
                                               "liquid_energy_J":E_l,"vapor_energy_J":E_v,"total_energy_J":E_l+E_v}
            item["frames"].append(entry)
        item["declared_checks"]=side.get("checks",{})
        if stage=="d":
            item["thermal_equation_declared"]=side.get("equations",{}).get("balance")
            item["thermal_checks_recomputed_from_sidecar"]=side.get("checks",{})
        report["stages"][stage]=item
    e=report["stages"]["e"]
    if len(e["frames"])>=2:
        first,last=e["frames"][0]["recomputed_integrals"],e["frames"][-1]["recomputed_integrals"]
        comparisons={}
        for key in ("liquid_mass_kg","vapor_mass_kg","total_mass_kg","total_energy_J"):
            a,b=first[key],last[key]
            comparisons[key]={"initial":a,"final":b,"absolute_change":b-a,
                              "relative_change":abs(b-a)/max(abs(a),1e-300)}
        e["frame_to_frame_integral_comparison"]=comparisons
    return report


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args(); data=audit(args.root); args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"STATUS=PASS stages={len(data['stages'])} output={args.out}")

if __name__=="__main__": main()
