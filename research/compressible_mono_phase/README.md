# Palier 1 — solveur compressible mono-phase Fortran

## Modèle réellement implémenté

Ce palier est un solveur 1D des équations d’Euler compressibles mono-phase, cas test gaz parfait, par volumes finis conservatifs et flux HLL :

```text
∂ρ/∂t + ∂(ρu)/∂x = 0
∂(ρu)/∂t + ∂(ρu²+p)/∂x = 0
∂(ρE)/∂t + ∂[(ρE+p)u]/∂x = 0
```

avec :

```text
E = e + u²/2
p = (γ-1) [ρE - ρu²/2]
```

Le cas est le tube à choc de Sod :

```text
x < 0.5 : ρ=1, u=0, p=1
x > 0.5 : ρ=0.125, u=0, p=0.1
γ = 1.4
```

## Vérification

```bash
gfortran -std=f2008 -Wall -Wextra -O2 src/sod_hll.f90 -o sod_hll
./sod_hll
python3 validation/validate_sod.py
```

Le contrôle vérifie la positivité de `rho`, `p` et `E`, l’absence de valeurs non finies, l’existence d’un choc/gradient et les variations relatives de masse/énergie enregistrées.

## Variante couplée visqueuse-conductive

Le fichier `src/sod_hll_viscous.f90` conserve le flux convectif HLL et ajoute, à chaque face, la correction :

```text
F_total = F_HLL - F_dissipatif
F_dissipatif = (0, tau, tau*u_face - q)
tau = 2 mu (u_R-u_L)/dx
q = -k (T_R-T_L)/dx
```

Ainsi les composantes utilisées sont bien :

```text
F_momentum = F_convective - tau
F_energy   = F_convective - tau*u_face + q
```

Pour ce test gaz parfait, la température est calculée par `T=p/(rho R)`, avec `mu=1e-5 Pa s`, `k=0.02 W/(m K)` et `R=287 J/(kg K)`. Les sorties sont isolées dans `results_viscous/`.

Exécution et contrôle :

```bash
gfortran -std=f2008 -Wall -Wextra -O2 src/sod_hll_viscous.f90 -o sod_hll_viscous
./sod_hll_viscous
python3 validation/validate_viscous_sod.py
```

Le cas couplé conserve la masse et l’énergie à l’erreur machine près et maintient `rho`, `p` et `E` positifs. Les tests Poiseuille et conduction 1D du répertoire `../viscous_conduction/` restent exécutés séparément comme contrôles analytiques des deux opérateurs.

## Limites

Cette variante reste un cas mono-phase gaz parfait 1D. Elle ne contient pas encore l’EOS hydrogène dans le flux conservatif, les parois multidimensionnelles, la turbulence, l’interface LH₂/GH₂, le transfert de masse ou l’AMR. L’interface ParaHydrogen mono-phase est testée séparément dans `../hydrogen_eos_general/`; son couplage dans ce solveur nécessitera l’inversion cohérente `e(rho,T) -> T(rho,e)` avant d’être activé.
