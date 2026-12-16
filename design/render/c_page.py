# 상태 화면 C 아티팩트 페이지: python3 c_page.py → c-page/index.html + img/
import json, os, hashlib, html as H
from PIL import Image
D = '/mnt/project-files/pencil-diary/screens/full/'
O = '/mnt/project-files/pencil-diary/c-page/'
ROUNDS = json.load(open(O + 'rounds.json'))
os.makedirs(O + 'img', exist_ok=True)


def jpg(src):
    p = D + src
    key = hashlib.md5((src + str(os.path.getmtime(p))).encode()).hexdigest()[:10] + '.jpg'
    if not os.path.exists(O + 'img/' + key):
        Image.open(p).convert('RGB').save(O + 'img/' + key, quality=86, optimize=True)
    return 'img/' + key


used = set()
secs = []
for r in ROUNDS:
    items = []
    for s in r['screens']:
        n = s['name']
        a = jpg(f'{n}_가로.png'); b = jpg(f'{n}_세로.png'); used |= {a, b}
        notes = ''.join(f'<li>{H.escape(x)}</li>' for x in s['notes'])
        items.append(f'<article><h3>{H.escape(s["page"])} · <span>{H.escape(s["state"])}</span></h3><ul>{notes}</ul>'
                     f'<div class="pair"><figure><figcaption>가로 1194×834</figcaption><img src="{a}" alt="{H.escape(n)} 가로" loading="lazy"></figure>'
                     f'<figure><figcaption>세로 834×1194</figcaption><img src="{b}" alt="{H.escape(n)} 세로" loading="lazy"></figure></div>'
                     f'<p class="file">screens/full/{H.escape(n)}_가로.png · _세로.png</p></article>')
    secs.append(f'<section id="r{r["no"]}"><h2>{r["no"]}회차 · {H.escape(r["when"])}</h2><p class="sum">{H.escape(r["sum"])}</p>{"".join(items)}</section>')
for f in os.listdir(O + 'img'):
    if 'img/' + f not in used:
        os.remove(O + 'img/' + f)
links = ''.join(f'<a href="#r{r["no"]}">{r["no"]}회차</a>' for r in ROUNDS)
total = sum(len(r['screens']) for r in ROUNDS)
page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>펜슬 다이어리 상태 화면</title>
<meta name="claude:search" content="손글씨 플래너 앱 시안 중 페이지마다 빈 상태, 불러오는 중, 오류, 아주 긴 내용이 찬 상태를 그린 화면 모음. 회차별로 가로·세로 이미지와 설명이 나란히 있어요. 빈 화면 디자인, 로딩 스켈레톤, 오류 상태, 엣지 케이스 갤러리.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#1c1416);--ink:light-dark(#2a2224,#f3e9eb);--mute:light-dark(#6b5a5d,#bfaeb1);--acc:light-dark(#a8475f,#e58aa3);--band:light-dark(#f4e6e4,#2c1f23);--line:light-dark(#eadfdf,#3a2c30)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Noto Sans KR",system-ui,sans-serif;overflow-x:clip}}
header{{background:var(--band);padding:28px 16px 18px}}
header div,main{{max-width:1240px;margin:0 auto}}
h1{{font-size:40px;line-height:1.05;margin:0 0 8px}}
header p{{margin:0;color:var(--mute)}}
nav{{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}}
nav a{{color:var(--acc);font-weight:700;text-decoration:none;padding:8px 14px;border-radius:20px;background:var(--bg)}}
main{{padding:8px 16px 60px}}
h2{{font-size:26px;margin:32px 0 4px;color:var(--acc)}}
.sum{{color:var(--mute);margin:0 0 8px}}
article{{border-top:1px solid var(--line);padding:18px 0}}
h3{{font-size:20px;margin:0 0 6px}} h3 span{{color:var(--acc)}}
ul{{margin:0 0 12px;padding-left:20px}}
.pair{{display:grid;grid-template-columns:minmax(0,1.43fr) minmax(0,1fr);gap:12px;align-items:start}}
figure{{margin:0}}
figcaption{{font-size:13px;font-weight:700;color:var(--mute);margin-bottom:4px}}
img{{width:100%;height:auto;display:block;border-radius:8px;border:1px solid var(--line)}}
.file{{font-size:13px;color:var(--mute);margin:6px 0 0}}
@media(max-width:600px){{.pair{{grid-template-columns:minmax(0,1fr)}}}}
</style></head><body>
<header><div><h1>펜슬 다이어리 상태 화면</h1><p>페이지마다 처음 열 때, 불러오는 중, 오류, 아주 긴 내용이 찬 모습이에요. 지금 {total}화면, 화면마다 가로·세로 한 세트예요.</p><nav>{links}</nav></div></header>
<main>{"".join(reversed(secs))}</main></body></html>'''
open(O + 'index.html', 'w').write(page)
print('ok', total, len(used))
