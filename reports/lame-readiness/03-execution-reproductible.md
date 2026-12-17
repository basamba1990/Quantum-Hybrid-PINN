# Exécution reproductible — cas PCCV transitoire

Le dépôt contient un run PCCV archivé sous l’identifiant `PCCV-TRANSIENT-RUN-001`. Il a été exécuté avec OpenFOAM v2512. Le solveur OpenFOAM n’est pas disponible dans l’environnement d’audit actuel; le calcul CFD n’a donc pas été relancé pendant cette mission. Les commandes ci-dessous décrivent la procédure prévue pour un environnement OpenFOAM compatible. [1] [2]

## Environnement constaté pendant l’audit

L’audit s’est déroulé le 17 décembre 2026 sur Python 3.12.3, Node.js 22.23.4, pnpm 10.4.1, Next.js 15.5.18 et Vitest 2.1.9. Le venv Python temporaire contenait pytest 9.2.0, httpx 0.29.0, CoolProp 8.1.0, meshio 5.3.5, NumPy 2.5.5, Pydantic 2.14.4 et FastAPI 0.166.0. Le build Web et Vitest ont utilisé les dépendances présentes dans `apps/web/node_modules`.

`pimpleFoam`, `snappyHexMesh` et `checkMesh` n’étaient pas disponibles dans le sandbox. `torch`, `pennylane`, `scipy` et le paquet Python `supabase` étaient également absents de l’environnement concerné. Aucun identifiant ou secret Supabase n’a été utilisé. Les versions Python listées décrivent le venv temporaire; elles ne sont pas fixées dans un lockfile du dépôt.

## Rejouer le solveur dans un environnement OpenFOAM

Depuis la racine du dépôt, installer une version compatible et charger son script `bashrc`. L’exemple de chemin ci-dessous correspond à une installation Linux OpenFOAM v2512; le chemin dépend de l’installation locale.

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

Avant le calcul, vérifier la version renvoyée par OpenFOAM et conserver la sortie complète des commandes. Le fichier STL est une reconstruction du pilote. La commande `snappyHexMesh -overwrite` remaille le cas local; exécuter la séquence dans une copie de travail si l’on veut préserver strictement les artefacts archivés.

## Construire les manifestes et le sidecar

Après le solveur, revenir à la racine du dépôt et assembler le run :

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

Le sidecar doit exposer `p` en m²/s² et `U` en m/s. Il ne doit pas annoncer de `T`, `rho` ou de pression en Pa. Pour le preview statique local, copier les frames VTU dans `apps/web/public/cfd-demo/pccv-valve-preview/`, copier le sidecar, puis exécuter `python3 tools/adapt_public_cfd_sidecar.py`.

## Vérifier les artefacts et l’interface

```bash
PYTHONPATH=tools python3 -m pytest -q \
  pilot_case/PILOT-PCCV-TRANSIENT-001/test_pccv_artifacts.py
pnpm --dir apps/web test
pnpm --dir apps/web build
```

Le premier test vérifie les champs, les empreintes et la cohérence entre le sidecar et les huit frames. Les tests Vitest vérifient le routage PCCV, l’exclusion du preview synthétique LH₂ et le filtrage des champs vectoriels que le renderer ne sait pas afficher comme scalaires.

Pendant cet audit, 11 tests Python ciblés sur les artefacts PCCV et les parseurs ont passé à la relance finale. Sept suites Vitest ont passé, soit 37 tests. `pnpm --dir apps/web build` a réussi. Ces vérifications logicielles ne relancent pas OpenFOAM et ne prouvent pas la convergence physique.

## Résultats et limites de reproductibilité

Le run archivé s’étend de `0` à `0,07 s`, avec `dt=0,001 s` et huit sorties espacées de `0,01 s`. Le manifeste rapporte un résidu linéaire maximal de `9,8415×10⁻⁹`; le journal donne un maximum de Courant de `0,6640`. Le run manifest contient aussi une déclaration de reproduction indépendante et des hashes de journaux, mais les dossiers temporaires de cette reproduction ne font pas partie de l’archive courante. Le présent audit n’a pas vérifié ces dossiers indépendamment. [1] [3]

Aucune valeur de résultat expérimental n’est requise pour rejouer le cas. Les entrées sont les fichiers OpenFOAM versionnés et le STL paramétrique. La validation expérimentale est **INCONCLUSIVE**.

## Références

[1]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/run_manifest.json "Manifestes et identifiant du run PCCV"
[2]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/README_FR.md "Procédure d’exécution du cas dans le checkout local"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/independent_reproduction.json "Déclaration archivée de reproduction indépendante"
