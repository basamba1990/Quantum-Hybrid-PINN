# Audit final des paliers — état vérifié

Date de l’audit : 2026-11-15.

## Paliers validés

Les validations suivantes passent avec les sidecars et les seuils enregistrés :

```text
Palier A : transport deux-fluides, conservation masse/énergie
Palier B : Schrage, Gamma positif/négatif, énergie latente opposée
Palier C : échange d’impulsion opposé, CSF non nul, impulsion globale
Palier D : T_interface par bilan thermique local, domaine EOS, résidu thermique
RANS/k-epsilon isolé : positivité
AMR isolé : restriction, prolongation, coalescence, reflux conservatif
Couplage RANS-AMR abstrait : état conservatif et reflux de contrôle
```

Commandes de validation :

```bash
cd research/two_fluid_non_equilibrium
python3 validate_stage_a.py
python3 validate_stage_b.py
python3 validate_stage_c.py
python3 validate_stage_d.py
cd ../rans_amr_verification
python3 verify_rans_amr.py
python3 validate_rans_amr.py
cd ../coupled_rans_amr
python3 coupled_rans_amr.py
python3 validate_coupled.py
```

## Solveur 2D historique

`compressible_vof_schrage/src/coupled_solver.py` passe ses contrôles numériques, mais son sidecar déclare explicitement :

```text
fermeture de pression gaz parfait gamma/R
propriétés ParaHydrogen utilisées comme références de phase
EOS réelle biphasique non branchée dans primitive/HLL
RANS/LES non branché
AMR hiérarchique et reflux HLL/CSF non branchés
```

Il ne doit donc pas être appelé solveur LH₂ réel validé.

## Blocage vérifié du couplage EOS réelle

Le candidat `coupled_solver_real7_candidate.py` est exécuté sans masquer son échec. Après le premier flux HLL/CSF, il s’arrête avec :

```text
RuntimeError: closure failure after conservative HLL/CSF step 1:
rho,e has no equilibrium two-phase solution in the declared domain
```

Ce résultat est attendu avec la fermeture d’équilibre `rho-E-alpha` : le flux conservatif modifie `rho` et `rhoE`, tandis que `alpha` n’est pas une fermeture thermodynamique suffisante pour reconstruire un état d’équilibre. Ajouter une projection de `rho`, `rhoE` ou `alpha` ferait perdre la conservation et serait refusé.

## Conclusion zéro-hallucination

Le pipeline complet demandé n’est pas encore validé. La chaîne réellement démontrée est :

```text
A deux-fluides
→ B Schrage
→ C impulsion/CSF
→ D bilan thermique local
→ RANS/AMR isolés
```

La chaîne non démontrée reste :

```text
flux HLL 2D + EOS ParaHydrogen non équilibrée
+ température interfaciale D
+ CSF conservatrice
+ RANS/LES
+ AMR hiérarchique et reflux physique
```

Le prochain développement obligatoire est de brancher un vecteur conservatif multiphasique complet dans les flux 2D, puis d’inverser séparément les EOS liquide et vapeur après chaque mise à jour. La fermeture `rho-E-alpha` ne doit pas être réactivée.
