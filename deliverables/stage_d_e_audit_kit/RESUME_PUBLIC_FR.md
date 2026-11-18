## Avancement d'un prototype numérique diphasique

Le bilan thermique interfacial local du Palier D a été raccordé au transport d'énergie multidimensionnel du prototype Stage E. Le calcul résout une température d'interface avec CoolProp et contrôle le résidu thermique sur les cellules d'interface. Sur le cas de démonstration (grille 8×8, un pas), 10 tests logiciels passent et le résidu maximal rapporté est de 8,35×10⁻⁵ W/m³.

Cette étape ne valide pas encore un modèle complet d'évaporation-condensation : le flux de Schrage n'est pas appliqué aux masses des phases, et la fermeture de vitesse interfaciale n'est pas encore couplée à l'advection de la fraction volumique. Aucun résultat expérimental ni convergence maillage/pas de temps n'est revendiqué.

Le kit comprend les frames, manifestes, visualisations, scripts de validation et un audit bilingue afin de rendre cette étape reproductible et ses limites explicites.
