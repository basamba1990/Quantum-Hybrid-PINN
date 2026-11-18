# Audit technique et scientifique — solveur diphasique non équilibré, paliers D/E

**Langue :** français
**Périmètre audité :** `research/two_fluid_non_equilibrium`, sorties `results_d` et `results_e`, et implémentation locale présente au moment de l'audit.
**Référence Git de base :** branche `main`, commit `84b2e15c88942f5024c64d07b6758932f1f7d401`; l'audit couvre aussi les modifications de livraison préparées à partir de cette base.
**Nature :** audit de code et de sorties numériques fournies, pas certification, validation expérimentale, ni simulation de production.

## Résumé exécutif

Le Palier D calcule une température interfaciale locale et un flux de Schrage sur une grille 2D ParaHydrogen. Le solveur Stage E contient maintenant un chemin qui évalue ce bilan à partir des états reconstruits par l'EOS CoolProp à chaque pas puis applique les sources aux deux équations d'énergie avec les flux HLL 2D. Trois frames des sorties courantes (une D, deux E) et les deux frames exactes du ZIP utilisateur ont été contrôlées et visualisées séparément, soit cinq images individuelles. Le solveur E courant passe son validateur, avec 60 cellules actives sur 64 dans chacune des frames, quatre valeurs de `T_interface` masquées hors interface par frame, un résidu local maximal déclaré de `8.35e-5 W/m³` et une variation relative totale d'énergie nulle dans ce test.

**Cela ne constitue pas un modèle complet d'évaporation-condensation.** Le flux de Schrage intervient dans le terme latent, mais les masses de phase, les quantités de mouvement et l'équation de volume/fraction ne reçoivent pas son transfert. L'advection de `alpha_l` du solveur utilise toujours une moyenne des vitesses de phase ; la classe de vitesse interfaciale est testée séparément et n'est pas branchée à cette advection. Le calcul ne comporte qu'un pas sur une petite grille et n'établit aucune convergence de maillage ou de pas de temps, ni validation physique.

## 1. Ce que les fichiers prouvent directement

- `two_fluid_stage_d.py` emploie CoolProp HEOS pour ParaHydrogen, estime `|grad(alpha_l)|`, des distances conductives bornées et une température interfaciale résolue par bissection. Son sidecar donne une grille `16×16`, `dx=6.25e-5 m`, `dt=1e-8 s`, deux pas configurés, mais une seule frame de diagnostic à `t=0`.
- `two_fluid_stage_e.py` transporte des vecteurs conservatifs séparés par phase (`alpha_k rho_k`, deux composantes de quantité de mouvement, énergie totale partielle) et `alpha_l`. Le sidecar E annonce `8×8`, `dx=1.25e-4 m`, `dt=1e-10 s`, un pas et deux frames à `0` et `1e-10 s`.
- Les CSV D/E contiennent les indices de cellule `i,j`, pas des coordonnées physiques explicites. Les axes des visualisations sont reconstruits à partir de ces indices et `dx` du sidecar ; domaine affiché : `1 mm × 1 mm`.
- La frame D contient `alpha_l`, les températures liquide/vapeur/interfaciale, `q_l`, `q_v`, `Gamma_lv` et le résidu du bilan. Elle ne contient pas de champs de vitesse ou de pression.
- Les frames E contiennent les neuf champs d'état `alpha_l`, `rho_l`, `rho_v`, `T_l`, `T_v`, `p_l`, `p_v`, `E_l`, `E_v`, ainsi que `T_interface`, `q_l`, `q_v`, `Gamma_lv` et le résidu thermique cellule par cellule. `T_interface` est écrit comme NaN hors des cellules où la densité d'aire interfaciale dépasse le seuil ; les sources d'échange y restent nulles. Les vitesses ne sont pas exportées.
- Le sidecar E identifie explicitement `phase_mass_transfer: false`, malgré l'utilisation de `Gamma_lv` dans le terme latent. Le code ne met donc pas à jour les masses des phases par évaporation/condensation.

### Archive originale jointe

Le ZIP utilisateur contient sept entrées : deux scripts Python, un README, deux CSV, un sidecar JSON et une entrée de répertoire. Le CRC est valide et aucun chemin dangereux ni lien symbolique n'a été détecté. Seuls les deux CSV et le sidecar ont été extraits ; les scripts archivés n'ont pas été exécutés. Les frames originales sont ordonnées par `sidecar.json` à `t=0` et `t=1e-10 s`, 8×8 (64 cellules), `dx=1.25e-4 m`; elles contiennent neuf champs physiques et aucun diagnostic local de `T_interface`, flux ou `Gamma_lv`. Les cinq diagnostics thermiques sont présents dans les frames E régénérées par le code courant, et ne sont pas rétroattribués au ZIP original.

