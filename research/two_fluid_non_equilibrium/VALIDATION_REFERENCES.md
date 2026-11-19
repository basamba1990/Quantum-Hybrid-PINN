# Références de vérification et de validation

## Ce que ces sources permettent d'établir

La validation doit être progressive. Le papier VOF ci-dessous rapporte une vérification sur un problème de Stefan 1D et un cas de film bouillant 2D; il décrit une reconstruction géométrique PLIC pour la fraction volumique et un schéma MUSCL du troisième ordre pour les flux convectifs. Cela motive un benchmark analytique de Stefan pour la convergence de la fermeture thermique, puis un cas hydrodynamique de film bouillant pour tester l'advection d'interface. Ces études ne valident pas directement le solveur ParaHydrogen du dépôt ni son coefficient de Schrage.

L'étude cryogénique de Kassemi et Kartuzova compare des prédictions à des mesures de pressurisation de réservoirs d'hydrogène liquide (facilités NASA K-site et MHTB). Son résumé rapporte que les résultats dépendent des traitements de turbulence et de transfert interfacial; certains cas laminaires concordent mieux avec la pressurisation mesurée que les variantes RANS, lesquelles sous-prédisaient parfois le taux de pressurisation. Elle signale aussi une limite de la relation de Schrage hors interface plane proche de l'équilibre. Il serait donc injustifié de considérer l'ajout d'un modèle RANS comme une validation ou comme une amélioration automatique.

## Références

- “Development of a vapor–liquid phase change model for volume-of-fluid method in FLUENT,” *International Communications in Heat and Mass Transfer*, 2012. La page de l'article mentionne la vérification par un problème de Stefan 1D et un film bouillant 2D, ainsi que PLIC/MUSCL : https://www.sciencedirect.com/science/article/pii/S0735193312001807
- Mohammad Kassemi and Olga Kartuzova, “Effect of interfacial turbulence and accommodation coefficient on CFD predictions of pressurization and pressure control in cryogenic storage tank,” *Cryogenics* 74 (2016), 138–153, DOI 10.1016/j.cryogenics.2015.10.018. Résumé et portée expérimentale : https://www.sciencedirect.com/science/article/pii/S0011227515001447
- “Evaporation & Condensation at a Liquid/Vapor Interface,” NASA Technical Reports Server, 2017, PDF de source : https://ntrs.nasa.gov/api/citations/20170008827/downloads/20170008827.pdf
- Groulx, “Stefan's Problem: Validation of a One-Dimensional Solid-Liquid Phase Change Model,” PDF de conférence hébergé par COMSOL : https://www.comsol.com/paper/download/62472/groulx_paper.pdf

Les liens aux PDFs NASA/COMSOL ont été trouvés et ouverts, mais l'extracteur de page a retourné leur contenu comme données PDF encodées plutôt que texte exploitable; aucune affirmation spécifique de ces deux PDFs n'est reprise ici.
