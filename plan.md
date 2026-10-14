# Plan — intégration complète de `Lh2_cryo`

## Objectif et décisions

Réutiliser le contrat CFD et le formulaire d’import déjà présents dans l’application pour intégrer dans le projet de production `Lh2_cryo` la reconstruction `ArticleAxisym50L`, puis enregistrer une démonstration exploitable par des partenaires commerciaux, investisseurs, clients ou partenaires industriels. La source reste l’archive remise par l’utilisateur; aucune frame, unité, résidu ou donnée scientifique ne sera inventé.

L’archive contient huit topologies distinctes (trois maillages volumiques et cinq maillages de surface) avec 37 temps exportés. Ces séries ne seront pas concaténées en un maillage unique : chaque topologie recevra sa propre analyse `cfd-volume.v1`, avec les 37 frames originales, ses champs mesurés et ses hashes. L’analyse fluide complète sera créée en dernier afin qu’elle demeure la vue la plus récente. L’analyse 32-frames existante est immuable et sera conservée.

Pour permettre 37 fichiers dans un import, relever à 64 la limite par défaut du proxy et du backend, tout en conservant les contrôles de taille et d’intégrité. Corriger l’initialisation du curseur de temps pour afficher le premier instant réellement exporté (33 s, pas 0 s) et réinitialiser le sélecteur sur un champ disponible lors du chargement d’un autre maillage. Les surfaces seront nommées comme telles dans l’en-tête de la visualisation. Tous les jeux resteront explicitement `UNVALIDATED`; les résidus absents demeureront nuls et les critères de preuve non fournis resteront faux. Aucun état VTU 0 s ne sera créé, puisqu’il n’existe pas dans l’archive.

## Structure et responsabilités existantes

- `apps/web/components/cfd/CFDImportForm.tsx` : formulaire et téléversement signé des fichiers VTU et du sidecar.
- `apps/web/app/api/cfd/upload-session/route.ts` et `import-storage/route.ts` : session Storage et proxy d’import authentifié.
- `apps/api/cfd_import_router.py` : validation de contrat, de hashes, de champs, de topologie et persistance immuable.
- `apps/web/lib/cfd/cfd-contract.ts`, `cfd-validation.ts`, `cfd-normalize.ts` : contrat, validation et buffers de rendu.
- `apps/web/components/cfd/CFDViewer.tsx` et `CFDControls.tsx` : visualisation, choix de champ, temps de simulation et exports.
- L’archive source, les sidecars locaux et les sorties vidéo restent hors du dépôt Git; seules les corrections fonctionnelles et la documentation de capacité peuvent être versionnées.

## Direction visuelle

- Interface scientifique sombre actuelle, contrastes cyan et libellés industriels : **0,08 — retenue**, par cohérence avec le tableau de bord existant.
- Rapport blanc de type publication : **0,06 — écartée**, car elle ne correspond pas à l’interface à filmer.
- Habillage cinématique promotionnel : **0,04 — écartée** pour la capture exhaustive, afin de garder les contrôles et les résultats de l’application fidèles.

Aucun redesign du dashboard n’est prévu; la vidéo montrera les écrans réels, les noms de champs, les unités, les temps et le statut scientifique exact.
