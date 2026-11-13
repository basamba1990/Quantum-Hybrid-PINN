# Intégration EOS réelle HLL à sept variables — état

Le candidat `src/coupled_solver_real7_candidate.py` initialise et évalue directement :

```text
rho, rho*u, rho*v, rho*E, alpha_l, rho*k, rho*epsilon
EOS réelle ParaHydrogen
fermeture d’équilibre rho-E-alpha
vitesse du son de Wood
flux HLL x/y à sept composantes
force CSF dans quantité de mouvement et énergie
```

Le premier pas de temps est volontairement contrôlé. Le candidat s’arrête si `rho`, `rho*E` et `alpha_l` ne correspondent plus à un état d’équilibre biphasique. Lors du test, l’arrêt intervient après le premier flux HLL/CSF : l’évolution conservative modifie `rho` et `rho*E`, tandis que le champ VOF `alpha_l` n’est pas encore mis à jour par une loi thermodynamique compatible.

Cette erreur est un résultat de vérification, pas une erreur à contourner. Projeter l’énergie ou alpha pour forcer la cohérence détruirait la conservation. La prochaine fermeture nécessaire est un système multiphasique non équilibré ou un transport couplé de variables de phase, avec sources de masse/énergie Schrage et conditions de saut.

Le solveur principal historique est restauré afin que le dépôt ne contienne pas un exécutable présenté à tort comme validé.
