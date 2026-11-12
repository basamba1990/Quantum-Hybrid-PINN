# Solveur compressible VOF–PLIC–Schrage — sous-palier couplé

Ce répertoire assemble les briques précédemment vérifiées dans un cas 2D court et contrôlé :

```text
flux HLL compressible pour rho, rho*u, rho*v, rho*E
conduction de Fourier dans l’énergie totale
force CSF sigma*kappa*grad(alpha) dans la quantité de mouvement
advection de alpha par reconstruction PLIC polygonale
flux Schrage localisé dans les cellules mixtes
température interfaciale calculée par bilan conduction–latent
source de masse et d’enthalpie
frames CSV et sidecar
```

Les équations transportées sont les équations d’Euler compressibles avec corrections :

```text
dU/dt + div(F_HLL) = div(k grad T) + S_CSF + S_phase
```

Le prototype utilise une fermeture compressible idéale `p=(gamma-1) rho e` avec `gamma=1,40` et `R=Ru/MW`. Les propriétés saturées du parahydrogène sont utilisées pour la référence de phase, le flux Schrage, les conductivités et l’enthalpie latente.

La température interfaciale est calculée localement par :

```text
k_l (T_l - T_i)/delta_l
- k_v (T_i - T_v)/delta_v
- mdot(T_i) h_fg(T_i) = 0
```

La source Schrage est appliquée seulement dans les cellules `0 < alpha < 1`. La force CSF utilise la courbure calculée à partir de la normale `grad(alpha)/|grad(alpha)|`.

## Résultats du cas court

```text
N = 24 × 24
dt = 1e-6 s
étapes = 8
frames = 5
rho_min = 1,340663 kg/m³
p_min = 1,121226e5 Pa
T_min = 19,08346 K
alpha dans [0,1]
variation relative masse = 0
variation relative énergie = 6,958914e−12
cellules corrigées par limiteur thermique = 0
```

Exécution :

```bash
python3 src/coupled_solver.py
python3 validate_solver.py
```

## Limites obligatoires

Ce commit ne déclare pas encore un solveur industriel complet LH₂/GH₂. La fermeture `p(rho,T)` est idéale et ne couvre pas la coexistence réelle. La reconstruction PLIC est utilisée pour l’advection de `alpha`, mais le champ de vitesse n’est pas encore un solveur multiphasique réel avec conditions de saut. Le terme CSF est un terme prototype. Il n’y a pas encore de RANS/LES, d’AMR hiérarchique, de coalescence, de reflux inter-niveaux ni de validation expérimentale LH₂ avec incertitudes.

Ces limites sont enregistrées dans `results/sidecar.json` et doivent être résolues dans des sous-paliers indépendants avant toute simulation de réservoir.
