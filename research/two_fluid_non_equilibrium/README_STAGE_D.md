# Palier D — bilan thermique interfacial local

Ce palier remplace `T_interface = T_l` par une résolution locale bornée du bilan thermique liquide/interface/vapeur pour `ParaHydrogen`.

## Flux et bilan

Les distances normales effectives sont construites à partir de la fraction VOF :

```text
d_l = clip(alpha_l / |grad alpha_l|)
d_v = clip(alpha_v / |grad alpha_l|)
```

Les flux conductifs surfaciques sont :

```text
q_l,n = k_l (T_l - T_interface) / d_l
q_v,n = k_v (T_interface - T_v) / d_v
```

Le transfert de masse est volumique. Le bilan résolu est donc écrit avec les unités cohérentes :

```text
q_l,n - q_v,n - (Gamma_lv/A_i/V) h_fg(T_interface) = 0
```

Après multiplication par `A_i/V`, le résidu volumique audité est :

```text
R_T = Q_l - Q_v - Gamma_lv h_fg
```

La racine est cherchée par bissection dans le domaine déclaré de CoolProp, sans extrapolation.

## Sources d’énergie

Les sources appliquées sont opposées au niveau du bilan local :

```text
S_E,l = -Q_l
S_E,v = +Q_v + Gamma_lv h_fg
```

Leur somme est le résidu numérique `-R_T`. Le contrôle global d’énergie doit donc rester proche de zéro lorsque le résidu thermique est résolu.

## Résultat du cas

```text
T_interface = 20.220838 ... 20.333164 K
balance_residual_max = 7.504917e-06 W/m3
energy_relative_change = 0
```

Le cas est un test thermique source-only sur une interface VOF 2D. Il ne constitue pas encore un couplage complet avec les flux HLL multidimensionnels.

## Exécution

```bash
python3 two_fluid_stage_d.py
python3 validate_stage_d.py
```

CSF, relaxation interfaciale, turbulence et AMR sont désactivés dans ce palier afin d’isoler le bilan thermique.
