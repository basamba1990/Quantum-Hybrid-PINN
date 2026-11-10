# Test Schrage — ParaHydrogen

Ce répertoire contient un test isolé du flux interfacial Hertz–Knudsen–Schrage. Il ne modifie pas encore le solveur compressible ni le champ VOF.

La convention est :

```text
mdot > 0 : liquide -> vapeur
mdot < 0 : vapeur -> liquide
```

La forme testée est celle donnée dans la note NASA :

```text
mdot = 2/(2 - sigma_cond) * sqrt(MW/(2 pi Ru)) *
       [ sigma_evap p_sat(T_liq)/sqrt(T_liq)
         - sigma_cond p_vap/sqrt(T_vap) ]
```

Le test utilise `ParaHydrogen` dans CoolProp à `T=20,277 K`. La pression de saturation, l’enthalpie liquide, l’enthalpie vapeur et la chaleur latente sont obtenues par le backend déclaré, sans extrapolation dans le script.

Les deux coefficients d’accommodation sont fixés à `1.0` uniquement pour le test de signe et d’équilibre. Ils ne sont pas présentés comme des coefficients validés pour l’hydrogène. La source NASA souligne que l’équilibre à la saturation impose des coefficients cohérents ; utiliser des valeurs différentes sans traitement supplémentaire produirait un flux résiduel à l’équilibre.

Cas testés :

```text
p_v = p_sat        -> mdot = 0
p_v = 0,9 p_sat    -> évaporation, mdot > 0
p_v = 1,1 p_sat    -> condensation, mdot < 0
```

La puissance latente associée est enregistrée comme `q_latent = mdot h_fg`. Le test ne localise pas encore cette énergie dans les cellules VOF.

```bash
python3 schrage_hydrogen.py
python3 phase_source_coupling.py
python3 validate_schrage.py
```

`phase_source_coupling.py` applique ensuite le flux Schrage à une cellule d’interface de test. La masse transférée est retirée du liquide et ajoutée à la vapeur. Les mises à jour d’enthalpie liquide/vapeur sont accompagnées d’un réservoir latent explicite afin que la convention énergétique soit contrôlable. Ce n’est pas encore une localisation VOF ni un solveur compressible.

Références :

- NASA, *Evaporation & Condensation at a Liquid/Vapor Interface*, 2017.
- Vaartstra et al., *Revisiting the Schrage Equation for Kinetically Limited Evaporation and Condensation*, Journal of Heat Transfer, 2022.

Limites : ce test ne constitue pas un modèle complet LH₂/GH₂. Il manque le choix de température interfaciale, la fermeture énergétique locale, la régularisation de source, l’interface VOF dynamique, le solveur deux-fluides et une valeur d’accommodation validée pour le cas expérimental ciblé.
