# Revue approfondie du dossier `research/` — 19 sous-dossiers

**Dépôt examiné :** `basamba1990/Quantum-Hybrid-PINN`, branche `main`, HEAD observé `84b2e15`.
**Périmètre :** 19 répertoires de premier niveau de `research/`, sources, README, validateurs, CSV, sidecars, images et manifestes lisibles.
**Méthode :** revue structurée en lecture seule par sous-dossier. Aucun solveur, test, validateur, archive binaire ou commande provenant de ces projets n’a été exécuté par cette revue. Les `PASS` et bilans cités sont des déclarations présentes dans les fichiers, sauf indication explicite contraire. Les validations exécutées dans le travail Stage D/E actuel sont traitées dans le rapport scientifique Stage D/E séparé.

## Synthèse exécutive

Les 19 dossiers forment un ensemble de prototypes, tables de propriétés, tests d’opérateurs, résultats déclarés et briques de recherche ; ils ne démontrent pas un solveur unique intégré et validé de bout en bout. Ils couvrent notamment Euler/HLL, propriétés d’hydrogène, EOS réelles, VOF/PLIC, Schrage, échanges thermiques, RANS/AMR, conduction conjuguée et comparaison à des données LH₂. Plusieurs README disent expressément que les briques ne sont pas encore connectées.

Les critères les plus fréquents sont des tests de fumée : présence/formats des fichiers, champs finis/positifs, bornes de fraction, bilans repris du sidecar, cas synthétiques d’AMR, statut textuel `PASS` et images préexistantes. Ils vérifient la structure d’artefacts ou des identités jouets ; ils ne démontrent pas seuls l’intégration des équations, la convergence numérique ni la validité physique. La revue n’a pas recalculé les 19 projets. Le rapport Stage D/E livré séparément décrit les tests effectivement exécutés dans ce seul sous-projet.

## Conclusions transversales

- **EOS :** plusieurs voies coexistent — gaz parfait, table CoolProp interpolée, appels directs CoolProp, adaptateur EOS réelle et fermeture biphase d’équilibre. Le choix de vitesse du son ou de propriétés de transport n’est pas homogène. Certains dossiers rejettent explicitement le biphasique ; d’autres interpolent des propriétés de mélange ou fixent l’interface.
- **Interface et changement de phase :** VOF, PLIC, Schrage et bilan thermique existent dans plusieurs prototypes distincts. Ils n’établissent pas une évolution couplée et universelle de masse, quantité de mouvement, énergie et occupation volumique dans un solveur compressible.
- **AMR/RANS :** les cas examinés sont principalement sources de turbulence jouets, prolongation/rérestriction simple et flux synthétiques ; ils ne prouvent pas un RANS compressible avec raffinement non uniforme et reflux effectif des flux physiques.
- **Validation LH₂ :** le dossier public contient sept cas récapitulatifs/transcrits et des outils de numérisation/comparaison, mais pas les séries pression-temps brutes appariées ni les séries simulées nécessaires à une validation pointwise ; son état est explicitement bloqué sur ces données manquantes.
- **Conservation :** plusieurs bilans nuls sont algébriquement construits par comptabilité d’énergie latente, opérateurs réplication/moyenne ou flux synthétiques. Une conservation dans ces cas n’équivaut pas à une validation indépendante d’un modèle physique complet.
- **Reproductibilité :** plusieurs scripts supprimeraient ou réécriraient leur dossier de résultats à l’exécution. Des statuts `PASS` dans un sidecar ou une instruction d’impression ne prouvent pas à eux seuls que la version de code examinée a produit ces fichiers.

## Revue par sous-dossier

### 1. `compressible_mono_phase`
Trois variantes 1D sont documentées : Euler/HLL gaz parfait, flux visqueux-conductif sur tube de Sod et ParaHydrogen mono-phase via table EOS. Des CSV, métadonnées, validateurs et sorties VTK/PVD sont présents. Les bilans près de la précision machine sont consignés, mais n’ont pas été reproduits par la revue. La version hydrogène emploie une estimation d’onde HLL de type gaz parfait (`gamma=1,4`) alors que les propriétés viennent d’une EOS tabulée ; la validité de cette approximation n’est pas démontrée. Les modules EOS référencés vivent dans un dossier voisin.

