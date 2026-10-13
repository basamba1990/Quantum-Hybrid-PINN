# Quantum Hybrid PINN pour la prédiction état–action de la pression absolue d’un réservoir d’hydrogène cryogénique

**Manuscrit de travail scientifique — version auditée le 13 octobre 2026**  
**Statut :** manuscrit structuré et documenté, **non prêt pour soumission comme article de validation industrielle** tant que les expériences CFD/OpenFOAM, la calibration d’incertitude et la revue humaine de la règle d’action ne sont pas produites.

## Résumé

Nous présentons un cadre hybride état–action pour approximer l’évolution transitoire d’un système de stockage d’hydrogène cryogénique sous l’effet d’une action thermique. Le contrat de prédiction est
\[
 x_{t+\Delta t}=F_\theta(x_t,a_t,\Delta t)+\varepsilon_t,
\]
où l’état comprend au minimum la pression absolue, la température, les masses liquide et vapeur, la qualité vapeur et les variables de conservation, tandis que l’action comprend le flux thermique imposé et les paramètres opératoires. La sortie opérationnelle est la pression absolue future, un intervalle prédictif calibré et une règle d’action associée à un seuil approuvé.

Le dépôt contient un adaptateur Python CoolProp pour le para-hydrogène et une campagne de douze trajectoires d’un modèle thermo-CHT réduit. Ces trajectoires couvrent des flux thermiques de 50 à 250 W m−2 et des horizons de 120 à 1200 s, avec des pressions finales calculées entre 95.3 et 841.4 kPa dans l’artefact disponible. Elles sont explicitement étiquetées comme **oracle réduit CoolProp, non comme CFD OpenFOAM**. Le solveur OpenFOAM 12 est installé, mais l’adaptateur C++ existant cible une API antérieure et ne constitue pas encore une fermeture HEOS exécutable dans le chemin `compressibleVoF` d’OpenFOAM 12. En conséquence, aucune précision CFD–PINN, couverture d’intervalle, décision de sécurité ou validation industrielle n’est revendiquée dans ce manuscrit.

## 1. Introduction

Les modèles PINN combinent une approximation neuronale avec des lois physiques exprimées par des équations différentielles et des résidus de conservation [1]. Pour un réservoir LH₂, la question pertinente n’est pas seulement de reconstruire une courbe de pression. Elle est de déterminer, à partir d’un état mesuré et d’une action thermique connue, quelle pression absolue sera atteinte après un délai, avec quelle incertitude et quelle action opérationnelle doit être engagée.

Cette formulation exige quatre niveaux distincts de preuve : une fermeture thermodynamique explicite pour la composition d’hydrogène, un solveur de référence indépendant, une quantification d’incertitude évaluée sur des trajectoires non utilisées pour l’apprentissage, et une règle d’action approuvée indépendamment. La présence d’un réseau, d’un maillage ou d’un tableau de résultats ne suffit pas à établir ces quatre preuves.

## 2. Contributions et limites de portée

Le travail proposé apporte :

1. un contrat état–action explicite ;
2. une convention de composition fixée à **ParaHydrogen** ;
3. une interface Python CoolProp/HEOS pour les propriétés thermodynamiques et les inversions \(p,h\) ;
4. une campagne reproductible de douze trajectoires réduites ;
5. un gate de validation qui interdit le statut `VALIDATED` en l’absence de preuves CFD, de calibration et de règle d’action approuvée ;
6. un plan d’intégration d’une fermeture HEOS compatible avec l’API OpenFOAM 12.

La présente version ne prétend pas avoir démontré une fermeture OpenFOAM 12 HEOS, une comparaison indépendante CFD–PINN, une couverture probabiliste, ni une décision de sûreté.

## 3. Modèle état–action

On définit
\[
 x_t=[p_{abs},T,m_l,m_v,\chi,\rho,\mathbf{u},E_f,E_w,E_i,\mathcal{R}_m,\mathcal{R}_E,\mathcal{R}_p,\mathcal{R}_{ph}]_t,
\]
où \(p_{abs}\) est la pression absolue en Pa, \(T\) la température en K, \(m_l,m_v\) les masses liquide et vapeur, \(\chi\) la qualité vapeur, \(\mathbf{u}\) la vitesse, \(E_f,E_w,E_i\) les énergies du fluide, de la paroi et de l’isolant, et les quatre derniers termes les résidus indépendants de masse, énergie, quantité de mouvement et changement de phase.

