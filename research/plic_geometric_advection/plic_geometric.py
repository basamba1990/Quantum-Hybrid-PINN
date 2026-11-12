from __future__ import annotations
import math
import numpy as np


def polygon_area(poly):
    if len(poly) < 3: return 0.0
    p=np.asarray(poly,float)
    return 0.5*abs(float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1))))


def signed_area(poly):
    if len(poly) < 3: return 0.0
    p=np.asarray(poly,float)
    return 0.5*float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))


def clip_halfplane(poly, normal, offset, keep_le=True):
    """Sutherland-Hodgman clipping for n.x <= c or n.x >= c."""
    if len(poly)==0: return []
    n=np.asarray(normal,float); out=[]
    def val(p): return float(np.dot(n,p)-offset)
    def inside(v): return v <= 1e-14 if keep_le else v >= -1e-14
    for a,b in zip(poly, list(poly[1:])+[poly[0]]):
        va,vb=val(a),val(b); ina,inb=inside(va),inside(vb)
        if ina: out.append(np.asarray(a,float))
        if ina != inb:
            den=va-vb
            t=0.5 if abs(den)<1e-30 else va/den
            out.append(np.asarray(a,float)+t*(np.asarray(b,float)-np.asarray(a,float)))
    return out


def plic_polygon(alpha, normal, h=1.0, tol=1e-13):
    """Return liquid polygon in a square centered at zero with target area alpha*h²."""
    alpha=float(np.clip(alpha,0.0,1.0)); half=h/2
    square=[np.array([-half,-half]),np.array([half,-half]),np.array([half,half]),np.array([-half,half])]
    if alpha<=tol: return []
    if alpha>=1-tol: return square
    n=np.asarray(normal,float); norm=float(np.linalg.norm(n))
    if norm<1e-14: return square if alpha>=0.5 else []
    n=n/norm
    lo=float(np.min([np.dot(n,p) for p in square])); hi=float(np.max([np.dot(n,p) for p in square]))
    target=alpha*h*h
    for _ in range(80):
        mid=0.5*(lo+hi); poly=clip_halfplane(square,n,mid,True); area=polygon_area(poly)
        if area<target: lo=mid
        else: hi=mid
    return clip_halfplane(square,n,0.5*(lo+hi),True)


def face_swept_area(poly, velocity, dt, h=1.0, axis=0, positive_face=True):
    """Area of liquid crossing one face during a constant translation, exact for PLIC polygon.

    The polygon is in local cell coordinates. For u_axis>0, the right-face swept
    region is x_axis >= h/2-u_axis*dt. For u_axis<0 it is x_axis <= -h/2-|u_axis|dt.
    """
    if not poly: return 0.0
    u=float(velocity[axis]); shift=abs(u)*dt
    if shift<=0: return 0.0
    shift=min(shift,h)
    if positive_face:
        if u<=0: return 0.0
        n=np.zeros(2); n[axis]=1.0
        clipped=clip_halfplane(poly,n,h/2-shift,False)
    else:
        if u>=0: return 0.0
        n=np.zeros(2); n[axis]=1.0
        clipped=clip_halfplane(poly,n,-h/2+shift,True)
    return polygon_area(clipped)


def _directional_sweep(alpha, velocity, dt, h, axis):
    """One conservative split directional sweep; avoids x/y corner double counting."""
    ny,nx=alpha.shape; out=alpha.copy(); fx_r=np.zeros_like(alpha); fx_l=np.zeros_like(alpha); fy_t=np.zeros_like(alpha); fy_b=np.zeros_like(alpha)
    gy,gx=np.gradient(alpha,h,h)
    for j in range(ny):
        for i in range(nx):
            n=np.array([gx[j,i],gy[j,i]])
            poly=plic_polygon(alpha[j,i],n,h)
            if axis==0:
                fx_r[j,i]=face_swept_area(poly,velocity,dt,h,0,True)/(h*h)
                fx_l[j,i]=face_swept_area(poly,velocity,dt,h,0,False)/(h*h)
            else:
                fy_t[j,i]=face_swept_area(poly,velocity,dt,h,1,True)/(h*h)
                fy_b[j,i]=face_swept_area(poly,velocity,dt,h,1,False)/(h*h)
    # Outgoing/incoming fluxes are paired periodically in one direction only.
    out=alpha-fx_r-fx_l-fy_t-fy_b+np.roll(fx_r,1,axis=1)+np.roll(fx_l,-1,axis=1)+np.roll(fy_t,1,axis=0)+np.roll(fy_b,-1,axis=0)
    return np.clip(out,0.0,1.0), {'fx_right':fx_r,'fx_left':fx_l,'fy_top':fy_t,'fy_bottom':fy_b}


def geometric_advection(alpha, velocity, dt, h=1.0):
    """One conservative split PLIC geometric-advection step.

    X and Y sweeps are applied sequentially. Each sweep uses exact polygon
    clipping for its reconstructed PLIC polygon, so periodic mass is conserved
    without double-counting the diagonal swept corner.
    """
    after_x,fx=_directional_sweep(alpha,velocity,dt,h,0)
    after_y,fy=_directional_sweep(after_x,velocity,dt,h,1)
    return after_y, {'x_sweep':fx,'y_sweep':fy}
