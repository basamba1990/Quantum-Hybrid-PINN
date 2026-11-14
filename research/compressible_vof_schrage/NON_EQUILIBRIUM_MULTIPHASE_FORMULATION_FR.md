# Formulation multiphasique non équilibrée LH₂/GH₂

## 1. Choix recommandé

Le problème rencontré par le modèle `rho-E-alpha` vient du fait que `rho`, `rhoE` et `alpha` sont transportés comme variables liées, puis interprétés comme un état d’équilibre unique. Après un flux HLL, ces trois valeurs ne représentent pas nécessairement une température et une qualité compatibles.

La formulation recommandée est un modèle à deux fluides non équilibré. Elle transporte séparément les variables du liquide et du gaz :

```text
phase liquide : LH₂
phase vapeur  : GH₂
```

Les phases peuvent avoir des vitesses, pressions et températures différentes avant relaxation interfaciale :

```text
u_l != u_v
p_l != p_v
T_l != T_v
```

Aucune relation d’équilibre `p_l=p_v=psat(T)` n’est imposée dans le transport hyperbolique.

## 2. Variables conservatives

Pour chaque cellule, utiliser :

```text
U = [m_l, m_v,
     m_l*u_l, m_l*v_l,
     m_v*u_v, m_v*v_v,
     E_l, E_v,
     alpha_l]
```

avec :

```text
m_l = alpha_l*rho_l
m_v = alpha_v*rho_v
alpha_v = 1-alpha_l
E_l = alpha_l*rho_l*e_l + 1/2*m_l*|u_l|²
E_v = alpha_v*rho_v*e_v + 1/2*m_v*|u_v|²
```

`E_l` et `E_v` sont des énergies par volume. Le vecteur contient donc deux masses, quatre composantes de quantité de mouvement, deux énergies et la géométrie d’interface.

L’ancienne variable `rho-E-alpha` est reconstruite :

```text
rho_total = m_l + m_v
rhoE_total = E_l + E_v
```

Elle n’est plus utilisée comme fermeture thermodynamique unique.

## 3. Équations de conservation

Pour `k=l,v` :

```text
∂m_k/∂t + ∇·(m_k u_k) = Gamma_k
```

avec la conservation interfaciale :

```text
Gamma_l = -Gamma_lv
Gamma_v = +Gamma_lv
```

Quantité de mouvement :

```text
∂(m_k u_k)/∂t
+ ∇·(m_k u_k⊗u_k + alpha_k p_k I)
= ∇·(alpha_k tau_k)
  + M_k
  + f_CSF,k
  + Gamma_k*u_I
```

Énergie totale :

```text
∂E_k/∂t
+ ∇·[(E_k + alpha_k p_k)u_k]
= ∇·(alpha_k tau_k·u_k - alpha_k q_k)
  + Q_k
  + Gamma_k*h_I
  + M_k·u_I
  + W_CSF,k
```

Les conventions doivent être fixées une fois : `Gamma_lv > 0` signifie évaporation liquide vers vapeur.

## 4. Transport de l’interface

Pour une interface VOF, garder `alpha_l` comme fraction volumique géométrique :

```text
∂alpha_l/∂t + ∇·(alpha_l*u_I) = 0
```

Le transport est réalisé par PLIC géométrique. `u_I` doit être choisi explicitement. Pour le premier modèle :

```text
u_I = alpha_l*u_l + alpha_v*u_v
```

Cette équation ne doit pas être remplacée par une interpolation arbitraire après le flux.

Dans une cellule mixte :

```text
0 < alpha_l < 1
```

Le polygone PLIC définit une aire interfaciale `A_i`, une normale `n_i` et une courbure `kappa_i`.

## 5. EOS séparées

Pour chaque phase, utiliser la même composition d’hydrogène déclarée, mais l’état local de la phase :

```text
p_l = EOS_liquide(rho_l,T_l)
e_l = EOS_liquide(rho_l,T_l)

p_v = EOS_vapeur(rho_v,T_v)
e_v = EOS_vapeur(rho_v,T_v)
```

Dans une phase pure, `rho_k` et `e_k` sont inversés vers `T_k` avec refus hors domaine.

Dans une cellule mixte, ne pas calculer une unique température à partir de `rho_total` et `rhoE_total`. Les deux inversions sont séparées :

```text
T_l = EOS_l^{-1}(rho_l,e_l)
T_v = EOS_v^{-1}(rho_v,e_v)
```

La saturation intervient seulement dans la loi d’échange interfacial, pas dans le transport de chaque phase.

## 6. Transfert de masse Schrage

Calculer d’abord une température interfaciale `T_I` par bilan thermique local ou par une loi explicitement choisie. Puis utiliser une forme documentée de Schrage :

```text
Gamma_lv = C_S * A_i/V *
           [p_sat(T_I)/sqrt(T_I)
            - p_v/sqrt(T_v)]
```

La constante `C_S` doit contenir le coefficient d’accommodation et les constantes moléculaires selon la convention adoptée. Elle ne doit pas être ajustée silencieusement.

