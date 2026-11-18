# Kit d'audit et résultats Stage D/E

Ce paquet regroupe les sources et sorties nécessaires à reproduire l'audit des paliers D/E, l'examen des deux frames exactes du ZIP fourni et la synthèse de la revue des 19 sous-dossiers `research`. Il ne contient pas de credentials. Les rapports distinguent les observations directes, les contrôles exécutés et les limites du modèle.

## Organisation

- `AUDIT_FR.md`, `AUDIT_EN.md` : rapports d'audit bilingues.
- `ANNEXE_FR.md` : légendes et insertion des cinq images individuelles (deux frames ZIP d'origine, une D et deux E courantes).
- `AUDIT_FR.pdf`, `AUDIT_EN.pdf`, `ANNEXE_FR.pdf`, `RESEARCH_AUDIT_FR.pdf`, `RESEARCH_AUDIT_EN.pdf` : versions PDF.
- `RESEARCH_AUDIT_FR.md`, `RESEARCH_AUDIT_EN.md` : revue détaillée des 19 sous-dossiers, avec constats et limites par projet.
- `RESUME_PUBLIC_FR.md` : résumé public prudent.
- `data_quality_audit.json` : contrôles recalculés sur les CSV.
- `research_inventory.json` : inventaire de fichiers des 19 sous-dossiers (comptages seulement, pas une preuve de validité).
- `validation_log.txt` : commandes réellement exécutées, versions Python/CoolProp et résultats des tests D/E.
- `INDEX_VISUALISATIONS.md` : 5 images individuelles et 31 planches-contact, classées par source.
- `input_archive_data/` : uniquement les CSV et le sidecar de l'archive initiale, son inventaire/empreintes et son audit ; les scripts ZIP n'ont pas été exécutés.
- `visualizations/uploaded_zip_stage_e/` : deux frames exactes du ZIP et neuf planches-contact, sans champs reconstruits.
- `visualizations/stage_d/` : image de la frame D courante, huit planches par champ et manifeste.
- `visualizations/stage_e/` : images des deux frames E courantes enrichies, quatorze planches par champ et manifeste.
- `source/` : scripts du solveur, fermetures thermiques/cinématiques, validateurs, tests, docs et outils de rendu/audit.
- `results_stage_d/`, `results_stage_e/` : CSV et sidecars courants utilisés pour les figures.
- `requirements-audit.txt` : dépendances Python requises pour les scripts et tests.

## Ordre et temps

L'ordre et les temps viennent des tableaux `frames` des sidecars : ZIP d'origine, frames 0000/0001 à `0` et `1e-10 s`; D courant, frame 0000 à `0 s`; E courant, frames 0000/0001 à `0` et `1e-10 s`. Les séries d'origine et régénérées restent séparées. Le CSV n'enregistre que `i,j`, sans coordonnées physiques ; les axes des figures sont reconstruits avec le `dx` du sidecar. Les unités sont indiquées sur les figures et manifestes.

## Reproduction

Depuis la racine du dépôt, avec CoolProp, NumPy, Matplotlib et Pillow installés :

```bash
python -m pip install -r deliverables/stage_d_e_audit_kit/requirements-audit.txt
python research/two_fluid_non_equilibrium/two_fluid_stage_d.py
python research/two_fluid_non_equilibrium/validate_stage_d.py
python research/two_fluid_non_equilibrium/two_fluid_stage_e.py
python research/two_fluid_non_equilibrium/validate_stage_e.py
python -m unittest discover -s research/two_fluid_non_equilibrium -p 'test_*.py' -v
python research/two_fluid_non_equilibrium/audit_two_fluid_frames.py \
  --root research/two_fluid_non_equilibrium \
  --out deliverables/stage_d_e_audit_kit/data_quality_audit.json
python research/two_fluid_non_equilibrium/visualize_and_audit_frames.py \
  --results research/two_fluid_non_equilibrium/results_d \
  --out deliverables/stage_d_e_audit_kit/visualizations/stage_d
python research/two_fluid_non_equilibrium/visualize_and_audit_frames.py \
  --results research/two_fluid_non_equilibrium/results_e \
  --out deliverables/stage_d_e_audit_kit/visualizations/stage_e
python research/two_fluid_non_equilibrium/visualize_and_audit_frames.py \
  --results deliverables/stage_d_e_audit_kit/input_archive_data/results_e \
  --out deliverables/stage_d_e_audit_kit/visualizations/uploaded_zip_stage_e
python research/two_fluid_non_equilibrium/audit_uploaded_archive_data.py \
  --results deliverables/stage_d_e_audit_kit/input_archive_data/results_e \
  --inventory deliverables/stage_d_e_audit_kit/input_archive_data/archive_input_inventory.json \
  --out deliverables/stage_d_e_audit_kit/input_archive_data/uploaded_archive_audit.json
```

Attention : les solveurs régénèrent/écrasent leurs dossiers de résultats D/E. Les scripts et le validateur présents dans le ZIP initial n'ont pas été exécutés. L'audit des CSV du ZIP lit uniquement des données CSV/JSON.

## Résultats et limites

Dix tests logiciels thermiques et cinématiques passent dans l'environnement contenant CoolProp. Le cas E utilise une petite grille et un seul pas. Le bilan thermique est appliqué aux deux équations d'énergie ; `Gamma_lv` n'est pas appliqué aux masses des phases ni aux équations de quantité de mouvement/volume. L'advection de `alpha_l` reste distincte de la fermeture cinématique testée isolément. Ce paquet ne prétend donc pas fournir une simulation de changement de phase validée physiquement.

Les auditeurs et visualiseurs lisent des CSV/JSON ; les solveurs D/E, eux, régénèrent leurs sorties. Les rapports et le kit n'incluent ni données privées ni tokens.
