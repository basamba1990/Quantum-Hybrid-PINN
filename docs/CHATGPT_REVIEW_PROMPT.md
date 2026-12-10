# Prompt de revue indépendante — traçabilité mesure → modèle → opérateur

Agis comme auditeur logiciel indépendant senior, avec expérience FastAPI, Supabase/Postgres, Next.js/React et systèmes de traçabilité industrielle. Examine le dépôt Quantum-Hybrid-PINN et les fichiers de ce kit. Ne présume pas que les tests synthétiques prouvent une intégration réelle.

## Objectif

Vérifie si le code établit une chaîne de preuve cohérente entre une mesure reçue, l'entrée transmise à l'adaptateur modèle, l'entrée que cet adaptateur affirme avoir consommée, sa sortie et le reçu présenté à l'opérateur.

La classification `IMPLEMENTED_AND_TESTED` n'est autorisée que si un test end-to-end démontre la chaîne complète pour une mesure unique et le reçu opérateur correspondant. Sinon, classe la capacité globale `INCONCLUSIVE` et indique précisément les preuves manquantes.

## Contrôles demandés

1. Vérifie la conservation de la valeur/unité originales, du timestamp, des métadonnées source, des contrôles qualité et des transformations.
2. Vérifie les empreintes canoniques, l'enchaînement SHA-256, les contrôles de version et de run ID, la configuration exacte, la sortie et le reçu opérateur.
3. Cherche les chemins qui pourraient afficher un résultat comme vérifié malgré des événements manquants, incohérents ou altérés.
4. Examine les routes backend, le proxy Next.js, l'authentification et l'isolation par propriétaire.
5. Examine les contraintes PostgreSQL, les privilèges, RLS, l'append-only et les courses concurrentes de déduplication/séquence.
6. Vérifie les cas négatifs : invalides, champs absents, retard/péremption, doublon, unité incohérente, communication interrompue, échec modèle, mauvaise version, mauvais hash consommé, reçu incohérent.
7. Repère toute revendication de connexion industrielle, d'exécution réelle, de certification ou de validation physique non étayée.
8. Signale les tests absents qui empêchent la classification `IMPLEMENTED_AND_TESTED`, sans inventer qu'ils ont été exécutés.

## Contexte factuel connu à contrôler

- L'implémentation utilise un stockage mémoire et un runner synthétique uniquement dans les tests.
- Aucun runner de production n'est enregistré par défaut ; l'API doit rester indisponible sans stockage durable ou runner réel.
- La migration Supabase n'a pas été appliquée à une base distante.
- Aucun test HTTP/browser complet n'a été exécuté dans l'environnement de développement.
- Le test Python ciblé a réussi avec 21 cas : `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_measurement_traceability -v` depuis `apps/api`. Il couvre désormais les UUID valides/invalides et la non-divulgation cross-owner dans le service de test.
- La syntaxe Python a été vérifiée. Le compilateur TypeScript a confirmé la syntaxe TS/TSX, mais le contrôle de types complet est bloqué par l'absence de `node_modules`.
- Le timestamp d'événement est stocké comme texte RFC3339 pour préserver les octets canoniques. Les courses sont traitées par une contrainte unique et une reprise bornée, mais ne sont pas testées contre Postgres réel.

## Format de réponse

Rends une revue concise avec :

- verdict global parmi `IMPLEMENTED_AND_TESTED`, `PARTIALLY_IMPLEMENTED`, `INCONCLUSIVE`, `BLOCKED` ;
- constat vérifiable et exact sur le parcours mesure–run–opérateur ;
- défauts bloquants classés P0/P1/P2, avec chemin et ligne/fonction si possible ;
- preuves manquantes nécessaires avant activation de production ;
- tests additionnels concrets à exécuter ;
- mention explicite qu'une revue logicielle ne constitue pas une validation CFD/physique, une certification, ni une preuve de connectivité industrielle.

Ne modifie pas le dépôt et n'invente aucun résultat d'exécution. Si tu ne peux pas inspecter les fichiers, indique-le et formule seulement une liste de points à vérifier.
