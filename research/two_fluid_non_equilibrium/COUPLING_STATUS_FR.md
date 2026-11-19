# État du raccordement diphasique — 19 novembre 2026

## Implémenté et testé isolément

- La fermeture thermique retourne désormais le flux surfacique signé de Schrage `j`, `Gamma_lv=a_i*j`, les enthalpies saturées `h_l^i`, `h_v^i` et le résidu local.
- `InterfacialAlphaTransport` reconstruit `a_i=|grad(alpha_l)|` et la normale, refuse `j != 0` hors interface, calcule `u_I` en exigeant les deux sauts, et retourne les sources de masse et de quantité de mouvement opposées.
- Quand `Q_l`, `Q_v`, `h_l^i` et `h_v^i` sont fournis, la classe retourne les sources conservatives d'énergie
  `S_E,l=-Q_l-Gamma_lv*(h_l^i+|u_I|^2/2)` et
  `S_E,v=Q_v+Gamma_lv*(h_v^i+|u_I|^2/2)`, avec contrôle de
  `Q_l-Q_v=Gamma_lv*(h_v^i-h_l^i)`. Aucune source latente supplémentaire n'est ajoutée.
- Le transport alpha périodique advecte avec `u_I`, vérifie le CFL et rejette tout résultat hors `[0,1]`; il ne clippe pas la fraction.
- `conservation_audit.py` fournit un audit intégral par pas pour chaque masse de phase, la masse totale, le momentum total, l'énergie, le résidu de saut et les bornes d'alpha.

Les tests couvrent le transfert de masse et le saut en 2D/3D, l'énergie locale conservative, les cas incompatibles, l'advection multi-pas sur trois maillages et l'audit 2D/3D. Ils ne constituent pas une validation d'un solveur de changement de phase complet.

## Blocage découvert en tentant de brancher Stage E

Un essai temporaire a initialisé `u_l.n=j/rho_l` et `u_v.n=j/rho_v`, donc un état satisfaisant le saut avec `u_I.n=0`. Le premier pas HLL avec les sources de masse, momentum et énergie s'est exécuté. Au recalcul du flux thermique au pas suivant, la fermeture a refusé l'état :

```text
uI_n(liquid) = -1.0191987781e-05 m/s
uI_n(vapor)  =  7.9456573413e-04 m/s
difference   = -8.04758e-04 m/s
```

Le schéma HLL/source actuel ne préserve donc pas le saut discret après un pas. Le rejet strict est intentionnel : moyenner ces vitesses ou modifier `j` pour faire disparaître l'écart masquerait une incompatibilité physique/numérique. Le code principal Stage E et ses sorties validées ont été restaurés à leur état de référence; l'API de couplage reste séparée et testée. **L'intégration multi-pas du bilan thermique aux flux conservatifs de Stage E n'est pas déclarée terminée.**

## Reprise nécessaire avant validation physique

1. Spécifier puis vérifier une fermeture discrète de momentum interfacial / relaxation de pression qui maintient simultanément les deux sauts avec les flux HLL. Toute projection éventuelle devra être explicitement modélisée et auditer ses impulsions ainsi que sa redistribution d'énergie; elle ne doit pas être ajoutée comme correctif opaque.
2. Remplacer l'upwind diffusif de démonstration par un flux VOF borné géométriquement (PLIC/FCT selon la dimension) et vérifier les bilans cellule-par-cellule ainsi qu'intégrés.
3. Intégrer les sources `±Gamma_lv`, `±Gamma_lv*u_I` et les sources d'énergie dérivées ci-dessus au même état temporel que les flux; produire des audits à chaque pas.
4. Stabiliser le cas laminaire sur plusieurs pas et maillages. Comparer séparément le transport d'interface à translation exacte, le bilan thermique à un benchmark de Stefan adapté, puis un cas diphasique de référence. La convergence d'une advection sinusoidale ne valide ni Schrage ni l'écoulement diphasique.
5. Seulement après ce jalon, le candidat unique prévu pour une première extension RANS murale est **k-omega SST**. Il faudra ajouter ses variables/flux, les conditions de paroi, les transports turbulents de quantité de mouvement et de chaleur, puis justifier et valider leur interaction avec `a_i` et `j`; aucune correction empirique de Schrage n'est introduite sans validation.
6. L'AMR vient après le solveur laminaire couplé : raffinement piloté par `|grad(alpha_l)|` et les résidus thermiques, prolongation/restriction conservative de toutes les variables de phase, synchronisation des flux aux interfaces de raffinement et répétition des audits de conservation.

## Vérifications exécutées

- 20 tests unitaires thermiques, cinématiques, de transport et d'audit : PASS.
- Advection lisse périodique, `t=0.15 s`, `u=(0.13,-0.07) m/s`, CFL nominale 0.4 : erreur L1 `3.86830e-3` (N=16, 2 pas), `1.81145e-3` (N=32, 3 pas), `8.60517e-4` (N=64, 5 pas). Cette convergence monotone caractérise seulement le schéma d'advection lisse.
- Validateurs existants Palier D et Palier E, sur le solveur de référence restauré : PASS.
- Compilation Python des modules de fermeture et d'audit : PASS.

Le statut PASS des tests unitaires concerne les fermetures isolées et le solveur historique; il ne doit pas être présenté comme une validation physique du modèle pleinement couplé.
