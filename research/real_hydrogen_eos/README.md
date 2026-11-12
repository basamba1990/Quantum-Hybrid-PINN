# EOS réelle `p(rho,T)` pour hydrogène

`RealHydrogenEOS` utilise CoolProp comme backend réel `ParaHydrogen` ou `OrthoHydrogen`. Il ne prolonge pas les propriétés hors du domaine accepté par le backend.

Pour `T<Tcrit`, la région biphasique est traitée explicitement :

```text
p(rho,T) = psat(T)
1/rho = (1-x)/rho_l(T) + x/rho_v(T)
```

`x` est la qualité massique. L’énergie interne et l’enthalpie sont interpolées par qualité. Les propriétés `cp`, `k` et `mu` sont retournées comme indéfinies en biphasique, car un modèle de transport de mélange n’est pas fourni.

Hors coexistence, `p`, `u`, `h`, `cp`, `k` et `mu` sont obtenus directement par CoolProp à `(T,rho)`. Le module lève `EOSDomainError` si la température ou la densité ne sont pas acceptées.

Test :

```bash
python3 test_real_eos.py
```

Résultat attendu : vapeur, biphasique, liquide, supercritique et refus hors domaine.

Cette interface n’est pas encore branchée dans le flux HLL du solveur compressible. Le branchement correct doit inverser `e(rho,T)` vers `T(rho,e)` à chaque cellule et refuser une cellule biphasique tant qu’un modèle de mélange compressible n’est pas défini.
