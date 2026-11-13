# État du couplage direct après audit

## Déjà branché dans le prototype compressible

Le répertoire `compressible_vof_schrage` contient dans le même pas de temps :

```text
flux HLL compressibles
conduction de Fourier
force CSF
advection PLIC de alpha
source Schrage
bilan thermique local de T_interface
```

## Non encore branché dans ce même flux physique

Les éléments suivants existent comme modules séparés mais ne sont pas encore utilisés directement par le flux HLL/CSF du solveur :

```text
EOS réelle p(rho,T) dans primitive/HLL
rho*k et rho*epsilon dans les flux HLL
prolongation AMR des flux HLL/CSF
reflux physique par variable conservative
```

Le sous-palier `coupled_rans_amr` vérifie la conservation et le reflux sur un vecteur d’état complet avec flux de contrôle. Il ne doit pas être décrit comme un reflux HLL/CSF physique tant que les flux du solveur compressible ne lui sont pas transmis.

## Validation NASA point par point

La comparaison temporelle est bloquée factuellement : la notice NASA NTRS du rapport 1991 fournit le PDF et aucun fichier associé. Les séries `t,P_exp(t)` n’y sont pas disponibles sous forme machine-readable.

Le comparateur refuse donc de produire une métrique sans fichiers expérimentaux réels. Aucune courbe synthétique n’est créée.
