# Rounded-bottom 3-D mesh

Geometry: radius=0.193 m, cylindrical length=0.5491 m, dome depth=0.10145 m.
STL facets: 9216. Target background cells: 40 x 40 x 62.

Run manually after review: `blockMesh && surfaceCheck constant/triSurface/lh2_rounded_tank.stl && snappyHexMesh -overwrite && checkMesh`.
