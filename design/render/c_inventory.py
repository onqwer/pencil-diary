# app-inventory.md 의 '시안에서 추가(C)' 구역만 rounds.json으로 다시 씀 (다른 부분은 그대로)
import json, re
P = '/mnt/project-files/pencil-diary/app-inventory.md'
R = json.load(open('/mnt/project-files/pencil-diary/c-page/rounds.json'))
rows = []
for r in R:
    for s in r['screens']:
        n = s['name']
        rows.append(f"| {n} | {s['page']} | {s['state']} | C{r['no']} | `screens/full/{n}_가로.png` | `screens/full/{n}_세로.png` |")
sec = ('<!-- C-START -->\n## 시안에서 추가(C): 상태 화면\n'
       '- 페이지마다 빈 상태(첫 실행·기록 없음)·불러오는 중·오류·아주 긴 내용. 백업 상태·오프라인 띠·휴지통은 A, 기존 화면 고치기는 B 담당이라 뺌.\n'
       '- 그리는 코드: `render/screens_c.py` (`python3 render/screens_c.py 이름`), 모음 페이지: 아티팩트 \'펜슬 다이어리 상태 화면\' https://claude.ai/artifact/5RMsCaM7xNUZ6Aumxm9ZLu\n\n'
       '| 화면 | 메뉴·페이지 | 상태 | 회차 | 가로 | 세로 |\n|---|---|---|---|---|---|\n' + '\n'.join(rows) + '\n<!-- C-END -->\n')
t = open(P).read()
if '<!-- C-START -->' in t:
    t = re.sub(r'<!-- C-START -->.*?<!-- C-END -->\n', lambda m: sec, t, flags=re.S)
else:
    t = t.rstrip('\n') + '\n\n' + sec
open(P, 'w').write(t)
print('ok', len(rows))
