# Traçabilité mesure–modèle–opérateur

## Statut

Le dépôt contient un premier parcours logiciel et des tests avec des données et un runner synthétiques, explicitement marqués `synthetic`. Les 21 tests du noyau passent avec `python3 -m unittest tests.test_measurement_traceability -v`. Cette preuve ne démontre ni une connexion industrielle, ni un runner de production, ni le déploiement de l'interface. La capacité de bout en bout reste **INCONCLUSIVE** pour un usage opérationnel. Un reçu synthétique réussi est classé `PARTIALLY_IMPLEMENTED`, et son statut de trace est `VERIFIED_SOFTWARE_TRACE`.

## Contrat de mesure

Le backend accepte `source_id`, `measurement_id`, `quantity`, `value`, `unit` et `observed_at` avec fuseau horaire. Il conserve les champs originaux et `source_metadata`, exécute les contrôles d'unité et de fraîcheur, consigne les transformations normalisées et refuse les identifiants déjà reçus. Les unités reconnues figurent dans `apps/api/measurement_traceability.py`.

L'adaptateur modèle doit exposer une version et retourner le hash SHA-256 de l'entrée canonique exacte qu'il rapporte avoir consommée. Le hash reçu doit correspondre au hash transmis et la version doit correspondre à celle demandée. Cette vérification repose sur l'attestation de l'adaptateur ; elle ne prouve pas indépendamment le fonctionnement interne du modèle.

## Mise en place locale

1. Appliquer `apps/web/supabase/migrations/20261210_measurement_trace_events.sql` par le processus de migration Supabase du projet. La table active RLS, n'accorde pas de politique aux clients, interdit les UPDATE/DELETE par trigger et révoque UPDATE/DELETE/TRUNCATE sur le rôle de service. Des contraintes d'unicité couvrent l'ordre des événements et `(source_id, measurement_id)` accepté.
2. Configurer côté API `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `MEASUREMENT_TRACE_API_TOKEN`, `MEASUREMENT_MAX_AGE_SECONDS` et `MEASUREMENT_MAX_DELIVERY_DELAY_SECONDS`. Les valeurs de fraîcheur et retard par défaut sont respectivement 300 et 60 secondes.
3. Configurer côté Next.js `MEASUREMENT_TRACE_BACKEND_URL` et `MEASUREMENT_TRACE_API_TOKEN`, ainsi que la configuration Supabase serveur déjà utilisée par `apps/web/lib/supabase/server`. Ne jamais exposer le jeton API ni la clé service-role dans une variable `NEXT_PUBLIC_*`.
4. Enregistrer un adaptateur modèle réel par `register_measurement_model_runner` pendant le démarrage de l'API, après revue de sa version, de son entrée exacte, de la configuration et de son mécanisme d'attestation. Aucun runner n'est fourni ou activé par défaut ; les routes d'exécution retournent donc un statut indisponible.
5. L'interface est accessible à `/dashboard/measurement-traces/{traceId}` pour un utilisateur authentifié. Les appels passent par le proxy serveur qui injecte l'identité utilisateur et garde le jeton de service côté serveur.

## Routes

- `POST /v2/measurements` reçoit une mesure.
- `POST /v2/measurement-traces/{trace_id}/execute` tente l'exécution liée à une trace acceptée.
- `GET /v2/measurement-traces/{trace_id}/operator?owner_id=...` retourne le reçu et la vérification de la chaîne.

Ces routes backend requièrent l'en-tête `X-Measurement-Trace-Token`. Le proxy Next.js ajoute aussi ce jeton et le backend le valide en comparant les valeurs côté serveur.

## Vérifications et limites connues

Exécuter les tests depuis `apps/api` :

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_measurement_traceability -v
```

Les tests couvrent les mesures valides, champs manquants ou invalides, retards, péremption, doublons, unités non reconnues, absence de mesure, UUID valides/invalides, accès cross-owner, erreur runner, version incorrecte, mismatch de hash, cohérence du reçu, liens d'exécution et altération de la chaîne. Les cas utilisent uniquement le stockage mémoire et un runner explicitement synthétiques. Il n'y a pas de test HTTP intégré ni de test de navigateur exécuté dans cet environnement : `httpx` et `node_modules` étaient absents. Les fichiers TS/TSX ajoutés passent le contrôle syntaxique du compilateur TypeScript global ; le contrôle de types complet reste bloqué par l'absence des dépendances du projet. La migration distante n'a pas été appliquée et aucune connexion à un équipement réel n'a été effectuée.

Le stockage Supabase relit les événements et recalcule le hash côté API ; le timestamp est conservé comme texte RFC3339 afin d'éviter une normalisation implicite par `timestamptz`. La stabilité du canonique après sérialisation/désérialisation de `payload jsonb` n'a pas été vérifiée contre PostgreSQL. Les doublons mesure/source deviennent des rejets journalisés et une collision de séquence entraîne une reprise bornée qui recalcule la chaîne ; ces comportements ne sont pas éprouvés sur une base réelle. Une validation en environnement isolé reste requise avant d'activer un runner réel.