### 2. `compressible_vof_schrage`
Prototype 2D 24×24 VOF–PLIC–Schrage avec branche principale idéale et un candidat à EOS réelle séparé. Les sorties PASS du prototype sont des déclarations de sidecar. Le document `REAL7_INTEGRATION_STATUS.md` indique un arrêt du candidat réel après le premier flux HLL/CSF, lorsque les variables énergie/densité évoluent sans mise à jour thermodynamique cohérente de `alpha`. Pas de fermeture de production pour turbulence, AMR hiérarchique, ni validation expérimentale ; certains scripts effacent les résultats au démarrage.

### 3. `coupled_rans_amr`
Le script n’actualise que les sources `rho*k` et `rho*epsilon` sur un état uniforme ; masse, quantité de mouvement, énergie et `alpha` restent fixes. La production initiale est nulle pour le champ uniforme. Prolongation, restriction et reflux sont testés par réplication/moyenne et flux synthétiques, sans divergence de flux physique ni correction de reflux appliquée au champ. Le sidecar et le validateur ne prouvent pas un calcul AMR couplé.

### 4. `fortran_fdm_jet`
Code Fortran de transport advectif-diffusif d’un scalaire sur grille rectiligne, avec quatre frames VTR/PVD. Le README précise qu’il ne s’agit pas de Navier–Stokes ni d’un solveur multiphasique. `STATUS=PASS`, 4 498 pas et les métadonnées sont présents mais non reproduits. Le validateur réécrit le PVD ; aucune comparaison de référence indépendante ou étude de convergence n’est livrée.

### 5. `hydrogen_eos_general`
Générateur CoolProp et table `T,rho` pour ParaHydrogen, avec interpolation Fortran et inversion `rho,e`. Le README la classe comme approximation tabulée, non EOS analytique. Les points biphasiques du CSV peuvent porter des propriétés telles que `Cp` ou viscosités non physiques ; le validateur exclut explicitement la phase biphase des tests de positivité. Le code de phase de l’interpolation vient d’un coin de cellule, sans interpolation de phase. Tests non exécutés par la revue.

### 6. `interface_energy_balance`
Petit bilan local de flux conductifs et chaleur latente, avec `T_i` résolu par dichotomie CoolProp ; CSV et sidecar contiennent les mêmes valeurs numériques déclarées et un résidu faible. Le README dit que les longueurs de couche limite sont des paramètres de benchmark et qu’il n’y a ni équation d’énergie compressible, ni conduction de paroi, ni calibration de l’accommodation. La figure et le statut du validateur sont des artefacts fournis, pas une validation indépendante.

### 7. `lh2_public_validation`
Sept cas récapitulatifs associés à la Table 1 NASA/K-Site, outils de numérisation et comparaison temporelle. Les séries brutes pression–temps NASA et les séries de simulation appariées manquent ; le fichier de statut marque explicitement la comparaison pointwise comme bloquée. Les sources citent le rapport comme 1991 à certains endroits et 1992 ailleurs ; contradiction non résolue dans le dossier.

### 8. `multiphase_conservative_prototype`
Vérification séparée 1D : advection upwind de fraction volumique, transfert de masse prescrit, viscosité turbulente de longueur de mélange et fractionnement AMR scalaire. Les frames montrent un étalement numérique du créneau. L’AMR se réduit à division/moyenne ; pas de modèle thermodynamique LH₂/GH₂, PLIC multidimensionnel, CSF ni couplage compressible. Les bilans PASS ne valident pas un modèle physique complet.

### 9. `para_properties`
Table de propriétés saturées ParaHydrogen sur 73 températures, générateur CoolProp et interpolateur Fortran. Pas de README ni de version de dépendance/provenance détaillée. L’en-tête CSV séparé par espaces contraste avec les données séparées par virgules, ce qui peut gêner les lecteurs CSV. Le test Fortran imprime `PASS` sans assertions numériques détaillées ; aucun résultat d’exécution indépendant.

