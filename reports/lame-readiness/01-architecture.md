# Rapport d’architecture — Quantum-Hybrid-PINN

Quantum-Hybrid-PINN est un prototype de recherche qui réunit une interface Next.js, plusieurs services FastAPI, des outils CFD et des expériences PINN/FNO. Le dépôt est démontrable après correction du routage de preview PCCV, mais il ne constitue pas un service scientifique ou industriel validé. L’audit et les modifications sont locaux; aucun déploiement, accès à une base Supabase, commit ou push n’a eu lieu.

**État de référence :** branche `main`, HEAD initial `58581265b070d17836596b16c66df49ea5e4ab56`. Les changements locaux listés à la fin de ce rapport ne sont pas commités.

## Architecture observée

Le frontend principal se trouve dans `apps/web`. Il fournit le tableau de bord, les visualisations CFD et des routes API Next.js. L’application de simulations consomme des métadonnées de frames et des fichiers VTU statiques pour la prévisualisation CFD. Le chemin public qui est maintenant choisi est `/cfd-demo/pccv-valve-preview`, associé aux frames archivées du cas PCCV. Le preview LH₂ synthétique est bloqué dans cette page. [1]

Le backend principal est `apps/api/main.py`. Il assemble plusieurs routeurs FastAPI. Des applications autonomes, dont `hydrogen_api_v2.py` et `hydrogen_tfc_api.py`, coexistent avec ce point d’entrée. Cela impose de distinguer les chemins réellement montés dans l’application principale des services lançables séparément. [2] [3]

Le traitement asynchrone a deux formes visibles dans le dépôt : des tâches locales en mémoire et une voie BullMQ/Redis. La voie BullMQ n’est pas montée dans l’application FastAPI principale auditée. Il faut donc documenter l’entrypoint réellement utilisé avant toute mesure de performance ou mise en service. L’audit des sources ne permet pas de conclure à une exposition réseau.

Les modèles comprennent des PINN et des composants annoncés comme hybrides ou FNO. Les preuves reproductibles sont inégales. Aucun checkpoint d’évaluation indépendante n’a été identifié dans le checkout. Le PINN V8 entraîne sur des points de collocation; ses résidus d’entraînement ne remplacent pas des métriques sur des données tenues à l’écart. La route V8 expose certains paramètres qui ne sont pas tous transmis ou appliqués comme le nom de l’option pourrait le laisser croire. Le chemin FNO est rejeté par le contrat de phase examiné et aucun checkpoint FNO n’est versionné. Le cas NACA compare des prédictions au champ CFD qui a servi à construire les données, ce qui laisse une fuite d’évaluation possible.

## Données et traçabilité

Le cas retenu pour la démonstration est un run PCCV archivé, calculé par OpenFOAM. Ses preuves comprennent un journal de solveur, un journal de maillage, des historiques, un manifeste et huit exports VTU. Les VTU contiennent `p` et `U`. Ils ne contiennent ni température, ni densité. `p` est une pression cinématique en m²/s², pas une pression en Pa. [4] [5]

Le module de traçabilité mesure–modèle–opérateur contient un contrat logiciel et des tests avec des données et runners explicitement synthétiques. Aucun runner de production n’est activé. Le stockage Supabase et les routes d’intégration ne sont pas utilisés pendant cette mission. La Phase 5 d’Industrial Measurement Traceability reste hors périmètre. [6]

## Ajustements locaux justifiés

Les modifications se limitent à la fiabilité de la démonstration PCCV : des sidecars décrivent maintenant seulement `p` et `U`; le résolveur de preview sélectionne les frames PCCV archivées; la page signale la portée du calcul; le preview LH₂ synthétique est désactivé. Le visualiseur ne propose maintenant que les champs scalaires nodaux pris en charge par son renderer. Le vecteur `U` reste dans les fichiers source, mais n’est pas présenté comme un scalaire. Des tests vérifient le routage, le filtrage des champs, les hashes et la synchronisation des huit frames. Ces ajustements corrigent des métadonnées et des chemins de visualisation erronés sans supprimer les capacités de calcul du dépôt.

Fichiers modifiés ou ajoutés : [`page.tsx`](../../apps/web/app/dashboard/simulations/page.tsx), [`demo-preview.ts`](../../apps/web/lib/cfd/demo-preview.ts), [`sidecar.json`](../../apps/web/public/cfd-demo/pccv-valve-preview/sidecar.json), [`CFDViewer.tsx`](../../apps/web/components/cfd/CFDViewer.tsx), [`renderable-scalars.ts`](../../apps/web/lib/cfd/renderable-scalars.ts), [`cfd-demo-preview.test.ts`](../../apps/web/__tests__/cfd-demo-preview.test.ts), [`renderable-scalars.test.ts`](../../apps/web/__tests__/renderable-scalars.test.ts), [`build_transient_sidecar.py`](../../tools/build_transient_sidecar.py), [`README_FR.md`](../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/README_FR.md) et les tests Python associés.

## Décision d’architecture

Aucune réécriture globale n’est recommandée. Avant une collaboration technique, il faut figer l’entrypoint backend, rendre explicites les dépendances optionnelles, établir des checkpoints/versionnements des modèles et séparer les jeux d’entraînement des jeux d’évaluation. La configuration d’authentification et les workers doivent être audités dans leur environnement de déploiement avant toute conclusion de sécurité.

## Références

[1]: ../../apps/web/app/dashboard/simulations/page.tsx "Page simulations modifiée dans le checkout local"
[2]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/apps/api/main.py "Application FastAPI principale"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/apps/api/hydrogen_api_v2.py "API PINN hydrogène V8"
[4]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/run_manifest.json "Manifeste du run PCCV archivé"
[5]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/sidecar.json "Sidecar PCCV corrigé dans le checkout local"
[6]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/docs/MEASUREMENT_TRACEABILITY.md "État logiciel du parcours de traçabilité"
