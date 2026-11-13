# Système conservatif RANS–AMR couplé

Ce sous-palier transporte simultanément :

```text
rho
rho*u
rho*v
rho*E
alpha
rho*k
rho*epsilon
```

Le modèle RANS k-epsilon agit sur `rho*k` et `rho*epsilon`. Une hiérarchie AMR à deux niveaux réalise une prolongation par réplication, une restriction par moyenne conservative et un contrôle de reflux sur les flux d’interface.

Exécution :

```bash
python3 coupled_rans_amr.py
python3 validate_coupled.py
```

Les contrôles exigent positivité de `rho`, `rho*k`, `rho*epsilon`, bornes de `alpha`, conservation de restriction/prolongation et reflux nul.

Ce sous-palier est prêt à recevoir les flux physiques du solveur VOF–PLIC–Schrage. Les flux utilisés ici sont synthétiques pour vérifier l’algorithme AMR ; ils ne remplacent pas encore les flux HLL/CSF du solveur compressible.
