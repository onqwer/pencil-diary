# 학습 교훈 D 아티팩트 페이지: python3 d_page.py → d-page/index.html + img/
import json, os, hashlib
from PIL import Image
D = '/mnt/project-files/pencil-diary/screens/full/'
O = '/mnt/project-files/pencil-diary/d-page/'
ROUNDS = json.load(open(O + 'rounds.json'))
os.makedirs(O + 'img', exist_ok=True)


def jpg(src):
    dst = hashlib.md5(src.encode()).hexdigest()[:10] + '.jpg'
    Image.open(D + src).convert('RGB').save(O + 'img/' + dst, quality=86, optimize=True)
    return 'img/' + dst


secs = []
for r in ROUNDS:
    items = []
    for s in r['screens']:
        n = s['name']
        pts = ''.join(f'<li>{x}</li>' for x in s['pts'])
        a = jpg(f'{n}_가로_L.png')
        b = jpg(f'{n}_세로_L.png')
        items.append(f'<article><h3>{n.replace("_", " ")}</h3><ul>{pts}</ul>'
                     f'<figure class="land"><figcaption>가로 1194×834 · {n}_가로_L.png</figcaption><img src="{a}" alt="{n} 가로" loading="lazy"></figure>'
                     f'<figure class="port"><figcaption>세로 834×1194 · {n}_세로_L.png</figcaption><img src="{b}" alt="{n} 세로" loading="lazy"></figure></article>')
    secs.append(f'<section id="r{r["no"]}"><h2>{r["no"]}회차 · {r["learn"]}</h2><p class="sum">{r["sum"]}</p>{"".join(items)}</section>')
links = ''.join(f'<a href="#r{r["no"]}">{r["no"]}회차</a>' for r in ROUNDS)
html = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>펜슬 다이어리 학습 교훈 반영</title>
<meta name="claude:search" content="펜슬 다이어리 앱에 디자인학습 채널의 교훈을 반영한 시안 이미지 모음. 회차마다 반영한 학습 차수와 화면의 가로·세로 이미지, 바뀐 점 목록.">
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
article{{border-top:1px solid var(--line);padding:18px 0;display:grid;grid-template-columns:minmax(0,1.43fr) minmax(0,1fr);gap:12px}}
article h3,article ul{{grid-column:1/-1}}
h3{{font-size:20px;margin:0}}
ul{{margin:0;padding-left:20px}}
figure{{margin:0}}
figcaption{{font-size:13px;font-weight:700;color:var(--mute);margin-bottom:4px}}
img{{width:100%;height:auto;display:block;border-radius:8px;border:1px solid var(--line)}}
@media(max-width:700px){{article{{grid-template-columns:minmax(0,1fr)}}}}
</style></head><body>
<header><div><h1>펜슬 다이어리 학습 교훈 반영</h1><p>디자인학습 채널이 낸 교훈을 회차마다 화면 1~3개로 그린 시안이에요. 화면마다 가로·세로 한 세트이고, 다른 앱은 베끼지 않고 원리만 가져왔어요.</p><nav>{links}</nav></div></header>
<main>{"".join(reversed(secs))}</main></body></html>'''
open(O + 'index.html', 'w').write(html)
print('ok', len(html))
