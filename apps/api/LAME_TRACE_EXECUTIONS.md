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


## Sauvegarde locale et restauration vérifiée (B4)

Le module standard-library `execution_backup.py` réalise une photographie cohérente d’une base ouverte en WAL avec `sqlite3.Connection.backup()`; il ne copie jamais directement le fichier SQLite actif. Chaque sauvegarde est nommée avec un horodatage UTC, et accompagnée d’un manifeste JSON versionné (`manifest_version`, version SQLite `user_version`, date UTC, nom de fichier, SHA-256, résultat de `PRAGMA integrity_check`). La sauvegarde et le manifeste sont publiés atomiquement, et une sauvegarde n’est considérée valide qu’avec son manifeste. Sur POSIX, le répertoire de sauvegarde est en mode `0700` et les fichiers de sauvegarde/manifeste en `0600`.

Commandes depuis la racine du dépôt (utiliser le chemin réel de la base configurée) :

```sh
export QHP_EXECUTION_DB_PATH=/var/lib/qhp/qhp-executions.sqlite3
export QHP_BACKUP_DIR=/var/backups/qhp-executions
python apps/api/execution_backup.py backup "$QHP_EXECUTION_DB_PATH" "$QHP_BACKUP_DIR"
python apps/api/execution_backup.py verify "$QHP_BACKUP_DIR/qhp-executions-<horodatage-UTC>.sqlite3"
```

La commande `verify` contrôle manifeste, empreinte SHA-256, version de schéma, table du registre et intégrité SQLite, sans modifier la base source. Restauration locale :

```sh
# Arrêter l’API et tout processus qui ouvre ce fichier avant la restauration.
python apps/api/execution_backup.py restore \
  "$QHP_BACKUP_DIR/qhp-executions-<horodatage-UTC>.sqlite3" \
  "$QHP_EXECUTION_DB_PATH" --confirm-local-target
```

La restauration valide la sauvegarde avant tout remplacement, prépare puis vérifie une copie dans le répertoire cible, et utilise un remplacement atomique. L’ancienne base cible est conservée à côté sous un nom `*.pre-restore-<UTC>.sqlite3` afin de permettre un rollback manuel contrôlé; si le remplacement échoue, le code restaure l’ancien nom. La restauration refuse une cible ayant des fichiers SQLite `-wal`/`-shm` (service actif ou arrêt non propre). N’effacez pas de sidecars à chaud : arrêtez le service, sauvegardez l’état existant, diagnostiquez et suivez la procédure opératoire locale avant de réessayer.

**Périmètre strictement local** : cet utilitaire est pour des bases locales/de développement ou une restauration locale explicitement approuvée. Il n’effectue aucune restauration en production, réplication, accès cloud, ni opération Supabase. Ne pointez pas la cible vers une base de production; `--confirm-local-target` est une confirmation explicite, pas un mécanisme d’autorisation de production. Les tests d’intégration ne créent ni ne lisent aucune donnée hors `TemporaryDirectory` et utilisent uniquement des mesures, exécutions et reçus synthétiques.

### Rétention

Le composant ne supprime jamais de sauvegarde, d’ancien manifeste ni de fichier `pre-restore`. La durée et le volume de rétention sont configurables par l’exploitant (choix du répertoire/volume, cadence et durée de conservation dans la politique opérationnelle applicable); la purge, si l’organisation en autorise une, reste une opération distincte, explicite et contrôlée de l’exploitant, jamais déclenchée par ce code. Vérifier périodiquement les sauvegardes avec `verify` et conserver les sauvegardes/manifeste dans un stockage local protégé et suffisamment dimensionné.

## Sécurité du flux LAME et rotation de clé

Les routes métier `POST /v1/trace/execute` et les trois routes de consultation exigent une authentification service-à-service par `QHP_API_KEY`, envoyée dans `X-API-Key` ou `Authorization: Bearer`. Les comparaisons de la clé et des empreintes d’idempotence utilisent `hmac.compare_digest`; aucune clé n’est incluse dans les reçus ou erreurs applicatives. `GET /health` reste public et ne renvoie que l’état et la version du contrat. Le corps du POST est limité à 256 KiB, la profondeur/complexité JSON et les chaînes sont bornées, et les identifiants de consultation sont limités à 128 caractères. Les erreurs de validation sont génériques et ne reflètent pas le contenu fourni. Le registre et les sidecars SQLite sont en permissions POSIX `0600`; protégez également le volume parent selon la politique du système et n’activez pas les journaux de débogage HTTP qui enregistreraient les en-têtes.

Rotation recommandée de `QHP_API_KEY` (une seule clé active est supportée, sans période de double-clé) :

1. Générer une nouvelle valeur aléatoire forte hors du dépôt, par exemple avec `python -c 'import secrets; print(secrets.token_urlsafe(48))'`; la transmettre au service de secrets, jamais dans un ticket, une commande journalisée ou un log.
2. Planifier une courte fenêtre de rotation avec l’appelant IMT/service, car les anciens identifiants cessent de fonctionner dès le basculement; mettre à jour le secret du client et `QHP_API_KEY` du service de façon coordonnée.
3. Redémarrer le processus API pour charger l’environnement, effectuer une requête de santé puis un appel authentifié de test, et confirmer qu’une requête sans clé/avec l’ancienne clé reçoit `401` sans contenu secret.
4. Révoquer/supprimer l’ancienne valeur du gestionnaire de secrets et vérifier que ni journaux ni artefacts de déploiement ne la conservent. En cas d’incident, répéter immédiatement la procédure avec une nouvelle valeur; ne jamais réutiliser une clé exposée.

La fonctionnalité ne change pas l’enveloppe `lame-trace-envelope.v1`, les routes de l’API générale QHP ni les contrats de B3.
