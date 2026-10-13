#!/usr/bin/env python3
"""Generate a reproducible 3-D rounded-bottom LH2 tank snappyHexMesh case.

The script only writes to the requested output directory. It does not execute
OpenFOAM or any file from an input archive.
"""
from __future__ import annotations
import argparse, math
from pathlib import Path

def point(r, z, a):
    return (r*math.cos(a), r*math.sin(a), z)

def write_stl(path: Path, radius: float, cylinder: float, dome: float, ntheta: int, nz: int):
    rings=[]
    for j in range(nz+1):
        u=j/nz; rings.append((radius*math.sin(u*math.pi/2), -dome + dome*(1-math.cos(u*math.pi/2))))
    rings += [(radius,cylinder)]
    for j in range(nz-1,-1,-1):
        u=j/nz; rings.append((radius*math.sin(u*math.pi/2), cylinder + dome*(math.cos(u*math.pi/2))))
    tris=[]
    for r0z,r1z in zip(rings,rings[1:]):
        r0,z0=r0z; r1,z1=r1z
        for i in range(ntheta):
            a=2*math.pi*i/ntheta; b=2*math.pi*(i+1)/ntheta
            if r0==0:
                c=(0,0,z0); tris.append((c,point(r1,z1,b),point(r1,z1,a)))
            elif r1==0:
                c=(0,0,z1); tris.append((c,point(r0,z0,a),point(r0,z0,b)))
            else:
                tris += [(point(r0,z0,a),point(r1,z1,a),point(r1,z1,b)),(point(r0,z0,a),point(r1,z1,b),point(r0,z0,b))]
    def facet(t):
        a,b,c=t; u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
        n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        return " facet normal 0 0 0\n  outer loop\n"+"".join(f"   vertex {p[0]:.12g} {p[1]:.12g} {p[2]:.12g}\n" for p in t)+"  endloop\n endfacet\n"
    path.write_text("solid lh2_rounded_tank\n"+"".join(facet(t) for t in tris)+"endsolid lh2_rounded_tank\n")
    return len(tris)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("output",type=Path); ap.add_argument("--radius",type=float,default=.193); ap.add_argument("--cylinder-length",type=float,default=.5491); ap.add_argument("--dome-depth",type=float,default=.10145); ap.add_argument("--cells",type=int,default=40); args=ap.parse_args()
    root=args.output; tri=root/"constant/triSurface"; sys=root/"system"; tri.mkdir(parents=True,exist_ok=True); sys.mkdir(parents=True,exist_ok=True)
    facets=write_stl(tri/"lh2_rounded_tank.stl",args.radius,args.cylinder_length,args.dome_depth,96,24)
    extent=args.radius*1.35; zmin=-args.dome_depth-.03; zmax=args.cylinder_length+args.dome_depth+.03; nx=ny=args.cells; nz=max(2,round(args.cells*(zmax-zmin)/(2*extent)))
    (sys/"blockMeshDict").write_text(f'''FoamFile {{ version 2.0; format ascii; class dictionary; object blockMeshDict; }}\nscale 1;\nvertices (({-extent} {-extent} {zmin}) ({extent} {-extent} {zmin}) ({extent} {extent} {zmin}) ({-extent} {extent} {zmin}) ({-extent} {-extent} {zmax}) ({extent} {-extent} {zmax}) ({extent} {extent} {zmax}) ({-extent} {extent} {zmax}));\nblocks ((hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1)));\nedges ();\nboundary ((outer {{ type patch; faces ((0 4 7 3) (1 2 6 5) (0 1 5 4) (3 7 6 2) (0 3 2 1) (4 5 6 7)); }}));\nmergePatchPairs ();\n''')
    (sys/"snappyHexMeshDict").write_text(f'''FoamFile {{ version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }}\ncastellatedMesh true; snap true; addLayers false;\ngeometry {{ lh2_rounded_tank.stl {{ type triSurfaceMesh; name tank; }} }}\ncastellatedMeshControls {{ maxLocalCells 200000; maxGlobalCells 1000000; minRefinementCells 10; maxLoadUnbalance 0.10; nCellsBetweenLevels 3; features (); refinementSurfaces {{ tank {{ level (2 3); }} }}; resolveFeatureAngle 30; refinementRegions {{}}; locationInMesh (0 0 0); allowFreeStandingZoneFaces true; }}\nsnapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 30; nRelaxIter 5; }}\naddLayersControls {{ relativeSizes true; layers {{}}; expansionRatio 1.0; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedianAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}\nmeshQualityControls {{ #includeEtc "caseDicts/meshQualityDict" }}\nmergeTolerance 1e-6;\n''')
    (root/"MESH_GENERATION.md").write_text(f"# Rounded-bottom 3-D mesh\n\nGeometry: radius={args.radius} m, cylindrical length={args.cylinder_length} m, dome depth={args.dome_depth} m.\nSTL facets: {facets}. Target background cells: {nx} x {ny} x {nz}.\n\nRun manually after review: `blockMesh && surfaceCheck constant/triSurface/lh2_rounded_tank.stl && snappyHexMesh -overwrite && checkMesh`.\n")
    print(root)
if __name__=='__main__': main()
