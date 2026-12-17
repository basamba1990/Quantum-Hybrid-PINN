# Contrat de données proposé pour Industrial Measurement Traceability

Ce document définit une interface future entre des mesures traçables et un service de modèle. Il ne crée pas d’intégration avec Industrial Measurement Traceability et ne se connecte à aucune base. La Phase 5 IMT est hors périmètre de cette mission.

## État actuel dans QHP

Le dépôt contient un contrat logiciel de mesure et des tests en mémoire utilisant des données synthétiques. Le backend actuel accepte `source_id`, `measurement_id`, `quantity`, `value`, `unit`, `observed_at` avec fuseau horaire et `source_metadata`. Les métadonnées d’instrument, de calibration, d’incertitude et de provenance peuvent être conservées dans `source_metadata`. Le `trace_id` est généré par le service et renvoyé dans le reçu; il ne doit pas être inventé par l’émetteur. Aucun runner de production n’est activé. [1]

## Règles du contrat d’échange

Les champs requis pour accepter une mesure sont `source_id`, `measurement_id`, `quantity`, `value`, `unit` et `observed_at`. `observed_at` doit être une date RFC 3339 avec décalage horaire. Si un champ explicite `timezone` est fourni, il doit être cohérent avec ce décalage.

Les champs suivants sont facultatifs et doivent être omis s’ils ne sont pas connus : `instrument_id`, `calibration_reference`, `uncertainty` et `provenance`. L’absence d’une donnée ne doit jamais être remplacée par une valeur supposée. Les extensions seront conservées sous `source_metadata` par un adaptateur, plutôt que présentées comme déjà prises en charge dans toutes les routes.

Le service destinataire attribue `trace_id` et le retourne avec le reçu. L’émetteur doit conserver le lien entre `measurement_id` et le `trace_id` reçu. Les champs de mesure originaux, unités et horodatage doivent rester disponibles sans normalisation silencieuse.

## Exemple de schéma JSON

Les valeurs de cet exemple sont des placeholders de schéma, pas des mesures expérimentales :

```json
{
  "source_id": "<identifiant-source>",
  "measurement_id": "<identifiant-mesure-unique>",
  "quantity": "<grandeur>",
  "value": 0.0,
  "unit": "<unité>",
  "observed_at": "2000-01-01T00:00:00Z",
  "timezone": "UTC",
  "instrument_id": "<facultatif>",
  "calibration_reference": {
    "id": "<facultatif>",
    "valid_until": "2000-01-01T00:00:00Z"
  },
  "uncertainty": {
    "value": 0.0,
    "unit": "<même-unité-que-value>",
    "coverage_factor": 2.0
  },
  "provenance": {
    "system": "<système-source>",
    "record_reference": "<référence-interne-ou-URI>"
  }
}
```

Les objets optionnels doivent être entièrement omis si leur information est indisponible. Un adaptateur ne doit pas transformer les placeholders de cet exemple en valeurs par défaut.

Réponse minimale proposée :

```json
{
  "trace_id": "<UUID-généré-par-le-service>",
  "measurement_id": "<identifiant-mesure-reçu>",
  "status": "ACCEPTED",
  "canonical_input_sha256": "<empreinte-calculée-par-le-service>"
}
```

Les valeurs de réponse ci-dessus sont également des placeholders. Le code actuel attend une attestation du runner sur la version et le hash de l’entrée canonique; cette attestation ne vérifie pas indépendamment le comportement interne du modèle. [1]

## Validation et compatibilité

Un adaptateur IMT devra vérifier les champs requis, l’unité, le format et le fuseau de l’horodatage, l’unicité de `(source_id, measurement_id)`, la validité des métadonnées fournies et la version du modèle. Les champs optionnels doivent rester optionnels de bout en bout. Les incertitudes doivent déclarer leur unité et, si elles sont étendues, leur facteur de couverture.

Avant une intégration réelle, il faudra convenir du versionnement du schéma, des codes d’erreur, des règles d’idempotence, de la conservation des données et de l’identité du service. Ce rapport n’autorise aucune migration, aucun accès Supabase et aucun appel vers IMT.

## Références

[1]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/docs/MEASUREMENT_TRACEABILITY.md "Contrat logiciel actuel et statut de la traçabilité"
