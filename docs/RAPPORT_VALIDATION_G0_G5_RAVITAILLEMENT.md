# Audit des affirmations G0–G5 — ravitaillement en hydrogène

**Statut de ce document : NON VALIDÉ — aucune certification industrielle n’est établie par les preuves référencées ici.**

Ce document remplace les formulations antérieures qui qualifiaient le scénario `HEAVY_DUTY_HYDROGEN_REFUELING` de « validé et certifié » et d’« exploitation industrielle sécurisée ». Ces conclusions dépassaient les preuves disponibles dans le dépôt au moment de cette révision.

## Ce que le dépôt permet d’affirmer

Le dépôt contient des outils et contrats pour importer et vérifier des artefacts CFD, ainsi que des contrôles de statut. Cette capacité logicielle ne démontre pas, à elle seule, la validité physique d’un scénario de ravitaillement ni son aptitude à guider des décisions de sécurité.

Les tests `apps/api/tests/test_lh2_tank_contract.py` vérifient que le cas LH₂ est déclaré non exécutable sans solveur de référence enregistré et que la validation du contrat retourne `UNVALIDATED_ORACLE_REFERENCE`. Les tests correspondants pour PCCV figurent dans `apps/api/tests/test_pccv_contract.py`. Le service de portes CFD `apps/api/cfd_gate_service.py` ne retourne `VALIDATED` que lorsque les preuves requises pour toutes les portes sont réunies.

## Affirmations historiques non vérifiées

La version précédente de ce document avançait les affirmations suivantes :

- un artefact STEP nommé `dn50_refueling_enriched.step` aurait validé la géométrie et les ports de capteurs ;
- la qualité du maillage aurait satisfait des seuils de skewness et de jacobienne ;
- des propriétés thermodynamiques auraient été alignées sur NIST REFPROP ;
- des résidus de masse, de quantité de mouvement et d’énergie auraient été calculés sur 11 000 points de collocation ;
- la simulation serait certifiée pour une exploitation industrielle sécurisée.

Ces éléments sont conservés ici comme historique des déclarations précédentes, pas comme résultats confirmés. Dans l’arbre du dépôt examiné, l’artefact STEP nommé n’a pas été retrouvé et les trois valeurs de résidus avancées n’ont pas été retrouvées dans un rapport de calcul ou un artefact associé. Aucune référence à un évaluateur indépendant, à des mesures expérimentales ou à une autorité de certification n’accompagne la conclusion industrielle.

## Conditions nécessaires pour rétablir un rapport de validation

Avant de publier des résultats G0–G5 pour ce scénario, joindre les artefacts identifiés et leurs hashes, les journaux du solveur et sa version, les définitions des conditions aux limites et des propriétés, le rapport de qualité de maillage, les scripts exacts de calcul des résidus, les sorties reproductibles, ainsi qu’une comparaison indépendante et une revue qualifiée. Une validation expérimentale ou réglementaire doit être documentée séparément si elle est revendiquée.

Le statut demeure **NON VALIDÉ** tant que ces éléments ne sont pas réunis et vérifiés. Aucun statut `PASS`, `VALIDATED` ou « certifié » n’est attribué par cette révision.
