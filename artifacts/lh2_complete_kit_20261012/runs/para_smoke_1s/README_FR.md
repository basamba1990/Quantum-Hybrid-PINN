# Smoke test OpenFOAM ParaHydrogen — 1 s

- Solveur : OpenFOAM Foundation 12, `foamMultiRun`
- Bibliothèques compilées : `liblh2EOS.so`, `liblh2RanzMarshallPhaseChange.so`, `liblh2ReducedCHTFoam.so`
- Composition déclarée dans le cas : ParaHydrogen, seuils `Tc=32.93785506891549 K`, `Pc=1285776.1785274085 Pa`
- Temps simulé : 0–1 s, sorties de champs à 0.5 s et 1 s
- Cas : reconstruction axisymétrique en wedge, 2 304 cellules, pas la géométrie 3D finale à fonds bombés
- Pression exportée : champ `p` absolu, moyenne volumique
- Bilans indépendants : `balances_independent.json` et `.csv`

## Statut

`SOLVER_SMOKE_PASS_WITH_EVIDENCE_GAP`

Le solveur termine sans `FOAM FATAL` et produit les champs physiques. La fermeture énergétique externe reste non validée, car les `wallHeatFlux` n’ont pas été écrits aux temps 0.5 s et 1 s dans cette campagne. Le fichier de bilan conserve ces valeurs comme indisponibles; aucune valeur n’est inventée.

Ce résultat ne suffit pas à déclarer le projet `VALIDATED` : il manque encore l’EOS monophasique supercritique intégrée au solveur, les functionObjects de bilans à chaque sortie, les trajectoires multi-cas, la comparaison indépendante CFD/PINN, la calibration de l’incertitude et l’approbation humaine de la règle d’action.
