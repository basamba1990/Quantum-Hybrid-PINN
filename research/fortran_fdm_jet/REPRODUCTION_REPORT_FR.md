# Rapport de reproduction — prototype FDM Fortran90

## Résultat

Le prototype compile avec GNU Fortran et produit des sorties VTK rectilinéaires lisibles par ParaView. Le test automatique retourne `STATUS=PASS`.

## Ce qui est effectivement reproduit

Les captures fournies montrent un projet Fortran90 utilisant un schéma FDM, un maillage non uniforme et une visualisation ParaView d’un jet. Le code source original n’est pas présent dans `pasted_content.txt`; ce fichier contient un cahier des charges d’audit de ZIP.

Le projet livré reproduit donc une version minimale et contrôlée de l’idée : transport d’un scalaire représentant un jet plan dans un écoulement uniforme prescrit, sur maillage non uniforme en `x`.

L’équation résolue est :

```text
∂c/∂t + U ∂c/∂x = D ∂²c/∂y²
```

Le terme convectif est discrétisé par différence amont. Le terme diffusif transversal est centré. Le pas de temps est choisi avec des limites CFL et diffusion. L’injection à l’entrée est un profil top-hat fixé par le code.

## Vérifications réalisées

- compilation : `gfortran -std=f2008 -Wall -Wextra -O2` ;
- exécution : `STATUS=PASS` ;
- grille : `161×121` points ;
- maillage non uniforme : `x = 4 [i/(Nx-1)]^1.5` ;
- pas de temps : `8,8928412628×10⁻⁴ s` ;
- nombre de pas : `4498` ;
- frames : `4` ;
- temps : `0`, `1,000444642`, `2`, `4 s` ;
- champ : `concentration` ;
- valeurs finies et bornées dans `[0,1]` ;
- coordonnées strictement monotones ;
- manifeste ParaView `.pvd` généré.

## Ce qui n’est pas reproduit

Le prototype ne résout pas les équations de Navier–Stokes. Il ne contient pas de pression, de turbulence homogène-isotrope, de raffinement adaptatif réel, de parois sans glissement, de conservation de la quantité de mouvement, de LH₂/GH₂ ou de changement de phase. Les captures seules ne permettent pas de reconstruire ces éléments sans inventer le code original.

Il ne constitue pas une validation du modèle Quantum-Hybrid-PINN ni du benchmark NASA K-Site. Il constitue une brique de vérification logicielle et numérique pour le pipeline Fortran → VTK → ParaView.

## Utilisation

```bash
gfortran -std=f2008 -Wall -Wextra -O2 src/jet_fdm.f90 -o jet_fdm
./jet_fdm
python3 validation/validate_vtk.py
```

Ouvrir `results/jet.pvd` dans ParaView.

## Intégration future avec LH₂ et CoolProp

CoolProp n’est pas appelé directement par ce programme Fortran. Pour intégrer des propriétés thermodynamiques, il faut choisir explicitement une interface :

1. générer hors ligne une table de propriétés à partir d’un backend documenté puis la lire en Fortran ; ou
2. écrire une liaison C/Python, avec une vérification séparée des unités et de l’état thermodynamique.

Le nom générique `Hydrogen` dans un backend CoolProp ne suffit pas à prouver une composition ortho/para donnée. NIST distingue des EOS pour parahydrogène, hydrogène normal et orthohydrogène. Le prototype actuel n’utilise donc aucune propriété LH₂ et ne prétend pas traiter cet effet.