L’action est
\[
 a_t=[q''_{in},\tau_q,p_{init},T_{init},\phi,\delta_{ins},h_{conv},g]_t,
\]
où \(q''_{in}\) est le flux thermique, \(\tau_q\) sa durée, \(\phi\) le niveau de remplissage, \(\delta_{ins}\) l’épaisseur d’isolation, \(h_{conv}\) le coefficient convectif et \(g\) la géométrie versionnée.

Le modèle discret est
\[
 x_{t+\Delta t}=F_\theta(x_t,a_t,\Delta t)+\varepsilon_t.
\]
Le terme \(\varepsilon_t\) représente l’erreur de discrétisation, l’erreur de modèle, l’erreur de mesure et les effets non résolus. Il ne doit pas être remplacé par une constante arbitraire. La sortie principale est \(\hat p_{abs,t+\Delta t}\).

La perte proposée est
\[
\mathcal L=\lambda_d\mathcal L_d+\lambda_m\mathcal L_m+\lambda_E\mathcal L_E+\lambda_p\mathcal L_p+\lambda_{ph}\mathcal L_{ph}+\lambda_b\mathcal L_b,
\]
avec une séparation stricte des données d’apprentissage, de validation, de calibration et de test. Les poids \(\lambda\) doivent être enregistrés dans le manifeste d’entraînement et ne peuvent pas être ajustés sur le jeu de test.

## 4. Fermeture thermodynamique

La convention de cette étude est `ParaHydrogen`. CoolProp documente pour cette fluidité une formulation fondée sur l’équation d’état fondamentale de Leachman et al. [2] et indique un point critique à 32.937855 K et 1,285,776.1785 Pa. La documentation décrit les formulations d’énergie de Helmholtz comme donnant accès aux propriétés par dérivées partielles et indique une portée typique du liquide sous-refroidi au supercritique [3]. NIST rapporte les limites générales de la formulation de Leachman à 1000 K et 2000 MPa, avec des incertitudes qui dépendent fortement de la région thermodynamique [4].

La fermeture doit donc être déclarée dans chaque cas :

```text
composition = ParaHydrogen
eos = CoolProp HEOS / Leachman et al. (2009)
pressure = absolute pressure in Pa
```

La limite d’utilisation ne doit pas être déduite d’une simple valeur `pMax`. Une trajectoire proche de la saturation, du point critique ou de la ligne de fusion doit être marquée et testée avec un protocole dédié. La page CoolProp elle-même signale des points de cohérence HEOS non satisfaits à certaines pressions et températures élevées ; cette information interdit de présenter une invocation HEOS non testée comme une garantie universelle [2].

Dans l’état actuel du dépôt, `apps/api/lh2_thermo_contract.py` réalise des appels Python `PropsSI` para-hydrogène avec une limite de production sous-critique. En revanche, le fichier C++ `tools/openfoam_coolprop_lib/openfoam_coolPropThermo.H` dépend de headers et de l’enregistrement `heRhoThermo` qui ne sont pas présents sous la même forme dans l’installation OpenFOAM Foundation 12 utilisée ici. La tentative de compilation échoue avant une exécution physique. Les fichiers `physicalProperties.liquid` et `physicalProperties.vapour` ne doivent donc pas être remplacés aveuglément par un nom de thermo non enregistré.

## 5. Solveur de référence et état de l’implémentation

OpenFOAM Foundation 12 est installé dans l’environnement et fournit `foamRun`, `foamMultiRun`, `blockMesh` et `snappyHexMesh`. La version 12 introduit une organisation moderne des solveurs, des modèles multiphasiques et des `system/functions` [5].

