# Température interfaciale dynamique — ParaHydrogen

Le module résout localement :

```text
q_l - q_v - mdot(T_i) h_fg(T_i) = 0

q_l = k_l (T_l_bulk - T_i) / delta_l
q_v = k_v (T_i - T_v_bulk) / delta_v
```

Le flux `mdot(T_i)` est la loi Schrage avec la pression vapeur imposée par le cas de test. `p_sat(T_i)`, `h_fg(T_i)` et les conductivités saturées sont obtenus par CoolProp `ParaHydrogen` dans le domaine appelé par le script.

Cas numérique :

```text
T_liquid_bulk = 20,30 K
T_vapor_bulk  = 20,25 K
delta_liquid  = 1 mm
delta_vapor   = 1 mm
```

Exécution :

```bash
python3 interface_temperature.py
python3 validate_interface_temperature.py
```

Ce module remplace l’imposition directe de `T_interface` par une résolution locale du bilan thermique. Il ne constitue pas encore le bilan d’énergie total d’un solveur compressible : les longueurs de couche limite `delta_l` et `delta_v` sont encore des paramètres du benchmark.
