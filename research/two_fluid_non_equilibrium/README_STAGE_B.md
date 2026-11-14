# Palier B — transfert de masse Schrage

Ce palier ajoute uniquement le transfert de masse interfacial au modèle deux-fluides non équilibré du Palier A.

## Convention

```text
Gamma_lv > 0 : évaporation, liquide -> vapeur
Gamma_lv < 0 : condensation, vapeur -> liquide
Gamma_l = -Gamma_lv
Gamma_v = +Gamma_lv
```

La loi utilisée est explicitement :

```text
Gamma_lv = (A_i/V) * a/(2-a) * [ psat(T_I)/sqrt(2*pi*Rspec*T_I)
                                 - pv/sqrt(2*pi*Rspec*T_v) ]
```

avec :

- `a = 0.05`, coefficient d’accommodation déclaré dans le sidecar ;
- `Rspec` calculé à partir de la masse molaire de l’hydrogène ;
- `T_I = T_l` local au Palier B ;
- `A_i/V = |grad(alpha_l)|` par gradient central ;
- `psat(T_I)` obtenu par CoolProp `ParaHydrogen` ;
- aucune extrapolation EOS n’est acceptée par l’inversion utilisée.

La température interfaciale est encore une fermeture simplifiée du Palier B. Elle sera calculée par bilan thermique local au palier suivant.

## Énergie

La masse transférée reçoit une enthalpie interfaciale `h_I = h_v(T_I)`. Les sources sont opposées :

```text
S_E,l = -Gamma_lv*h_I
S_E,v = +Gamma_lv*h_I
```

Ainsi, dans une cellule isolée, le transfert ne crée ni ne détruit d’énergie totale :

```text
Delta(E_l + E_v) = 0
```

Le limiteur de positivité agit uniquement sur la masse du donneur et n’est pas une calibration physique.

## Cas vérifié

Le cas périodique contient volontairement deux zones :

- une zone sous-saturée (`p_v = 0.80 psat(T0)`) donnant `Gamma_lv > 0` ;
- une zone surpressurisée à température vapeur distincte (`p_v = 1.20 psat(T0)`) donnant `Gamma_lv < 0`.

Ce choix vérifie le signe de la loi sans prétendre reproduire encore le réservoir NASA.

## Exécution

```bash
python3 two_fluid_stage_b.py
python3 validate_stage_b.py
python3 visualize_stage_b.py
```

Sorties : `results_b/frame_*.csv`, `results_b/frame_*.png`, `results_b/contact_sheet.png`, `results_b/sidecar.json`.

## Critères de passage

```text
masse totale conservée < 1e-12
énergie totale conservée < 1e-12
m_l > 0 et m_v > 0
0 < alpha_l < 1
Gamma_max > 0
Gamma_min < 0
```

Le CSF, la relaxation de quantité de mouvement, la conduction interfaciale, RANS/LES et l’AMR restent désactivés.
