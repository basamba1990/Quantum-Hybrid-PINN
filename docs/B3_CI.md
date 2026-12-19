# CI B3 — Quantum-Hybrid-PINN

Le workflow `QHP CI` couvre explicitement les pushes sur `feat/b3-execution-recovery` et `feat/b4-storage-security`, ainsi que les PR destinées à `main`/`master`. Il installe les dépendances de `apps/api/requirements.txt`, puis exécute séparément les tests Python racine, les tests API (`python -m pytest apps/api/tests -v`), les tests/outils de recherche et les validations de scripts. La partie web installe le lockfile pnpm et exécute les tests, le contrôle TypeScript et le build. Le build Docker Gmsh/Netgen est conservé.

Le lint frontend n’est pas activé : le dépôt ne contient aucune configuration ESLint ni dépendance ESLint explicite, et `pnpm --dir apps/web run lint` lance une invite Next.js interactive au lieu d’un contrôle déterministe. Il sera rétabli après une décision et l’ajout d’une configuration ESLint versionnée; la CI ne choisit pas de règles arbitraires.

Le contrat partagé définit les enveloppes de traçabilité IMT→QHP, les fonctions de canonicalisation/digest et de validation, les vecteurs v1 et leurs règles d’intégrité. Il n’est pas requis pour les tests indépendants d’API, de modèle ou de frontend. QHP l’installe via la distribution Python IMT depuis le commit immuable `d0ac6c9699cc33df0c76e745df201cf737c0106c`; aucun chemin local vers un second dépôt n’est utilisé. Les tests contractuels QHP exécutent le même jeu de vecteurs sur les implémentations IMT et QHP, vérifient les constantes de version et confrontent la validation d’une fixture explicitement synthétique.

La fixture de contrat n’est pas un essai LAME, un résultat de modèle ni une donnée expérimentale. Les références d’instrumentation, de calibration et d’incertitude sont explicitement indisponibles. La CI n’affaiblit pas les contrôles de sécurité.

Les dépendances applicatives existantes restent déclarées sous forme de plages dans `apps/api/requirements.txt`; seul le paquet IMT inter-dépôts est verrouillé sur un commit Git immuable. Une future exigence de reproductibilité binaire complète de toute la pile Python nécessiterait un lockfile dédié, hors du périmètre de cette correction CI.
