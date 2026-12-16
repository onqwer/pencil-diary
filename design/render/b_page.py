# 다듬기 B 아티팩트 페이지 만들기: python3 b_page.py → b-page/index.html + img/
import json, os
from PIL import Image
D = '/mnt/project-files/pencil-diary/screens/full/'
O = '/mnt/project-files/pencil-diary/b-page/'
ROUNDS = json.load(open(O + 'rounds.json'))
os.makedirs(O + 'img', exist_ok=True)


def jpg(src, dst):
    import hashlib
    dst = hashlib.md5(dst.encode()).hexdigest()[:10] + '.jpg'
    if '_v2' in src or not os.path.exists(O + 'img/' + dst):
        Image.open(D + src).convert('RGB').save(O + 'img/' + dst, quality=86, optimize=True)
    return 'img/' + dst


secs = []
for r in ROUNDS:
    items = []
    for s in r['screens']:
        n = s['name']
        rows = []
        for o, lab in [('가로', '가로 1194×834'), ('세로', '세로 834×1194')]:
            bn = s.get('base', n)
            a = jpg(f'{bn}_{o}.png', f'{bn}_{o}.jpg')
            b = jpg(f'{n}_{o}_v2.png', f'{n}_{o}_v2.jpg')
            rows.append(f'<div class="pair {o}"><figure><figcaption>전 · {lab}{(' · ' + s['base'].replace('_', ' ') + ' 원래 도구 줄') if 'base' in s else ''}</figcaption><img src="{a}" alt="{n} {o} 전" loading="lazy"></figure>'
                        f'<figure><figcaption class="after">후 · {lab}</figcaption><img src="{b}" alt="{n} {o} 후" loading="lazy"></figure></div>')
        fixes = ''.join(f'<li>{x}</li>' for x in s['fixes'])
        items.append(f'<article><h3>{n.replace("_", " ")}</h3><ul>{fixes}</ul>{"".join(rows)}</article>')
    secs.append(f'<section id="r{r["no"]}"><h2>{r["no"]}회차 · {r["when"]}</h2><p class="sum">{r["sum"]}</p>{"".join(items)}</section>')
links = ''.join(f'<a href="#r{r["no"]}">{r["no"]}회차</a>' for r in ROUNDS)
html = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>펜슬 다이어리 시안 다듬기</title>
<meta name="claude:search" content="펜슬 다이어리 앱 시안 이미지를 고치기 전과 고친 뒤로 나란히 보여 주는 비교 페이지. 회차마다 고친 화면의 가로·세로 이미지와 고친 점 목록이 있어요. 디자인 리뷰, 전후 비교, before after 갤러리.">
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
h3{{font-size:20px;margin:0 0 6px}}
ul{{margin:0 0 12px;padding-left:20px}}
.pair{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;margin-bottom:14px}}
.pair.세로{{max-width:820px}}
figure{{margin:0}}
figcaption{{font-size:13px;font-weight:700;color:var(--mute);margin-bottom:4px}}
figcaption.after{{color:var(--acc)}}
img{{width:100%;height:auto;display:block;border-radius:8px;border:1px solid var(--line)}}
@media(max-width:600px){{.pair{{grid-template-columns:minmax(0,1fr)}}}}
</style></head><body>
<header><div><h1>펜슬 다이어리 시안 다듬기</h1><p>기존 시안 이미지에서 겹침·빈 곳·작은 글씨·어긋난 모양을 찾아 고친 전·후예요. 원본은 그대로 두고 고친 이미지는 _v2로 따로 저장해요.</p><nav>{links}</nav></div></header>
<main>{"".join(reversed(secs))}</main></body></html>'''
open(O + 'index.html', 'w').write(html)
print('ok', len(html))
