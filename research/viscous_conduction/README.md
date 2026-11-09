# Tests séparés — viscosité et conduction

## Poiseuille

Le programme `poiseuille.f90` résout par relaxation la forme stationnaire :

```text
mu d²u/dy² + G = 0
```

avec `u(-H)=u(H)=0`. La solution de référence est :

```text
u(y)=G(H²-y²)/(2mu)
```

Le test vérifie la paroi sans glissement et l’erreur par rapport à cette solution.

## Conduction 1D

Le programme `conduction_1d.f90` résout la conduction stationnaire :

```text
d/dx(k dT/dx)=0
```

avec températures imposées aux deux extrémités et `k` constant. La solution de référence est linéaire.

## Exécution

```bash
mkdir -p results
gfortran -std=f2008 -Wall -Wextra -O2 poiseuille.f90 -o poiseuille
./poiseuille
gfortran -std=f2008 -Wall -Wextra -O2 conduction_1d.f90 -o conduction_1d
./conduction_1d
python3 validate_viscous_conduction.py
```

Ces deux programmes sont des tests d’opérateurs isolés. Ils ne sont pas encore couplés au flux HLL compressible. Le couplage suivant devra ajouter `tau` et `q` dans le flux de quantité de mouvement et d’énergie, puis vérifier séparément les mêmes cas.
