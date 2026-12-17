# Rapport des métriques calculées

Les métriques PCCV ci-dessous ont été recalculées à partir des historiques et journaux archivés dans le dépôt. Elles décrivent le run `PCCV-TRANSIENT-RUN-001`; le solveur n’a pas été relancé pendant cet audit. Aucune MAE, RMSE ou erreur expérimentale ne peut être calculée à partir de ces fichiers, car le checkout ne fournit pas de référence expérimentale indépendante.

## Diagnostics du run PCCV archivé

| Mesure | Valeur | Source et interprétation |
|---|---:|---|
| Cellules du maillage | 104 950 | manifeste/checkMesh archivé |
| Fenêtre temporelle | 0–0,07 s | configuration du cas |
| Pas de calcul | 0,001 s | `controlDict` |
| Frames exportées | 8 | temps 0,00; 0,01; …; 0,07 s |
| Résidus consignés | 70 lignes | `residual_history.csv` |
| Résidu linéaire maximal | 9,84151127537×10⁻⁹ | manifeste et historique |
| Mesure locale de continuité finale | 2,29223821451×10⁻¹³ | ligne `t=0,07 s` |
| Mesure globale de continuité finale | −3,67146396684×10⁻¹⁴ | ligne `t=0,07 s` |
| Continuité cumulée finale | −8,69161411931×10⁻⁸ | ligne `t=0,07 s` |
| Nombre de Courant maximal journalisé | 0,664001320522 | maximum extrait des lignes du solveur |

Les unités des colonnes de continuité ne sont pas déclarées dans le manifeste. Elles sont rapportées comme diagnostics du solveur, sans les convertir en kg/s. Le résidu linéaire mesure la résolution des systèmes algébriques; il ne mesure pas l’écart à la physique réelle. Le nombre de Courant observé renseigne sur le pas de calcul, mais ne constitue pas une étude de stabilité ou de convergence.

Avec le diamètre nominal hypothétique `D=0,020 m`, la vitesse `U=1 m/s` et `nu=1,5×10⁻⁵ m²/s`, le Reynolds calculé est `Re=U D/nu=1 333,33`. La valeur dépend de la dimension choisie pour la géométrie reconstruite. [1] [2]

## Essai local du solveur réduit LH₂

Le script `tools/run_independent_lh2_solver.py` a été exécuté le 17 décembre 2026 dans un dossier temporaire. Il n’est pas retenu comme validation scientifique. Pour la configuration de base, l’erreur `L∞` annoncée par le comparateur est `0,0237804878052 K`; le déséquilibre énergétique maximal est `3,32434524353×10⁻¹⁰ W`. Pour la variante où la température droite vaut `19,5 K`, l’erreur `L∞` est `0,0297256097563 K`; le déséquilibre énergétique maximal est `3,29864094373×10⁻¹⁰ W`.

Le seuil du test est `0,05 K`, ce qui laisse passer ces deux résultats. Le stencil évalue toutefois les températures imposées à une distance `dx` des centres de cellules, alors que les frontières sont à `dx/2`. Avec 40 cellules et un écart de température de `2 K`, le biais analytique correspondant vaut `0,023780487805 K`. Avec un écart de `2,5 K`, il vaut `0,029725609756 K`. Ces valeurs égalent les erreurs rapportées par le comparateur. Le faible déséquilibre énergétique ne corrige pas ce biais de condition limite.

## Métriques de modèles prédictifs

Aucune MAE, RMSE ou biais sur un jeu indépendant n’est rapporté pour les modèles PINN, FNO ou NACA. Aucun checkpoint versionné avec protocole train/validation/test indépendant n’a été identifié. Les résidus de collocation ne sont pas des métriques held-out. L’évaluation prédictive et la validation expérimentale restent **INCONCLUSIVE**.

## Références

[1]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/run_manifest.json "Métriques consignées du run PCCV"
[2]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/balance_history.csv "Historique de continuité PCCV"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/tools/run_independent_lh2_solver.py "Solveur réduit LH₂ inspecté"
