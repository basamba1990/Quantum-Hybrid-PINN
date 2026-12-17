# Dossier de préparation scientifique et technique QHP

État de l’audit au 17 décembre 2026. Le cas PCCV transitoire archivé est retenu pour une démonstration technique, sans prétention de validation expérimentale ou par le LAME. Aucun déploiement ni accès Supabase n’a été effectué. Le correctif et ce dossier ont été commités et poussés sur `feat/lame-pccv-transient-demo-20261217`.

1. [Rapport d’architecture](01-architecture.md)
2. [Fiche scientifique du cas PCCV](02-cas-scientifique-pccv.md)
3. [Documentation d’exécution reproductible](03-execution-reproductible.md)
4. [Rapport des tests](04-rapport-tests.md)
5. [Rapport des métriques](05-metriques.md)
6. [Analyse des limites](06-limites.md)
7. [Contrat de données proposé pour IMT](07-contrat-donnees-imt.md)
8. [Guide de démonstration au LAME](08-guide-demonstration-lame.md)

**État de validation expérimentale : INCONCLUSIVE.** Le run PCCV est archivé et n’a pas été relancé dans l’environnement de reprise. Les six fichiers de test Vitest (35 tests) et le build Next.js passent. Trois tests Python PCCV ciblés passent. Un précédent lot plus large de tests Python a révélé trois échecs distincts; plusieurs suites restent indisponibles faute de dépendances. Voir le rapport des tests.
