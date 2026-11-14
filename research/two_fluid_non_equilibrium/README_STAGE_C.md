# Palier C — quantité de mouvement interfaciale et CSF

Ce palier ajoute les sources de quantité de mouvement au modèle deux-fluides ParaHydrogen. Il s’agit d’un cas source-only 2D : les flux HLL multidimensionnels, la turbulence et l’AMR restent désactivés.

## Échange interfacial

La vitesse d’interface est :

```text
u_I = alpha_l u_l + alpha_v u_v
```

Le terme d’échange utilisé est :

```text
M_lv = Gamma_lv u_I + K_relax (u_v-u_l)
```

Les phases reçoivent des sources opposées :

```text
S_mom,l = -M_lv + f_CSF
S_mom,v = +M_lv - f_CSF
```

La construction garantit donc une somme nulle des sources internes de quantité de mouvement à chaque cellule.

## Force CSF

La tension superficielle est interrogée directement dans CoolProp pour `ParaHydrogen` à `T=20.277 K`.

```text
n = grad(alpha_l)/|grad(alpha_l)|
kappa = -div(n)
f_CSF = sigma*kappa*grad(alpha_l)
```

La fraction liquide est une goutte lisse 2D. La force CSF est appliquée à la phase liquide et avec le signe opposé à la phase vapeur dans ce test de conservation.

## Travail mécanique

Le travail est évalué avec la vitesse d’interface commune. Les contributions d’énergie sont opposées entre phases, afin que le transfert interne n’introduise pas artificiellement d’énergie totale :

```text
S_E,l + S_E,v = 0
```

Le transfert de masse Schrage et son enthalpie restent actifs, avec sources d’énergie latente opposées.

## Résultats attendus

```text
masse totale conservée
énergie totale conservée
impulsion totale conservée
somme des sources internes nulle
force CSF non nulle
masses positives
états monophasés admissibles par l’inversion EOS
```

Le `dt=1e-9 s` est enregistré dans le sidecar : il est choisi pour que la mise à jour source reste dans le domaine monophasé accepté par l’adaptateur EOS. Le choix n’est pas une calibration expérimentale.

## Exécution

```bash
python3 two_fluid_stage_c.py
python3 validate_stage_c.py
```

Le cas ne constitue pas encore une simulation complète de réservoir. Le couplage suivant devra intégrer ces sources aux flux multidimensionnels et traiter la pression capillaire avec une discrétisation équilibrée.
