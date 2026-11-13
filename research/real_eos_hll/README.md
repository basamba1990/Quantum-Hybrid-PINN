# Adaptateur HLL à EOS réelle et reflux physique

Ce sous-palier ajoute :

```text
inversion conservative u(rho,T) -> T(rho,u)
pression réelle p(rho,T) via CoolProp
flux HLL monophasique
refus explicite d’un état biphasique dans HLL monophasique
vecteur de flux à 7 composantes
flux capillaire CSF ajouté au flux HLL
correction de reflux coarse/fine
```

Le vecteur conservatif est :

```text
[rho, rho*u, rho*v, rho*E, alpha, rho*k, rho*epsilon]
```

Le reflux applique, à une face coarse/fine :

```text
Delta U = s * dt/dx_coarse * (F_coarse - I_fine/dt)
```

où `I_fine` est le flux fin intégré temporellement. La composante CSF est ajoutée au vecteur de flux avant le reflux. La source d’énergie capillaire doit être fournie par l’appelant avec la puissance `u·f_CSF`.

Tests :

```bash
python3 test_real_eos_hll.py
python3 test_physical_reflux.py
```

## Limite physique obligatoire

Un flux HLL à quatre équations avec un seul état thermodynamique ne suffit pas pour une cellule biphasique. L’adaptateur refuse donc l’inversion d’une cellule biphasique au lieu d’inventer une vitesse du son ou une fermeture de mélange. Pour brancher ce module au réservoir VOF réel, il faut encore choisir et implémenter une fermeture multiphasique cohérente pour `rho*E`, la vitesse du son, les sauts d’interface et les sources Schrage.

Ce module est donc un adaptateur HLL réel monophasique et un reflux physique vérifié, pas encore la déclaration d’un solveur LH2/GH2 complet validé.