### 10. `plic_geometric_advection`
Transport géométrique 2D de fraction avec reconstruction PLIC, balayages directionnels périodiques et écrêtage `alpha` dans `[0,1]`. Sept frames et une planche-contact sont livrées ; le sidecar déclare masse conservée. L’image révèle cependant une dégradation visible de la forme du disque au fil du temps, non quantifiée par une métrique de forme. L’écrêtage peut, en général, modifier la conservation ; pas de comparaison de convergence ou de référence d’advection fournie. Le script supprimerait les fichiers réguliers du dossier résultat avant régénération.

### 11. `rans_amr_verification`
Évolution 1D isolée de `k–epsilon` avec diffusion/périodicité et petit exercice AMR scalaire. Le reflux compare des valeurs choisies et la restriction compare des sommes ; ce ne sont pas des flux conservatifs issus d’un solveur multiphasique. Les mises à jour explicites réutilisent `k` déjà modifié pour l’équation d’epsilon. Pas d’intégration ni de validation expérimentale ; le validateur vérifie les nombres du sidecar.

### 12. `real_eos_hll`
Adaptateur HLL à sept composantes avec inversion d’énergie interne, fermeture biphase d’équilibre et correction de reflux. Il dépend de modules EOS voisins. La vitesse du son est estimée par dérivée isotherme numérique, décrite comme garde-fou plutôt que fermeture thermodynamique complète. Le terme CSF agit sur la quantité de mouvement ; la puissance énergétique est laissée à l’appelant. Aucun résultat ni test exécuté dans la revue.

### 13. `real_hydrogen_eos`
Interface CoolProp ParaHydrogen/OrthoHydrogen et mélange biphase par qualité massique ; les propriétés de transport du mélange sont absentes. Le README précise que l’interface n’est pas branchée aux flux HLL et que l’inversion `rho,e` et le biphasique exigent encore une intégration dédiée. Le classement supercritique dépend essentiellement de `T>=Tcrit`. Un petit test de phase est fourni, non exécuté par la revue.

### 14. `schrage_phase_change`
Banc d’essai de flux Hertz–Knudsen–Schrage et transfert jouet masse/enthalpie, avec cas équilibre/évaporation/condensation. Le modèle fixe l’interface et les coefficients d’accommodation ; README/sidecar excluent une interface VOF dynamique, température d’interface calculée, régularisation de source et solveur compressible couplé. Le réservoir latent rend le bilan comptable ; ce n’est pas une preuve indépendante d’énergie dans un solveur complet.

### 15. `two_fluid_non_equilibrium`
Dossiers A–E couvrant EOS séparées, vecteurs conservatifs, fermeture thermique locale et fermeture cinématique 2D/3D. Le Stage E original dépend de vitesses moyennes pour `alpha`; l’objet de vitesse interfaciale est testé indépendamment. Les sidecars historiques contenaient un `next_stage` obsolète ; il a été corrigé dans le travail actuel. Les lacunes physiques — transfert `Gamma` non appliqué aux masses, à l’impulsion ou au volume — restent explicites ; le rapport dédié D/E documente le cas local réellement exécuté.

### 16. `viscous_conduction`
Tests Fortran 1D isolés de Poiseuille et conduction stationnaire. Les métadonnées déclarent de faibles erreurs et `PASS`, non reproduits par l’audit transversal. Les programmes impriment PASS après leur boucle sans condition explicite montrant que la tolérance a été atteinte avant le maximum d’itérations ; le validateur n’inspecte que finitude, forme et seuil d’erreur très large. Aucun couplage aux flux HLL compressibles.

### 17. `vof_plic_2d`
Goutte circulaire statique, reconstruction PLIC, normales, courbure numérique et saut de Laplace imposé. Les trois frames PVD sont toutes à `t=0`; aucune dynamique, changement de phase ou tension superficielle dans un solveur quantité de mouvement n’est démontré. L’image de courbure comporte un pic central ; le validateur imprime `CURVATURE=PASS` sans assertion dédiée de courbure, donc ce marqueur est plus large que le contrôle codé.

