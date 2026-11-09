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

## Limites

Ce palier est mono-phase et inviscide. Il ne contient pas encore : viscosité `τ`, conduction `q`, parois, turbulence, EOS hydrogène, interface LH₂/GH₂, transfert de masse ou AMR. Il vérifie d’abord la structure conservative `rho`, `rho*u`, `rho*E` avant toute complexité thermophysique.
