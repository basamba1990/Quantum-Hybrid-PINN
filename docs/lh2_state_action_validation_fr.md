# Validation LH₂ état–action — convention v1

## Décision thermodynamique

La convention de la version v1 est **ParaHydrogen** avec CoolProp/HEOS. Le choix est explicite dans `apps/api/lh2_thermo_contract.py`.

Le contrat est **strictement sous-critique** :

- `T <= 32.50 K` ;
- `p <= 1,200,000 Pa` ;
- `Tc = 32.93785506891549 K` ;
- `Pc = 1,285,776.1785274085 Pa`.

Les seuils critiques sont ceux documentés par CoolProp pour `ParaHydrogen`. Cette version ne prétend pas traiter le régime supercritique. Toute entrée hors domaine est rejetée ; aucune saturation n’est prolongée par extrapolation et aucune valeur de repli locale ne peut rendre l’état valide.

## Contrat de transition

Pour chaque trajectoire :

```text
x_t = {pressure_abs_pa, temperature_k, mass_liquid_kg, mass_vapor_kg,
       total_energy_j, phase_fraction, density_kg_m3, velocity_m_s}
a_t = {heat_flux_w_m2, ambient_temperature_k, convection_coefficient_w_m2_k}
x_(t+dt) = F_theta(x_t, a_t, dt) + epsilon_t
p_abs = G_theta(x_(t+dt))
intervalle = calibration_conforme(p_abs)
decision = regle_approuvee(intervalle.superieur, preuves)
```

La production doit persister `case_id`, `oracle_run_id`, `calibration_id`, unités, horizon, version de règle, split de données et hashes des artefacts.

## Incertitude

`state_action_validation.py` fournit une calibration split-conformal de l’erreur absolue sur un jeu de calibration séparé. La fonction ne fournit pas une calibration si les prédictions ou références sont absentes, non finies ou si le jeu contient moins de deux observations.

Les métriques à publier sont : couverture empirique, largeur moyenne de l’intervalle, MAE, RMSE, biais, couverture par horizon et couverture hors distribution.

## Gate de promotion

Le gate CFD G5 bloque `VALIDATED` si un élément manque parmi :

- oracle CFD indépendant ;
- comparaison avec le CFD ;
- calibration et couverture ;
- pression absolue et intervalle ;
- résidus masse, quantité de mouvement, énergie et changement de phase ;
- règle d’action avec identifiant, version et approbateur ;
- contrat de séparation trajectoire-disjointe `train/calibration/test` ;
- domaine explicitement sous-critique.

Dans ces cas, la sortie est `UNVALIDATED` et la décision d’action est `UNDETERMINED`.

## Limite importante

Ce contrat ne crée pas un nouvel oracle CFD. Il rend impossible la promotion d’un PINN sans oracle et preuves indépendantes. La production d’un nouvel oracle exige encore une exécution OpenFOAM valide avec une fermeture compatible avec `ParaHydrogen`, des sorties de bilans indépendants et un manifeste hashé.

## Sources

[1]: https://coolprop.org/fluid_properties/fluids/ParaHydrogen.html "CoolProp ParaHydrogen — propriétés critiques et validation REFPROP"

[2]: https://coolprop.org/fluid_properties/PurePseudoPure.html "CoolProp — formulations d’énergie de Helmholtz pour les fluides purs"

[3]: https://www.nist.gov/publications/fundamental-equations-state-parahydrogen-normal-hydrogen-and-orthohydrogen "NIST — équations d’état du para-, normal- et ortho-hydrogène"

[4]: https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir7352.pdf "NIST IR 7352 — propriétés et considérations de l’hydrogène liquide"
