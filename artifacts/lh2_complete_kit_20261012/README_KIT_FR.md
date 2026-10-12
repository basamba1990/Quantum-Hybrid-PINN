# Kit LH₂ complet — état au 12 octobre 2026

## Statut honnête

Ce kit contient le code, les contrats, les tests, l’EOS ParaHydrogen, le modèle thermo-CHT réduit, la matrice de cas et les manifestes. Il distingue strictement les résultats calculés des éléments non exécutables dans l’environnement actuel.

```text
EOS ParaHydrogen sous-critique        CODE_VERIFIED
EOS ParaHydrogen supercritique        CODE_VERIFIED via CoolProp HEOS
Modèle CHT réduit                     EXECUTED / NOT_OPENFOAM
OpenFOAM foamMultiRun                 BLOCKED: executable absent
Bibliothèques OpenFOAM custom         BLOCKED: non disponibles
Oracle CFD OpenFOAM                   NOT_EXECUTED
Campagne multi-trajectoires OpenFOAM  NOT_EXECUTED
Calibration PINN held-out             NOT_EXECUTED
Approbation indépendante              PENDING_HUMAN_REVIEW
Promotion VALIDATED                   FORBIDDEN
```

## EOS supercritique

`ParaHydrogen` est évalué par CoolProp HEOS avec les couples `(P,T)` ou `(P,H)`. Les appels supercritiques ne demandent jamais une qualité `Q`, qui n’est pas définie au-delà du point critique. Aucune valeur idéale ou locale de repli n’est utilisée si CoolProp échoue.

Propriétés calculées :

- pression ;
- température ;
- densité ;
- enthalpie ;
- énergie interne ;
- `cp` et `cv` ;
- viscosité ;
- conductivité ;
- vitesse du son ;
- régime thermodynamique ;
- phase renvoyée par CoolProp.

Seuils ParaHydrogen : `Tc = 32,937855 K`, `Pc = 1 285 776,179 Pa`.

## Cas exécuté

Le run disponible est :

```text
run_id = lh2-reduced-oracle-20261012-001
model_status = REDUCED_THERMO_CHT_NOT_OPENFOAM
training_allowed = false
independent_review_required = true
```

Le modèle réduit a été exécuté pendant 1 200 s et contient :

- étude de maillage : 24, 48 et 96 cellules ;
- étude temporelle : `dt = 1, 2 et 5 s` ;
- étude d’isolation : 10, 20 et 30 mm ;
- pression absolue ;
- température ;
- qualité et masses liquide/vapeur ;
- fermeture énergétique interne ;
- sortie JSON et CSV.

Ce run n’est pas un calcul OpenFOAM et ne peut pas être utilisé seul pour déclarer la validation CFD du PINN.

## Matrice OpenFOAM requise

La matrice complète doit être exécutée après installation d’OpenFOAM Foundation 12 et compilation des bibliothèques ParaHydrogen/OpenFOAM :

- flux thermique : 50, 100, 160 et 250 W/m² ;
- durée : 60, 300, 600 et 1 200 s ;
- pression initiale : 100, 300, 800 et 1 100 kPa ;
- température initiale : 20, 25, 30 et 32,5 K ;
- remplissage : 30 %, 50 %, 70 % ;
- isolation : 10, 20 et 30 mm ;
- convection : 5, 9,5 et 20 W/m²/K ;
- géométrie : reconstruction axisymétrique, géométrie 3D à fonds bombés ;
- cas particuliers : saturation initiale, approche critique, action brusque, perte d’isolation, mesure manquante, hors domaine et changement de phase rapide.

La matrice est décrite dans `configs/trajectory_matrix.json`. Les cas non exécutés y sont marqués `BLOCKED_OPENFOAM_UNAVAILABLE`, jamais comme résultats.

## Preuves obligatoires par trajectoire

Chaque cas OpenFOAM devra produire :

1. géométrie et maillage versionnés ;
2. conditions initiales et action thermique ;
3. `p`, `T`, `rho`, `U`, fraction liquide et enthalpie ;
4. flux de chaque frontière, y compris Al–PU ;
5. bilan masse ;
6. bilan énergie ;
7. bilan quantité de mouvement ;
8. bilan de changement de phase ;
9. résidus du solveur ;
10. journal d’exécution ;
11. version du solveur et bibliothèques ;
12. identifiant `oracle_run_id` ;
13. hash SHA-256 de chaque artefact ;
14. comparaison avec une référence indépendante.

## Calibration PINN

La calibration doit utiliser des trajectoires entières jamais vues pendant l’entraînement. Le split obligatoire est :

```text
train_calibration_test_trajectory_disjoint
```

La couverture, la largeur de l’intervalle, MAE, RMSE et biais doivent être rapportés par horizon et par régime.

## Approbation indépendante

L’approbation d’une règle d’action ne peut pas être produite automatiquement par le modèle. Le fichier `approvals/independent_review.template.json` doit être rempli et signé par une personne compétente en sûreté des procédés et/ou cryogénie.

Tant que ce fichier n’est pas approuvé, le résultat est `UNDETERMINED`.

## Sources

[1]: https://coolprop.org/fluid_properties/fluids/ParaHydrogen.html "CoolProp ParaHydrogen"

[2]: https://coolprop.org/fluid_properties/PurePseudoPure.html "CoolProp formulations d’énergie de Helmholtz"

[3]: https://www.nist.gov/publications/fundamental-equations-state-parahydrogen-normal-hydrogen-and-orthohydrogen "NIST équations d’état de l’hydrogène"

[4]: https://www.mdpi.com/2311-5521/8/9/239 "CFD thermo-hydraulique d’un réservoir LH2 50 L"
