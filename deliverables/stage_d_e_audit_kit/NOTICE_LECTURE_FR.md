# Notice de lecture des frames

Les images `frame_*.png` sont des composites des champs réellement présents dans le CSV source. Les temps proviennent du sidecar et les indices `i,j` sont convertis en axes `x,y` aux centres de maille à l'aide de `dx`; les CSV ne stockent pas de coordonnées. La longueur affichée `N*dx` est donc reconstruite.

Les planches-contact partagent une échelle de couleur entre les temps d'un même champ. Ne comparez pas numériquement les couleurs entre champs différents. Les unités sont explicites dans les titres/barres et le `manifest.json`. Une mention « unité non déclarée » signifierait que le champ n'a pas de convention d'unité identifiée.

Le ZIP original fournit deux frames (`t=0`, `1e-10 s`) avec neuf champs physiques, sans diagnostics thermiques interfacials. Stage D courant fournit une seule frame (`t=0`) avec température d'interface, flux volumiques, transfert Schrage volumique et résidu local. Stage E courant fournit deux frames (`t=0`, `1e-10 s`) avec fraction, densités, températures, pressions reconstruites par phase, énergies partielles et diagnostics thermiques locaux (`T_interface`, `q_l`, `q_v`, `Gamma_lv`, résidu). Les NaN de `T_interface` hors interface indiquent une valeur non définie, ils sont masqués et comptés ; ce ne sont pas des données numériques manquantes accidentelles. Les champs absents du CSV ne sont pas reconstruits ou dessinés.

Les cartes sont des diagnostics d'un cas numérique grossier et bref ; elles ne sont pas des validations expérimentales ni des résultats industriels.
