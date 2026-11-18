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

## Couplage du bilan thermique Palier D

Le solveur appelle `interfacial_thermal.py` à chaque pas depuis les états conservatifs reconstruits par les inversions EOS de chaque phase. Il calcule périodiquement `|grad(alpha_l)|`, les distances normales bornées, les conductivités CoolProp, la pression de vapeur, la racine locale `T_interface` et le flux de Schrage. Les termes énergie sont ajoutés au même pas que les flux HLL :

```text
S_E,l = -Q_l
S_E,v =  Q_v + Gamma_lv*h_fg(T_interface)
S_E,l + S_E,v = -(Q_l - Q_v - Gamma_lv*h_fg)
```

Le sidecar et le validateur contrôlent le nombre de cellules actives, le résidu local et la somme des sources. Le cas de démonstration impose une petite différence thermique lisse entre phases afin d'exercer réellement ce chemin.

Chaque CSV de frame exporte aussi `T_interface_K`, `q_l_W_m3`, `q_v_W_m3`, `Gamma_lv_kg_m3_s` et `balance_residual_W_m3`, en plus des champs conservatifs reconstruits. `T_interface_K` est NaN lorsque la densité d'aire interfaciale est sous le seuil : aucune température n'est définie hors interface ; les autres termes d'échange restent finis et nuls dans ces cellules. Les visualisations masquent explicitement ces cellules. Les diagnostics sont recalculés à chaque frame enregistrée, y compris à l'état final.

**Limite physique explicite :** `Gamma_lv` intervient dans le bilan latent, mais sa source de masse n'est pas appliquée aux variables conservatrices de phase et aucune source de quantité de mouvement ni fermeture d'équation de volume n'est activée. Ainsi la masse liquide et vapeur restent conservées séparément dans ce cas ; ce n'est pas encore un solveur d'évaporation/condensation pleinement couplé. La fermeture de vitesse d'interface documentée ci-dessous reste séparée de l'advection de `alpha_l` du solveur, qui n'est pas encore validée pour vitesses distinctes.

## Fermeture cinématique isolée (2D/3D)

`interface_velocity.py` fournit une fermeture testable séparément du solveur. La normale est normalisée et orientée liquide vers vapeur ; le flux positif correspond à l’évaporation :

```text
j = rho_l * (u_l . n - u_I . n)
  = rho_v * (u_v . n - u_I . n)
```

Sans flux prescrit, la classe calcule `u_I . n` par compatibilité des deux sauts. Avec `mass_flux=...` (par exemple un flux fourni par une loi interfaciale), elle infère la vitesse normale depuis chaque phase et lève `InterfaceCompatibilityError` si les deux ne concordent pas. Les densités quasi égales, normales dégénérées, poids invalides et états non finis sont refusés explicitement.

Le tangentiel est une convention de transport explicite : `u_I,t = w_l P_t u_l + w_v P_t u_v`, où `P_t = I - n n^T` et où l’appelant doit fournir des poids non négatifs sommant à un. Cette loi n’est pas déduite du bilan de masse ; ses poids doivent être justifiés par le modèle d’interface. `face_normal_speed` projette ensuite la vitesse d’interface sur une normale de face FV.

Tests reproductibles :

```bash
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_interface_velocity.py' -v
```

Ces tests valident la fermeture ponctuelle en 2D/3D (vitesses normales et tangentielles distinctes), le flux prescrit et les erreurs de compatibilité. **Ils ne valident pas encore l’advection de `alpha_l` couplée au transport HLL**, ni la conservation multi-cellule avec sources de phase, quantité de mouvement et énergie ; le cas Stage E est un démonstrateur à un pas et la fermeture n’y est pas encore branchée.

## Exécution

```bash
python3 two_fluid_stage_e.py
python3 validate_stage_e.py
```