L'audit des CSV d'origine reconstruit `m_l`, `m_v`, la masse totale et l'énergie totale identiques entre les deux frames (variations relatives recalculées nulles), avec 64 valeurs finies par champ et `alpha_l∈[0.05,0.95]`. Le sidecar déclare `2.3692724247932995e-05 kg` de masse totale et `0.3054817744277022 J` d'énergie totale aux deux extrémités ; les extrema par champ et les empreintes SHA-256 sont dans `input_archive_data/uploaded_archive_audit.json` et `input_archive_data/archive_input_inventory.json`. La lecture statique du script archivé confirme que `p_l_Pa` et `p_v_Pa` proviennent de `CoolProp.PropsSI('P',...)` : ce sont des pressions thermodynamiques EOS en Pa, non une pression cinématique. Les températures, champs et temps affichés dans les visualisations originales proviennent exclusivement des CSV et du sidecar archivés.

## 2. Contrôles réalisés pour ce kit

Les scripts livrés vérifient : ordre des frames depuis `frames[].time_s` du sidecar ; noms de fichiers sûrs et concordants ; dimensions attendues ; unicité et couverture des indices `i,j` ; colonnes cohérentes ; valeurs numériques finies (à l'exception du NaN masqué, explicitement attendu, de `T_interface` hors interface) ; extrema par champ ; échelles de couleur communes entre frames au sein de chaque champ. Les visualisations n'inventent aucun champ absent.

Les bilans E courants ont aussi été recalculés directement à partir des CSV, avec `m_l = Σ(alpha_l rho_l) dx²`, `m_v = Σ((1-alpha_l)rho_v)dx²` et `E = Σ(E_l+E_v)dx²`. Entre les deux frames courantes, les changements relatifs recalculés de masse liquide, masse vapeur, masse totale et énergie totale sont tous nuls pour les valeurs enregistrées. Le sidecar courant rapporte `1.43e-16` de variation relative de masse totale, compatible avec l'arrondi flottant. Le validateur Stage D passe avec 256 cellules interfaciales, un résidu thermique maximal `7.50e-6 W/m³`, et une variation relative d'énergie nulle pour son test source-only. Le validateur Stage E passe avec 60 cellules interfaciales actives et un résidu maximal `8.35e-5 W/m³`. L'audit distinct des CSV du ZIP d'origine est décrit ci-dessus ; les deux jeux ne sont pas confondus.

Dix tests unitaires thermiques et cinématiques passent dans l'environnement virtuel avec CoolProp : fermeture locale non isotherme, signe de condensation, zone sans interface, vitesses d'interface ponctuelles 2D/3D, flux imposé compatible/incompatible et entrées dégénérées. Stage D et Stage E ainsi que leurs validateurs ont aussi été exécutés. Ces résultats sont des **vérifications logicielles et de cohérence numérique sur cas jouets**, pas une validation physique.

## 3. Équations, variables et conventions

Pour les phases `k∈{l,v}`, les variables transportées dans E sont la masse partielle `m_k=alpha_k rho_k`, la quantité de mouvement `m_k u_k` et l'énergie partielle totale `E_k=alpha_k rho_k(e_k+|u_k|²/2)`. Les flux convectifs HLL des phases sont évalués séparément selon `x` et `y`. Les conditions aux limites du calcul E sont périodiques dans le code (`numpy.roll`).

Le bilan local du Palier D, avec flux positif du liquide vers l'interface puis vers la vapeur, est :

```text
q_l,n = k_l (T_l - T_i) / d_l
q_v,n = k_v (T_i - T_v) / d_v
Gamma_lv = (A_i/V) [a/(2-a)] [p_sat(T_i)/sqrt(2 pi R T_i) - p_v/sqrt(2 pi R T_v)]
Q_l - Q_v - Gamma_lv h_fg(T_i) = 0
```

Ici `q_l,n,q_v,n` sont des flux surfaciques (`W/m²`), `A_i/V` est une densité d'aire (`m⁻¹`), tandis que `Q_l=(A_i/V)q_l,n`, `Q_v=(A_i/V)q_v,n` sont volumiques (`W/m³`) et `Gamma_lv` est volumique (`kg/m³/s`). `h_fg=h_v-h_l` est en `J/kg`; `R` est la constante spécifique utilisée par le solveur et `a=0.05` le coefficient d'accommodation. Le signe de `Gamma_lv` est conservé ; il peut être négatif.

Les sources thermiques appliquées aux équations d'énergie E sont :

```text
S_E,l = -Q_l
S_E,v =  Q_v + Gamma_lv h_fg
S_E,l + S_E,v = -(Q_l - Q_v - Gamma_lv h_fg)
```

La somme est nulle à la tolérance du solveur de racine près. Cependant, les équations de masse actuellement exécutées restent `S_m,l=S_m,v=0` : `Gamma_lv` n'est **pas** appliqué comme transfert de masse. Les sources d'énergie ne suffisent donc pas à définir les sauts massiques, le transfert d'impulsion et la source d'occupation volumique d'un modèle complet de changement de phase.

## 4. Résultats exploratoires et lecture des figures

Les sorties courantes D/E et les deux frames originales du ZIP sont dans des sous-dossiers distincts de `visualizations/`. Chaque frame a une image multipanneau ; chaque champ disponible a sa propre planche-contact. Les barres d'échelle sont communes entre frames d'une même série et d'un même champ ; les séries originale et régénérée restent séparées. Les cellules où `T_interface` n'est pas définie sont masquées en gris et comptées dans le manifeste. Les extrema sont dans les manifestes JSON.

Pour E courant, les extrêmes de température liquide et vapeur proviennent d'états initiaux légèrement non isothermes préparés sur les branches de saturation CoolProp. Les pressions des frames originales et courantes proviennent de la pression thermodynamique EOS CoolProp (`PropsSI('P')`), en Pa ; elles ne sont ni des pressions cinématiques ni des mesures expérimentales. L'énergie E de chaque phase est une énergie partielle par volume de mélange (`J/m³`), pas une énergie massique.

## 5. Ce qui n'est pas démontré et risques

1. **Fermeture de volume/advection :** `alpha_l` demeure advectée avec une vitesse moyenne des deux phases dans `alpha_flux`. La nouvelle fermeture `interface_velocity.py` n'est pas intégrée au flux d'advection de `alpha_l`; ses tests unitaires ne prouvent pas la conservation multidimensionnelle.
2. **Changement de phase complet :** aucune source `-Gamma/+Gamma` dans les masses ; pas de fermeture couplée de fraction volumique ; pas de source d'impulsion au transfert de masse. Le bilan latent est donc activé sans évolution correspondante des masses.
3. **Couplage thermique limité :** sources explicites d'ordre un calculées à l'état du pas ; aucune étude de stabilité/raideur ou de sensibilité à `dt`, au coefficient d'accommodation, aux distances ou à l'aire interfaciale.
4. **Résolution et durée :** mailles grossières (`N=8` en E), un seul pas E (`1e-10 s`) et un seul instant D exporté. Aucun test de convergence espace-temps, étude de conservation longue durée ou analyse d'incertitude.
5. **Validation physique absente :** aucune comparaison à des mesures, solution de référence, cas analytique pertinent ou publication reproduite n'est fournie dans ce kit.
6. **Portée du résidu :** le résidu est contrôlé à partir du même modèle et des mêmes propriétés CoolProp que ceux utilisés pour la racine ; cela vérifie l'exécution algébrique, pas la validité des hypothèses de transfert.

## 6. Prochaines étapes recommandées

1. Fermer ensemble les bilans de masse, quantité de mouvement, énergie et volume/fraction avec une convention unique pour `Gamma_lv`, `u_I`, l'enthalpie et l'énergie cinétique transférées.
2. Remplacer la moyenne de vitesse dans le flux de `alpha_l` par une loi face-à-face clairement spécifiée et compatibiliser ses sources avec les flux de masse des deux phases.
3. Ajouter des tests de non-équilibre 2D/3D à vitesses normales et tangentielles distinctes, incluant conservation intégrale, bornes de `alpha`, pas de temps adaptatif et frontières.
4. Réaliser études de convergence de grille et de pas de temps, contrôles de sensibilité des paramètres, puis comparaison à des références expérimentales ou analytiques documentées.
5. Après cela seulement, examiner CSF, RANS/LES ou AMR, avec validations indépendantes.

## Fichiers associés

- Manifeste des images : [`visualizations/stage_d/manifest.json`](visualizations/stage_d/manifest.json) et [`visualizations/stage_e/manifest.json`](visualizations/stage_e/manifest.json).
- Audit numérique recalculé depuis les CSV : [`data_quality_audit.json`](data_quality_audit.json).
- Annexe contenant toutes les frames : [`ANNEXE_FR.md`](ANNEXE_FR.md).
- Revue transversale des 19 sous-dossiers : [`RESEARCH_AUDIT_FR.md`](RESEARCH_AUDIT_FR.md) ; version anglaise : [`RESEARCH_AUDIT_EN.md`](RESEARCH_AUDIT_EN.md).
