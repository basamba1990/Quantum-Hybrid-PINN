# Prototype FDM Fortran90 — jet scalaire sur maillage non uniforme

## Position exacte

Ce projet reproduit **l’idée visible dans les captures** : code Fortran90, différences finies, maillage non uniforme et visualisation ParaView. Le code original n’a pas été fourni. Le fichier `pasted_content.txt` contient un cahier des charges d’audit de ZIP, pas ce code source.

Le prototype livré ici est volontairement borné : il résout le transport diffusif d’un scalaire injecté par un jet plan dans un écoulement uniforme prescrit :

```text
∂c/∂t + U ∂c/∂x = D ∂²c/∂y²
```

Il ne résout pas Navier–Stokes, la turbulence, la pression, la phase LH₂/GH₂, l’ortho/para-hydrogène, ni le changement de phase. Il ne doit donc pas être appelé « solveur CFD complet » ou « validation industrielle ».

## Exécution

```bash
gfortran -std=f2008 -Wall -Wextra -O2 src/jet_fdm.f90 -o jet_fdm
./jet_fdm
python3 validation/validate_vtk.py
```

Les sorties sont des fichiers VTK XML `RectilinearGrid` (`.vtr`) directement ouvrables dans ParaView. Ouvrir `results/jet.pvd` après génération du manifeste :

```bash
python3 validation/validate_vtk.py
paraview results/jet.pvd
```

Dans ParaView : `Color By → concentration`, puis `Play` pour animer les temps.

## Maillage et schéma

Le domaine est `[0, 4] × [-1, 1]`. Le maillage possède `161 × 121` points. La coordonnée `x` est non uniforme :

```text
x_i = L_x [ (i-1)/(N_x-1) ]^1.5
```

La résolution est explicite : amont amont par différence amont en `x`, diffusion centrée en `y`. Le pas de temps est choisi à partir des limites CFL et diffusion. Les valeurs numériques sont celles enregistrées dans `results/run_metadata.txt`.

## Contrôles

`validation/validate_vtk.py` vérifie :

- XML VTK bien formé ;
- dimensions attendues ;
- coordonnées monotones ;
- nombre de valeurs cohérent ;
- absence de NaN/Inf ;
- champ dans `[0, 1]` ;
- temps croissants ;
- présence d’un manifeste `.pvd`.

Ces contrôles sont une vérification du code et des fichiers de sortie. Ils ne sont pas une validation expérimentale.
