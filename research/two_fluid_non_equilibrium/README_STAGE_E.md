# Palier E — vecteur conservatif séparé et EOS par phase

Ce palier corrige la fermeture `rho-E-alpha` en transportant séparément :

```text
liquide : m_l, m_l*u_l, m_l*v_l, E_l
vapeur  : m_v, m_v*u_v, m_v*v_v, E_v
géométrie : alpha_l
```

Les flux HLL sont évalués séparément en x et y. Chaque primitive est reconstruite avec sa propre inversion :

```text
T_l = EOS_liquide^{-1}(rho_l, e_l)
T_v = EOS_vapeur^{-1}(rho_v, e_v)
```

L’inversion directe `CoolProp(T|rho,u)` est acceptée uniquement si la densité appartient au domaine de la phase demandée. Une bissection contrôlée sert de repli. Une cellule hors domaine provoque une erreur explicite ; aucune projection énergétique ou volumique n’est appliquée.

## Cas vérifié

Le cas est un test statique d’admissibilité sur une interface 2D ParaHydrogen. Les vitesses sont nulles et Schrage, CSF, bilan thermique, RANS/LES et AMR sont désactivés. Ce choix isole précisément la correction du blocage EOS et évite de masquer une incompatibilité entre le transport d’une unique `alpha_l` et deux vitesses de phase différentes.

Résultats :

```text
masse totale conservée
masse liquide conservée
masse vapeur conservée
énergie conservée
inversion liquide PASS
inversion vapeur PASS
```

## Limite restante

Une advection dynamique doit encore choisir une fermeture cohérente pour l’interface : une seule `alpha_l` ne peut pas être advectée simultanément par deux vitesses indépendantes sans loi de vitesse d’interface et échange de volume explicitement définis. Le Palier E ne prétend donc pas encore être le réservoir complet.

## Exécution

```bash
python3 two_fluid_stage_e.py
python3 validate_stage_e.py
```