### 18. `vof_schrage_coupling`
Prototype 2D qui transporte séparément des masses de phase par upwind périodique et applique un transfert Schrage dans cellules mixtes, avec température d’interface prescrite. La fermeture volumique vapeur et un réservoir latent sont mis à jour ; l’énergie totale nulle est en partie une comptabilité interne du réservoir. README exclut PLIC exacte après déformation, CSF, quantité de mouvement compressible, turbulence, AMR et validation expérimentale. Les sorties et les bilans n’ont pas été recalculés par la revue transversale.

### 19. `wall_coupling`
Conduction conjuguée 1D transitoire entre 80 cellules fluides et 40 solides, avec flux partagé à l’interface, et 40 frames déclarées. Le code ne résout pas la quantité de mouvement ; `u_wall=0` est un champ prescrit/enregistré. README indique que le couplage au flux compressible HLL, au non-glissement et au bilan énergétique fluide-paroi reste à réaliser. Le validateur fait confiance à l’erreur énergétique inscrite dans les métadonnées.

## Lacunes globales de validation

1. La revue des 19 dossiers n’a exécuté aucun des codes ou validateurs répertoriés. Les PASS préexistants, nombres de sidecar et figures demeurent des artefacts déclaratifs ; plusieurs ont été lus ou inspectés visuellement, sans reproduction.
2. Peu de dossiers fournissent des études de convergence en maillage/pas de temps ou des incertitudes ; les tests isolés ne valident pas les assemblages multi-physiques.
3. Les données de validation publique LH₂ ne permettent pas une comparaison pointwise faute de séries temporelles brutes et de résultats simulés correspondants.
4. Plusieurs implémentations de sauvegarde effacent ou réécrivent le dossier `results/`; exécuter les générateurs/tests sans copie de sécurité peut détruire des sorties versionnées.
5. Les archives ZIP de plusieurs sous-dossiers ont été seulement listées ; les audits structurés ne prétendent pas en valider tous les contenus binaires.

## Priorités d’ingénierie

1. Établir une CI reproductible qui exécute les tests existants, consigne versions, dépendances, journaux, codes retour et empreintes des résultats.
2. Unifier l’interface EOS et ses contrats de domaine, inversions, vitesse du son, propriétés de transport et états biphasiques, puis tester les références thermodynamiques externes.
3. Coupler masse, impulsion, énergie, changement de phase et fraction volumique dans un même schéma conservatif HLL–VOF/PLIC–Schrage ; vérifier également l’enthalpie et l’énergie cinétique transférées.
4. Vérifier PLIC sur advection/déformation et métriques de forme ; intégrer réellement les flux visqueux, conductifs et paroi à l’évolution compressible visée.
5. Remplacer les tests synthétiques RANS/AMR par raffinement non uniforme, prolongation/rérestriction des états conservatifs, reflux réellement appliqué et bilans avant/après.
6. Pour LH₂, obtenir les séries originales et simulées appariées, traiter les incertitudes, résoudre les références bibliographiques et publier des résidus reproductibles.
7. Étiqueter clairement chaque dossier : test d’opérateur, prototype, candidat interrompu, intégré, exécuté ou validé. Réserver « validation » aux comparaisons indépendantes pertinentes.

## Interprétation

La présence d’un code, d’un sidecar, de neuf frames ou d’une étiquette `PASS` est une preuve de contenu livré, pas une preuve automatique qu’un calcul a été exécuté avec cette version, qu’il converge ou qu’il représente fidèlement l’expérience. Cette revue transversale n’établit ni certification ni performance industrielle. Les conclusions détaillées propres à Stage D/E, et les sorties exactes de l’archive utilisateur, sont dans [`AUDIT_FR.md`](AUDIT_FR.md) et [`input_archive_data/uploaded_archive_audit.json`](input_archive_data/uploaded_archive_audit.json).
