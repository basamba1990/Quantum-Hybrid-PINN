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

`interfacial_thermal.py` calcule la température interfaciale locale, le flux surfacique de Schrage `j` et les flux conductifs depuis les états reconstruits par les EOS. La conversion en source volumique est `Gamma_lv=a_i*j`, avec `a_i` en m^-1 et `j` en kg m^-2 s^-1. Les signes positifs correspondent à l'évaporation liquide vers vapeur. La fermeture thermique est :

```text
Q_l - Q_v = Gamma_lv*(h_v^i - h_l^i)
h_fg = h_v^i - h_l^i
```

La fermeture renvoie `j`, `Gamma_lv`, `h_l^i`, `h_v^i` et le résidu thermique. L'emploi d'enthalpies de transfert saturées à la même température interfaciale est une convention explicite du modèle.

Chaque CSV de frame exporte aussi `T_interface_K`, `q_l_W_m3`, `q_v_W_m3`, `Gamma_lv_kg_m3_s` et `balance_residual_W_m3`, en plus des champs conservatifs reconstruits. `T_interface_K` est NaN lorsque la densité d'aire interfaciale est sous le seuil : aucune température n'est définie hors interface ; les autres termes d'échange restent finis et nuls dans ces cellules. Les visualisations masquent explicitement ces cellules. Les diagnostics sont recalculés à chaque frame enregistrée, y compris à l'état final.

Les sorties thermiques historiques du démonstrateur restent un calcul de fermeture, pas une preuve de simulation pleinement couplée. La suite de travaux documentée ci-dessous ajoute une API de couplage testée séparément ; tant qu'elle n'est pas activée dans le solveur HLL multi-pas, aucun résultat historique ne doit être qualifié de simulation complète de changement de phase.

## Fermeture cinématique isolée (2D/3D)

`interface_velocity.py` fournit une fermeture testable séparément du solveur. La normale est normalisée et orientée liquide vers vapeur ; le flux positif correspond à l’évaporation :

```text
j = rho_l * (u_l . n - u_I . n)
  = rho_v * (u_v . n - u_I . n)
```

Sans flux prescrit, la classe calcule `u_I . n` par compatibilité des deux sauts. Avec `mass_flux=...` (par exemple un flux fourni par une loi interfaciale), elle infère la vitesse normale depuis chaque phase et lève `InterfaceCompatibilityError` si les deux ne concordent pas. Les densités quasi égales, normales dégénérées, poids invalides et états non finis sont refusés explicitement.

Le tangentiel est une convention de transport explicite : `u_I,t = w_l P_t u_l + w_v P_t u_v`, où `P_t = I - n n^T` et où l’appelant doit fournir des poids non négatifs sommant à un. Cette loi n’est pas déduite du bilan de masse ; ses poids doivent être justifiés par le modèle d’interface. `face_normal_speed` projette ensuite la vitesse d’interface sur une normale de face FV.

### Raccordement du saut de masse à l'advection de `alpha_l`

`interface_alpha_transport.py` fournit `InterfacialAlphaTransport` pour un champ `alpha_l` 2D/3D périodique. Il reçoit directement le flux surfacique `j` produit par Schrage, reconstruit `a_i=|grad(alpha_l)|` et `n=-grad(alpha_l)/a_i`, met `j=Gamma_lv=0` hors des cellules d'interface actives, puis calcule `Gamma_lv=a_i*j`. Il appelle `InterfaceVelocityClosure` et refuse toute cellule qui ne satisfait pas les deux sauts `j=rho_k (u_k·n-u_I·n)`.

Le pas explicite utilise le transport matériel de l'interface et la correction de divergence :

```text
alpha_new = alpha - dt div(alpha*u_I) + dt*alpha*div(u_I)
S_m,l = -Gamma_lv       S_m,v = +Gamma_lv
S_M,l = -Gamma_lv*u_I   S_M,v = +Gamma_lv*u_I
S_E,l = -Q_l - Gamma_lv*(h_l^i + |u_I|^2/2)
S_E,v = +Q_v + Gamma_lv*(h_v^i + |u_I|^2/2)
S_E,l + S_E,v = -(Q_l-Q_v-Gamma_lv*h_fg)
```

Cette allocation suppose que la masse transférée emporte les enthalpies saturées à `T_interface`, que la même vitesse `u_I` est utilisée pour son énergie cinétique et qu'aucun travail interfacial additionnel non compensé n'est omis. La chaleur latente n'est pas ajoutée une seconde fois comme terme explicite. La correction `alpha*div(u_I)` est nécessaire si `div(u_I)` n'est pas nul. Les cellules sans aire interfaciale utilisent une vitesse d'extension déclarée ; tout flux surfacique non nul hors interface est rejeté. L'alpha n'est jamais écrêté.

Exemple d'appel, avec `j` et les termes thermiques calculés au même état :

```python
from interface_alpha_transport import InterfacialAlphaTransport

transport = InterfacialAlphaTransport(tangential_weights=(0.5, 0.5))
state = transport.advance(alpha_l, rho_l, rho_v, u_l, u_v,
                          j_schrage, dt, dx,
                          heat_liquid=Q_l, heat_vapor=Q_v,
                          enthalpy_liquid_interface=h_l_i,
                          enthalpy_vapor_interface=h_v_i)
alpha_l = state.alpha_next
q_l[0] += dt * state.mass_source_liquid
q_v[0] += dt * state.mass_source_vapor
q_l[1:3] += dt * state.momentum_source_liquid
q_v[1:3] += dt * state.momentum_source_vapor
q_l[3] += dt * state.energy_source_liquid
q_v[3] += dt * state.energy_source_vapor
```

L'API et les sources conservatives ont été testées séparément, mais ne sont pas branchées au démonstrateur `two_fluid_stage_e.py`. Un essai d'intégration temporaire a passé le premier pas mais le recalcul au pas suivant a violé le saut de vitesse; ce code expérimental a été retiré plutôt que de masquer l'incompatibilité. Les détails mesurés, les critères de reprise et le candidat RANS sont consignés dans [COUPLING_STATUS_FR.md](COUPLING_STATUS_FR.md).

Tests reproductibles :

```bash
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_interface_velocity.py' -v
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_interface_alpha_transport.py' -v
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_interfacial_thermal.py' -v
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_conservation_audit.py' -v
```

`conservation_audit.py` contrôle les résidus intégrés par pas pour les deux masses de phase, la masse totale, le momentum total et l'énergie, en plus du résidu de saut et des bornes d'alpha; il suppose des flux périodiques ou des flux de bord audités séparément. Le test multi-maillages porte uniquement sur l'advection périodique d'un profil lisse à vitesse uniforme. **Ni ce test ni les tests de fermeture n'établissent la validité d'un changement de phase couplé aux flux HLL.** Le bilan D et le Stage E historique demeurent distincts de ce raccordement expérimental.

## Exécution

```bash
python3 two_fluid_stage_e.py
python3 validate_stage_e.py
```
