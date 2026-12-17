# Guide de démonstration technique au LAME

La démonstration peut présenter un workflow CFD archivé et traçable autour du cas PCCV reconstruit. Elle ne doit pas être présentée comme une validation par le LAME, une validation expérimentale ou une simulation LH₂. Le statut expérimental est **INCONCLUSIVE**. [1] [2]

## Préparation

1. Lancer l’application web localement selon la procédure habituelle du dépôt. Ne pas publier le site pendant cette mission.
2. Ouvrir le tableau de bord des simulations. La page doit sélectionner le preview `/cfd-demo/pccv-valve-preview`.
3. Vérifier que le sidecar affiche uniquement les champs `p` et `U`, que huit temps sont disponibles et que l’avertissement de portée PCCV est visible.
4. Garder à portée les fichiers `run_manifest.json`, `solver.log`, `checkMesh.log`, `residual_history.csv` et `balance_history.csv`.
5. Ne pas activer le preview synthétique LH₂. Ne pas sélectionner l’ancien dossier `/cfd-demo/pccv-transient-run-001-real`, qui n’est pas la source retenue.

## Déroulé proposé

**Présenter le problème.** Expliquer que le calcul porte sur un composant PCCV représenté par une reconstruction analytique. Les dimensions du pilote sont des hypothèses. Elles ne remplacent pas la CAO officielle.

**Montrer les hypothèses.** Indiquer le modèle laminaire, incompressible, Newtonien et isotherme, avec `nu=1,5×10⁻⁵ m²/s`. La vitesse d’entrée et initiale est `(1,0,0) m/s`. La pression de sortie est une pression jauge nulle dans le champ `p` cinématique.

**Expliquer la méthode.** Présenter `pimpleFoam`, le maillage de 104 950 cellules, le pas de temps de `0,001 s` et la fenêtre de `0` à `0,07 s`. Les huit frames sont espacées de `0,01 s`.

**Montrer les résultats archivés.** Dans le visualiseur, sélectionner `p` et parcourir les frames. Le renderer courant ne prend en charge que des champs scalaires nodaux; `U` reste dans le VTU comme vecteur à trois composantes, mais il n’est pas proposé comme scalaire dans le menu. Les exports contiennent `p` et `U`, pas `T` ou `rho`. La pression `p` est en m²/s², pas en Pa. [3] [4] [5]

**Présenter les diagnostics.** Le run archivé affiche un résidu linéaire maximal de `9,8415×10⁻⁹`, une continuité cumulée finale de `−8,6916×10⁻⁸` et un nombre de Courant maximal de `0,6640`. Présenter ces nombres comme des diagnostics numériques, pas comme une erreur expérimentale. [2]

**Exposer les limites.** Signaler l’absence d’étude de convergence maillage/temps, de comparaison à une référence, de bilan énergétique et de mesure indépendante. Aucun résultat LH₂ ou résultat expérimental ne doit être attribué à ce run.

## Réponses à garder cohérentes

- **Le calcul a-t-il été validé par le LAME?** Non. Aucun examen ni validation du LAME n’a été réalisé.
- **S’agit-il d’une mesure expérimentale?** Non. Il s’agit d’un résultat CFD archivé.
- **La pression est-elle en Pa?** Non. Le champ `p` est une pression cinématique en m²/s².
- **Le modèle inclut-il température et densité?** Non. Les seuls champs exportés sont `p` et `U`.
- **Est-ce un résultat LH₂?** Non. Le cas PCCV est monophasique et isotherme.
- **Peut-on conclure à la précision physique?** Non. Aucune comparaison indépendante ni étude de convergence n’est fournie.

## Critère de démonstration réussie

La démonstration est réussie si les participants peuvent relier les champs affichés au manifeste et aux fichiers source, comprendre les unités et les conditions limites, et voir les limites affichées à l’écran. Elle ne cherche pas à obtenir une approbation scientifique ou industrielle.

## Références

[1]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/README_FR.md "Portée et paramètres du cas PCCV dans le checkout local"
[2]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/run_manifest.json "Manifeste du run PCCV"
[3]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/sidecar.json "Champs et frames du sidecar PCCV corrigé localement"
[4]: ../../apps/web/components/cfd/CFDViewer.tsx "Sélecteur des champs scalaires du visualiseur"
[5]: ../../apps/web/components/cfd/CFDMeshRenderer.tsx "Renderer de surface limité aux champs scalaires nodaux"