Le cas actuel comprend un chemin VOF avec champs liquide–vapeur et un modèle de changement de phase custom. Cette présence démontre l’intention du cas, mais non une fermeture HEOS complète. Le prototype `coolPropThermo` a été écrit selon une API thermophysique antérieure. Il n’a pas été validé contre l’API réellement installée d’OpenFOAM 12. La correction définitive doit créer une classe thermodynamique enregistrée contre l’API `BasicThermo`/`rhoFluidThermo` d’OpenFOAM 12, relier cette classe à `PhysicalPropertiesThermo`, compiler une bibliothèque versionnée et exécuter un cas minimal avant de modifier le cas multiphasique.

## 6. Données et campagne disponible

Le dépôt contient une campagne de douze trajectoires générées par `tools/run_lh2_multitrajectory_campaign.py`. L’artefact est déclaré `EXECUTED_REDUCED_ORACLE`. Chaque trajectoire contient des entrées variables et une série temporelle réduite. Les sorties finales disponibles couvrent des horizons de 120, 300, 600 ou 1200 s. Les pressions finales observées dans le manifeste vont de 95,300 Pa à 841,360 Pa. Ces nombres sont des sorties du modèle réduit CoolProp/CHT ; ils ne sont ni des sorties OpenFOAM, ni des observations expérimentales, ni des prédictions du PINN.

Cette campagne est utile pour tester le schéma de données et le passage état–action. Elle ne peut pas servir seule à calculer une erreur CFD–PINN, une couverture d’intervalle ou une règle de sûreté.

La séparation minimale recommandée est : 60 % des trajectoires pour l’entraînement, 20 % pour la validation des hyperparamètres, 10 % pour la calibration conforme et 10 % pour le test final, en séparant les trajectoires entières et non des points temporels mélangés. La calibration et le test doivent contenir des combinaisons de flux, pression initiale, remplissage, isolation et convection absentes de l’entraînement.

## 7. Incertitude et calibration

Pour une prédiction \(\hat p_i\), on construit un ensemble de modèles ou de répliques entraînés avec des initialisations et partitions fixées. Sur le jeu de calibration, on calcule le score non-conformel
\[
 s_i=|p_i^{ref}-\hat p_i|.
\]
Pour une couverture nominale \(1-\alpha\), le quantile conforme \(q_{1-\alpha}\) est obtenu uniquement sur la calibration. L’intervalle est
\[
 I_{1-\alpha}(x,a)=[\hat p(x,a)-q_{1-\alpha},\hat p(x,a)+q_{1-\alpha}].
\]
La couverture empirique est
\[
 \widehat C=\frac{1}{n}\sum_i\mathbf 1\{p_i^{ref}\in I_i\},
\]
et la largeur moyenne est
\[
 \overline W=\frac{1}{n}\sum_i(U_i-L_i).
\]
Le rapport doit aussi fournir la couverture conditionnelle par régime : sous-refroidi, proche saturation, diphasique, proche critique, action brusque, perte d’isolation et état hors domaine. Une couverture globale ne suffit pas à établir la sûreté dans les régimes rares.

Aucune couverture numérique n’est revendiquée dans cette version, car le jeu de référence CFD indépendant et le jeu de calibration conforme n’ont pas encore été produits.

## 8. Règle d’action

Une règle d’action doit être définie par un responsable procédé et approuvée indépendamment. Un exemple de contrat logiciel, sans valeur de seuil opérationnel tant qu’il n’est pas approuvé, est :

```text
si la borne supérieure de l’intervalle calibré dépasse P_warn : alerte opérateur ;
si elle dépasse P_trip : arrêt contrôlé ou action de dépressurisation selon procédure ;
si l’état est hors domaine, si un résidu dépasse sa tolérance,
si la couverture n’est pas démontrée ou si l’oracle est absent : statut INDETERMINATE, jamais VALIDATED.
```

Les valeurs `P_warn` et `P_trip` ne doivent pas être inventées dans le code. Elles doivent provenir d’une spécification de sécurité, d’une analyse de risques et d’une approbation signée. Le code doit enregistrer l’identifiant de la version de cette approbation et l’heure de décision.

## 9. Résidus physiques

