# Palier A — deux-fluides non équilibré

Ce palier remplace la fermeture unique `rho-E-alpha` par deux états transportés séparément :

```text
m_l, m_v
m_l*u_l, m_v*u_v
E_l, E_v
alpha_l
```

Le prototype utilise des flux HLL séparés pour la phase liquide et la phase vapeur, ainsi qu’un transport conservatif de `alpha_l`. Les EOS ParaHydrogen sont interrogées séparément pour les deux états. Les phases ne sont pas forcées à avoir la même vitesse, pression ou température.

Sources désactivées dans ce palier :

```text
transfert de masse Schrage
relaxation de vitesse
transfert thermique interfacial
force CSF
RANS/LES
AMR
```

Ce choix est volontaire : il permet de vérifier d’abord le transport et les bilans avant d’ajouter des sources interfaciales.

## Exécution

```bash
python3 two_fluid_stage_a.py
python3 validate_stage_a.py
python3 visualize_stage_a.py
```

Sorties dans `results/` :

```text
frame_*.csv
frame_*.png
contact_sheet.png
sidecar.json
```

## Résultat vérifié

Le cas exécuté produit trois frames et vérifie :

```text
masse totale conservée
énergie totale conservée
masses de phase positives
fraction volumique dans [0,1]
pressions et températures finies
```

Le résultat est une vérification numérique du palier A, pas une validation expérimentale LH₂.

## Prochain palier

Ajouter `Gamma_lv` avec :

```text
Gamma_l = -Gamma_lv
Gamma_v = +Gamma_lv
```

puis vérifier séparément la conservation de masse et le bilan d’énergie latente avant de réactiver CSF ou AMR.
