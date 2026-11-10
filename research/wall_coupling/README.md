# Palier 3 — paroi solide et bilan d’énergie couplé

## Cas implémenté

`conjugate_wall_1d.f90` résout une conduction transitoire dans deux domaines :

```text
fluide : 0 <= x <= 0,010 m
paroi solide : 0,010 <= x <= 0,014 m
```

Le fluide et le solide ont des températures et des capacités thermiques distinctes. À l’interface, un seul flux est calculé :

```text
q_interface = (T_fluid − T_solid)
               / [dx_fluid/(2 k_fluid) + dx_solid/(2 k_solid)]
```

Le même flux est retiré du bilan énergétique fluide et ajouté au bilan solide. Les faces extérieures sont adiabatiques, donc l’énergie totale fluide + paroi doit rester constante.

La condition mécanique de paroi est explicitement représentée par :

```text
u_wall = 0
```

Elle est enregistrée dans les frames et vérifiée par le test. Ce cas thermique ne résout pas encore une équation de quantité de mouvement dans le solide.

## Exécution

```bash
gfortran -std=f2008 -Wall -Wextra -O2 conjugate_wall_1d.f90 -o conjugate_wall_1d
./conjugate_wall_1d
python3 visualize_wall_case.py
python3 validate_wall_case.py
```

Sorties dans `results_wall/` :

```text
frame_*.csv
wall_case_sidecar.json
wall_temperature.png
metadata.txt
```

## Vérifications

Le test contrôle :

```text
u_wall = 0
T > 0
flux d’interface unique et opposé
énergie fluide + solide conservée
frames présentes
sidecar et visualisation présents
```

## Limite

Il s’agit d’un cas de conduction conjuguée isolé. Le couplage avec le solveur HLL compressible demandera ensuite d’ajouter les cellules de paroi, la condition de non-glissement dans le flux de quantité de mouvement, le flux thermique à l’interface et le bilan d’énergie fluide-paroi directement dans le pas de temps compressible.