Limiter le transfert par la masse disponible :

```text
Gamma_lv*dt <= m_l
-Gamma_lv*dt <= m_v
```

Ce limiteur est une contrainte de positivité, pas une calibration physique.

## 7. Énergie du changement de phase

La masse transférée reçoit l’enthalpie interfaciale :

```text
source_liquide = -Gamma_lv*h_I
source_vapeur   = +Gamma_lv*h_I
```

Si `h_I` est choisi comme enthalpie vapeur, le saut latent apparaît dans l’énergie des phases par la différence entre les états. Si une conduction interfaciale est aussi appliquée, elle doit être comptée une seule fois.

Contrôle obligatoire dans une cellule isolée :

```text
Delta(m_l+m_v) = 0
Delta(E_l+E_v) = Q_externe + W_externe
```

Un bilan qui change l’énergie totale sans terme externe déclaré est refusé.

## 8. Quantité de mouvement interfaciale

Utiliser des échanges opposés :

```text
M_l = -M_lv
M_v = +M_lv
```

Une fermeture minimale est :

```text
M_lv = Gamma_lv*u_I + K_u*(u_v-u_l)
```

`K_u` est un coefficient de relaxation documenté. Pour un premier cas, mettre `K_u=0` et tester uniquement le transfert de masse. Ajouter la relaxation de vitesse ensuite, avec un test d’impulsion totale.

## 9. Force capillaire CSF

La force CSF est localisée dans les cellules mixtes :

```text
f_CSF = sigma*kappa*n*|∇alpha_l|
```

Pour conserver la quantité de mouvement globale, distribuer la force aux deux phases avec une convention opposée ou utiliser une représentation de contrainte capillaire dans le flux.

La puissance doit être introduite dans l’énergie :

```text
W_CSF = f_CSF·u_I
```

Le signe et le choix de vitesse doivent être documentés. Un test de goutte statique doit vérifier la pression de Laplace avant d’utiliser le réservoir.

## 10. Flux numérique

À chaque face, reconstruire séparément :

```text
U_l,L, U_l,R -> HLL_l
U_v,L, U_v,R -> HLL_v
```

Puis construire :

```text
F_total = F_l + F_v + F_capillaire
```

Les flux de masse et d’énergie des phases sont séparés. Il ne faut pas appliquer le HLL monophasique actuel à `rho_total,rhoE_total,alpha`.

Pour l’AMR, intégrer dans le temps les flux complets de chaque phase :

```text
I_l = sum(dt_f * F_l,f)
I_v = sum(dt_f * F_v,f)
I_cap = sum(dt_f * F_cap,f)
```

Puis appliquer le reflux à toutes les composantes conservatives :

```text
m_l, m_v,
 m_l*u_l, m_l*v_l,
 m_v*u_v, m_v*v_v,
 E_l, E_v
```

`alpha_l` est transféré géométriquement par PLIC et doit avoir son propre contrôle de volume.

## 11. Ordre d’implémentation recommandé

### Palier A — deux phases sans transfert

- deux masses ;
- deux énergies ;
- deux flux HLL ;
- alpha PLIC ;
- EOS séparées ;
- pas de Schrage ;
- pas de turbulence ;
- pas d’AMR.

Tests : positivité, advection d’une interface, conservation de chaque masse et de l’énergie totale.

### Palier B — échange de masse seul

- Schrage ;
- `Gamma_l=-Gamma_v` ;
- énergie latente explicite ;
- contrôle de masse totale.

### Palier C — quantité de mouvement et CSF

- échange de vitesse ;
- force capillaire ;
- goutte statique ;
- bilan de quantité de mouvement.

### Palier D — conduction et température interfaciale

- `q_l`, `q_v` ;
- bilan thermique local ;
- `T_I` calculée et non imposée.

### Palier E — RANS/LES

Ajouter `rho_l*k_l`, `rho_l*epsilon_l`, `rho_v*k_v`, `rho_v*epsilon_v` seulement après les paliers précédents.

### Palier F — AMR

Ajouter indicateur, marquage, prolongation, coalescence et reflux phase par phase.

## 12. Critères de passage

Un palier ne passe que si :

```text
rho_l > 0, rho_v > 0
0 <= alpha_l <= 1
E_l >= 0, E_v >= 0
m_l + m_v conservée
E_l + E_v conservée hors flux externes
Gamma_l + Gamma_v = 0
M_l + M_v = 0 pour les échanges internes
reflux identique avant/après adaptation
```

La validation LH₂ expérimentale vient seulement après les tests analytiques, les tests de conservation et la vérification du domaine EOS.

## 13. Conclusion

Cette formulation résout le défaut structurel du triplet monophasique `rho-E-alpha` en ne demandant plus à une seule EOS de représenter simultanément deux phases non équilibrées. Elle augmente cependant le nombre de variables et impose des lois d’échange supplémentaires. Le modèle est donc plus honnête physiquement, mais pas automatiquement plus validé.
