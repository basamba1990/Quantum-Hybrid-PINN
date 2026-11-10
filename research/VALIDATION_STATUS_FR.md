# État de validation des paliers

## Vérifié dans le dépôt

- HLL compressible mono-phase gaz parfait.
- Flux visqueux et conductif HLL.
- Poiseuille et conduction 1D.
- Table ParaHydrogen `(T,rho)` avec bornes et refus d’extrapolation.
- Inversion mono-phase `e(rho,T) -> T(rho,e)` par dichotomie.
- Cas ParaHydrogen court avec 9 frames VTK/CSV et bilan masse-énergie.
- Palier 3 thermique fluide-solide avec flux d’interface conservatif, 40 frames et énergie totale conservée.
- Opérateurs VOF 1D, source de transfert prescrite, fermeture RANS mixing-length et fractionnement AMR conservatif, avec résultats JSON et frames VOF.

## Non déclaré comme validé

- Solveur compressible deux-fluides LH₂/GH₂ complet.
- Loi thermodynamique interfaciale de changement de phase.
- VOF multidimensionnel avec reconstruction PLIC, normale, courbure et tension superficielle.
- RANS ou LES couplé au solveur compressible hydrogène.
- AMR hiérarchique avec coalescence et reflux des flux.
- Validation expérimentale LH₂/GH₂.

Le code de transfert de masse du prototype utilise une source prescrite uniquement pour vérifier la conservation de la masse liquide + vapeur. Il ne constitue pas une loi de boil-off ou de changement de phase.
