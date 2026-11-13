# Numérisation des graphiques NASA

Le script rasterise une page PDF avec `pdftoppm`, sélectionne les pixels proches d’une couleur de courbe et convertit les pixels en coordonnées physiques avec une calibration explicite.

La calibration n’est pas devinée. Il faut fournir les deux extrémités pixel/valeur de chaque axe :

```bash
python3 digitize_nasa_pressure.py report.pdf \
  --page 4 \
  --crop X0 Y0 X1 Y1 \
  --x-pixels PX0 PX1 --x-values 0 20 \
  --y-pixels PY0 PY1 --y-values 100 220 \
  --line-color 0,0,0 --tolerance 45 \
  --out results/pressure_curve.csv
```

Le fichier CSV contient le point numérisé, les coordonnées pixel et l’incertitude de demi-pixel propagée dans les unités des axes. Un fichier `.qc.png` permet de contrôler visuellement les pixels retenus.

Le script traite une courbe par appel. Si plusieurs courbes se superposent, il faut sélectionner chaque couleur ou segment séparément et conserver la provenance de chaque extraction. Les points numérisés à partir d’une figure ne doivent pas être présentés comme des mesures brutes ; l’incertitude de numérisation doit rester attachée aux données.
