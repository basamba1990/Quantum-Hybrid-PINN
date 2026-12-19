# Exécutions LAME Trace QHP : persistance et reprise

L’API autonome `lame_trace_http.py` conserve désormais le registre des requêtes et des résultats dans SQLite. Aucun changement n’est apporté à l’enveloppe `lame-trace-envelope.v1`, au calcul PVT existant ou aux routes B1/B2 (`GET /health` et `POST /v1/trace/execute`). SQLite utilise le module standard Python, une migration locale versionnée (`migrations/001_execution_registry.sql`), WAL et `synchronous=FULL`.

## Configuration

- `QHP_EXECUTION_DB_PATH` choisit le fichier SQLite. Sans cette variable, le chemin est `apps/api/data/qhp-executions.sqlite3` (relatif au fichier API, pas au répertoire de lancement). Le répertoire parent est créé automatiquement.
- En Docker/production, monter un volume persistant à l’emplacement configuré. Sans volume, le fichier du conteneur disparaît avec le conteneur et la persistance après remplacement n’est pas assurée.
- Une base dont `PRAGMA user_version` est plus récent que cette version du service n’est pas rétrogradée; le démarrage échoue explicitement.

Toutes les routes d’exécution et de consultation exigent la même clé `QHP_API_KEY` (`X-API-Key` ou `Authorization: Bearer …`).

## Consultation d’état

- `GET /v1/trace/executions/{execution_id}` retourne le reçu d’état par identifiant d’exécution.
- `GET /v1/trace/executions/by-request?request_id=…` retrouve une demande à partir de la clé `X-Idempotency-Key` (ou du `trace_id` quand aucune clé distincte n’a été envoyée). C’est la voie de résolution si la réponse du POST contenant `execution_id` a été perdue.
- `GET /v1/trace/traces/{trace_id}/execution` permet une recherche par trace. Si plusieurs clés de requête ont été envoyées pour le même trace, cette route retourne l’enregistrement le plus récent; la clé de demande reste préférable pour une résolution non ambiguë.

L’état contient `execution_id`, `request_id`, `trace_id`, `status`, les identifiants/version du modèle, les paramètres présents dans l’entrée exacte consommée, l’empreinte d’entrée, le résultat et son empreinte lorsqu’ils sont disponibles, ainsi que `created_at`, `updated_at` et `completed_at`. Les horodatages sont UTC ISO-8601.

Les états possibles sont `RUNNING`, `COMPLETED`, `FAILED` et `INTERRUPTED`. À l’ouverture du registre, toute ligne restée `RUNNING` est marquée `INTERRUPTED`; le résultat absent n’est pas inventé et le calcul n’est pas relancé automatiquement. Une répétition de POST avec la même clé et la même charge utile restitue le reçu d’une exécution `COMPLETED`, mais retourne un conflit explicite pour un état en cours, interrompu ou échoué. Une clé déjà associée à un autre contenu produit `409 IDEMPOTENCY_CONFLICT`. Les empreintes de l’enregistrement, des entrées consommées, du résultat et de l’enveloppe relue sont revérifiées à la consultation; une divergence donne `500 EXECUTION_RECORD_CORRUPT`.

## Limites opérationnelles et scientifiques

Cette première tranche est conçue pour un seul processus API et un volume modéré. L’unicité en base protège contre une double réservation concurrente dans un processus, mais le registre SQLite local n’est pas un stockage partagé multi-région ni une file de travaux. Ne lancez pas plusieurs processus d’API sur le même fichier : chacun interprète les lignes `RUNNING` à son démarrage comme laissées par un processus interrompu. Il n’y a pas encore de politique de rétention/purge, d’authentification distincte pour la consultation, ni d’attestation cryptographique du runner.

`INTERRUPTED` signifie que le service ne peut pas confirmer l’achèvement durable; il ne prouve ni que le calcul n’a pas tourné, ni qu’un résultat n’a pas été perdu juste avant son commit. IMT doit traiter cet état comme ambigu et décider explicitement de sa politique de reprise, par exemple une nouvelle clé de requête après résolution. La densité reste le résultat logiciel synthétique du calcul PVT préexistant; cette fonctionnalité n’ajoute aucun modèle scientifique, donnée expérimentale ou validation physique.
