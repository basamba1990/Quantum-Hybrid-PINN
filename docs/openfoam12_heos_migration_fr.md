# Migration HEOS ParaHydrogen vers OpenFOAM Foundation 12

## Conclusion vérifiée

Le prototype `tools/openfoam_coolprop_lib/openfoam_coolPropThermo.H` n’est pas une fermeture OpenFOAM 12 validée. Il dépend de l’ancien enregistrement `heRhoThermo` et d’un chemin `transportModels/compressible` qui n’existe pas dans l’installation Foundation 12 vérifiée. La compilation échoue avant l’exécution du solveur. Il ne faut donc pas modifier uniquement `constant/fluid/physicalProperties.liquid` et `physicalProperties.vapour` en remplaçant des mots-clés par `coolPropThermo` : le nom ne serait pas enregistré et le cas échouerait lors de la sélection runtime.

OpenFOAM 12 sépare la sélection `thermoType` de la construction des propriétés physiques. Les tutoriels `compressibleVoF` utilisent, par exemple, `heRhoThermo`, `pureMixture`, un modèle de transport, un modèle thermodynamique, une équation d’état et une énergie. Le modèle actuellement présent dans le dépôt doit être porté vers cette API, puis enregistré dans une bibliothèque chargée par `libs`.

## Fichiers à modifier dans l’ordre

Le premier fichier à corriger est `tools/openfoam_coolprop_lib/Make/options`, afin de supprimer les chemins obsolètes et de cibler les headers OpenFOAM 12 réellement présents. Ensuite, `openfoam_coolPropThermo.H` doit être réécrit comme une combinaison de types thermodynamiques attendue par `BasicThermo`/`rhoFluidThermo`, et non comme une classe héritant directement de l’ancien `EquationOfState` isolé. Enfin, `openfoam_coolPropThermos.C` doit enregistrer exactement la combinaison de templates appelée par le dictionnaire `thermoType` du cas.

Le modèle doit fournir au minimum `rho(p,T)`, `psi(p,T)`, `Cp(p,T)`, `Hs(p,T)`, `Ha(p,T)`, `S(p,T)`, `limit(T)` et l’inversion cohérente `T(p,h)`. Toutes ces fonctions doivent appeler l’API C CoolProp avec le fluide `ParaHydrogen`, refuser les valeurs non finies et écrire la pression absolue dans les messages d’erreur. Les dérivées utilisées par le solveur doivent être contrôlées numériquement sur la plage réellement utilisée.

## Structure cible des dictionnaires

Une fois le nouveau type réellement enregistré et compilé, les deux fichiers de phases devront utiliser une structure de ce type, à adapter au nom exact enregistré par la bibliothèque :

```text
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       <transport-coolprop-ou-const-valide>;
    thermo          <thermo-coolprop-enregistre>;
    equationOfState <eos-coolprop-enregistre>;
    specie          specie;
    energy          sensibleInternalEnergy;
}

mixture
{
    specie
    {
        molWeight       2.01588;
    }
    thermodynamics
    {
        fluid            ParaHydrogen;
        eosBackend       HEOS;
        pMin             7041.0867515;
        pMax             2000000000;
        TMin             13.8033;
        TMax             1000;
    }
}
```

Ce bloc est un **gabarit de conception**, pas une configuration exécutable actuelle : les valeurs `<...>` ne doivent jamais être commitées dans un cas de production. La configuration ne devient exécutable qu’après enregistrement runtime vérifié, compilation, `ldd`, test de sélection du thermo et smoke test.

## Tests obligatoires avant de toucher au cas VOF

1. Compiler la bibliothèque contre OpenFOAM 12 sans erreur.
2. Vérifier `nm -D` et `ldd` pour la bibliothèque CoolProp et l’adaptateur.
3. Lancer un cas mono-cellule avec plusieurs couples `(p,T)` sous-critique, proche saturation et supercritique.
4. Vérifier `rho`, `Cp`, `h`, `psi` et l’inversion `T(p,h)` contre `PropsSI` Python.
5. Vérifier la monotonie locale et l’absence de `NaN`.
6. Charger explicitement la bibliothèque dans un cas `compressibleVoF` minimal.
7. Vérifier les champs `rho`, `p`, `T`, `alpha` et la fermeture énergie sur quelques pas.
8. Seulement après ces tests, remplacer les fichiers de phases du cas LH₂.

## Point critique VOF

`compressibleVoF` peut représenter liquide et vapeur par deux phases avec une fraction volumique, mais une paire de propriétés HEOS monophasique ne fournit pas automatiquement une thermodynamique diphasique cohérente. Il faut définir séparément la relation de saturation, le transfert de masse, la chaleur latente, les propriétés de chaque phase et la règle de passage au voisinage critique. Une simple invocation `PropsSI` dans `rho(p,T)` ne prouve pas la cohérence du modèle de changement de phase.

La transition supercritique doit être traitée comme un régime monophasique continu avec une EOS valide, tandis que la condensation/évaporation doit être limitée à une formulation diphasique clairement définie. Il faut refuser les appels de saturation avec `Q` lorsque `p >= Pc`.

## Ce qui est réellement validé aujourd’hui

Le dépôt contient un adaptateur Python CoolProp pour `ParaHydrogen`, des tests de domaine et un oracle thermo-CHT réduit. Il contient également un prototype C++ et OpenFOAM 12 installé. La tentative de compilation du prototype montre que l’adaptateur C++ n’est pas encore porté à l’API Foundation 12. Le statut doit donc rester `UNVALIDATED` pour la fermeture OpenFOAM HEOS et pour toute conclusion industrielle.
