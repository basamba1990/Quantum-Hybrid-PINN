# Analyse des limites scientifiques et techniques

Le dépôt contient des artefacts calculés et des outils de recherche, mais les preuves actuelles ne valident pas un modèle industriel. Le cas PCCV convient à une démonstration de chaîne CFD et d’intégrité des artefacts. Sa validation expérimentale reste **INCONCLUSIVE**. Aucune validation par le LAME n’a été réalisée.

## Limites du cas PCCV

La géométrie est une reconstruction analytique. Les valeurs de diamètre et de rayon sont des hypothèses du pilote, pas des cotes certifiées de la CAO de l’article. Le calcul suppose un fluide incompressible, Newtonien, laminaire et isotherme. Il ne représente ni changement de phase, ni énergie thermique, ni densité variable. [1] [2]

Le maillage contient 104 950 cellules, mais aucune étude d’indépendance au maillage ou au pas de temps n’est fournie. Le run archive des résidus algébriques et une mesure de continuité, sans courbes de débit massique entrée/sortie avec unités explicites. Le modèle est isotherme et ne produit pas de bilan énergétique. Aucune analyse de sensibilité aux conditions limites, à la viscosité ou à la géométrie n’est disponible.

Le manifeste conserve une déclaration de reproduction indépendante et des hashes de journaux. Les fichiers de la reproduction temporaire ne sont pas conservés dans le dépôt courant. Le présent audit n’a pas pu relancer OpenFOAM, absent du sandbox. Aucune comparaison numérique avec une référence publiée ou une mesure expérimentale n’est disponible. [3]

## Limites des modèles prédictifs

Pour le PINN V8, les points de collocation aléatoires et les résidus de l’objectif décrivent l’entraînement. Ils ne forment pas un jeu de test indépendant. Le checkout ne fournit pas de protocole complet de séparation entraînement/validation/test ni de checkpoint versionné suffisant pour reproduire une évaluation held-out. Certains paramètres présentés dans le contrat d’API ne sont pas tous appliqués au chemin d’entraînement.

Le chemin FNO n’est pas utilisable dans le contrat de phase examiné et aucun checkpoint FNO n’est versionné. Les données NACA utilisent un champ CFD comme cible de comparaison, ce qui présente un risque de fuite entre la source de données et l’évaluation. Les fichiers de run et checkpoints nécessaires à la reproduction de ce cas ne sont pas présents dans le checkout étudié.

Le dépôt ne permet donc pas de rapporter une MAE, une RMSE ou un biais prédictif sur une référence expérimentale tenue à l’écart. Les résidus d’entraînement ne doivent pas être présentés comme une validation scientifique.

## Essai LH₂ non retenu

Un rerun local du solveur 1D LH₂ donne des erreurs correspondant exactement à une convention de demi-maille incohérente. Les limites sont imposées comme si elles se trouvaient à `dx`, alors qu’elles sont à `dx/2` des centres de cellules. Le seuil de `0,05 K` laisse passer le biais observé. Ce solveur n’est donc pas le cas principal et ses résultats ne démontrent pas une validation LH₂. [4]

Les données thermophysiques et les tables de démonstration présentes ailleurs dans le dépôt ne doivent pas être confondues avec des mesures expérimentales du LAME. Le statut expérimental reste **INCONCLUSIVE** tant qu’un jeu indépendant traçable, une procédure de comparaison et des critères d’acceptation convenus ne sont pas disponibles.

## Limites logicielles

L’application principale regroupe plusieurs routeurs, tandis que des applications FastAPI autonomes subsistent. Les tâches en mémoire et la voie BullMQ/Redis sont toutes deux présentes, mais ne suivent pas le même chemin d’exécution. Les dépendances nécessaires à certaines suites ne sont pas installées dans l’environnement. L’authentification doit être vérifiée dans la configuration d’exécution avant de conclure sur l’exposition d’une route.

Les tests locaux ont trois échecs Python documentés dans le rapport de tests. Quatre autres tests n’ont pas été collectés à cause de dépendances absentes. Aucune connexion Supabase n’a été tentée et aucun service distant n’a été sollicité.

## Conditions minimales avant toute validation scientifique

Il faut obtenir une géométrie contrôlée, figer les versions et paramètres du solveur, documenter des bilans de masse et d’énergie adaptés au modèle, réaliser des études maillage/temps et comparer les sorties à une référence indépendante. Pour une validation expérimentale, les mesures doivent inclure leurs unités, incertitudes, instruments, étalonnages, timestamps et provenance. Le protocole d’acceptation doit être défini avec les responsables concernés avant de comparer les résultats.

## Références

[1]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/analytic_geometry/geometry_manifest.json "Hypothèses de géométrie PCCV"
[2]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/README_FR.md "Hypothèses et portée du calcul PCCV dans le checkout local"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/pilot_case/PILOT-PCCV-TRANSIENT-001/openfoam_reconstructed/run/independent_reproduction.json "Trace de reproduction indépendante archivée"
[4]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/tools/run_independent_lh2_solver.py "Solveur réduit LH₂ audité"
