# OpenFOAM Laminar Pipe Task Kit

Kit de tâche d’évaluation scientifique pour Frontier Evaluations : un cas de conduit laminaire entièrement spécifié, une solution de référence réellement exécutée sous OpenCFD OpenFOAM v2512, un verifier JSON dont les seuils ont été recalibrés sur cette exécution, et un environnement Docker reproductible.

## Fichiers

`instruction.md` contient les consignes destinées au modèle évalué. `verifier/verify.py` valide le résumé JSON avec la bibliothèque standard Python uniquement. `task/result.example.json` montre le format attendu. `submission/` contient la solution de référence réellement calculée : le cas complet, les journaux bruts, le rapport et le `result.json` mesuré. `Dockerfile` et `docker-entrypoint.sh` définissent l’environnement de tâche. `tests/` couvre le verifier.

## Preuves d’exécution disponibles

Le cas de référence a été exécuté le 21 novembre 2026 dans `opencfd/openfoam-run:2512` (build `_87ed40d2-20251219`), image ARM64. Les journaux sont archivés sans modification dans `submission/logs/` : `blockMesh.log`, `checkMesh.log`, `simpleFoam.log` et `postProcess.log`. Les codes de retour observés sont 0 pour chacun de ces outils.

Le maillage wedge de 5° compte 9 600 cellules et `checkMesh` conclut `Mesh OK`, avec un rapport d’aspect maximal de 80,08 et une non-orthogonalité maximale de 3,19e-6. `simpleFoam` a atteint `Time = 5000` en 217 s, avec des résidus finaux de 7,88e-11 pour `p` et 4,42e-7 pour la composante `Uz` (les composantes `Ux` et `Uy` sont à 2,7e-14 et 7,9e-14), et une erreur de continuité globale de −7,59e-14.

Les valeurs mesurées sont consignées dans `submission/result.json` et détaillées dans `submission/report.md` :

| Grandeur | Référence analytique | Mesure CFD | Écart |
|---|---:|---:|---:|
| perte de charge sur 1 m | 3,2 Pa | 3,2051 Pa | +0,159 % |
| débit massique | 7,8539816e-4 kg/s | 7,84402e-4 kg/s | −0,127 % |
| nombre de Reynolds | 100 | 99,873 | −0,127 % |

Une vérification indépendante du profil confirme la solution : la vitesse axiale sur l’axe vaut 0,019982 m/s, soit 1,998 fois la vitesse moyenne calculée, comme attendu pour un écoulement de Poiseuille établi.

Deux nuances doivent rester visibles. Le solveur s’est arrêté sur `endTime` et non sur le `residualControl` interne à 1e-6, car le résidu initial de `Uz` est resté légèrement au-dessus de ce seuil ; la convergence est donc revendiquée sur la base des résidus finaux inférieurs à 1e-5, de champs stationnaires et d’un bilan de masse à 1e-10, et ce raisonnement est explicité dans le rapport. Le débit est 0,13 % sous la valeur nominale parce que la face du wedge est un polygone rectiligne et non un arc : la surface du patch vaut 1,08945e-6 m² contre 1,09083e-6 m² pour le secteur exact.

## Utilisation du verifier

```bash
python3 verifier/verify.py submission/result.json
python3 -m unittest discover -s tests -v
```

Le code de sortie `0` indique que le JSON passe les contrôles configurés, `1` un résultat non conforme et `2` une erreur d’utilisation ou de lecture. Les seuils ont été recalibrés sur les écarts mesurés : 5 % sur la perte de charge (31 fois l’écart observé), 2 % sur les débits (16 fois), 1 % sur le Reynolds (8 fois), 0,5 % sur le déséquilibre de masse et 1e-5 sur les résidus (23 fois le pire résidu final observé). Huit tests passent, dont un test qui valide le JSON issu du calcul réel.

Ce script vérifie le contenu déclaré dans le JSON : il ne lance pas OpenFOAM et ne prouve pas à lui seul que les valeurs proviennent du cas fourni. La tâche prévoit une vérification séparée des fichiers du cas et du journal de solveur.

## Tester le conteneur en local

Pour valider le kit sur votre machine, sans réseau Docker particulier :

```bash
docker pull opencfd/openfoam-run:2512
docker run --rm -it -v "$PWD:/work" opencfd/openfoam-run:2512 bash
```

Dans le conteneur, vérifiez les binaires puis rejouez le cas de référence :

```bash
simpleFoam -help | head -5
cd /work/submission/case
blockMesh > /tmp/bm.log 2>&1 && checkMesh > /tmp/cm.log 2>&1 && simpleFoam > /tmp/sf.log 2>&1
tail -3 /tmp/cm.log && grep -E "Time = 5000|End" /tmp/sf.log
simpleFoam -postProcess -latestTime
```

Le fichier `constant/polyMesh` étant déjà présent dans `submission/case`, `blockMesh` n’est nécessaire que si vous modifiez `system/blockMeshDict`. Pour reconstruire l’image avec Python, depuis la racine du kit :

```bash
docker build -t laminar-pipe-task:openfoam2512 .
docker run --rm -it -v "$PWD:/work" laminar-pipe-task:openfoam2512
```

Le `Dockerfile` ajoute `python3` à l’image OpenCFD. Dans cet environnement d’exécution, le réseau bridge Docker n’était pas disponible et le conteneur a été lancé avec `--network=none` sur l’image officielle, sans reconstruire l’image locale ; la construction du `Dockerfile` n’a donc pas été validée ici et doit être testée lors du premier build.

## Choix de la version OpenFOAM

OpenCFD v2512 a été retenue plutôt que la version Foundation 12. Elle est publiée en amd64 et arm64, correspond au `Dockerfile` du kit, et son exécution complète a été vérifiée ici. La version Foundation 12 n’a pas été testée et ne doit pas être présentée comme équivalente : les dictionnaires matériaux et les functionObjects diffèrent entre les deux lignées, comme l’a montré le passage de `physicalProperties`/`momentumTransport` à `transportProperties`/`turbulenceProperties` et l’absence de `flowRatePatch` dans ce runtime 2512.

## Limites restantes

Le cas utilise un seul maillage de 9 600 cellules ; aucune étude de sensibilité au maillage n’a été conduite, et la tâche ne prétend donc pas à une certification de conception. La vérification porte sur un écoulement laminaire établi, sans effets d’entrée dans la section de mesure, conformément à l’énoncé. Le `result.json` est dérivé des sorties du solveur et du post-traitement, jamais recopié de la référence analytique.

## Références

L’image `opencfd/openfoam-run:2512` est publiée par OpenCFD. La documentation du `blockMesh` décrit la construction des wedges axisymétriques par sommets effondrés, et celle de `surfaceFieldValue` documente les opérations `sum` et `areaAverage` utilisées ici.

- [OpenFOAM v2512 announcement](https://www.openfoam.com/news/main-news/openfoam-v2512)
- [OpenCFD openfoam-run tags](https://hub.docker.com/r/opencfd/openfoam-run/tags)
- [blockMesh user guide](https://www.openfoam.com/documentation/user-guide/4-mesh-generation-and-conversion/4.3-mesh-generation-with-the-blockmesh-utility)
- [surfaceFieldValue reference](https://doc.openfoam.com/2312/tools/post-processing/function-objects/field/surfaceFieldValue/)
