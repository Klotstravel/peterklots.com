#!/usr/bin/env python3
"""Собирает peterklots.com/travel (только просмотр) из файлов артефакта «Мои путешествия».

python3 src/travel/build.py ПАПКА
В ПАПКЕ лежат файлы артефакта: index.html, app.js, data.js, flags.webp, world.json и marks.json.
marks.json - отметки из базы артефакта: {"fr": {"status": "yes", "trips": [...], "vis": {...}}, ...}
Можно положить только те файлы, которые изменились.
"""
import hashlib, json, os, re, shutil, sys

SRC = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'travel')
STATE = os.path.join(HERE, 'state.json')
state = json.load(open(STATE)) if os.path.exists(STATE) else {}
path = lambda f: os.path.join(SRC, f)
has = lambda f: os.path.exists(path(f))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def put(name, text):
    open(os.path.join(OUT, name), 'w', encoding='utf-8').write(text)


for f in ('app.js', 'flags.webp', 'world.json'):
    if has(f):
        shutil.copy(path(f), os.path.join(OUT, f))

if has('data.js'):  # служебные примечания к рейсам на сайт не выносим
    t = open(path('data.js'), encoding='utf-8').read()
    m = re.search(r'const FLIGHTS=(\[.*?\n\]);', t, re.S)
    fl = json.loads(m[1])
    for x in fl:
        x[7] = ''
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    put('data.js', t[:m.start(1)] + '[\n' + ',\n'.join(map(j, fl)) + '\n]' + t[m.end(1):])

if has('marks.json'):
    marks = json.load(open(path('marks.json'), encoding='utf-8'))
    marks = {k: marks[k] for k in sorted(marks)}
    put('marks.js', '// Отметки из артефакта «Мои путешествия»\nwindow.MARKS='
        + json.dumps(marks, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';\n')

PHONE = open(os.path.join(HERE, 'view.css'), encoding='utf-8').read()
HEAD = '''<meta name="robots" content="index, follow">
<meta name="description" content="Путешествия Петра Клоца с 2008 года: 70 стран, карта всех перелётов, списки по годам и видео.">
<link rel="canonical" href="https://peterklots.com/travel/">
<link rel="icon" href="../img/favicon.png" type="image/png">
<meta property="og:type" content="website"><meta property="og:title" content="История моих путешествий">
<meta property="og:description" content="Карта перелётов и стран, где побывал Петр Клоц">
<meta property="og:image" content="https://peterklots.com/travel/og.jpg"><meta property="og:url" content="https://peterklots.com/travel/">
<meta name="twitter:card" content="summary_large_image">'''

if has('index.html'):
    s = open(path('index.html'), encoding='utf-8').read()

    def h(x, y):
        global s
        assert s.count(x) == 1, ('Не найден или повторяется кусок страницы', s.count(x), x[:90])
        s = s.replace(x, y)

    s = re.sub(r'<meta name="claude:search"[^>]*>', lambda m: HEAD, s, count=1)
    s = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>', '', s, count=1)
    assert 'googleapis' not in s and 'claude:search' not in s
    s = re.sub(r'<script src="https://[^"]*/d3\.min\.js"></script>', '<script src="lib/d3.min.js"></script>', s)
    s = re.sub(r'<script src="https://[^"]*/topojson-client\.min\.js"></script>', '<script src="lib/topojson-client.min.js"></script>', s)
    assert 'src="https://' not in s
    h('content="width=device-width,initial-scale=1"', 'content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"')
    h('<h1>Мои путешествия</h1>', '<a class="home" href="../">Петр Клоц</a><h1>Мои путешествия</h1>')
    h('<script src="data.js"></script>', '<script src="data.js"></script><script src="marks.js"></script>')
    h('<p class="sub">Нажмите на страну, чтобы отметить её, и ещё раз, чтобы снять отметку. Календарик справа открывает даты поездок.',
      '<p class="sub tap">Нажмите на страну, чтобы увидеть даты и рейсы.')
    h('data-f="all" aria-pressed="true"', 'data-f="all" aria-pressed="false"')
    h('data-f="yes" aria-pressed="false"', 'data-f="yes" aria-pressed="true"')
    i = s.index('<div class="sg" id="ds">')
    k = s.index('<p id="di">')
    s = s[:i] + '<div id="ds" hidden></div>' + s[k:]
    h('<form id="df">', '<form id="df" hidden>')
    h('<button id="fs"', '<button id="vb" hidden></button><button id="fs"')
    h('</body>', '<!--video--><!--/video-->\n</body>')
    k = s.index('</style></head>')
    s = s[:k] + PHONE + s[k:]
    put('index.html', s)

# адреса файлов с меткой содержимого, чтобы браузеры не держали старую версию
p = os.path.join(OUT, 'index.html')
s = open(p, encoding='utf-8').read()
for f in ('app.js', 'data.js', 'marks.js'):
    s = re.sub(r'src="' + re.escape(f) + r'[^"]*"', f'src="{f}?v={sha(os.path.join(OUT, f))[:8]}"', s)
# ролики: travel/video/ГОД.mp4 и ГОД.jpg (all - все годы); кнопка есть только у тех лет, для которых ролик лежит в папке
VID = os.path.join(OUT, 'video')
vids = {f[:-4]: [sha(os.path.join(VID, f))[:8], sha(os.path.join(VID, f[:-4] + '.jpg'))[:8]] for f in sorted(os.listdir(VID)) if f.endswith('.mp4')}
block = open(os.path.join(HERE, 'video.html'), encoding='utf-8').read().replace('/*VIDEOS*/{}', json.dumps(vids, separators=(',', ':')))
s, n = re.subn(r'<!--video-->.*?<!--/video-->', lambda m: '<!--video-->' + block + '<!--/video-->', s, flags=re.S)
assert n == 1, n
# число стран сразу в разметке, чтобы при загрузке не мелькало другое
stays = json.loads(re.search(r'const STAYS=(\{.*\});', open(os.path.join(OUT, 'data.js'), encoding='utf-8').read())[1])
marks = json.loads(re.search(r'window\.MARKS=(.*);', open(os.path.join(OUT, 'marks.js'), encoding='utf-8').read())[1])
total = len({c for c in set(stays) | set(marks) if marks.get(c, {}).get('status', 'yes') == 'yes'})
s, n = re.subn(r'(id="(?:s3|tot)">)\d+', lambda m: m[1] + str(total), s)
assert n == 2, n
open(p, 'w', encoding='utf-8').write(s)

for f in ('index.html', 'app.js', 'data.js', 'flags.webp', 'world.json', 'marks.json'):
    if has(f):
        state[f] = sha(path(f))
json.dump(state, open(STATE, 'w'), indent=1, sort_keys=True)
print('Готово:', ', '.join(f for f in state if has(f)))
