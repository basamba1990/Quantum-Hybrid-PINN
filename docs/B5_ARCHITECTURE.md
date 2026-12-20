# B5 — Architecture du moteur et paquet de preuves QHP

## Objectif

Le premier incrément B5 formalise une frontière stable entre le moteur Quantum-Hybrid-PINN (QHP), ses contrats d'entrée/sortie et un paquet de preuves scientifique minimal. Il conserve les fonctionnalités B4 de stockage local, reprise, registre et sauvegarde des exécutions. Il n'ajoute ni Supabase, ni déploiement, ni accès réseau.

## Responsabilités

- **QHP Execution Engine** : reçoit une entrée canonique conforme aux contrats température, exécute le modèle/solveur local déclaré et produit un résultat d'exécution. QHP ne fabrique pas de mesure et ne transforme pas un résultat logiciel en preuve scientifique.
- **Evidence Package Builder** : assemble l'identité de l'exécution, les entrées, le résultat, la provenance déclarée et les statuts. Il calcule les empreintes SHA-256 déterministes et rejette les objets non finis ou incohérents.
- **Contract Boundary** : `temperature.v1`, `provenance.v1` et `scientific-validation.v1` sont les contrats QHP versionnés. Le contrat LAME v1 déjà présent reste compatible côté transmission; il n'est pas réimplémenté par B5.
- **IMT boundary** : IMT est l'autorité contractuelle externe pour la traçabilité de mesure lorsque cette intégration est disponible. QHP ne duplique ni son registre, ni sa validation de provenance, ni ses attestations. Le paquet QHP peut référencer une provenance IMT, mais ne prétend pas la certifier.
- **B4 local persistence** : le registre SQLite et le mécanisme de backup B4 restent inchangés et hors du paquet scientifique minimal.

## Paquet de preuves

`qhp-scientific-evidence-package.v1` contient :

1. un `temperature` normalisé en kelvins;
2. une `provenance` explicite (`synthetic`, `historical`, `experimental` ou `simulation`) et les disponibilités instrument/calibration/incertitude;
3. une section `execution` avec entrée, résultat et hash de chacun;
4. une section `validation` avec trois dimensions indépendantes : `software`, `metrological`, `scientific`, puis un `overall` dérivé;
5. des limites textuelles qui empêchent toute interprétation excessive des hashes.

Un résultat logiciel déterministe peut être `software: PASS` alors que `metrological: INCONCLUSIVE` et `scientific: INCONCLUSIVE`. `PASS` scientifique est réservé à une affirmation fournie par l'appelant avec ses critères et références; le constructeur par défaut n'invente aucune donnée LAME.

## Invariants et sécurité

- Les hashes couvrent l'objet exact avant son champ digest.
- Une altération d'entrée, de résultat ou de température invalide le paquet.
- Les températures sont finies et strictement supérieures au zéro absolu après normalisation.
- Les statuts acceptés sont `PASS`, `FAIL` et `INCONCLUSIVE`; l'absence de preuve ne vaut jamais `FAIL` ni `PASS` scientifique.
- Le paquet est un artefact local de calcul; il ne signe pas l'émetteur et ne prouve pas à lui seul l'exécution d'un modèle ou la validité physique.

## Flux B5

L'orchestrateur valide l'entrée, invoque le moteur local, construit le paquet, puis peut le remettre au stockage B4. La publication, la persistance distante et l'intégration IMT sont des étapes ultérieures et ne font pas partie de cet incrément.
