# Audit scientifique — Palier VOF PLIC 2D

## Ce que les fichiers démontrent directement

Le script construit une goutte circulaire de rayon `R=0,22 m` dans un domaine carré `1 m × 1 m`, sur une grille `128 × 128`. La fraction volumique liquide est calculée par quadrature de cellule. Dans les cellules mixtes, une normale de Youngs est calculée et un plan PLIC est reconstruit par inversion binaire de la fraction de cellule.

La tension superficielle est fixée explicitement à `sigma=0,002 N/m`. La pression extérieure vaut `100000 Pa` et la pression intérieure est construite avec la loi de Laplace 2D du cercle :

```text
Delta p = sigma / R = 0,009090909 Pa
```

Trois frames statiques identiques sont écrites au format VTK, avec un fichier PVD. Le sidecar indique les champs, les unités, le maillage et les erreurs.

## Contrôles effectivement réalisés

```text
204 cellules mixtes
erreur maximale de fraction PLIC : 9,765625e-04
erreur maximale de normale dans la bande d’interface : 1,676099e-04
erreur moyenne de courbure dans la bande : 1,180068e-01 1/m
pression de Laplace : PASS
frames/PVD/PNG : PASS
```

## Interprétation

Ce cas vérifie la géométrie PLIC, la représentation de la fraction liquide, la normale, une estimation de courbure et la cohérence analytique de la pression de Laplace pour une goutte statique. Il s’agit d’une vérification géométrique et analytique, pas d’un calcul temporel Navier–Stokes.

## Ce qui n’est pas démontré

Le cas ne démontre pas une advection VOF multidimensionnelle, la reconstruction PLIC après déplacement, la conservation sous déformation, la tension superficielle CSF dans un solveur de quantité de mouvement, ni la stabilité pression–courbure d’un solveur compressible.

Aucune loi Hertz–Knudsen ou Schrage n’est utilisée. Il n’y a pas de transfert de masse, d’EOS liquide/vapeur branchée, de solveur deux-fluides, de turbulence ou d’AMR.

## Prochaines étapes nécessaires

Il faut ensuite ajouter séparément : advection VOF PLIC avec test de translation d’une goutte, force CSF et test de goutte statique dynamique, puis loi de changement de phase documentée et vérifiée. L’AMR ne devra être activé qu’après conservation de la fraction liquide et des variables conservatives sur une grille fixe.
