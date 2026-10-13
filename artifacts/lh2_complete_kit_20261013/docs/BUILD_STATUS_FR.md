# Kit LH2 — état technique du 13 octobre 2026

## Réalisé

- OpenFOAM Foundation 12 installé sur Ubuntu 24.04 ARM64.
- CoolProp C++ autonome compilé depuis la source officielle et installé dans `/opt/coolprop`, sans dépendance Python.
- Plugin `lh2RanzMarshallPhaseChange` recompilé et chargé par OpenFOAM avec appels directs `PropsSI(..., ParaHydrogen)`.
- Le log confirme : `Using CoolProp HEOS ParaHydrogen saturation properties directly`.
- Les functionObjects OpenFOAM 12 sont configurés pour masse, énergie, quantité de mouvement, changement de phase et flux de paroi à chaque `writeTime`.
- Géométrie STL 3D à fonds bombés contrôlée par `surfaceCheck` : 9 216 triangles, surface fermée, toutes les arêtes connectées à deux faces.
- Campagne thermo-CHT réduite CoolProp exécutée sur 12 trajectoires paramétrées : flux thermique, durée, pression/température initiales, remplissage, isolation et convection.

## Limite d’exécution OpenFOAM

Le run multi-région avec le plugin natif CoolProp a démarré correctement et a produit les premières sorties de functionObjects. Il a été arrêté automatiquement par la limite d’attente de l’infrastructure après environ 2 heures ; dernier temps simulé : `0.25981 s`. Il n’a donc pas couvert l’horizon industriel demandé et ne constitue pas une validation CFD complète.

Les sorties disponibles à `t=0` comprennent : masse liquide, énergie `rhoh`, sources `mDotEvap/mDotCond/qEvap/qCond` et flux de paroi. Certaines quantités (`rho.gas`, `rhoU`) ne sont pas présentes dans ce cas précis et sont signalées par avertissement ; aucune valeur de remplacement n’est injectée.

Statut final : `PARTIAL_OPENFOAM_RUN`, `REDUCED_CAMPAIGN_EXECUTED`, `VALIDATED` interdit.
