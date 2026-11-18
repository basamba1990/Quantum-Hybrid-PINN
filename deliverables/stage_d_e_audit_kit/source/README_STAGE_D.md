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

Le calcul local est réutilisé à chaque pas du solveur multidimensionnel Stage E ; les sources d'énergie ci-dessus sont appliquées avec les flux HLL et auditées dans `results_e/sidecar.json`. Ce couplage conserve le bilan énergie local au résidu numérique près.

Limite : le flux `Gamma_lv` est utilisé dans le terme latent mais n'est pas appliqué comme source de masse des phases ; l'équation d'évolution de volume et le transfert de quantité de mouvement ne sont pas encore couplés. Ce résultat valide le couplage du bilan thermique local aux énergies, pas un solveur complet d'évaporation/condensation.

## Exécution

```bash
python3 two_fluid_stage_d.py
python3 validate_stage_d.py
```

CSF, relaxation interfaciale, turbulence et AMR sont désactivés dans ce palier afin d’isoler le bilan thermique.
