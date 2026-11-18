# Annexe visuelle — frames d'origine et paliers D/E

Les temps sont ceux du `sidecar.json` associé à chaque série. Les axes spatiaux en millimètres sont reconstruits à partir des indices de cellule et du `dx` déclaré ; ils ne proviennent pas de colonnes de coordonnées du CSV. Les barres de couleur portent les unités du champ. L'échelle est commune entre les frames d'un même champ à l'intérieur de chaque série. Les deux frames du ZIP d'origine sont maintenues séparées des frames Stage E régénérées, car leur schéma et leurs champs diffèrent.

## ZIP fourni — frame 0000, t = 0 s

Source : `input_archive_data/results_e/frame_0000.csv`, grille `8×8`, `dx=1.25e-4 m`. Les champs visualisés sont les neuf champs physiques réellement présents : `alpha_l`, `rho_l`, `rho_v`, `T_l_K`, `T_v_K`, `p_l_Pa`, `p_v_Pa`, `E_l_J_m3`, `E_v_J_m3`. Cette frame originale ne comporte aucun diagnostic thermique interfacial par cellule.

![Frame 0000 du ZIP original à t=0 s, neuf champs du CSV](visualizations/uploaded_zip_stage_e/frames/frame_0000.png)

## ZIP fourni — frame 0001, t = 1e-10 s

Source : `input_archive_data/results_e/frame_0001.csv`, temps extrait du sidecar. Les échelles sont communes à la frame 0000 de cette série d'origine ; elles ne sont pas mélangées aux échelles des sorties E récentes.

![Frame 0001 du ZIP original à t=1e-10 s, neuf champs du CSV](visualizations/uploaded_zip_stage_e/frames/frame_0001.png)

## Stage D — frame 0000, t = 0 s

Source : `results_stage_d/frame_0000.csv`, grille `16×16`, `dx=6.25e-5 m`. Les champs montrés sont exactement ceux présents : fraction liquide, températures liquides/vapeur/interfaciale, flux conductifs volumiques, transfert de masse Schrage volumique et résidu du bilan. La frame est le diagnostic D exporté ; elle n'est pas une séquence temporelle D.

![Stage D frame 0000 à t=0 s, champs du CSV D](visualizations/stage_d/frames/frame_0000.png)

## Stage E — frame 0000, t = 0 s

Source : `results_stage_e/frame_0000.csv`, grille `8×8`, `dx=1.25e-4 m`. Les champs comprennent fraction liquide, densités, températures et pressions reconstruites par phase, énergies partielles volumiques, température interfaciale, flux conductifs volumiques, taux de Schrage et résidu thermique. Les `NaN` de `T_interface` hors interface sont des masques de valeurs non définies, pas des températures.

![Stage E frame 0000 à t=0 s, champs du CSV E](visualizations/stage_e/frames/frame_0000.png)

## Stage E — frame 0001, t = 1e-10 s

Source : `results_stage_e/frame_0001.csv`. C'est la frame finale du cas à un pas. Les différences de couleur entre `frame_0000` et `frame_0001` se lisent sur des échelles communes par champ, mais le faible intervalle temporel et la résolution grossière ne permettent pas d'inférer une dynamique physique convergée.

![Stage E frame 0001 à t=1e-10 s, champs du CSV E](visualizations/stage_e/frames/frame_0001.png)

## Planches-contact par champ

Une planche-contact avec échelle commune est livrée pour chaque champ dans chaque série : neuf champs de l'archive originale, huit champs D courants et quatorze champs E courants, soit 31 planches. Les manifestes JSON listent les CSV sources, les temps, les champs, les unités, les extrema et les cellules de température interfaciale masquées.
