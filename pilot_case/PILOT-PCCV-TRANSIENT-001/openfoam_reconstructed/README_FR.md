# Cas PCCV transitoire reconstruit — exécution reproductible

Ce dossier contient un calcul OpenFOAM v2512 exécuté avec `pimpleFoam`. Le domaine utilise une géométrie analytique reconstruite, fermée et maillée avec `snappyHexMesh`. Il ne s’agit ni de la CAO officielle de l’article, ni d’une validation industrielle ou LH₂.

Le modèle est monophasique, incompressible, Newtonien, laminaire et isotherme. Les champs calculés sont la pression cinématique `p` en m²/s² et la vitesse `U` en m/s. Aucun champ température `T` ni densité `rho` n’est calculé dans ce cas.

## Configuration archivée

| Paramètre | Valeur |
|---|---:|
| Solveur | OpenFOAM v2512, `pimpleFoam` |
| Modèle de turbulence | `laminar` |
| Viscosité cinématique `nu` | 1,5 × 10⁻⁵ m²/s |
| Vitesse initiale et d’entrée | (1, 0, 0) m/s |
| Pression de sortie | jauge 0, champ `p` cinématique |
| Début et fin | 0 s et 0,07 s |
| Pas de temps | 0,001 s |
| Écriture | toutes les 0,01 s, huit frames |
| Maillage archivé | 104 950 cellules |

Les frontières sont `inlet`, `outlet`, `sideWalls`, `front`, `back` et `pccvWall`. L’entrée impose une vitesse fixe, la sortie impose une pression fixe et une vitesse à gradient nul. Les murs sont sans glissement. `front` et `back` sont des plans de symétrie.

## Reproduction du calcul

Installer une version OpenFOAM compatible et consigner la version exacte. Le dépôt a été exécuté avec v2512. Le chemin du script `bashrc` dépend de l’installation locale.

```bash
source /usr/lib/openfoam/openfoam2512/etc/bashrc
cd pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed
blockMesh
surfaceCheck constant/triSurface/pccv_analytic_reconstructed.stl
snappyHexMesh -overwrite
checkMesh | tee run/checkMesh.log
pimpleFoam | tee run/solver.log
foamToVTK -ascii -time '0:0.07' -fields '(p U)' | tee run/foamToVTK.log
```

Cette séquence recalcule le solveur. Elle ne modifie aucune base distante. Le fichier STL est celui du dépôt, une reconstruction paramétrique. Remplacer ce fichier exige une autorisation et une révision de géométrie distinctes.

## Assemblage des preuves et du sidecar

Depuis la racine du dépôt, créer les huit frames, les historiques, le manifeste et l’archive du cas à partir des fichiers produits par OpenFOAM :

```bash
python3 tools/assemble_pccv_transient_run.py \
  --case-dir pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed \
  --run-id PCCV-TRANSIENT-RUN-001

python3 tools/build_transient_sidecar.py \
  --run-dir pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run \
  --out pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/sidecar.json \
  --case-id PCCV-TRANSIENT-RUN-001 \
  --mesh-revision pccv-analytic-openfoam2512-v1
```

Le sidecar décrit seulement `p` et `U`. L’unité de `p` suit ses dimensions OpenFOAM `[0 2 -2 0 0 0 0]`; ce champ n’est pas une pression en Pa.

Pour préparer les fichiers statiques du visualiseur local, copier les huit frames et le sidecar assemblé, puis adapter les chemins relatifs :

```bash
cp pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/frames/frame_*.vtu \
  apps/web/public/cfd-demo/pccv-valve-preview/
cp pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/sidecar.json \
  apps/web/public/cfd-demo/pccv-valve-preview/sidecar.json
python3 tools/adapt_public_cfd_sidecar.py
```

Exécuter ensuite les tests d’intégrité et de sélection du preview. Le navigateur doit charger `/cfd-demo/pccv-valve-preview`, qui pointe sur les frames archivées du cas retenu.

```bash
PYTHONPATH=tools python3 -m pytest -q \
  pilot_case/PILOT-PCCV-TRANSIENT-001/test_pccv_artifacts.py
pnpm --dir apps/web test
```

## Portée des résultats

Le manifeste conservé déclare huit états entre 0 et 0,07 s, un maillage de 104 950 cellules et une reproduction indépendante archivée. Le résidu linéaire maximal indiqué est 9,84 × 10⁻⁹. L’erreur de continuité cumulée finale indiquée est −8,69 × 10⁻⁸. Ces valeurs décrivent le run archivé; elles ne constituent pas une comparaison à une solution de référence.

Aucune étude de convergence en maillage ou en temps, aucun bilan énergétique, aucune comparaison de référence quantitative et aucune mesure expérimentale ne sont fournis. La validation expérimentale est **INCONCLUSIVE**. Ne pas présenter le résultat comme validé par le LAME.
