#!/usr/bin/env python3
"""Prepare, but do not silently certify, a 100 s OpenFOAM continuation case.

The source case is copied to a new directory. The script refuses to invent a
restart time: if no written time exists, it starts explicitly from 0.
"""
from __future__ import annotations
import argparse, re, shutil
from pathlib import Path

def times(case: Path):
    out=[]
    for p in case.iterdir():
        if p.is_dir() and re.fullmatch(r"(?:0|[0-9]+(?:\.[0-9]+)?)", p.name):
            try: out.append(float(p.name))
            except ValueError: pass
    return sorted(set(out))

def replace(d: str, key: str, value: str) -> str:
    pat=rf"(^\s*{re.escape(key)}\s+)[^;]+;"
    new,n=re.subn(pat, rf"\g<1>{value};", d, count=1, flags=re.M)
    if n!=1: raise RuntimeError(f"controlDict key not found: {key}")
    return new

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("source",type=Path); ap.add_argument("output",type=Path); ap.add_argument("--end-time",type=float,default=100.0); ap.add_argument("--write-interval",type=float,default=.5); args=ap.parse_args()
    src=args.source.resolve(); dst=args.output.resolve()
    if not (src/'system/controlDict').is_file(): raise SystemExit(f"missing controlDict: {src}")
    if dst.exists(): raise SystemExit(f"refusing to overwrite existing output: {dst}")
    shutil.copytree(src,dst)
    cd=dst/'system/controlDict'; s=cd.read_text()
    available=times(dst)
    latest=max((t for t in available if t>0), default=None)
    # The previous timed-out run has no written nonzero checkpoint. Never infer one.
    restart=latest if latest is not None else 0.0
    s=replace(s,'startFrom','latestTime' if latest is not None else 'startTime')
    s=replace(s,'startTime',str(restart))
    s=replace(s,'stopAt','endTime')
    s=replace(s,'endTime',f'{args.end_time:g}')
    s=replace(s,'writeControl','adjustableRunTime')
    s=replace(s,'writeInterval',f'{args.write_interval:g}')
    cd.write_text(s)
    (dst/'RUN_PLAN.md').write_text(f'''# OpenFOAM run plan\n\n- Target horizon: `{args.end_time:g} s`\n- Start mode: `{'latestTime' if latest is not None else 'startTime'}`\n- Start time: `{restart:g} s`\n- Existing written times detected: `{available}`\n- Write interval: `{args.write_interval:g} s`\n\nThis is a prepared case, not a completed validation. Run with the OpenFOAM environment loaded and archive the full solver log, all time directories, functionObject outputs and SHA-256 manifest.\n''')
    print({'output':str(dst),'start_mode':'latestTime' if latest is not None else 'startTime','start_time':restart,'end_time':args.end_time})
if __name__=='__main__': main()
