#!/usr/bin/env python3
"""Digitize one plotted pressure curve from a NASA PDF page.

The plot crop and axis calibration are explicit; no values are guessed.
One invocation extracts one curve selected by RGB colour distance.
"""
from pathlib import Path
import argparse, csv, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw

ap=argparse.ArgumentParser(); ap.add_argument('pdf'); ap.add_argument('--page',type=int,required=True,help='1-based PDF page'); ap.add_argument('--crop',nargs=4,type=int,required=True,metavar=('X0','Y0','X1','Y1'),help='pixel crop after rasterization'); ap.add_argument('--x-pixels',nargs=2,type=float,required=True,metavar=('PX0','PX1')); ap.add_argument('--x-values',nargs=2,type=float,required=True,metavar=('X0','X1')); ap.add_argument('--y-pixels',nargs=2,type=float,required=True,metavar=('PY0','PY1')); ap.add_argument('--y-values',nargs=2,type=float,required=True,metavar=('Y0','Y1')); ap.add_argument('--line-color',default='0,0,0'); ap.add_argument('--tolerance',type=float,default=45); ap.add_argument('--dpi',type=int,default=300); ap.add_argument('--out',required=True); args=ap.parse_args()
pdf=Path(args.pdf); out=Path(args.out); out.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    prefix=Path(td)/'page'; subprocess.run(['pdftoppm','-f',str(args.page),'-l',str(args.page),'-r',str(args.dpi),'-png','-singlefile',str(pdf),str(prefix)],check=True)
    im=Image.open(str(prefix)+'.png').convert('RGB'); crop=tuple(args.crop); img=im.crop(crop); arr=np.asarray(img).astype(float)
color=np.array([float(v) for v in args.line_color.split(',')]); dist=np.sqrt(((arr-color)**2).sum(axis=2)); mask=dist<=args.tolerance
# Remove isolated single-pixel noise using a 3-column/3-row neighbour requirement.
neigh=sum(np.roll(mask,(dy,dx),(0,1)) for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)))
mask &= neigh>=1
xs=[]; ys=[]
for x in range(mask.shape[1]):
    yy=np.flatnonzero(mask[:,x])
    if yy.size: xs.append(x); ys.append(float(np.median(yy)))
if len(xs)<5: raise SystemExit('NO_CURVE_PIXELS: adjust crop, colour or tolerance')
px0,px1=args.x_pixels; xv0,xv1=args.x_values; py0,py1=args.y_pixels; yv0,yv1=args.y_values
xdata=xv0+(np.asarray(xs)-px0)*(xv1-xv0)/(px1-px0)
# Explicit top/bottom mapping: pixel py0 -> yv0, pixel py1 -> yv1.
ydata=yv0+(np.asarray(ys)-py0)*(yv1-yv0)/(py1-py0)
# Half-pixel digitization uncertainty, propagated independently to both axes.
dx=0.5*abs(xv1-xv0)/abs(px1-px0); dyv=0.5*abs(yv1-yv0)/abs(py1-py0)
with out.open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['time_or_x','pressure_or_y','x_uncertainty','y_uncertainty','source_page','pixel_x','pixel_y'])
    for a,b,p,q in zip(xdata,ydata,xs,ys): w.writerow([f'{a:.12g}',f'{b:.12g}',f'{dx:.12g}',f'{dyv:.12g}',args.page,p,q])
qc=img.copy(); d=ImageDraw.Draw(qc)
for x,y in zip(xs,ys): d.ellipse((x-1,y-1,x+1,y+1),fill=(255,0,0))
qc.save(out.with_suffix('.qc.png'))
print(f'STATUS=PASS'); print(f'POINTS={len(xs)}'); print(f'X_UNCERTAINTY={dx:.6g}'); print(f'Y_UNCERTAINTY={dyv:.6g}'); print(out)
