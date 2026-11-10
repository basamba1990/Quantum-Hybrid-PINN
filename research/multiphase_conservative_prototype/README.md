# Kit de vérification multiphasique — prototype séparé

## Ce kit contient

`verify_operators.py` vérifie séparément :

1. transport VOF 1D conservatif de `alpha_liquid` par flux upwind périodique ;
2. transfert de masse prescrit avec convention `mdot_lv > 0 : liquide -> vapeur` ;
3. fermeture RANS choisie : viscosité turbulente de longueur de mélange
   `mu_t = rho * l_m^2 * |du/dy|` ;
4. raffinement 1D par fractionnement de cellules avec conservation de la masse extensive.

`visualize_operator_kit.py` produit :

```text
results/vof_frame_*.csv
results/vof_frame_*.png
results/vof_contact_sheet.png
results/operator_kit_sidecar.json
results/operator_verification.json
```

Le sidecar indique pour chaque frame le temps généré, le champ, l’unité et les extrema. Les images utilisent une échelle commune `[0,1]` pour `alpha_liquid`.

## Exécution

```bash
python3 verify_operators.py
python3 visualize_operator_kit.py
```

## Ce qui est effectivement vérifié

```text
0 <= alpha_liquid <= 1
conservation de l’intégrale VOF
conservation de la masse liquide + vapeur pour la source prescrite
positivité de mu_t
conservation après fractionnement AMR
```

## Ce qui n’est pas encore un solveur LH₂/GH₂

Le transfert de masse est une source prescrite de test, pas une loi thermodynamique de changement de phase. Aucun modèle Hertz–Knudsen, Schrage ou loi issue d’une corrélation publiée n’est sélectionné ici.

La VOF est 1D et ne représente donc pas encore :

```text
normale multidimensionnelle
courbure
tension superficielle
reconstruction géométrique PLIC
flux compressible deux-fluides
```

L’AMR vérifie le fractionnement conservatif, mais ne contient pas encore la coalescence avec reflux des flux sur une hiérarchie temporelle. Le modèle RANS est une fermeture de viscosité turbulente de test ; il n’est pas encore couplé au solveur compressible LH₂/GH₂.
