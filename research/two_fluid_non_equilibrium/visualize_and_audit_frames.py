#!/usr/bin/env python3
"""Audit a Stage-D or Stage-E frame set and create deterministic PNGs.

Reads CSV/JSON outputs only; it never imports or executes solver code.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIELD_META = {
    "alpha_l": ("fraction volumique liquide", "1"),
    "rho_l": ("densité liquide reconstruite", "kg m$^{-3}$"),
    "rho_v": ("densité vapeur reconstruite", "kg m$^{-3}$"),
    "T_l_K": ("température liquide reconstruite", "K"),
    "T_v_K": ("température vapeur reconstruite", "K"),
    "T_interface_K": ("température interfaciale résolue", "K"),
    "p_l_Pa": ("pression liquide reconstruite", "Pa"),
    "p_v_Pa": ("pression vapeur reconstruite", "Pa"),
    "E_l_J_m3": ("énergie volumique liquide", "J m$^{-3}$"),
    "E_v_J_m3": ("énergie volumique vapeur", "J m$^{-3}$"),
    "q_l_W_m3": ("flux conductif volumique côté liquide", "W m$^{-3}$"),
    "q_v_W_m3": ("flux conductif volumique côté vapeur", "W m$^{-3}$"),
    "Gamma_lv_kg_m3_s": ("taux volumique de transfert de masse Schrage", "kg m$^{-3}$ s$^{-1}$"),
    "balance_residual_W_m3": ("résidu du bilan thermique", "W m$^{-3}$"),
}


def load_frames(results: Path):
    side = json.loads((results / "sidecar.json").read_text(encoding="utf-8"))
    grid = side.get("grid") or side.get("parameters") or {}
    n = int(grid["N"])
    dx = float(grid["dx_m"])
    if n <= 0 or dx <= 0:
        raise ValueError("invalid grid dimensions in sidecar")
    records, seen, fields = [], set(), None
    for meta in side["frames"]:
        name = meta["file"]
        if Path(name).name != name or name in seen:
            raise ValueError(f"unsafe or duplicate frame filename: {name!r}")
        seen.add(name)
        path = results / name
        if not path.is_file():
            raise FileNotFoundError(path)
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            rows = list(reader)
        if len(rows) != n * n:
            raise ValueError(f"{name}: expected {n*n} cells, got {len(rows)}")
        if not {"i", "j"}.issubset(headers):
            raise ValueError(f"{name}: missing grid index columns i,j")
        physical = [k for k in headers if k not in ("i", "j")]
        if fields is None:
            fields = {k: FIELD_META.get(k, (k.replace("_", " "), "unité non déclarée")) for k in physical}
        elif set(fields) != set(physical):
            raise ValueError(f"{name}: field columns differ from other frames")
        arrays = {key: np.full((n, n), np.nan) for key in fields}
        occupied = np.zeros((n, n), dtype=bool)
        for row in rows:
            i, j = int(row["i"]), int(row["j"])
            if not (0 <= i < n and 0 <= j < n) or occupied[i, j]:
                raise ValueError(f"{name}: invalid or duplicate cell index {(i,j)}")
            occupied[i, j] = True
            for key in fields:
                arrays[key][i, j] = float(row[key])
        if not occupied.all():
            raise ValueError(f"{name}: incomplete grid")
        for key, arr in arrays.items():
            if key == "T_interface_K":
                if np.isinf(arr).any() or np.isfinite(arr).sum() == 0:
                    raise ValueError(f"{name}: invalid or wholly undefined interface-temperature field")
            elif not np.isfinite(arr).all():
                raise ValueError(f"{name}: non-finite values in {key}")
        records.append({"metadata": meta, "path": path, "arrays": arrays})
    if not records:
        raise ValueError("sidecar contains no frames")
    records.sort(key=lambda r: (float(r["metadata"]["time_s"]), int(r["metadata"]["frame"])))
    if len({float(r["metadata"]["time_s"]) for r in records}) != len(records):
        raise ValueError("duplicate frame times in sidecar")
    return side, n, dx, records, fields


def scale_for(key, records):
    vals = np.concatenate([r["arrays"][key][np.isfinite(r["arrays"][key])] for r in records])
    lo, hi = float(vals.min()), float(vals.max())
    if key == "alpha_l":
        return 0.0, 1.0
    if lo == hi:
        eps = max(abs(lo) * 1e-9, 1e-12)
        return lo - eps, hi + eps
    return lo, hi


def make_figures(results: Path, out: Path):
    side, n, dx, records, fields = load_frames(results)
    out.mkdir(parents=True, exist_ok=True)
    frames_dir, contacts_dir = out / "frames", out / "contact_sheets"
    frames_dir.mkdir(exist_ok=True); contacts_dir.mkdir(exist_ok=True)
    extent = (0.0, n * dx * 1e3, 0.0, n * dx * 1e3)
    scales = {key: scale_for(key, records) for key in fields}
    stage = "stage_d" if "stage d" in side.get("model", "").lower() else "stage_e" if "stage e" in side.get("model", "").lower() else "stage_unknown"
    manifest = {
        "stage": stage,
        "title": f"{stage.upper()} — visualisations de frames issues des données fournies",
        "input_sidecar": "sidecar.json",
        "grid": {"nx": n, "ny": n, "dx_m": dx,
                 "coordinate_note": "x,y reconstruits à partir des indices i,j et dx; axes aux centres de cellules; les coordonnées ne sont pas stockées dans les CSV."},
        "frame_order_source": "sidecar.json: frames[].time_s, puis frame index; les CSV sont vérifiés par nom et dimensions.",
        "time_unit": "s, champ time_s du sidecar",
        "coordinate_unit": "mm, dérivé de dx_m; domaine affiché = N*dx",
        "fields": {}, "frames": [],
    }
    for key, (label, unit) in fields.items():
        vals = np.concatenate([r["arrays"][key][np.isfinite(r["arrays"][key])] for r in records])
        manifest["fields"][key] = {"description": label, "unit": unit,
            "min_all_frames": float(vals.min()), "max_all_frames": float(vals.max()),
            "undefined_masked_cells": int(sum(np.isnan(r["arrays"][key]).sum() for r in records)),
            "display_scale_common_across_frames": list(scales[key]),
            "unit_note": "unités reprises du nom de champ, du sidecar et/ou de l'implémentation documentée; voir rapport d'audit"}
    ncols = min(3, len(fields)); nrows = math.ceil(len(fields) / ncols)
    for rec in records:
        meta, arrays = rec["metadata"], rec["arrays"]
        fid, time_s = int(meta["frame"]), float(meta["time_s"])
        fig, axes = plt.subplots(nrows, ncols, figsize=(5.2*ncols, 4.2*nrows), squeeze=False, constrained_layout=True)
        fig.suptitle(f"{stage.upper()} — frame {fid:04d} — t = {time_s:.6g} s\nSource: {meta['file']} | axes reconstruites de i,j,dx", fontsize=14)
        for ax, (key, (label, unit)) in zip(axes.flat, fields.items()):
            lo, hi = scales[key]
            cmap = plt.get_cmap("viridis").copy(); cmap.set_bad("lightgray")
            im = ax.imshow(np.ma.masked_invalid(arrays[key].T), origin="lower", extent=extent, interpolation="nearest",
                           cmap=cmap, vmin=lo, vmax=hi, aspect="equal")
            ax.set_title(f"{label} [{unit}]"); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
            cb = fig.colorbar(im, ax=ax, shrink=.82); cb.set_label(unit)
        for ax in axes.flat[len(fields):]: ax.remove()
        frame_png = frames_dir / f"frame_{fid:04d}.png"
        fig.savefig(frame_png, dpi=160); plt.close(fig)
        manifest["frames"].append({"frame": fid, "time_s": time_s, "source_csv": meta["file"],
            "visualization": str(frame_png.relative_to(out)), "fields": list(fields),
            "field_extrema": {key: {"min": float(arr[np.isfinite(arr)].min()), "max": float(arr[np.isfinite(arr)].max()),
                                    "masked_undefined_cells": int(np.isnan(arr).sum()), "unit": fields[key][1]}
                              for key, arr in arrays.items()}})
    for key, (label, unit) in fields.items():
        cols = min(3, len(records)); rows = math.ceil(len(records) / cols)
        fig, axes = plt.subplots(rows, cols, figsize=(5.2*cols, 4.7*rows), squeeze=False, constrained_layout=True)
        lo, hi = scales[key]; images = []
        for ax, rec in zip(axes.flat, records):
            meta = rec["metadata"]
            cmap = plt.get_cmap("viridis").copy(); cmap.set_bad("lightgray")
            im = ax.imshow(np.ma.masked_invalid(rec["arrays"][key].T), origin="lower", extent=extent, interpolation="nearest",
                           cmap=cmap, vmin=lo, vmax=hi, aspect="equal")
            images.append(im)
            ax.set_title(f"Frame {int(meta['frame']):04d} | t={float(meta['time_s']):.6g} s")
            ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
        for ax in axes.flat[len(records):]: ax.remove()
        fig.suptitle(f"{key} — {label} [{unit}] — échelle commune aux frames", fontsize=13)
        fig.colorbar(images[0], ax=list(axes.flat[:len(records)]), shrink=.82, label=unit)
        fig.savefig(contacts_dir / f"contact_{key}.png", dpi=160); plt.close(fig)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True, help="folder containing sidecar.json and frames")
    parser.add_argument("--out", type=Path, required=True, help="output directory for figures and manifest")
    args = parser.parse_args()
    m = make_figures(args.results, args.out)
    print(f"STATUS=PASS stage={m['stage']} frames={len(m['frames'])} fields={len(m['fields'])} output={args.out}")

if __name__ == "__main__":
    main()
