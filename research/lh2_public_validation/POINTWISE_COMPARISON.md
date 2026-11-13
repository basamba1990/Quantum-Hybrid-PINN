# Comparaison point par point NASA–solveur

La comparaison n’est pas exécutée avec les données actuellement accessibles. La notice NASA NTRS du rapport 1991 indique un seul téléchargement, le PDF du rapport, et aucune notice ou donnée associée. Le PDF contient des courbes et une Table 1 de taux moyens, mais pas un fichier machine-readable `t, P_exp(t)`.

Le comparateur est prêt et refuse toute exécution sans séries réelles :

```bash
python3 compare_nasa_timeseries.py \
  --experimental nasa_pressure_timeseries.csv \
  --simulation solver_pressure_timeseries.csv
```

Les deux fichiers doivent contenir exactement au minimum :

```text
time_s,pressure_Pa
```

Le script interpole uniquement la simulation sur les temps expérimentaux communs et calcule MAE, RMSE, biais et résidu maximal. L’incertitude de pression est enregistrée comme `10 Pa`, correspondant à ±0,01 kPa. Aucune incertitude de `dP/dt` n’est inventée.

État actuel : `BLOCKED_RAW_TIME_SERIES_UNAVAILABLE`.

La Table 1 reste utilisable pour une comparaison de taux quasi-stationnaires, mais elle ne doit pas être présentée comme une validation point par point.
