from pathlib import Path
import csv
import math

base = Path(__file__).parent / 'results'
for name, error_key in [('poiseuille_metadata.txt','MAX_ABSOLUTE_ERROR='), ('conduction_1d_metadata.txt','MAX_ABSOLUTE_ERROR=')]:
    text = (base/name).read_text()
    assert 'STATUS=PASS' in text
    err = float(next(x.split('=',1)[1] for x in text.splitlines() if x.startswith(error_key)))
    assert math.isfinite(err) and err < 1.0
for name, expected in [('poiseuille.csv',4), ('conduction_1d.csv',4)]:
    with (base/name).open() as f:
        rows=list(csv.reader(f))
    assert len(rows)==102
    for row in rows[1:]:
        assert len(row)==expected
        assert all(math.isfinite(float(v)) for v in row)
print('STATUS=PASS')
print('POISEUILLE=PASS')
print('CONDUCTION_1D=PASS')