Pour chaque trajectoire CFD, les résidus indépendants doivent être calculés à partir des champs exportés, et non seulement des lignes de convergence du solveur. Les contrôles minimaux sont
\[
 R_m(t)=\frac{|M(t)-M(0)-\int_0^t(\dot m_{in}-\dot m_{out}+\dot m_{phase})\,d\tau|}{M_{scale}},
\]
\[
 R_E(t)=\frac{|E_f(t)+E_w(t)+E_i(t)-E(0)-Q_{in}(t)+Q_{out}(t)-Q_{phase}(t)|}{E_{scale}},
\]
\[
 R_p(t)=\frac{\left\|\partial_t(\rho\mathbf u)+\nabla\cdot(\rho\mathbf u\otimes\mathbf u)+\nabla p-\nabla\cdot\boldsymbol\tau-\rho\mathbf g\right\|}{P_{scale}},
\]
\[
 R_{ph}(t)=\frac{|m_v(t)-m_v(0)-\int_0^t\dot m_{evap}-\dot m_{cond}\,d\tau|}{M_{phase,scale}}.
\]

Le rapport doit exporter séparément l’énergie du fluide, de la paroi et de l’isolant, les flux entrant et sortant, la chaleur latente et l’erreur de fermeture. Une valeur manquante doit être `null` et bloquer la validation ; elle ne doit pas être remplacée par zéro.

## 10. Comparaisons et ablations

Le test final doit comparer au minimum : CFD de référence, hybride état–action, PINN sans action et modèle supervisé sans résidu physique. Les métriques sont l’erreur absolue et relative sur la pression absolue, l’erreur de température, l’erreur de qualité vapeur, les erreurs de bilan, la couverture, la largeur d’intervalle et la justesse de la décision d’action.

L’étude d’ablation retire successivement la contrainte de masse, la contrainte d’énergie, la contrainte de phase, l’action thermique, la calibration et la géométrie 3D. Chaque suppression doit être évaluée sur les mêmes trajectoires non vues. Aucun résultat de cette matrice n’est actuellement disponible dans le dépôt ; la section Résultats d’un article soumis devra rester vide jusqu’à leur production.

## 11. Reproductibilité

Chaque run final doit publier un manifeste contenant l’identifiant `oracle_run_id`, la version OpenFOAM, le commit du code, la version CoolProp, la composition, la géométrie, le nombre de cellules, le pas de temps, l’horizon, les dictionnaires, les champs exportés, les logs, les résidus, le code de retour et les SHA-256. Le cas doit être copié avant exécution et l’original ne doit pas être modifié.

Le dépôt possède déjà des scripts de génération de géométrie arrondie, d’export de bilans, de préparation d’un horizon de 100 s et de validation stricte CFD–PINN. Ils sont des éléments de reproductibilité, non des preuves de convergence ou de validation physique tant qu’un run complet n’est pas terminé et inspecté.

## 12. Limites et statut de publication

Le manuscrit peut être soumis comme **article de méthode ou de protocole logiciel** si la revue accepte les travaux dont les résultats CFD sont encore en cours, mais il ne doit pas être soumis comme validation industrielle. Pour une publication revendiquant la prédiction fiable d’une pression et d’une action, il manque encore la fermeture HEOS compilée et testée dans le chemin OpenFOAM 12, le run CFD multiphasique complet, la comparaison indépendante, la calibration conforme, l’étude hors distribution, l’ablation, les seuils approuvés et la revue humaine.

La conclusion défendable aujourd’hui est donc : le projet possède une architecture état–action et une preuve réduite de faisabilité thermodynamique, mais son statut scientifique et industriel reste `UNVALIDATED`.

## Références

[1]: https://doi.org/10.1016/j.jcp.2018.10.045 "Physics-informed neural networks: A deep learning framework for solving forward and inverse problems involving nonlinear partial differential equations"

[2]: https://coolprop.org/fluid_properties/fluids/ParaHydrogen.html "CoolProp ParaHydrogen documentation"

[3]: https://coolprop.org/fluid_properties/PurePseudoPure.html "CoolProp pure and pseudo-pure fluid properties"

[4]: https://www.nist.gov/publications/fundamental-equations-state-parahydrogen-normal-hydrogen-and-orthohydrogen "NIST fundamental equations of state for parahydrogen, normal hydrogen, and orthohydrogen"

[5]: https://openfoam.org/release/12/ "OpenFOAM 12 release notes"
