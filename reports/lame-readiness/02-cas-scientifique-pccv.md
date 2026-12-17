# Fiche scientifique — calcul transitoire PCCV reconstruit

Le cas PCCV archivé est le meilleur exemple reproductible du dépôt pour une démonstration logicielle. Il documente un calcul CFD réalisé avec OpenFOAM v2512 et `pimpleFoam`. Il ne représente pas la géométrie CAO officielle et n’a pas été confronté à une solution de référence ou à des mesures expérimentales. La validation expérimentale reste **INCONCLUSIVE**. [1] [2]

## Problème physique et équations

Le modèle est monophasique, incompressible, Newtonien, laminaire et isotherme. Les équations résolues sont la conservation de masse incompressible et la quantité de mouvement :

\[
\nabla\cdot\mathbf{U}=0,
\qquad
\frac{\partial\mathbf{U}}{\partial t}+\nabla\cdot(\mathbf{U}\mathbf{U})=-\nabla p+\nabla\cdot(\nu\nabla\mathbf{U}).
\]

Dans ce cas incompressible, `p` désigne la pression cinématique, soit la pression divisée par la masse volumique de référence. Le fichier OpenFOAM donne les dimensions `[0 2 -2 0 0 0 0]`, donc m²/s². Aucune masse volumique n’est spécifiée pour convertir ce champ en Pa. Le champ `U` est une vitesse en m/s. Le run ne calcule pas de température `T`, de densité `rho` ni d’énergie. [3] [4]

## Paramètres, unités et frontières

| Élément | Valeur du run archivé |
|---|---:|
| Solveur et version | `pimpleFoam`, OpenFOAM v2512 |
| Régime | laminaire, incompressible, isotherme |
| Viscosité cinématique `nu` | `1,5 × 10⁻⁵ m²/s` |
| Champ initial `U` | `(1, 0, 0) m/s` |
| Champ initial `p` | `0 m²/s²` |
| Pas et durée | `0,001 s`; de `0` à `0,07 s` |
| Sorties | huit états de `0` à `0,07 s`, espacés de `0,01 s` |
| Maillage | 104 950 cellules |
| Diamètre nominal utilisé pour `Re` | `0,020 m`, hypothèse du pilote |

Les frontières sont `inlet`, `outlet`, `sideWalls`, `front`, `back` et `pccvWall`. L’entrée impose `U=(1,0,0) m/s` avec gradient nul de `p`. La sortie impose `p=0` en pression jauge cinématique et un gradient nul de `U`. Les parois sont sans glissement. `front` et `back` sont des plans de symétrie. [3] [5]

La géométrie provient d’une reconstruction analytique maillée par `snappyHexMesh`. La documentation du pilote indique `D=0,020 m` et `R_body=0,040 m` comme hypothèses de test. Ces dimensions ne sont pas attribuées à l’article source. [6]

## Méthode numérique

Le calcul utilise Euler en temps. La convection de `U` est discrétisée par `Gauss linearUpwind grad(U)`. Le laplacien utilise `Gauss linear corrected`. Le contrôleur PIMPLE indique deux correcteurs externes, deux correcteurs de pression et un correcteur non orthogonal. Le solveur de pression est GAMG avec une tolérance de `10⁻⁸`; celui de `U` est `smoothSolver` avec une tolérance de `10⁻⁹`. [7]

Avec `U=1 m/s`, `D=0,020 m` et `nu=1,5×10⁻⁵ m²/s`, le Reynolds nominal vaut `Re ≈ 1 333`. Cette valeur dépend du diamètre hypothétique. Elle n’établit pas à elle seule que l’écoulement du composant réel est laminaire.

## Résultats disponibles

Le manifeste associe l’identifiant `PCCV-TRANSIENT-RUN-001` à huit frames et à un maillage de 104 950 cellules. Il rapporte un résidu linéaire maximal de `9,8415×10⁻⁹` et une mesure cumulée finale de continuité de `−8,6916×10⁻⁸`. Le journal indique un maximum du nombre de Courant de `0,6640`. Ce sont des diagnostics du run archivé, pas une erreur par rapport à une solution de référence. [1] [8]

Le sidecar et les huit exports affichent uniquement `p` et `U`. Aucun bilan d’énergie n’est applicable au modèle isotherme enregistré. L’historique de continuité ne fournit pas un tableau documenté de débits massiques entrée/sortie en kg/s.

## Critères de validité

Les résultats décrivent uniquement cette géométrie reconstruite, cette viscosité, ces conditions d’entrée et de sortie et cette fenêtre de temps. Le dépôt ne fournit ni étude de convergence en maillage ou en pas de temps, ni étude de sensibilité, ni comparaison quantitative à une référence indépendante. Les conditions industrielles, multiphasiques ou cryogéniques sont hors du domaine de ce calcul.

## Références

[1]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/run_manifest.json "Manifeste PCCV"
[2]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/README_FR.md "Documentation de portée du cas PCCV dans le checkout local"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/0/U "Champ vitesse initial et conditions limites"
[4]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/0/p "Champ pression cinématique et conditions limites"
[5]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/system/controlDict "Fenêtre temporelle et écriture"
[6]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/analytic_geometry/geometry_manifest.json "Hypothèses de reconstruction de géométrie"
[7]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/system/fvSolution "Contrôleurs et solveurs algébriques"
[8]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/solver.log "Journal OpenFOAM archivé"
