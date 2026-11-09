# Palier 2 — table EOS générale hydrogène

## Statut

Ce palier fournit une table `(T,rho)` générée par CoolProp et un lecteur/interpolateur Fortran. Il ne remplace pas encore l’EOS dans le solveur HLL du palier 1 ; il prépare l’interface `p(rho,T)` et les propriétés nécessaires.

## Table générée

Fluide utilisé pour la version livrée : `ParaHydrogen` CoolProp.

```text
T : 14 à 50 K, pas 0,5 K
rho : 0,05 à 80 kg/m3, 121 points uniformes
lignes : 8833
Tc : 32,937855 K
Pc : 1 285 776,18 Pa
```

Champs :

```text
T, rho, p, e, h, Cp, k, mu, quality, phase_code
```

Codes :

```text
0 = gaz/vapeur
1 = liquide
2 = biphasique
3 = supercritique
```

La table contient des points subcritiques, biphasique, liquide, vapeur et supercritique selon la classification retournée par CoolProp. Les bornes sont inscrites dans l’en-tête et le lecteur Fortran refuse `T` ou `rho` hors domaine.

## Génération

```bash
python3 generate_eos_table.py --fluid ParaHydrogen
```

Le générateur accepte aussi `--fluid OrthoHydrogen`, mais cette table doit être générée et testée séparément ; elle ne doit pas être mélangée à la table ParaHydrogen.

## Lecture Fortran

```bash
gfortran -std=f2008 -Wall -Wextra -O2 \
  eos_table.f90 test_eos_table.f90 -o test_eos_table
./test_eos_table
```

L’interpolation est bilinéaire sur la grille régulière `(T,rho)`. Elle est adaptée à un prototype de lookup, mais elle n’est pas une EOS analytique et peut lisser fortement les dérivées près de la ligne de saturation et du point critique. Pour un solveur de production, il faudra une interpolation thermodynamiquement cohérente ou une EOS Helmholtz documentée.

## Limites

- la table est une approximation tabulée de CoolProp ;
- `phase_code` ne doit pas être interpolé comme une variable continue ;
- la zone critique demande une résolution plus fine et des contrôles de stabilité ;
- une table de propriétés ne suffit pas à fermer un modèle multiphasique avec interface et transfert de masse ;
- le palier 1 reste un solveur Euler gaz parfait jusqu’à son remplacement explicite par cet accès EOS.
