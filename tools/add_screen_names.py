"""One-off: add a first-guess `screen_name` column to data/stimuli/foods.xlsx (sheet 1 col E, sheet 2 col B).
Edits the sheet XML in place so formatting is kept. Refuses to run if the column already exists,
so hand-refined names are never overwritten. Usage: python tools/add_screen_names.py [path.xlsx]
"""
import os
import re
import shutil
import sys
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'stimuli', 'foods.xlsx')

# For two-word ids such as JUICE_APPLE the natural phrase is "apple juice".
HEADS = {'juice', 'jam', 'cheese', 'sauce', 'cake', 'yoghurt', 'beer', 'wine', 'coffee', 'milk', 'soup', 'bread', 'pizza',
         'cream', 'oil', 'butter', 'chocolate', 'candy', 'fish', 'pastry', 'wrap', 'cider', 'salad', 'potatoes', 'sausage'}
DROP_LAST = {'b', 'other', 'fl'}


def guess(food_id):
    s = re.sub(r'^V_', '', food_id)
    s = re.sub(r'^TR\.FOOD_', '', s)
    s = re.sub(r'_T\d+$', '', s)
    toks = s.lower().split('_')
    if toks and toks[0] == 's' and len(toks) > 1:
        toks = toks[1:]
    while len(toks) > 1 and toks[-1] in DROP_LAST:
        toks = toks[:-1]
    if len(toks) == 2 and toks[0] in HEADS:
        toks = toks[::-1]
    name = ' '.join(toks)
    return name[:1].upper() + name[1:]


def cell(ref, text):
    return f'<c r="{ref}" t="inlineStr"><is><t>{escape(text)}</t></is></c>'


def add_column(xml, col, header, value_of):
    def fix_row(m):
        row = m.group(0)
        n = int(re.search(r'<row r="(\d+)"', row).group(1))
        text = header if n == 1 else value_of(row, n)
        row = re.sub(r'spans="(\d+):(\d+)"', lambda s: f'spans="{s.group(1)}:{max(int(s.group(2)), ord(col) - 64)}"', row, count=1)
        return row.replace('</row>', cell(f'{col}{n}', text) + '</row>')
    xml = re.sub(r'<row .*?</row>', fix_row, xml, flags=re.S)
    return re.sub(r'<dimension ref="A1:[A-Z]+(\d+)"/>', rf'<dimension ref="A1:{col}\1"/>', xml)


def main():
    with zipfile.ZipFile(PATH) as z:
        files = {n: z.read(n) for n in z.namelist()}
    root = ET.fromstring(files['xl/sharedStrings.xml'])
    ss = [''.join(t.text or '' for t in si.iter(NS + 't')) for si in root.findall(NS + 'si')]
    if any(s.strip().lower() == 'screen_name' for s in ss):
        sys.exit('screen_name column already exists; not changing anything.')

    def food_of(col):
        def f(row, n):
            m = re.search(rf'<c r="{col}{n}"[^>]*t="s"[^>]*><v>(\d+)</v>', row)
            return guess(ss[int(m.group(1))]) if m else ''
        return f

    for name, col, src in (('xl/worksheets/sheet1.xml', 'E', 'D'), ('xl/worksheets/sheet2.xml', 'B', 'A')):
        files[name] = add_column(files[name].decode('utf-8'), col, 'screen_name', food_of(src)).encode('utf-8')

    shutil.copy(PATH, PATH + '.bak')
    with zipfile.ZipFile(PATH, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            z.writestr(n, d)
    os.remove(PATH + '.bak')
    print('added screen_name column to', PATH)


if __name__ == '__main__':
    main()
