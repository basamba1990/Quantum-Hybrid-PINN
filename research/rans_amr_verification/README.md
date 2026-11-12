# Vérification RANS k-epsilon et AMR conservatif

Ce répertoire contient deux contrôles séparés :

1. une évolution 1D de `k` et `epsilon` avec production turbulente et diffusion, contrôlée par positivité ;
2. un transfert de moyenne cellulaire coarse/fine, une coalescence et un contrôle de reflux par égalité entre flux grossier et moyenne des flux fins.

Les contrôles ne sont pas encore branchés au solveur compressible VOF–PLIC–Schrage. Ils démontrent uniquement les opérateurs algorithmiques isolés.

```bash
python3 verify_rans_amr.py
python3 validate_rans_amr.py
```

Le branchement réel devra transporter simultanément `rho`, `rho u`, `rho v`, `rho E`, `alpha`, `k` et `epsilon`, puis appliquer un reflux inter-niveaux sur les flux physiques de chaque variable conservative.
