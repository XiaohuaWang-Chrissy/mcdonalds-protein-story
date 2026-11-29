"""Extract story paragraphs (verbatim), embedded figures and stock data for the site.
Run from site/:  python3 scripts/extract.py
Needs poppler (pdftotext, pdfimages) and openpyxl.
"""
import glob, html, json, os, re, shutil, subprocess, tempfile
import openpyxl

ROOT = '..'
PDF = f'{ROOT}/company strategy edited 2.pdf'
SKIP_LINES = {'Interactive Website'}  # link at the top of the doc, not article text

# ---- paragraphs: rebuild from line geometry. A line ends a paragraph if there is a
# vertical gap after it, or if the next line's first word would have fit on it. ----
bbox = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True, check=True).stdout
lines = []  # (page, yMin, yMax, words)
for pi, page in enumerate(re.findall(r'<page.*?</page>', bbox, re.S)):
    for la, lb in re.findall(r'<line (.*?)>(.*?)</line>', page, re.S):
        words = [(float(a), float(b), html.unescape(w)) for a, b, w in re.findall(
            r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)" yMax="[\d.]+">([^<]*)</word>', lb)]
        y0, y1 = (float(v) for v in re.search(r'yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)"', la).groups())
        if words and ' '.join(w[2] for w in words) not in SKIP_LINES:
            lines.append((pi, y0, y1, words))
right = max(l[3][-1][1] for l in lines)
paras, cur = [], []
for k, (pi, y0, y1, words) in enumerate(lines):
    cur.append(' '.join(w[2] for w in words))
    nxt = lines[k + 1] if k + 1 < len(lines) else None
    end = (nxt is None
           or (nxt[0] == pi and nxt[1] - y1 > (y1 - y0) * 0.8)
           or words[-1][1] + 4 + (nxt[3][0][1] - nxt[3][0][0]) < right - 2)
    if end:
        paras.append(' '.join(cur))
        cur = []

# Curly quotes throughout: apostrophes inside words -> ’, straight double quotes -> “ ”.
def curly(t):
    t = re.sub(r"(?<=\w)'(?=\w)", '’', t)
    t = re.sub(r'(^|[\s(\[])"', r'\1“', t)
    t = t.replace('"', '”')
    if "'" in t:
        print('WARNING: straight single quote left:', re.findall(r".{0,10}'.{0,10}", t))
    return t
paras = [curly(p) for p in paras]
json.dump(paras, open('src/lib/data/story.json', 'w'), ensure_ascii=False, indent=1)

# ---- figures embedded in the PDF (in order of appearance) ----
names = ['chicken-vs-beef', 'next-costs', 'revenue-profit', 'mcdonalds-vs-sp500']
for f in glob.glob('static/figures/*.png'):
    os.remove(f)
os.makedirs('static/figures', exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['pdfimages', '-png', PDF, f'{tmp}/img'], check=True)
    for src, name in zip(sorted(glob.glob(f'{tmp}/img-*.png')), names):
        shutil.copy(src, f'static/figures/{name}.png')

# ---- stock data: 2026 daily closes (from the Dec. 31, 2025 base), dates both series share ----
ws = openpyxl.load_workbook(f'{ROOT}/MCD and SP500.xlsx', data_only=True)['Sheet1']
d = lambda x: x.strftime('%Y-%m-%d')
rows = list(ws.iter_rows(values_only=True))[1:]
mcd = {d(r[0]): r[1] for r in rows if r[0] and r[1] is not None}
spx = {d(r[2]): r[3] for r in rows if r[2] and r[3] is not None}
days = sorted(k for k in set(mcd) & set(spx) if k >= '2025-12-31')
daily = [[k, mcd[k], spx[k]] for k in days]
json.dump({'daily': daily}, open('src/lib/data/stocks.json', 'w'), separators=(',', ':'))
print(len(paras), 'paragraphs;', len(names), 'figures;', len(daily), 'daily rows', days[0], '→', days[-1])
