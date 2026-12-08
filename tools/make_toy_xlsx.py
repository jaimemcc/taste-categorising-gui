"""Generate toy_foods.xlsx (100 training, 150 test foods) using only the stdlib."""
import os
import random
import sys
import zipfile
from xml.sax.saxutils import escape

random.seed(1)
CATS = ['sweet', 'savoury', 'sour', 'bitter', 'other']
WORDS = {
    'sweet': ['honey', 'caramel', 'chocolate', 'maple', 'candy', 'fudge', 'syrup', 'jam', 'date', 'meringue'],
    'savoury': ['bacon', 'cheddar', 'roast beef', 'soy sauce', 'mushroom', 'sausage', 'gravy', 'olive', 'ham', 'parmesan'],
    'sour': ['lemon', 'vinegar', 'sauerkraut', 'tamarind', 'sour cherry', 'yogurt', 'pickle', 'lime', 'rhubarb', 'kefir'],
    'bitter': ['coffee', 'dark chocolate', 'kale', 'grapefruit', 'endive', 'tonic water', 'rocket', 'bitter melon', 'radicchio', 'hops'],
    'other': ['water', 'plain rice', 'bread', 'oats', 'tofu', 'potato', 'milk', 'egg white', 'pasta', 'cucumber'],
}
FORMS = ['{}', 'fresh {}', 'baked {}', '{} sauce', '{} snack', 'organic {}', '{} mix', 'dried {}', 'smoked {}', 'spiced {}']

pool = [(f.format(w), c) for c in CATS for w in WORDS[c] for f in FORMS]
random.shuffle(pool)
seen, uniq = set(), []
for food, cat in pool:
    if food not in seen:
        seen.add(food); uniq.append((food, cat))
N_TRAIN = int(sys.argv[1]) if len(sys.argv) > 1 else 100
N_TEST = int(sys.argv[2]) if len(sys.argv) > 2 else 150
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'stimuli', 'toy_foods.xlsx')
train = uniq[:N_TRAIN]
test = [f for f, _ in uniq[N_TRAIN:N_TRAIN + N_TEST]]


def sheet(rows):
    out = []
    for r, row in enumerate(rows, 1):
        cells = ''.join(f'<c r="{"AB"[i]}{r}" t="inlineStr"><is><t>{escape(v)}</t></is></c>' for i, v in enumerate(row))
        out.append(f'<row r="{r}">{cells}</row>')
    return ('<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(out)}</sheetData></worksheet>')


files = {
    '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
    '_rels/.rels': '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
    'xl/workbook.xml': '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="training" sheetId="1" r:id="rId1"/><sheet name="test" sheetId="2" r:id="rId2"/></sheets></workbook>',
    'xl/_rels/workbook.xml.rels': '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/></Relationships>',
    'xl/worksheets/sheet1.xml': sheet([('food', 'category')] + train),
    'xl/worksheets/sheet2.xml': sheet([('food',)] + [(f,) for f in test]),
}
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        z.writestr(name, data)
print(len(train), len(test))
