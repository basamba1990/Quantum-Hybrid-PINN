# Rapport des tests — état au 17 décembre 2026

Les vérifications du routage PCCV et de l’interface Web passent. Des tests Python supplémentaires ont toutefois révélé trois échecs. D’autres suites n’ont pas été collectées à cause de dépendances manquantes. Le dépôt ne peut donc pas être déclaré sans défaut.

## Résultats passés

| Vérification | Résultat | Portée |
|---|---:|---|
| Tests Python PCCV relancés dans le clone de reprise | 3 passés | `/tmp/qhp-audit-venv/bin/python -m pytest -q pilot_case/PILOT-PCCV-TRANSIENT-001/test_pccv_artifacts.py` |
| Tests Python ciblés antérieurs | 31 passés | artefacts PCCV, contrats locaux, résidus et intégrité |
| Tests Python PCCV antérieurs | 11 passés | artefacts et parseurs PCCV, après le dernier ajustement frontend |
| Tests Vitest relancés dans le clone de reprise | 35 passés | six fichiers de test, dont preview PCCV et filtrage scalaire |
| Build Next.js | réussi | `pnpm --dir apps/web build` |
| Tests Python supplémentaires antérieurs | 56 passés, 3 échoués | contrats, thermophysique, validation et audits locaux |

Le test de collecte pytest a émis un avertissement concernant la classe `TestModelRunner`, qui possède un constructeur personnalisé. Cette classe n’est pas comptée comme une classe de test pytest.

## Trois échecs observés

1. `apps/api/tests/test_evidence_firewall.py::test_ci_has_blocking_backend_and_frontend_tests` attend le libellé `Run Vitest Unit Tests (blocking)` dans le workflow CI. Le workflow du checkout ne contient pas cette chaîne exacte. [3]
2. `tools/tests/test_lh2_thermo_contract.py::test_ph_round_trip_preserves_saturated_vapor_and_two_phase` échoue, car CoolProp ne définit pas la viscosité d’un état diphasique `Q=0.5` via l’appel `PropsSI("V", ...)` utilisé par le module. [4]
3. `tools/tests/test_lh2_validation_pipeline.py::test_sidecar_distinguishes_solver_and_derived_fields` échoue parce que `artifacts/lh2_validation_baseline/sidecar.json` est absent. [5]

Ces échecs concernent le CI, un contrat thermophysique LH₂ et un artefact LH₂. Ils ne sont pas provoqués par les modifications du preview PCCV. Ils restent à traiter avant une qualification plus large du dépôt.

## Suites non exécutées

Une tentative distincte de collecte n’a pas lancé les tests concernés. `test_cao_blocking.py` ne pouvait pas importer `scipy`. Trois tests CFD ne pouvaient pas importer le paquet Python `supabase`. Aucune connexion à Supabase n’a été tentée. Les suites PINN/quantum nécessitant PyTorch ou PennyLane n’ont pas été lancées, car ces paquets étaient absents. Les tests d’intégration CFD qui peuvent appeler ou configurer Supabase n’ont pas été exécutés.

Le solveur OpenFOAM n’était pas installé. Aucun `pimpleFoam`, `snappyHexMesh` ni `checkMesh` n’a été relancé dans cet environnement. Les tests de modèle ne valident donc pas le calcul CFD archivé.

## Bilan des changements PCCV

Les nouveaux tests Python de `pilot_case/PILOT-PCCV-TRANSIENT-001/test_pccv_artifacts.py` vérifient les champs déclarés, les hashes et la correspondance des huit frames. Les tests frontend vérifient le choix du preview PCCV, excluent le preview LH₂ synthétique et empêchent le vecteur `U` d’être proposé comme scalaire. Ils ont passé dans les groupes ciblés. [1] [2] [6]

Les dépendances temporaires de test ont été installées dans `/tmp/qhp-audit-venv`, hors du dépôt. Aucun fichier de dépendance suivi par Git n’a été modifié pour l’audit. Aucun secret ou service distant n’a été utilisé.

## Références

[1]: ../../apps/web/__tests__/cfd-demo-preview.test.ts "Tests Vitest du routage du preview dans le checkout local"
[2]: ../../pilot_case/PILOT-PCCV-TRANSIENT-001/test_pccv_artifacts.py "Tests d’intégrité des artefacts PCCV dans le checkout local"
[3]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/apps/api/tests/test_evidence_firewall.py "Test du workflow CI"
[4]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/tools/tests/test_lh2_thermo_contract.py "Contrat thermophysique LH₂"
[5]: https://github.com/basamba1990/Quantum-Hybrid-PINN/blob/58581265b070d17836596b16c66df49ea5e4ab56/tools/tests/test_lh2_validation_pipeline.py "Tests de l’artefact de validation LH₂"
[6]: ../../apps/web/__tests__/renderable-scalars.test.ts "Tests du filtrage des champs scalaires dans le checkout local"
