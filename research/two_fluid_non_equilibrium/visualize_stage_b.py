from pathlib import Path
import csv
import numpy as np
from PIL import Image, ImageDraw

p = Path(__file__).parent
r = p / 'results_b'
imgs = []
for f in sorted(r.glob('frame_*.csv')):
    rows = list(csv.DictReader(f.open()))
    a = np.array([float(x['alpha_l']) for x in rows])
    pl = np.array([float(x['p_l_Pa']) for x in rows])
    pv = np.array([float(x['p_v_Pa']) for x in rows])
    gm = np.array([float(x['Gamma_lv_kg_m3_s']) for x in rows])
    w, h = 900, 560
    im = Image.new('RGB', (w, h), 'white')
    d = ImageDraw.Draw(im)
    def line(vals, y0, y1, color, label):
        lo, hi = float(vals.min()), float(vals.max())
        xx = np.linspace(40, w-20, len(vals))
        yy = y1 - (vals-lo)/(hi-lo+1e-30)*(y1-y0)
        d.line(list(zip(xx, yy)), fill=color, width=2)
        d.text((45, y0+5), f'{label}: [{lo:.4g}, {hi:.4g}]', fill=color)
    line(a, 25, 145, (0,90,180), 'alpha_l')
    line(pl, 175, 285, (180,30,30), 'p_l')
    line(pv, 300, 410, (30,130,30), 'p_v')
    line(gm, 425, 535, (150,70,160), 'Gamma_lv')
    im.save(r/(f.stem+'.png'))
    imgs.append(im.resize((300,187)))
contact = Image.new('RGB', (300*len(imgs), 187), 'white')
for i, im in enumerate(imgs):
    contact.paste(im, (i*300, 0))
contact.save(r/'contact_sheet.png')
print('STATUS=PASS')
print(f'IMAGES={len(imgs)}')
