# B5 — Traçabilité du paquet de preuves et plan de validation

## Positionnement

QHP fournit le moteur d'exécution et le paquet de preuves local ; IMT reste la frontière de traçabilité des mesures. Le constructeur B5 ne collecte aucune mesure LAME, ne contacte pas Supabase et ne transforme pas un résultat logiciel en validation scientifique.

## Matrice de traçabilité

| Élément | Contrat ou module | Vérification | Limite |
|---|---|---|---|
| Entrée d'exécution | `execution.input` et `input_sha256` | Hash recalculé à la validation | Le hash ne signe pas l'émetteur |
| Résultat | `execution.result` et `result_sha256` | Détection de toute modification | Pas d'attestation indépendante du runner |
| Température | `temperature.v1.schema.json` et normalisation Kelvin | Zéro absolu, unité et finitude | Pas de capteur ni certificat réel |
| Provenance | `provenance.v1.schema.json` | Source et disponibilités explicites | Déclaration appelant, non vérification externe |
| Décision | `scientific-validation.v1.schema.json` | Statuts logiciels/métrologiques/scientifiques séparés | `PASS` scientifique exige des preuves externes |
| Paquet final | `apps/api/scientific_evidence.py` | Tests de déterminisme et anti-altération | Stockage distant hors périmètre |

## Règles de décision

Le statut logiciel peut être `PASS` si l'exécution et les invariants du paquet sont cohérents. Les statuts métrologique et scientifique restent `INCONCLUSIVE` par défaut. `PASS` scientifique ne sera utilisable qu'après définition documentée des références, tolérances, incertitudes, données sources et revue LAME. Une altération de l'entrée, du résultat ou de la température invalide le paquet ; elle ne doit pas être reclassée automatiquement en `FAIL` scientifique.

## Plan de validation avec le LAME

1. Recevoir un enregistrement température réel avec identifiant de capteur, instrument, unité, timestamp UTC, certificat, incertitude, conditions et méthode.
2. Enregistrer la provenance et conserver la source originale sans remplacer les champs absents par des valeurs synthétiques.
3. Définir avant calcul les références, tolérances, critères d'acceptation et règles de verdict.
4. Exécuter le modèle avec une version logicielle et des paramètres identifiés ; produire les hashes d'entrée et de résultat.
5. Rejouer le paquet et vérifier l'identité des hashes.
6. Faire examiner séparément la validité logicielle, métrologique et scientifique par les parties compétentes.
7. Ne promouvoir le statut scientifique qu'après revue conjointe et preuve documentaire.

## Recommandation

La prochaine étape doit être une revue de contrat avec un petit lot LAME identifié. Il faut ensuite ajouter des vecteurs inter-langages et un adaptateur IMT/QHP avant toute route HTTP B5 ou évolution PostgreSQL. Les branches B5 doivent rester soumises à validation explicite et ne pas être fusionnées automatiquement.
