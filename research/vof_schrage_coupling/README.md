# Couplage VOF–Schrage — prototype conservatif

Ce cas couple une source Hertz–Knudsen–Schrage à des cellules mixtes VOF 2D. La source est appliquée uniquement lorsque `0 < alpha_liquid < 1`. L’aire interfaciale utilisée est l’approximation locale `|grad(alpha)| dx²`.

La température interfaciale est fixée à `20,277 K`, valeur commune liquide/vapeur du test. Cette convention est explicite ; elle n’est pas encore une résolution de température interfaciale par conduction ou énergie compressible.

Les masses de phase sont les variables conservatives du prototype :

```text
m_l = alpha rho_l V
m_v = (1-alpha) rho_v V
```

Pour `dm > 0` liquide vers vapeur :

```text
m_l <- m_l - dm
m_v <- m_v + dm
```

La densité vapeur est recalculée pour fermer le volume cellulaire après transfert. L’énergie de phase est comptabilisée avec les enthalpies saturées CoolProp. Un réservoir latent explicite reçoit ou restitue `dm h_fg` afin de vérifier la conservation du bilan énergie choisi.

Le transport périodique advecte séparément `m_l` et `m_v` avec un flux upwind conservatif. Les frames CSV sont converties en VTK et en collection PVD.

## Résultats obtenus

```text
frames = 9
alpha_min = 3.253248e-29
alpha_max = 9.999941e-01
rho_min = 1.340663 kg/m3
variation relative de masse = 0
variation relative du bilan énergie = 0
```

## Exécution

```bash
python3 coupled_vof_schrage.py
python3 visualize_coupling.py
python3 validate_coupling.py
```

## Limites non masquées

Ce n’est pas encore un solveur physique complet. Le transport utilise directement les masses de phase et non une reconstruction polygonale PLIC pour calculer les flux de face. Il n’y a pas encore de quantité de mouvement compressible, de force CSF, de courbure/tension superficielle couplée, de turbulence, d’AMR, de reflux, ni de comparaison expérimentale LH₂ avec incertitudes. La température interfaciale est imposée pour isoler le contrôle de source ; elle devra ensuite être obtenue par le bilan énergétique fluide–paroi et les EOS liquide/vapeur.
