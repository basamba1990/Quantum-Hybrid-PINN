# Validation LH2 publique — NASA K-Site

Le fichier `nasa_k_site_table1.csv` retranscrit les valeurs publiées dans la Table 1 du rapport NASA de 1991 : remplissages 29, 49 et 83 %, flux de paroi 0,35, 2,0 et 3,5 W/m², intervalles de pression et taux de montée de pression mesuré/homogène.

L’analyse conserve les incertitudes explicitement accessibles :

```text
pression : ±0,01 kPa
capteurs de température fluide : ±0,1 K
capteurs de température paroi : ±0,6 K
incertitude du taux dP/dt : non rapportée dans la table
```

Aucune incertitude synthétique n’est créée pour `dP/dt`. Une comparaison point par point du solveur CFD nécessite les séries temporelles brutes, qui ne sont pas fournies par la Table 1 seule.

Exécution :

```bash
python3 analyze_nasa_lh2.py
```

Sources :

- NASA 1991, *Self-Pressurization of a Flightweight, Liquid Hydrogen Tank*, Table 1.
- NASA 2016, *Self-Pressurization of a Flightweight Liquid Hydrogen Tank*, calibration des capteurs et comparaison K-Site à 49 %.

Le lien avec le solveur reste un benchmark de validation externe. Les valeurs ne sont pas utilisées pour calibrer automatiquement `sigma_evap`, `sigma_cond` ou une constante de turbulence.
