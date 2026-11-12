# Advection VOF PLIC polygonale

Ce sous-palier reconstruit, dans chaque cellule, un polygone liquide PLIC dont l’aire correspond à `alpha`. La constante du plan est trouvée par dichotomie sur le découpage du carré de cellule.

Le flux d’une face est calculé comme l’aire de l’intersection entre le polygone PLIC et la bande balayée par la translation pendant `dt`. Le transport 2D utilise deux balayages directionnels conservatifs périodiques afin d’éviter le double comptage du coin balayé par une translation diagonale.

Résultat du benchmark :

```text
N = 64
u = (0,20 ; 0,11) m/s
dt = 0,015625 s
étapes = 30
erreur maximale de masse = 5,684342e-14 cellule
alpha_min = 0
alpha_max = 0,912107
```

Exécution :

```bash
python3 run_plic_advection.py
python3 validate_plic_advection.py
```

La normale est calculée par gradient Youngs. Le flux polygonal est exact pour le polygone reconstruit et une translation constante dans chaque balayage. Ce résultat ne constitue pas encore un solveur Navier–Stokes compressible ni un calcul PLIC non fractionné pour un champ de vitesse général.
