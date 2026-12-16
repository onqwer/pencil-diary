# 다듬기 B: 기존 화면을 고친 _v2 이미지 (원본은 그대로 둠)
# 실행: python3 screens_b.py [이름 ...]  → screens/full/이름_가로_v2.png, 이름_세로_v2.png
import sys
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from screens import *  # noqa  (pd 부품 + 기존 화면 함수)
import screens as S0
# 12회차: 흐린 글자 공통 색을 진하게 (흰 종이 위 대비 2.9 → 4.95). B가 그리는 _v2에만 적용
C['faint'] = '#7D6C6F'

REGB = {}


def bscreen(name):
    def deco(fn):
        REGB[name] = fn
        return fn
    return deco


def num(cv, cx, cy, n, r=11):
    cv.circle(cx, cy, r, C['acc'])
    cv.t(cx, cy, str(n), 12, '700', '#FFFFFF', 'mm')


def legend(cv, x0, y0, x1, title, items):
    h = 46 + 30 * len(items)
    cv.card(x0, y0, x1, y0 + h, r=14, fill='#FFFFFF', outline='#EAD9DD')
    cv.t(x0 + 16, y0 + 24, title, 13, '700', C['acc2'], 'lm')
    for i, s in enumerate(items):
        yy = y0 + 54 + i * 30
        num(cv, x0 + 28, yy, i + 1)
        cv.t(x0 + 48, yy, s, 14, '500', C['ink'], 'lm')
    return y0 + h


# ---------- P32 주간 손가락 글상자 v2 ----------
@bscreen('상태_주간손가락글상자')
def b_weekbox(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_week(cv)  # 달력_주와 같은 머리·목표 띠·습관 점
    x0, x1, y1 = 16, W - 16, H - 16
    cols, rows = (7, 1) if land else (4, 2)
    cw = (x1 - x0 - 20) / cols
    y0 = 132
    rhh = (y1 - y0 - 20) / rows

    def cell(i):
        r, c = divmod(i, cols)
        return x0 + 10 + c * cw, y0 + 10 + r * rhh

    # 1) 수요일: 손가락 탭 → 글상자 + 글자 막대
    cx0, cy0 = cell(2)
    bx0, bx1 = cx0 + 6, cx0 + cw - 6
    by0 = cy0 + 182
    by1 = by0 + 54
    cv.rect(bx0, by0, bx1, by1, fill='#FFFFFF', outline=C['acc'], r=6, w=1.6)
    for px, py in [(bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)]:
        cv.circle(px, py, 4, '#FFFFFF', outline=C['acc'], w=1.4)
    cv.t(bx0 + 10, by0 + 15, '장보기: 우유, 달걀', 14, '400', C['ink'], 'lm')
    e = cv.t(bx0 + 10, by0 + 39, '세탁소 맡기기', 14, '400', C['ink'], 'lm')
    cv.line([(e + 3, by0 + 30), (e + 3, by0 + 48)], C['acc'], 2)
    tw_ = 226
    tx0 = (bx0 + bx1) / 2 - tw_ / 2
    ty0 = by0 - 50
    cv.card(tx0, ty0, tx0 + tw_, ty0 + 40, r=12, fill=C['ink'])
    cv.t(tx0 + 16, ty0 + 20, '글꼴 기본', 13, '500', '#FFFFFF', 'lm')
    cv.t(tx0 + 92, ty0 + 20, '16pt', 13, '500', '#FFFFFF', 'lm')
    cv.circle(tx0 + 142, ty0 + 20, 8, C['acc'], outline='#FFFFFF', w=1.5)
    cv.pill(tx0 + tw_ - 64, ty0 + 7, '완료', 13, '700', C['acc'], '#FFFFFF', h=26, padx=11)
    num(cv, bx0 + 12, by1 + 18, 1)

    # 2) 목요일: 펜으로 쓰면 손글씨
    cx0, cy0 = cell(3)
    e = cv.hand(cx0 + 10, cy0 + 182, '자료 출력', 21, C['blue'])
    cv.pen(e + 16, cy0 + 192, 'ball', C['blue'], 1.0)
    num(cv, e + 42, cy0 + 196, 2)

    # 3) 토요일: 손가락으로 끌어 옮기기
    cx0, cy0 = cell(5)
    gy = cy0 + 126
    cv.rect(cx0 + 6, gy, cx0 + cw - 6, gy + 26, fill='#FBF5F6', r=6)
    cv.dash(cx0 + 6, gy, cx0 + cw - 6, gy, C['faint'], 1)
    cv.dash(cx0 + 6, gy + 26, cx0 + cw - 6, gy + 26, C['faint'], 1)
    cv.t(cx0 + 14, gy + 13, '원래 자리', 11, '400', C['faint'], 'lm')
    my0 = cy0 + 210
    cv.dash((cx0 + cx0 + cw) / 2, gy + 30, (cx0 + cx0 + cw) / 2, my0 - 6, C['acc'], 1.4)
    cv.card(cx0 + 6, my0, cx0 + cw - 6, my0 + 44, r=8, fill=C['accLL'], outline=C['acc'])
    cv.t(cx0 + 16, my0 + 22, '등산 준비물', 15, '500', C['ink'], 'lm')
    cv.circle(cx0 + cw - 26, my0 + 40, 15, '#FFFFFF', outline=C['acc'], w=1.6)
    cv.circle(cx0 + cw - 26, my0 + 40, 6, C['accL'])
    num(cv, cx0 + 16, my0 + 64, 3)

    # 설명 카드: 비어 있는 아래쪽 줄 위에 한 장
    items = ['손가락 탭 → 글상자 (16pt)', '펜으로 쓰면 손글씨', '손가락으로 끌어 옮기기']
    if land:
        a, _ = cell(2)
        b, _ = cell(4)
        legend(cv, a + 12, H - 210, b + cw - 12, '손가락과 펜이 하는 일', items)
    else:
        a, _ = cell(4)
        b, _ = cell(5)
        legend(cv, a + 10, H - 210, b + cw - 10, '손가락과 펜이 하는 일', items)


# ---------- P33 줄 노트 확대 쓰기 칸 v2 ----------
@bscreen('상태_줄노트확대쓰기칸')
def b_zoomline(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar(cv, '데일리')
    toolbar(cv, 62)
    # 확대 칸 켜짐 (펜 서랍 왼쪽)
    y = 62
    zw = cv.tw('확대 칸', 13, '700') + 50
    zx1 = W - 16 - 8 - 84 - 10
    cv.rect(zx1 - zw, y + 9, zx1, y + 43, fill=C['acc'], r=17)
    cv.rect(zx1 - zw + 14, y + 19, zx1 - zw + 30, y + 33, outline='#FFFFFF', r=3, w=1.5)
    cv.t(zx1 - zw + 38, y + 26, '확대 칸', 13, '700', '#FFFFFF', 'lm')
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    cv.card(px0, 126, px1, H + 20, r=0)
    cv.t(px0 + 30, 186, '14', 52, 'serif', C['acc'], 'lm')
    cv.t(px0 + 100, 172, 'December', 26, 'serifi', C['ink'], 'lm')
    cv.t(px0 + 102, 202, '줄 노트 · 월요일', 12, '400', C['mute'], 'lm')
    lw = 340
    legend(cv, px1 - 30 - lw, 146, px1 - 30, '확대 칸으로 쓰기',
           ['줄을 고르면 아래에 크게 열려요', '크게 쓴 글씨가 줄에 작게 들어가요'])
    st = H - 300 if land else H - 400
    gap = 40 if land else 44
    Y0 = 280 if land else 300
    ents = ['오늘 할 일 정리', '오전: 블로그 초안 마무리', '사진 고르기', '점심 산책 20분', '오후: 보고서 표 고치기']
    mx = px0 + 64
    cv.line([(mx, 230), (mx, st)], '#F2C9D3', 1.2)
    cur = 5
    k = 0
    while Y0 + gap * k < st - 12:
        Yk = Y0 + gap * k
        cv.line([(px0 + 20, Yk), (px1 - 20, Yk)], '#E6DDDD', 1)
        if k < len(ents):
            cv.hand(mx + 10, Yk - 32, ents[k], 24)
        k += 1
    Yc = Y0 + gap * cur
    bx1 = px0 + (560 if land else 470)
    e = mx + 10 + cv.tw('저녁에 엄마', 24, 'pen')
    cv.rect(e + 6, Yc - 36, e + 116, Yc - 2, fill='#F8DCE4')
    cv.hand(mx + 10, Yc - 32, '저녁에 엄마', 24)
    cv.rect(mx + 2, Yc - 38, bx1, Yc + 1, outline=C['acc'], r=4, w=1.6)
    cv.t(bx1 + 12, Yc - 18, '← 지금 쓰는 칸', 13, '500', C['acc2'], 'lm')
    num(cv, px0 + 36, Yc - 18, 1)
    # 아래 시트
    sx0, sx1 = px0 + 16, px1 - 16
    cv.card(sx0, st, sx1, H - 8, r=24, fill=C['dlg'])
    cv.rect((sx0 + sx1) / 2 - 26, st + 10, (sx0 + sx1) / 2 + 26, st + 16, fill='#CDBDC0', r=3)
    num(cv, sx0 + 34, st + 40, 2)
    e = cv.t(sx0 + 54, st + 40, '확대 쓰기 칸', 16, '700', C['ink'], 'lm')
    cv.t(e + 12, st + 41, '손잡이로만 옮겨요', 13, '400', C['mute'], 'lm')
    cv.pill(sx1 - 92, st + 22, '닫기', 14, '700', C['ink'], '#FFFFFF', h=36, padx=22)
    bx = sx0 + 20
    for lab in ['지우개', '되돌리기', '← 앞 칸', '다음 칸 →']:
        bx = cv.pill(bx, st + 66, lab, 14, '500', '#FFFFFF', h=36, outline='#E3DADA') + 8
    ay0, ay1 = st + 116, H - 26
    cv.rect(sx0 + 20, ay0, sx1 - 20, ay1, fill='#FFFFFF', r=14, outline='#EFE6E4')
    base = ay1 - 34
    cv.line([(sx0 + 40, base), (sx1 - 40, base)], '#D8C9CC', 1.5)
    big = 80 if land else 96
    cv.hand(sx0 + 60, base - big - 4, '저녁에 엄마', big)
    dx = sx0 + (sx1 - sx0) * 0.7
    cv.dash(dx, ay0 + 12, dx, ay1 - 12, C['acc'], 1.6, 6, 5)
    cv.t(dx + 10, ay0 + 22, '여기를 넘으면 다음 칸으로', 13, '500', C['acc2'], 'lm')
    cv.pen(dx - 50, base - 40, 'ball', C['ink'], 2.6)


# ---------- 습관 트래커 v2: 세로는 한 달을 두 줄로, 아래에 이번 달 요약 ----------
def habit_block(cv, L, R, top, d0, d1, rowh, nameW, names=True):
    days = d1 - d0 + 1
    dw = (R - L - nameW) / days
    rad = min(dw / 2 - 2, 10)
    for d in range(d0, d1 + 1):
        cx = L + nameW + (d - d0) * dw + dw / 2
        wd = (d + 1) % 7
        if wd in (0, 6):
            cv.rect(cx - dw / 2, top - 4, cx + dw / 2, top + 30 + len(HABITS) * rowh, fill='#FBF1F3')
        cv.t(cx, top + 10, str(d), 11, '700' if d == 14 else '400', C['acc'] if d == 14 else C['mute'], 'mm')
        cv.t(cx, top + 25, DOW[wd], 9, '400', C['faint'], 'mm')
    for h, (nm, streak, pr) in enumerate(HABITS):
        y = top + 30 + rowh / 2 + h * rowh
        if names:
            cv.circle(L + 22, y, 19, outline='#F0E3E6', w=4)
            cv.d.arc(cv.p(L + 3, y - 19, L + 41, y + 19), -90, -90 + 360 * pr, fill=C['acc'], width=4 * S)
            cv.t(L + 22, y, f'{int(pr*100)}', 11, '700', C['acc2'], 'mm')
            cv.t(L + 52, y - 9, nm, 14, '500', C['ink'], 'lm')
            cv.t(L + 52, y + 11, f'연속 {streak}일', 11, '700' if streak >= 7 else '400', C['acc'] if streak >= 7 else C['mute'], 'lm')
        for d in range(d0, d1 + 1):
            cx = L + nameW + (d - d0) * dw + dw / 2
            s = habit_state(h, d)
            if s == 2:
                cv.circle(cx, y, rad, C['acc'] if d != 14 else C['acc2'])
            elif s == 1:
                cv.circle(cx, y, rad, outline=C['acc'], w=1.2)
                cv.line([(cx - rad / 2, y), (cx + rad / 2, y)], C['acc'], 1.2)
            elif s == 0:
                cv.circle(cx, y, rad, outline='#D6C9C9', w=1.2)
            else:
                cv.circle(cx, y, rad, outline='#EFE7E7', w=1)
        cv.line([(L, y + rowh / 2), (R, y + rowh / 2)], '#F3EDED', 1)
    return top + 30 + len(HABITS) * rowh


@bscreen('플래너_습관트래커')
def b_habit(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '습관')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 30
    cv.t(L, py0 + 40, 'HABIT TRACKER', 13, '700', C['mute'], 'lm', sp=2)
    cv.t(L, py0 + 74, '12월 습관 기록', 26, '700', C['ink'], 'lm')
    cv.t(L + 190, py0 + 76, 'December 2026', 18, 'serifi', C['mute'], 'lm')
    lx = R
    for lab, kind in [('안 함', 0), ('쉬는 날', 1), ('완료', 2)]:
        lx -= cv.tw(lab, 13) + 6
        cv.t(lx, py0 + 74, lab, 13, '400', C['mute'], 'lm')
        lx -= 18
        if kind == 2:
            cv.circle(lx + 7, py0 + 74, 7, C['acc'])
        elif kind == 1:
            cv.circle(lx + 7, py0 + 74, 7, outline=C['acc'], w=1.2)
            cv.line([(lx + 3, py0 + 74), (lx + 11, py0 + 74)], C['acc'], 1.2)
        else:
            cv.circle(lx + 7, py0 + 74, 7, outline='#D6C9C9', w=1.2)
        lx -= 14
    top = py0 + 110
    if land:
        end = habit_block(cv, L, R, top, 1, 31, 60, 180)
    else:
        e1 = habit_block(cv, L, R, top, 1, 16, 54, 170)
        end = habit_block(cv, L, R, e1 + 24, 17, 31, 54, 170)
    ny = end + 16
    e = cv.pill(L, ny, '+ 습관 추가', 13, '500', C['nav'], h=34, r=10)
    cv.t(e + 14, ny + 17, '꾹 누르면 쉬는 날 · 쉬는 날은 연속 기록이 끊기지 않아요', 12, '400', C['mute'], 'lm')
    # 이번 달 요약 (14일까지)
    done = sum(1 for h in range(5) for d in range(1, 15) if habit_state(h, d) == 2)
    rest = sum(1 for h in range(5) for d in range(1, 15) if habit_state(h, d) == 1)
    cards = [('가장 긴 연속', '14일', '일기 · 12월 1일부터'),
             ('이번 달 완료', f'{round(done / 70 * 100)}%', f'70칸 중 {done}칸 · 14일까지'),
             ('쉬는 날', f'{rest}번', '연속 기록은 그대로예요')]
    sy = ny + 56
    cv.t(L, sy, '이번 달 한눈에', 14, '700', C['acc2'], 'lm')
    sy += 18
    ch = 104 if land else 116
    gw = (R - L - 24) / 3
    for i, (a, b, c) in enumerate(cards):
        cx0 = L + i * (gw + 12)
        cv.rect(cx0, sy, cx0 + gw, sy + ch, fill=C['accLL'], r=14)
        cv.t(cx0 + 18, sy + 24, a, 13, '500', C['mute'], 'lm')
        cv.t(cx0 + 18, sy + 58, b, 28, '700', C['acc'], 'lm')
        cv.t(cx0 + 18, sy + ch - 20, c, 12, '400', C['mute'], 'lm')


# ---------- 할 일 v2: 오늘·이번 주·끝낸 일로 묶기 ----------
TODO_GROUPS = [('오늘', [('치과 예약 전화', 1, 2, '오늘', None), ('운동 30분', 0, 1, '오늘', None), ('택배 반품 접수', 0, 2, '오늘', '어제에서')]),
               ('이번 주', [('보고서 표 고치기', 3, 3, '12/15', None), ('장보기 목록 정리', 0, 1, '12/16', None), ('연말 카드 쓰기', 0, 2, '12/20', '지난주에서')]),
               ('끝낸 일', [('블로그 글 마무리', 2, 3, '오늘', None), ('책 반납', 2, 1, '12/13', None)])]


def todo_v2(cv, adding=False):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '할 일')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 30
    cv.t(L, py0 + 40, 'TO DO LIST', 13, '700', C['mute'], 'lm', sp=2)
    cv.t(L, py0 + 74, '할 일 목록', 26, '700', C['ink'], 'lm')
    e = cv.t(L + 140, py0 + 76, '2026. 12. 14', 16, 'serifi', C['mute'], 'lm')
    cv.t(e + 6, py0 + 76, '월요일', 13, '400', C['mute'], 'lm')
    cv.seg(R - 250, py0 + 56, ['전체', '진행 중', '넘어온 일'], 0, h=32, size=12)
    hy = py0 + 110
    cv.rect(L, hy, R, hy + 34, fill=C['accL' + 'L'], r=8)
    xi, xd = R - (300 if land else 270), R - (190 if land else 182)
    for nm, x in [('상태', L + 14), ('할 일', L + 90), ('중요도', xi), ('기한', xd)]:
        cv.t(x, hy + 17, nm, 12, '700', C['acc2'], 'lm')
    rs, gh = (42, 34) if land else (58, 46)
    y = hy + 34 + 8
    for gname, rows in TODO_GROUPS:
        cv.chev(L + 10, y + gh / 2, 'd' if gname != '끝낸 일' else 'd', 5, C['acc2'], 1.6)
        e = cv.t(L + 24, y + gh / 2, gname, 14, '700', C['ink'], 'lm')
        cv.badge(e + 8, y + gh / 2 - 10, str(len(rows)), '#FFFFFF', C['mute'])
        if gname == '끝낸 일':
            cv.t(R, y + gh / 2, '접기', 12, '500', C['mute'], 'rm')
        y += gh
        for tx, st, imp, due, tag in rows:
            cy = y + rs / 2
            todo_row(cv, L - 4, cy, R - 110, tx, st, tag)
            for k in range(3):
                cv.circle(xi + 8 + k * 18, cy, 6, C['acc'] if k < imp else None, outline=C['acc'] if k >= imp else None, w=1.1)
            cv.t(xd, cy, due, 13, '500', C['acc'] if due == '오늘' else C['ink'], 'lm')
            if st in (0, 1):
                cv.pill(R - 96, cy - 14, '내일로', 11, '500', '#F6F1F0', C['mute'], h=28, padx=10)
            y += rs
        if gname == '오늘' and adding:
            cy = y + rs / 2
            cv.rect(L + 6, cy - 11, L + 28, cy + 11, outline='#B9AEAE', r=4, w=1.4)
            bx0, bx1 = L + 40, L + (340 if land else 270)
            cv.rect(bx0, cy - 17, bx1, cy + 17, fill='#FFFFFF', outline=C['acc'], r=6, w=1.6)
            for qx, qy in [(bx0, cy - 17), (bx1, cy - 17), (bx0, cy + 17), (bx1, cy + 17)]:
                cv.circle(qx, qy, 4, '#FFFFFF', outline=C['acc'], w=1.4)
            e = cv.t(bx0 + 12, cy, '세탁소 코트 찾기', 16, '400', C['ink'], 'lm')
            cv.line([(e + 3, cy - 10), (e + 3, cy + 10)], C['acc'], 2)
            tw_ = 226 if land else 196
            tx0 = bx1 + 14
            cv.card(tx0, cy - 19, tx0 + tw_, cy + 19, r=12, fill=C['ink'])
            if land:
                cv.t(tx0 + 16, cy, '글꼴 기본', 13, '500', '#FFFFFF', 'lm')
                cv.t(tx0 + 92, cy, '16pt', 13, '500', '#FFFFFF', 'lm')
                cv.circle(tx0 + 142, cy, 8, C['acc'], outline='#FFFFFF', w=1.5)
            else:
                cv.t(tx0 + 14, cy, '기본 16pt', 13, '500', '#FFFFFF', 'lm')
                cv.circle(tx0 + 112, cy, 8, C['acc'], outline='#FFFFFF', w=1.5)
            cv.pill(tx0 + tw_ - 64, cy - 13, '완료', 13, '700', C['acc'], '#FFFFFF', h=26, padx=11)
            y += rs
        y += 4
    if not land:
        cv.rect(L, y + 6, R, y + 56, fill='#FFFFFF', r=10, outline='#E3DADA')
        cv.dash(L + 10, y + 6, R - 10, y + 6, '#FFFFFF', 1)
        cv.t(L + 18, y + 31, '+ 빈 줄을 탭하거나 펜으로 써서 할 일 더하기', 13, '500', C['mute'], 'lm')
        y += 66
    fy = y + 8
    if adding:
        cv.rect(L, fy, R, fy + 40, fill='#FFFFFF', r=20, outline=C['acc'], w=1.2)
        cv.circle(L + 20, fy + 20, 5, C['acc'])
        cv.t(L + 34, fy + 20, '손가락: 빈 줄 탭 = 새 할 일 · 끌기 = 순서 바꾸기 · 펜 = 손글씨', 13, '500', C['acc2'], 'lm')
    else:
        cv.rect(L, fy, R, fy + 40, fill='#FFFDFB', r=10, outline='#EFE6E4')
        cv.t(L + 16, fy + 20, '못 끝낸 일은 다음 날 아침 자동으로 넘어가요 · 설정 › 쓰기에서 끄기', 12, '400', C['mute'], 'lm')


@bscreen('플래너_할일')
def b_todo(cv):
    todo_v2(cv, False)


@bscreen('상태_할일글상자')
def b_todobox(cv):
    todo_v2(cv, True)


# ---------- 2회차 ----------
RM_ITEMS = [('블로그 주 2회', 0, 11.9, C['acc'], 0.75, '1월 1일 – 12월 28일'), ('영어 회화', 2, 7.5, C['blue'], 1.0, '3월 – 8월 중순 · 끝남'),
            ('이사 준비', 8, 10.2, C['green'], 0.5, '9월 – 11월 초'), ('건강검진', 4.4, 4.4, '#C46A2B', 1, '5월 13일 · 마일스톤'),
            ('여행 계획', 9.5, 11.5, '#8C6A4F', 0.25, '10월 중순 – 12월 중순')]


@bscreen('달력_로드맵')
def b_roadmap(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    cal_header_v2(cv, '로드맵', '2026', 'Roadmap', '한 해의 목표와 프로젝트')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.pill(x0 + 12, y0 + 14, '+ 로드맵 항목', 14, '500', C['nav'], C['ink'], h=38, r=10)
    cv.t(x0 + 160, y0 + 33, '막대를 누르면 고칠 수 있어요 · 같은 날이면 마일스톤 ◆', 13, '400', C['mute'], 'lm')
    gx0 = x0 + (190 if land else 170)
    mw = (x1 - 16 - gx0) / 12
    hy = y0 + 70
    rh = 58 if land else 88
    gy1 = hy + 46 + 5 * rh
    for m in range(12):
        cv.t(gx0 + m * mw + mw / 2, hy, f'{m+1}월', 12, '500', C['acc'] if m == 11 else C['mute'], 'mm')
        cv.line([(gx0 + m * mw, hy + 14), (gx0 + m * mw, gy1)], '#F2ECEC', 1)
    tx = gx0 + 11 * mw + mw * 13 / 31
    cv.line([(tx, hy + 14), (tx, gy1)], C['acc'], 1.5)
    cv.badge(tx - 20, hy + 16, '오늘', C['acc'], '#FFFFFF', 10)
    for i, (nm, a, b, col, pr, per) in enumerate(RM_ITEMS):
        yy = hy + 46 + i * rh
        if i == 0:
            cv.rect(x0 + 8, yy - 10, x1 - 8, yy + 36, fill=None, outline=C['acc'], r=10, w=1.4)
        cv.t(x0 + 22, yy + 4, nm, 15, '500', C['ink'], 'lm')
        cv.t(x0 + 22, yy + 24, per, 11, '400', C['mute'], 'lm')
        if a == b:
            cx = gx0 + a * mw
            cv.d.polygon(cv.p(cx, yy, cx + 11, yy + 12, cx, yy + 24, cx - 11, yy + 12), fill=col)
            continue
        xa, xb = gx0 + a * mw, gx0 + b * mw
        cv.rect(xa, yy, xb, yy + 24, fill='#FFFFFF', r=12, outline=col, w=1.5)
        cv.rect(xa, yy, xa + (xb - xa) * pr, yy + 24, fill=col, r=12)
        if xb + 44 < x1 - 8:
            cv.t(xb + 8, yy + 12, f'{int(pr*100)}%', 12, '700', col, 'lm')
        elif pr >= 0.4:
            cv.t(xa + (xb - xa) * pr - 8, yy + 12, f'{int(pr*100)}%', 12, '700', '#FFFFFF', 'rm')
        else:
            cv.t(xa - 8, yy + 12, f'{int(pr*100)}%', 12, '700', col, 'rm')
    # 다가오는 마감 (비던 아래쪽)
    sx0 = x1 - (430 if land else 410)
    sy0 = y1 - 290
    dx1 = (sx0 - 18) if land else (x1 - 16)
    dy0 = gy1 + 22
    dy1 = (y1 - 16) if land else (sy0 - 18)
    by = box(cv, x0 + 16, dy0, dx1, dy1, '다가오는 마감', '오늘 12월 14일')
    dues = [('D-14', '블로그 주 2회', '12월 28일 끝 · 지금 75%', C['acc']), ('D-4', '여행 계획', '12월 18일 숙소 정하기 · 지금 25%', '#8C6A4F'),
            ('지남', '이사 준비', '11월 6일 끝날 예정이었어요 · 50%', C['green'])]
    nrow = 3
    rgap = max(52, min(70, (dy1 - by - 16) / nrow))
    for i, (dd, nm, sub, col) in enumerate(dues):
        yy = by + 12 + i * rgap
        cv.rect(x0 + 30, yy, x0 + 88, yy + 30, fill=C['accLL'] if dd != '지남' else '#F3EEEA', r=8)
        cv.t(x0 + 59, yy + 15, dd, 13, '700', C['acc'] if dd != '지남' else C['mute'], 'mm')
        cv.circle(x0 + 106, yy + 15, 5, col)
        cv.t(x0 + 120, yy + 8, nm, 14, '500', C['ink'], 'lm')
        cv.t(x0 + 120, yy + 26, sub, 12, '400', C['mute'], 'lm')
        if i < nrow - 1:
            cv.line([(x0 + 30, yy + rgap - 10), (dx1 - 14, yy + rgap - 10)], '#F3EDED', 1)
    # 고치기 창
    cv.card(sx0, sy0, x1 - 14, y1 - 14, r=18, fill=C['dlg'])
    cv.t(sx0 + 20, sy0 + 28, '항목 고치기 · 블로그 주 2회', 15, '700')
    cv.t(sx0 + 20, sy0 + 62, '색', 13, '500', C['mute'], 'lm')
    for k, col in enumerate([C['acc'], C['blue'], C['green'], '#C46A2B', '#8C6A4F', '#6B5A9E']):
        cv.circle(sx0 + 76 + k * 34, sy0 + 62, 12, col)
        if k == 0:
            cv.circle(sx0 + 76, sy0 + 62, 16, outline=C['ink'], w=1.5)
    cv.t(sx0 + 20, sy0 + 102, '진행률', 13, '500', C['mute'], 'lm')
    cv.seg(sx0 + 76, sy0 + 87, ['0', '25%', '50%', '75%', '100%'], 3, h=30, size=12)
    cv.t(sx0 + 20, sy0 + 142, '기간', 13, '500', C['mute'], 'lm')
    cv.pill(sx0 + 76, sy0 + 128, '1월 1일', 13, '500', '#FFFFFF', h=30, r=8, outline='#E3DADA')
    cv.t(sx0 + 172, sy0 + 142, '→', 13, '400', C['mute'], 'mm')
    cv.pill(sx0 + 188, sy0 + 128, '12월 28일', 13, '500', '#FFFFFF', h=30, r=8, outline='#E3DADA')
    cv.pill(sx0 + 20, y1 - 66, '항목 지우기', 13, '500', '#FFFFFF', C['sun'], h=36, outline='#F0C9C6')
    cv.pill(x1 - 160, y1 - 66, '취소', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    cv.pill(x1 - 94, y1 - 66, '저장', 13, '700', C['ink'], '#FFFFFF', h=36)


@bscreen('달력_회고')
def b_review(cv):
    W, H = cv.W, cv.H
    cal_header_v2(cv, '회고', '51', 'Weekly Review', '2026 · 12월 14일 – 20일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.seg(x0 + 12, y0 + 12, ['주간', '월간'], 1, h=32, size=13)
    land = W > 1000
    if land:
        A = (x0 + 16, y0 + 60, x0 + 16 + (x1 - x0 - 48) * 0.42, y1 - 16)
        B = (A[2] + 16, y0 + 60, x1 - 16, y0 + 60 + 230)
        Cc = (A[2] + 16, B[3] + 16, x1 - 16, y1 - 16)
        ch = 170
    else:
        A = (x0 + 16, y0 + 60, x1 - 16, y0 + 60 + 450)
        B = (x0 + 16, A[3] + 16, x1 - 16, A[3] + 16 + 214)
        Cc = (x0 + 16, B[3] + 16, x1 - 16, y1 - 16)
        ch = 118
    by = box(cv, *A, '이날의 지난 기록', '12월 14일')
    recs = [('한 달 전 · 11월 14일', '보고서 첫 발표, 떨렸지만 끝!', 1), ('1년 전 · 2025', '첫 눈! 퇴근길에 붕어빵', 0), ('2년 전 · 2024', '이사 박스 20개 정리 끝', 1)]
    for i, (yr, txt, mood) in enumerate(recs):
        yy = by + 14 + i * (ch + 12)
        cv.rect(A[0] + 14, yy, A[2] - 14, yy + ch, fill='#FFFDFB', r=12, outline='#EFE6E4')
        cv.t(A[0] + 28, yy + 20, yr, 13, '700', C['acc'], 'lm')
        cv.face(A[2] - 36, yy + 20, 9, mood, '#B36A82')
        cv.hand(A[0] + 28, yy + 36, txt, 24)
        nl = 3 if ch > 130 else 2
        for k in range(nl):
            cv.line([(A[0] + 28, yy + 84 + k * 14), (A[0] + 28 + (A[2] - A[0] - 80) * [0.9, 0.7, 0.4][k], yy + 84 + k * 14)], '#E5DCDC', 3)
        cv.t(A[2] - 28, yy + ch - 16, '그날 펼치기 ›', 12, '500', C['acc'], 'rm')
    by = box(cv, *B, '오늘의 한 줄', '질문 바꾸기 ›')
    cv.t(B[0] + 20, by + 30, '이번 주에 나를 웃게 한 일은?', 16, '500', C['ink'], 'lm')
    cv.rect(B[0] + 18, by + 56, B[2] - 18, by + 150, fill='#FFFFFF', r=12, outline='#EADFDF')
    cv.hand(B[0] + 32, by + 66, '동생이 보낸 고양이 사진', 26, C['blue'])
    cv.t(B[2] - 28, by + 136, '펜으로 써요', 12, '400', C['faint'], 'rm')
    by = box(cv, *Cc, '이달 돌아보기 · 12월', '쓴 날만 칠해요')
    cw = 42 if land else 40
    for i, nm in enumerate(DOW):
        cv.t(Cc[0] + 26 + i * cw + cw / 2, by + 18, nm, 11, '500', C['acc'] if i == 0 else C['mute'], 'mm')
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        r, c = divmod(i, 7)
        if mm != 12:
            continue
        cx, cy = Cc[0] + 26 + c * cw + cw / 2, by + 46 + r * (cw - 4)
        if dd in REC and dd <= 14 and REC[dd]:
            cv.circle(cx, cy, cw / 2 - 4, ['#FFFFFF', '#F9E2E8', '#F1C5D2', '#E39AB0'][REC[dd]])
        if dd == 14:
            cv.circle(cx, cy, cw / 2 - 3, outline=C['acc'], w=1.6)
        cv.t(cx, cy, str(dd), 12, '500', C['ink'] if dd <= 14 else C['faint'], 'mm')
    sx = Cc[0] + 50 + 7 * cw
    stats = [('쓴 날', '12일'), ('끝낸 할 일', '31개'), ('자주 고른 기분', '보통')]
    for i, (a, b) in enumerate(stats):
        cv.t(sx, by + 26 + i * 54, a, 13, '400', C['mute'], 'lm')
        cv.t(sx, by + 50 + i * 54, b, 20, '700', C['ink'], 'lm')
    cv.t(Cc[0] + 26, Cc[3] - 22, '쉬어 간 날도 기록이에요. 다음 주도 쓰고 싶은 날만 써요.', 12, '400', C['mute'], 'lm')


@bscreen('플래너_주간플래너')
def b_wplan(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        px0, py0, px1 = planner_page(cv, '주간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 46, 'WEEK', 14, '700', C['mute'], 'lm', sp=2)
    cv.t(L + 70, py0 + 50, '51', 44, 'serif', C['acc'], 'lm')
    cv.t(L, py0 + 86, 'December 14 — December 20, 2026', 14, 'serifi', C['ink'], 'lm')
    # 12회차: 작은 달력을 위로 올리고 칸 상자와 띄움 (아래 칸 '15 화요일'과 겹쳐 보이던 것)
    mini_month(cv, R - 7 * 24, py0 + 20, 24, 10)
    cv.rect(R - 7 * 24, py0 + 20 + 21 * 2 + 10, R, py0 + 20 + 21 * 3 + 10, outline=C['acc'], r=10)
    top = py0 + (152 if land else 160)
    if land:
        lw = (R - L) * 0.34
        G = (L, top, L + lw, top + 214)
        Hb = (L, top + 228, L + lw, top + 228 + 184)   # 12회차: 셋째 습관의 요일 글자가 상자 선에 걸리던 것
        Cr = (L, Hb[3] + 12, L + lw, H - 16)
        rx0, ry0, ry1 = L + lw + 18, top, H - 16
    else:
        half = (R - L - 16) / 2
        G = (L, top, L + half, top + 214)
        Hb = (L + half + 16, top, R, top + 214)
        Cr = None
        rx0, ry0, ry1 = L, top + 230, H - 16
    by = box(cv, *G, '이번 주 목표')
    goals = [('블로그 글 2개', True), ('치과 다녀오기', False), ('운동 3번', False), ('', False), ('', False)]
    for i, (g, dn) in enumerate(goals):
        y = by + 22 + i * 34
        todo_row(cv, G[0], y, G[2], g, 2 if dn else 0) if g else cv.rect(G[0] + 18, y - 9, G[0] + 36, y + 9, outline='#B9AEAE', w=1.4, r=4)
    by = box(cv, *Hb, '습관 · 이번 주')
    hw = Hb[2] - Hb[0]
    for i, hb in enumerate(['물 8잔', '운동', '독서']):
        y = by + 28 + i * (42 if land else 46)
        cv.t(Hb[0] + 16, y, hb, 13, '500', C['ink'], 'lm')
        step = (hw - 96) / 7
        for k in range(7):
            cx = Hb[0] + 84 + k * step + step / 2
            if k == 0:
                cv.circle(cx, y, 9, C['acc'])
            else:
                cv.circle(cx, y, 9, outline='#D9CCCC', w=1.2)
            cv.t(cx, y + 19, '월화수목금토일'[k], 10, '400', C['faint'], 'mm')
    if Cr:
        by = box(cv, *Cr, '다음 주로 넘길 일')
        for i, tx in enumerate(['보고서 표 고치기', '연말 카드 쓰기']):
            todo_row(cv, Cr[0], by + 22 + i * 34, Cr[2], tx, 0)
    cw = (R - rx0) / 2
    dh = (ry1 - ry0) / 4
    cells = [(rx0 + (i % 2) * cw, ry0 + (i // 2) * dh) for i in range(8)]
    names = ['14 월요일', '15 화요일', '16 수요일', '17 목요일', '18 금요일', '19 토요일', '20 일요일', '메모']
    plans = {0: ['블로그 마감', '치과 전화'], 1: ['치과 3시'], 3: ['보고서 회의'], 4: ['친구 생일', '케이크 픽업'], 6: ['대청소'], 7: ['물 많이 마시기']}
    for i, (cx0, cy0) in enumerate(cells):
        today = i == 0
        cv.rect(cx0 + 4, cy0, cx0 + cw - 4, cy0 + dh - 8, fill=C['accLL'] if today else None, outline=C['acc'] if today else '#EADFDF', r=10, w=1.4 if today else 1)
        cv.t(cx0 + 16, cy0 + 16, names[i], 13, '700', C['acc'] if today else C['sun'] if i == 6 else C['acc2'], 'lm')
        for k in range(1, int((dh - 30) // 28) + 1):
            cv.line([(cx0 + 14, cy0 + 24 + k * 28), (cx0 + cw - 14, cy0 + 24 + k * 28)], '#F0E9E9', 1)
        for k, tx in enumerate(plans.get(i, [])):
            cv.hand(cx0 + 16, cy0 + 26 + k * 28, tx, 21, C['ink'] if k == 0 else C['acc2'])


# ---------- 3회차: 날짜 이동 [<][오늘][>] + 쓰기 도구 최소 (디자인학습 교훈 반영) ----------
import contextlib


@contextlib.contextmanager
def patched(**kw):
    old = {k: getattr(S0, k) for k in kw}
    for k, v in kw.items():
        setattr(S0, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(S0, k, v)


def datenav(cv, x, y, h=40, small=False):
    # [<] [오늘] [>] 세 단추. 반환: (오늘 단추 가운데 x, 오른쪽 끝 x)
    aw = 36 if small else 40
    tw_ = cv.tw('오늘', 14, '700') + (24 if small else 30)
    for i, (kind, w) in enumerate([('l', aw), ('t', tw_), ('r', aw)]):
        cv.rect(x, y, x + w, y + h, fill='#FFFFFF', r=12, outline='#E3D5D5')
        if kind == 't':
            cv.t(x + w / 2, y + h / 2, '오늘', 14, '700', C['acc'], 'mm')
            tc = x + w / 2
        else:
            cv.chev(x + w / 2, y + h / 2, kind, 6, C['ink'], 2)
        x += w + 4
    return tc, x - 4


def navw(cv, small=False):
    return (36 if small else 40) * 2 + cv.tw('오늘', 14, '700') + (24 if small else 30) + 8


def cal_header_v2(cv, view='월', big='12', title='December', sub='2026'):
    W = cv.W
    land = W > 1000
    x = 16
    x = cv.t(x, 38, big, 44, 'serif', C['acc'], 'lm') + 10
    if land:
        e = cv.t(x, 30, title, 24, 'serifi', C['ink'], 'lm')
        cv.chev(e + 12, 31, 'd', 5, C['acc'], 1.8)
        cv.t(x + 1, 52, sub, 10, '700', C['mute'], 'lm', sp=1.2) if sub else None
    else:
        cv.chev(x + 2, 40, 'd', 5, C['acc'], 1.8)
    gx = W - 34
    cv.iconbtn(gx, 36, 'gear', r=20, fill=None)
    cv.iconbtn(gx - 44, 36, 'search', r=20, fill=None)
    chip = '이 기기에 저장' if not land else '이 기기에만 저장'
    cw = cv.tw(chip, 12, '500') + 34
    cx0 = gx - 70 - cw
    cv.rect(cx0, 22, cx0 + cw, 50, fill='#FFFFFF', r=14)
    cv.circle(cx0 + 13, 36, 4, '#9C8F90')
    cv.t(cx0 + 22, 36, chip, 12, '500', C['mute'], 'lm')
    pw = cv.tw('플래너', 13, '500') + 40
    px0 = cx0 - 8 - pw
    cv.rect(px0, 20, px0 + pw, 52, fill='#FFFFFF', r=16)
    cv.t(px0 + 14, 36, '플래너', 13, '500', C['ink'], 'lm')
    cv.chev(px0 + pw - 16, 36, 'd', 4, C['ink'], 1.5)
    items = ['월', '주', '일', '로드맵', '연간', '회고']
    wds = [cv.tw(s, 15, '500') + (22 if land else 16) for s in items]
    vx0 = px0 - 10 - sum(wds) - 8
    cv.rect(vx0, 16, px0 - 10, 56, fill=C['seg'], r=20)
    xx = vx0 + 4
    for s_, wd in zip(items, wds):
        if s_ == view:
            cv.rect(xx, 20, xx + wd, 52, fill='#FFFFFF', r=16)
        cv.t(xx + wd / 2, 36, s_, 15, '700' if s_ == view else '500', C['ink'] if s_ == view else C['mute'], 'mm')
        if s_ == '일':
            cv.circle(xx + wd - 7, 22, 3, C['acc'])
        xx += wd
    small = not land
    datenav(cv, vx0 - 10 - navw(cv, small), 16, 40, small)


def planner_bar_v2(cv, active='데일리', title='12월 14일 월요일', extra=True):
    # A 10회차 R04·팝업_날짜제목달력과 같은 순서: 뒤로 · [<][오늘][>] · 날짜 제목(누르면 달력)
    W = cv.W
    land = W > 1000
    cv.iconbtn(38, 34, 'back', r=22)
    tc, nx = datenav(cv, 70, 14, 40, not land)
    cv._today_x = tc
    ttl = title if land else title.replace('요일', '')
    fs = 16 if land else 13
    tw_ = cv.tw(ttl, fs, '700') + (44 if land else 36)
    cv.rect(nx + 8, 14, nx + 8 + tw_, 54, fill='#FFFFFF', r=14, outline=C['acc'], w=1.5)
    cv.t(nx + 22, 34, ttl, fs, '700', C['ink'], 'lm')
    cv.chev(nx + 8 + tw_ - (18 if land else 14), 35, 'd', 4, C['acc'], 1.6)
    cv._title_x = (nx + 8, nx + 8 + tw_)
    tabs = [('월간', '12월'), ('주간', 'W51'), ('데일리', '12/14'), ('습관', '12월'), ('할 일', '')]
    labels = [(a if not land or not b else f'{b} {a}') for a, b in tabs]
    cv.seg(nx + tw_ + 18, 16, labels, [t[0] for t in tabs].index(active), h=36, size=13 if land else 12)
    rx = W - 36
    cv.iconbtn(rx, 34, 'sun', r=21)
    if land:
        cv.iconbtn(rx - 50, 34, 'panel', r=21)
    if extra:
        fw = cv.tw('집중', 13, '700') + 44
        fx1 = rx - (80 if land else 30)
        if land:
            cv.rect(fx1 - fw, 14, fx1, 54, fill='#FFFFFF', r=20)
            cv.iconbtn(fx1 - fw + 20, 34, 'focus', r=0, fill=None, fg=C['acc'])
            cv.t(fx1 - fw + 34, 34, '집중', 13, '700', C['acc'], 'lm')
        else:
            cv.iconbtn(rx - 46, 34, 'focus', r=20, fg=C['acc'])


# L17: 즐겨찾는 펜 5칸 (종류·색·굵기 한 묶음)
FAV = [('볼펜', 'ball', C['ink'], 0.5, 2), ('볼펜', 'ball', C['blue'], 0.5, 3), ('만년필', 'fountain', '#C2413B', 0.7, 3.5),
       ('형광펜', 'hl', C['yellow'], 5, 9), ('연필', 'pencil', C['green'], 1.0, 5)]


def fav_slot(cv, x, y, sz, f, sel=False, edit=False):
    nm, kd, col, mm, wd = f
    cv.rect(x, y, x + sz, y + sz, fill='#FFFFFF', r=11, outline=C['acc'] if (sel or edit) else '#E6DADA', w=2.2 if (sel or edit) else 1)
    a, b = (x + sz * 0.24, y + sz * 0.66), (x + sz * 0.76, y + sz * 0.34)
    if kd == 'hl':
        cv.line([a, b], C['hl'], wd * sz / 40)
        cv.line([a, b], col, wd * sz / 40 * 0.55)
    else:
        cv.line([a, b], col, max(1.6, wd * sz / 40))
    if edit:
        cv.rect(x - 4, y - 4, x + sz + 4, y + sz + 4, outline=C['acc'], w=1, r=14)


def toolbar_l17(cv, y=62, tool=0, fav=1, more=False, edit=None, hint=True):
    # 디자인학습 17차(L17): 기본 도구는 펜·형광펜·지우개·올가미·실행 취소만,
    # 옆에 즐겨찾는 펜 5칸, 나머지는 [더보기]로 접기
    W = cv.W
    land = W > 1000
    x = 16
    tools = [('pen', '펜'), ('hl', '형광펜'), ('eraser', '지우개'), ('lasso', '올가미'), ('undo', '실행 취소')]
    if land:
        ws = [cv.tw(l, 13, '700') + 46 for _, l in tools]
    else:
        ws = [42] * 5
    sz = 38 if land else 34
    favw = 5 * (sz + 6) - 6
    mw = (cv.tw('더보기', 13, '700') + 44) if land else 74
    tot = 28 + sum(ws) + 4 * 2 + 18 + favw + 18 + mw + 10
    cv.rect(x, y, x + tot, y + 52, fill=C['cream'], r=26, outline='#EFE3DC')
    for i in range(2):
        for j in range(3):
            cv.circle(x + 16 + i * 6, y + 18 + j * 8, 1.4, '#B9AEAE')
    bx = x + 28
    pos = {}
    fcol = FAV[fav][2] if fav is not None else C['ink']
    for k, (kind, lab) in enumerate(tools):
        w = ws[k]
        sel = k == tool
        if sel:
            cv.rect(bx, y + 7, bx + w, y + 45, fill='#FFFFFF', r=19, outline=C['acc'], w=1.5)
        ix = bx + (20 if land else w / 2)
        if kind == 'pen':
            cv.pen(ix, y + 26, FAV[fav][1] if fav is not None and FAV[fav][1] != 'hl' else 'ball', fcol, 0.9)
        elif kind == 'hl':
            cv.pen(ix, y + 26, 'hl', C['yellow'], 0.85)
        else:
            cv.iconbtn(ix, y + 26, kind, r=0, fill=None)
        if land:
            cv.t(bx + 36, y + 26, lab, 13, '700' if sel else '500', C['ink'], 'lm')
        pos[kind] = (bx, bx + w)
        bx += w + 2
    bx += 8
    cv.line([(bx, y + 13), (bx, y + 39)], '#E1D3CC', 1.2)
    bx += 10
    pos['fav'] = []
    for i, f in enumerate(FAV):
        fx = bx + i * (sz + 6)
        fav_slot(cv, fx, y + 26 - sz / 2, sz, f, sel=(i == fav and edit is None), edit=(i == edit))
        pos['fav'].append((fx, fx + sz))
    bx += favw + 10
    cv.line([(bx, y + 13), (bx, y + 39)], '#E1D3CC', 1.2)
    bx += 8
    cv.rect(bx, y + 9, bx + mw, y + 43, fill=C['accL'] if more else '#FFFFFF', r=17, outline=C['acc'] if more else '#E3D5D5')
    if land:
        cv.t(bx + 16, y + 26, '더보기', 13, '700', C['acc2'], 'lm')
        cv.chev(bx + mw - 14, y + 26, 'u' if more else 'd', 4, C['acc2'], 1.6)
    else:
        cv.iconbtn(bx + 22, y + 26, 'more', r=0, fill=None, fg=C['acc2'])
        cv.chev(bx + mw - 16, y + 26, 'u' if more else 'd', 4, C['acc2'], 1.6)
    pos['more'] = (bx, bx + mw)
    pos['end'] = x + tot
    if hint and fav is not None and edit is None and not more:
        f = FAV[fav]
        tx = x + tot + 14
        msg = f'다시 열어도 지난번 펜 그대로예요 · {f[0]} {f[3]}' if land else f'지난번 펜 그대로'
        cv.circle(tx + 5, y + 26, 5, f[2])
        cv.t(tx + 16, y + 26, msg, 12, '500', C['mute'], 'lm')
    cv._tb = pos
    return pos


# ---- 12회차(디자인개선 감점 점검): 되돌리기·다시 하기 아이콘, 날씨 아이콘, 3줄 안내 대비, 내일 할 일 빈 곳
import math as _m

_orig_iconbtn = Cv.iconbtn


def _ur_glyph(cv, cx, cy, kind, fg):
    # 되돌리기 = ↶ (화살촉 왼쪽 위, 반시계), 다시 하기 = ↷ (좌우 대칭)
    m = -1 if kind == 'undo' else 1
    ocx, ocy, r = cx + (1.5 if m < 0 else -1.5), cy + 1.5, 7.5
    pts = []
    for i in range(41):
        a = _m.radians(-150 + i * 240 / 40)
        x, y = r * _m.cos(a), r * _m.sin(a)
        pts.append((ocx + (x if m < 0 else -x), ocy + y))
    cv.line(pts, fg, 1.9)
    tx, ty = pts[0]
    a = _m.radians(-150)
    dx, dy = _m.sin(a), -_m.cos(a)
    if m > 0:
        dx = -dx
    for sg in (1, -1):
        th = _m.atan2(dy, dx) + _m.pi + sg * 0.6
        cv.line([(tx, ty), (tx + 5.5 * _m.cos(th), ty + 5.5 * _m.sin(th))], fg, 1.9)


def _iconbtn_v2(self, cx, cy, kind, r=22, fill='#FFFFFF', fg=None):
    if kind in ('undo', 'redo'):
        if fill:
            self.circle(cx, cy, r, fill)
        _ur_glyph(self, cx, cy, kind, fg or C['ink'])
        return
    return _orig_iconbtn(self, cx, cy, kind, r, fill, fg)


Cv.iconbtn = _iconbtn_v2


def _cloud(cv, cx, cy, fg, w=1.6):
    for bb in [(cx - 9, cy - 3, cx - 1, cy + 5), (cx - 5, cy - 8, cx + 5, cy + 3), (cx + 1, cy - 4, cx + 10, cy + 5)]:
        cv.d.ellipse(cv.p(*bb), fill='#FFFFFF', outline=fg, width=round(w * S))
    cv.rect(cx - 7, cy - 1, cx + 8, cy + 4.2, fill='#FFFFFF')
    cv.line([(cx - 6, cy + 5), (cx + 7, cy + 5)], fg, w)


def weather_icon(cv, cx, cy, k, fg='#6B5A5D'):
    # 0 맑음 · 1 흐림 · 2 비 · 3 눈 · 4 바람 — 모양만 보고 알 수 있게, 선 1.6 진한 색
    blue = '#4F7DBF'
    if k == 0:
        cv.circle(cx, cy, 4.6, '#F2B33D', outline='#C9800C', w=1.3)
        for i in range(8):
            a = i * _m.pi / 4
            cv.line([(cx + 7 * _m.cos(a), cy + 7 * _m.sin(a)), (cx + 9.6 * _m.cos(a), cy + 9.6 * _m.sin(a))], '#C9800C', 1.6)
    elif k == 1:
        _cloud(cv, cx, cy + 1, fg)
    elif k == 2:
        _cloud(cv, cx, cy - 3, fg)
        for dx in (-5, 0, 5):
            cv.line([(cx + dx, cy + 5), (cx + dx - 2, cy + 9)], blue, 1.6)
    elif k == 3:
        for i in range(3):
            a = i * _m.pi / 3 + _m.pi / 2
            cv.line([(cx - 8 * _m.cos(a), cy - 8 * _m.sin(a)), (cx + 8 * _m.cos(a), cy + 8 * _m.sin(a))], blue, 1.6)
        for i in range(6):
            a = i * _m.pi / 3 + _m.pi / 2
            px, py = cx + 5.5 * _m.cos(a), cy + 5.5 * _m.sin(a)
            for sg in (1, -1):
                b = a + sg * 0.9
                cv.line([(px, py), (px + 2.6 * _m.cos(b), py + 2.6 * _m.sin(b))], blue, 1.2)
    else:
        # 바람: 위 줄은 위로 말리고, 아래 줄은 아래로 말림
        for y0, ln, rr, up in [(cy - 3, 12, 3.2, True), (cy + 4, 8, 2.6, False)]:
            ex = cx - 9 + ln
            cv.line([(cx - 9, y0), (ex, y0)], fg, 1.6)
            if up:
                pts = [(ex + rr * _m.cos(_m.radians(a)), y0 - rr + rr * _m.sin(_m.radians(a))) for a in range(90, -181, -15)]
            else:
                pts = [(ex + rr * _m.cos(_m.radians(a)), y0 + rr + rr * _m.sin(_m.radians(a))) for a in range(-90, 181, 15)]
            cv.line(pts, fg, 1.6)


WEATHER = ['맑음', '흐림', '비', '눈', '바람']
QCOL_B = '#7D6C6F'   # 흰 종이 위 대비 4.95 (전: #CDBFC1, 1.78)


def daily_paper_v2(cv, x0, y0, x1, y1, carry=False, lasso=False, focus=False, qcol=None):
    ret = _daily_paper_orig(cv, x0, y0, x1, y1, carry=carry, lasso=lasso, focus=focus, qcol=QCOL_B)
    pw = x1 - x0
    sc = pw / 1000
    pad = 40 * min(1, sc + 0.05)
    L, R = x0 + pad, x1 - pad
    yy = y0 + 46 + 132 + 18
    third = (R - L - 20) / 3
    step = (third - 80) / 5
    for k in range(5):
        cx = L + 62 + k * step + step / 2
        cv.rect(cx - step / 2 + 1, yy + 5, cx + step / 2 - 1, yy + 39, fill='#FFFFFF')
        if k == 0:
            cv.circle(cx, yy + 22, 13, C['accL'])
        weather_icon(cv, cx, yy + 22, k)
    # 내일 할 일: 오른쪽 '아침 3줄' 상자 아래 끝까지 늘려 빈 곳을 채움
    yy += 62
    colL1 = L + (R - L) * 0.47
    tdh = 36 * len(TODOS) + 56
    yy3 = yy + 166 + tdh + 16
    rb = yy + 12 * 40 + 66 + 160
    if rb > yy3 + 150:
        cv.rect(L - 2, yy3 - 2, colL1 + 2, yy3 + 114, fill='#FFFFFF')
        by = box(cv, L, yy3, colL1, rb, '내일 할 일', '미룬 일이 여기로')
        todo_row(cv, L, by + 24, colL1, '보고서 표 고치기', 0, None)
        todo_row(cv, L, by + 60, colL1, '도서관 책 반납', 0, None)
        n = int((rb - by - 132) // 36)
        for i in range(max(0, n)):
            yl = by + 96 + i * 36
            cv.rect(L + 18, yl - 9, L + 36, yl + 9, outline='#D8CDCD', w=1.2, r=4)
            cv.line([(L + 46, yl + 12), (colL1 - 18, yl + 12)], '#EEE6E5', 1)
        dz0 = rb - 46
        cv.rect(L + 14, dz0, colL1 - 14, rb - 12, fill='#FBF6F5', r=10)
        cv.dash(L + 14, dz0, colL1 - 14, dz0, '#D9C6C9', 1.2, 5, 4)
        cv.t((L + colL1) / 2, dz0 + 17, '할 일을 여기로 끌어 놓으면 내일로', 12, '500', C['acc2'], 'mm')
    return ret


_daily_paper_orig = S0.daily_paper
S0.daily_paper = daily_paper_v2   # B의 모든 _v2 데일리 종이에 같은 고침


@bscreen('플래너_데일리')
def b_daily(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=toolbar_l17):
        s_daily(cv)


@bscreen('달력_주')
def b_week(cv):
    with patched(cal_header=cal_header_v2):
        s_week(cv)


@bscreen('달력_월')
def b_month(cv):
    with patched(cal_header=cal_header_v2):
        S0.REG['달력_월'](cv)


def dim(cv, y0):
    from PIL import Image
    ov = Image.new('RGBA', cv.im.size, (0, 0, 0, 0))
    from PIL import ImageDraw as D2
    D2.Draw(ov).rectangle([0, int(y0 * 2), cv.im.size[0], cv.im.size[1]], fill=(42, 34, 36, 70))
    cv.im = Image.alpha_composite(cv.im.convert('RGBA'), ov).convert('RGB')
    cv.d = __import__('PIL.ImageDraw', fromlist=['Draw']).Draw(cv.im)


def pointer(cv, ax, y0):
    cv.d.polygon(cv.p(ax - 11, y0 + 1, ax, y0 - 10, ax + 11, y0 + 1), fill='#FFFFFF')


@bscreen('상태_즐겨찾는펜편집')
def b_favedit(cv):
    # L17: 즐겨찾는 펜 칸을 길게 눌러 종류·색·굵기를 한 묶음으로 저장
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=lambda cv_, y=62, cur=0: toolbar_l17(cv_, y, 0, 2, edit=2, hint=False)):
        s_daily(cv)
    dim(cv, 120)
    pos = cv._tb
    fx0, fx1 = pos['fav'][2]
    ax = (fx0 + fx1) / 2
    pw = 420 if land else 400
    x0 = min(max(16, ax - pw / 2), W - 16 - pw)
    y0 = 128
    ph = 520
    cv.card(x0, y0, x0 + pw, y0 + ph, r=22)
    pointer(cv, ax, y0)
    L, R = x0 + 22, x0 + pw - 22
    cv.t(L, y0 + 32, '즐겨찾는 펜 3번', 17, '700', C['ink'], 'lm')
    cv.t(R, y0 + 32, '길게 눌러 열림', 12, '500', C['mute'], 'rm')
    # 미리 보기
    cv.rect(L, y0 + 56, R, y0 + 118, fill=C['cream'], r=14)
    cv.hand(L + 16, y0 + 70, '오늘 할 일 끝!', 30, '#C2413B')
    cv.t(R - 12, y0 + 87, '만년필 · 빨강 · 0.7', 12, '700', C['mute'], 'rm')
    # 종류
    cv.t(L, y0 + 142, '종류', 13, '700', C['ink'], 'lm')
    cv.seg(L + 56, y0 + 126, ['볼펜', '만년필', '연필', '형광펜'], 1, h=34, size=13)
    # 굵기
    cv.t(L, y0 + 188, '굵기', 13, '700', C['ink'], 'lm')
    gx = L + 70
    for i, r_ in enumerate([2, 3, 4.5, 6, 8]):
        cx = gx + i * 46
        if i == 2:
            cv.circle(cx, y0 + 188, 17, C['accL'], outline=C['acc'], w=1.6)
        cv.circle(cx, y0 + 188, r_, '#C2413B')
    cv.t(R, y0 + 188, '0.7', 14, '700', C['ink'], 'rm')
    sy = y0 + 222
    cv.rect(L + 56, sy - 3, R, sy + 3, fill='#E8DCDC', r=3)
    sx = L + 56 + (R - L - 56) * 0.42
    cv.rect(L + 56, sy - 3, sx, sy + 3, fill=C['acc'], r=3)
    cv.circle(sx, sy, 10, '#FFFFFF', outline=C['acc'], w=2)
    # 색
    cv.t(L, y0 + 262, '빠른 색', 13, '700', C['ink'], 'lm')
    cols = [C['ink'], C['blue'], '#C2413B', '#E0803A', C['yellow'], C['green'], '#7A5BB8', '#8A8F93']
    cg = (R - L - 70) / 8
    for i, c_ in enumerate(cols):
        cx = L + 70 + cg * i + cg / 2
        if i == 2:
            cv.circle(cx, y0 + 262, 16, None, outline=C['acc'], w=2)
        cv.circle(cx, y0 + 262, 12, c_)
    bw = (R - L - 10) / 2
    for i, lab in enumerate(['스포이트로 집기', '+ 내 색 더하기']):
        bx = L + i * (bw + 10)
        cv.rect(bx, y0 + 290, bx + bw, y0 + 326, fill='#FFFFFF', r=12, outline='#E3D5D5')
        cv.t(bx + bw / 2, y0 + 308, lab, 13, '500', C['ink'], 'mm')
    cv.line([(L, y0 + 346), (R, y0 + 346)], '#F1EAEA', 1)
    cv.t(L, y0 + 372, '마지막 펜 기억', 14, '500', C['ink'], 'lm')
    cv.t(L, y0 + 392, '앱을 다시 열면 쓰던 펜이 골라져 있어요', 12, '400', C['mute'], 'lm')
    cv.toggle(R - 44, y0 + 369, True)
    cv.rect(L, y0 + 420, R, y0 + 462, fill=C['acc'], r=16)
    cv.t((L + R) / 2, y0 + 441, '3번 칸에 저장', 15, '700', '#FFFFFF', 'mm')
    cv.t((L + R) / 2, y0 + 490, '칸을 끌어서 순서 바꾸기 · 한 번 누르면 이 펜으로 바뀜', 12, '400', C['mute'], 'mm')


@bscreen('상태_도구펼치기')
def b_toolsopen(cv):
    # L17: [더보기]를 누르면 접어 둔 도구가 한 겹으로 펼쳐짐 + 도구 줄 고치기
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=lambda cv_, y=62, cur=0: toolbar_l17(cv_, y, 0, 1, more=True, hint=False)):
        s_daily(cv)
    dim(cv, 120)
    pos = cv._tb
    mx0, mx1 = pos['more']
    ax = (mx0 + mx1) / 2
    pw = 440 if land else 420
    x0 = min(max(16, ax - pw + 60), W - 16 - pw)
    y0 = 128
    ph = 512
    cv.card(x0, y0, x0 + pw, y0 + ph, r=22)
    pointer(cv, ax, y0)
    L, R = x0 + 22, x0 + pw - 22
    cv.t(L, y0 + 30, '접어 둔 도구', 16, '700', C['ink'], 'lm')
    cv.t(R, y0 + 30, '꾹 눌러 도구 줄로 꺼내기', 12, '500', C['acc'], 'rm')
    tools = [('redo', '다시 하기'), ('grid', '펜 묶음'), ('star', '도장'), ('inbox', '사진 붙이기'),
             ('panel', '글상자'), ('focus', '확대 칸'), ('search', '손글씨 찾기'), ('more', '펜 서랍')]
    gw = (R - L - 3 * 8) / 4
    for i, (kind, lab) in enumerate(tools):
        r, c = divmod(i, 4)
        tx0, ty0 = L + c * (gw + 8), y0 + 52 + r * 92
        cv.rect(tx0, ty0, tx0 + gw, ty0 + 82, fill='#FBF6F4', r=14)
        cv.iconbtn(tx0 + gw / 2, ty0 + 30, kind, r=0, fill=None)
        cv.t(tx0 + gw / 2, ty0 + 62, lab, 13, '500', C['ink'], 'mm')
    yy = y0 + 250
    cv.line([(L, yy), (R, yy)], '#F1EAEA', 1)
    cv.t(L, yy + 26, '도구 줄 고치기', 15, '700', C['ink'], 'lm')
    cv.t(L, yy + 66, '실행 취소 자리', 14, '500', C['ink'], 'lm')
    cv.seg(R - 150, yy + 49, ['왼쪽', '오른쪽'], 0, h=34, size=13)
    cv.t(L, yy + 110, '도구 줄을 접어도 실행 취소는 남기기', 14, '500', C['ink'], 'lm')
    cv.toggle(R - 44, yy + 97, True)
    cv.t(L, yy + 150, '마지막 펜 기억', 14, '500', C['ink'], 'lm')
    cv.toggle(R - 44, yy + 137, True)
    bw = (R - L - 10) / 2
    for i, lab in enumerate(['− 빼기 · 끌어서 순서', '기본값으로']):
        bx = L + i * (bw + 10)
        cv.rect(bx, yy + 182, bx + bw, yy + 222, fill='#FFFFFF', r=14, outline='#E3D5D5')
        cv.t(bx + bw / 2, yy + 202, lab, 13, '700' if i == 0 else '500', C['acc2'] if i == 0 else C['ink'], 'mm')
    cv.t((L + R) / 2, yy + 246, '기본 도구 줄: 펜 · 형광펜 · 지우개 · 올가미 · 실행 취소', 12, '400', C['mute'], 'mm')


# ---------- 4회차: 쓰기 화면에 L17 도구 줄 넓히기 + 되돌리기 기록 세로 고침 ----------
def l17(tool=0, fav=1, **kw):
    return lambda cv_, y=62, cur=0: toolbar_l17(cv_, y, tool, fav, **kw)


@bscreen('상태_되돌리기기록')
def b_undo(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 1, hint=False)):
        s_daily(cv)
    pos = cv._tb
    ux0, ux1 = pos['undo']
    ax = (ux0 + ux1) / 2
    cv.rect(ux0, 62 + 7, ux1, 62 + 45, fill=None, outline=C['acc'], w=1.5, r=19)
    pw = 400 if land else 380
    x0 = min(max(16, ax - 120), W - 16 - pw)
    x1 = x0 + pw
    y0 = 128
    ph = 446
    cv.card(x0, y0, x1, y0 + ph, r=22)
    pointer(cv, ax, y0)
    cv.t(x0 + 22, y0 + 32, '되돌리기 기록', 17, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 74, y0 + 32, 'undo', r=17, fill=C['accL'], fg=C['acc'])
    cv.iconbtn(x1 - 34, y0 + 32, 'redo', r=17, fill='#F6F1F0')
    rows = [('방금', '형광펜 1줄', '되돌림', 0), ('1분 전', '할 일 「치과 예약」 완료', '', 1),
            ('3분 전', '글씨 3줄 · 오후 칸', '', 0), ('5분 전', '도장 ★ 붙이기', '', 0), ('8분 전', '물 3컵 표시', '', 0)]
    for k, (when, what, tag, cur) in enumerate(rows):
        yy = y0 + 62 + k * 58
        if cur:
            cv.rect(x0 + 12, yy, x1 - 12, yy + 52, fill=C['accLL'], r=12, outline=C['acc'], w=1.2)
        if k < 4:
            cv.line([(x0 + 32, yy + 33), (x0 + 32, yy + 58 + 20)], '#EADFDF', 1.5)
        cv.circle(x0 + 32, yy + 26, 6, C['acc'] if cur else ('#FFFFFF' if tag else C['faint']), outline=C['faint'] if tag else None, w=1.5)
        cv.t(x0 + 50, yy + 17, what, 14, '700' if cur else '500', C['faint'] if tag else C['ink'], 'lm')
        cv.t(x0 + 50, yy + 37, when + (' · 지금 여기' if cur else ''), 12, '500' if cur else '400', C['acc'] if cur else C['mute'], 'lm')
        if tag:
            cv.badge(x1 - 80, yy + 16, tag, '#FFFFFF', C['mute'], 11)
    ly = y0 + 362
    cv.line([(x0 + 16, ly), (x1 - 16, ly)], '#F1EAEA', 1)
    cv.t(x0 + 22, ly + 26, '줄을 누르면 그때로 돌아가요', 13, '700', C['ink'], 'lm')
    cv.t(x0 + 22, ly + 52, '두 손가락 톡 = 되돌리기 · 세 손가락 톡 = 다시 하기', 12, '400', C['mute'], 'lm')
    bw = 470 if land else 440
    bx0, by0 = (W - bw) / 2, H - (124 if not land else 70)
    cv.card(bx0, by0, bx0 + bw, by0 + 48, r=24, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 24, '형광펜 1줄을 되돌렸어요', 14, '500', '#FFFFFF', 'lm')
    cv.pill(bx0 + bw - 108, by0 + 8, '다시 하기', 13, '700', '#FFFFFF', C['ink'], h=32)


@bscreen('상태_못한일넘기기')
def b_carry(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17()):
        s_daily(cv, carry=True)


@bscreen('상태_올가미메뉴')
def b_lasso(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(3, 1, hint=False)):
        S0.REG['상태_올가미메뉴'](cv)


@bscreen('상태_펼침면')
def b_spread(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17()):
        S0.REG['상태_펼침면'](cv)


@bscreen('상태_빠른메모함')
def b_inbox(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['상태_빠른메모함'](cv)


# ---------- 5회차 ----------
@bscreen('팝업_일정메모패널')
def b_panel(cv):
    # 아래 절반이 비던 패널에 '이번 주 남은 일정'과 '이날 메모 미리 보기'
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(cal_header=cal_header_v2):
        S0.s_month(cv)
    if land:
        S0.dim(cv, 0.12)
        x0, y0, x1, y1 = W - 392, 76, W - 16, H - 16
    else:
        S0.dim(cv, 0.22)
        x0, y0, x1, y1 = 16, H - 640, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=22, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 20, y0 + 38, '12월 15일 화요일', 18, '700', C['ink'], 'lm')
    cv.t(x0 + 176, y0 + 39, '내일', 12, '700', C['acc'], 'lm')
    cv.iconbtn(x1 - 32, y0 + 38, 'x', r=16, fill='#FFFFFF')
    cv.seg(x0 + 20, y0 + 62, ['일정 2', '메모 1', '할 일 1'], 0, h=32, size=13)
    evs = [('오후 3:00', '치과', C['p4']), ('오후 7:30', '동생이랑 저녁', C['p1'])]
    for k, (tm, nm, col) in enumerate(evs):
        yy = y0 + 110 + k * 64
        cv.rect(x0 + 16, yy, x1 - 16, yy + 56, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.rect(x0 + 16, yy, x0 + 22, yy + 56, fill=col, r=3)
        cv.t(x0 + 36, yy + 17, tm, 12, '500', C['mute'], 'lm')
        cv.hand(x0 + 36, yy + 24, nm, 24)
    ny = y0 + 110 + 2 * 64 + 6
    cv.rect(x0 + 16, ny, x1 - 16, ny + 74, fill='#FFFFFF', r=12, outline=C['acc'], w=1.3)
    cv.t(x0 + 30, ny + 16, '새 일정 · 펜으로 쓰기', 12, '400', C['faint'], 'lm')
    cv.hand(x0 + 30, ny + 28, '약 받기', 26, C['acc'])
    by = ny + 86
    xx = cv.pill(x0 + 16, by, '시간 정하기', 13, '500', '#FFFFFF', h=34, outline='#E3DADA')
    cv.pill(xx + 8, by, '하루 종일', 13, '500', '#FFFFFF', h=34, outline='#E3DADA')
    cv.pill(x1 - 82, by, '저장', 13, '700', C['ink'], '#FFFFFF', h=34)
    # 아래: 이날 메모 + 이번 주 남은 일정
    sy = by + 56
    cv.line([(x0 + 16, sy), (x1 - 16, sy)], '#EADFDF', 1)
    cv.t(x0 + 20, sy + 24, '이날 메모', 13, '700', C['acc2'], 'lm')
    cv.rect(x0 + 16, sy + 40, x1 - 16, sy + 96, fill='#FFFDF8', r=12, outline='#EFE6E4')
    cv.hand(x0 + 30, sy + 50, '치과 끝나고 약국 들르기', 23, C['ink'])
    wy = sy + 120
    cv.t(x0 + 20, wy, '이번 주 남은 일정', 13, '700', C['acc2'], 'lm')
    cv.t(x1 - 20, wy, '누르면 그날로', 12, '500', C['mute'], 'rm')
    week = [('목 17', '보고서 회의', '오전 10:00', C['p2']), ('금 18', '친구 생일', '하루 종일', C['p1']),
            ('토 19', '대청소', '오후 2:00', C['p3']), ('일 20', '장보기', '오전 11:00', C['p4'])]
    rh = 48
    for k, (d_, nm, tm, col) in enumerate(week):
        yy = wy + 18 + k * (rh + 6)
        if yy + rh > y1 - 12:
            break
        cv.rect(x0 + 16, yy, x1 - 16, yy + rh, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.circle(x0 + 36, yy + rh / 2, 6, col, outline='#D9CACA')
        cv.t(x0 + 52, yy + rh / 2, d_, 13, '700', C['sat'] if d_.startswith('토') else C['sun'] if d_.startswith('일') else C['ink'], 'lm')
        cv.t(x0 + 104, yy + rh / 2, nm, 14, '500', C['ink'], 'lm')
        cv.t(x1 - 34, yy + rh / 2, tm, 12, '400', C['mute'], 'rm')
        cv.chev(x1 - 24, yy + rh / 2, 'r', 4, C['faint'], 1.5)


def popover_b(cv, x0, y0, w, h, title, ax):
    cv.card(x0, y0, x0 + w, y0 + h, r=22)
    pointer(cv, ax, y0)
    cv.t(x0 + 22, y0 + 30, title, 16, '700', C['ink'], 'lm')
    cv.iconbtn(x0 + w - 30, y0 + 30, 'x', r=15, fill=C['nav'])
    return x0 + 22, y0 + 58, x0 + w - 22, y0 + h - 18


@bscreen('팝업_색고르기')
def b_color(cv):
    # 고른 펜을 한 번 더 누르면 색·굵기 (꼬리를 L17 '펜' 단추에)
    W = cv.W
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 0, hint=False)):
        s_daily(cv)
    px0, px1 = cv._tb['pen']
    ax = (px0 + px1) / 2
    pw = 400
    X0 = max(16, min(ax - 60, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 128, pw, 412, '볼펜 색 · 굵기', ax)
    pal = ['#2A2224', '#5B5052', '#A8475F', '#D9403A', '#E9873A', '#F2C94C', '#3D8B5A', '#2E9C9A', '#3E63C9', '#6B5A9E', '#B36A82', '#8C6A4F']
    gw = (x1 - x0) / 6
    for k, col in enumerate(pal):
        r, c = divmod(k, 6)
        cx, cy = x0 + gw * c + gw / 2, y0 + 24 + r * 54
        cv.circle(cx, cy, 19, col)
        if k == 0:
            cv.circle(cx, cy, 24, outline=C['acc'], w=2)
    cv.t(x0, y0 + 138, '최근', 13, '700', C['acc2'], 'lm')
    for k, col in enumerate(['#A8475F', '#3E63C9', '#F2C94C', '#3D8B5A']):
        cv.circle(x0 + 64 + k * 38, y0 + 138, 13, col)
    cv.t(x0, y0 + 188, '굵기', 13, '700', C['acc2'], 'lm')
    for k, th in enumerate([1, 2, 3, 5, 8]):
        cx = x0 + 80 + k * 58
        cv.rect(cx - 22, y0 + 168, cx + 22, y0 + 208, fill=C['accL'] if th == 3 else '#F6F1F0', r=12, outline=C['acc'] if th == 3 else None)
        cv.circle(cx, y0 + 188, th / 1.4 + 1, C['ink'])
    cv.line([(x0, y0 + 230), (x1, y0 + 230)], '#F1EAEA', 1)
    cv.t(x0, y0 + 256, '즐겨찾는 펜 칸에 넣기', 14, '500', C['ink'], 'lm')
    for i, f in enumerate(FAV):
        fav_slot(cv, x0 + i * 40, y0 + 274, 34, f, sel=(i == 0))
    cv.t(x1, y0 + 291, '칸을 누르면 그 칸에 저장', 12, '400', C['mute'], 'rm')
    cv.t(x0, y0 + 334, '새 색은 마지막 펜으로 기억돼요', 12, '400', C['mute'], 'lm')


@bscreen('팝업_도장')
def b_stamp(cv):
    # 도장은 [더보기] 안으로 접혔으니 꼬리를 [더보기]에
    W = cv.W
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 1, more=True, hint=False)):
        s_daily(cv)
    mx0, mx1 = cv._tb['more']
    ax = (mx0 + mx1) / 2
    pw = 440
    X0 = max(16, min(ax - pw + 70, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 128, pw, 412, '도장', ax)
    cv.t(x0 + 52, y0 - 28, '더보기 › 도장', 12, '500', C['mute'], 'lm')
    cv.seg(x0, y0, ['자주 씀', '기분', '날씨', '표시', '내 도장'], 0, h=34, size=13)
    stamps = ['♥', '★', '✓', '!', '☀', '☁', '☂', '♪', '✿', '◆', '○', '△']
    cols = 4
    cw = (x1 - x0) / cols
    for k, st in enumerate(stamps):
        r, c = divmod(k, cols)
        cx, cy = x0 + c * cw + cw / 2, y0 + 86 + r * 82
        cv.rect(cx - 34, cy - 34, cx + 34, cy + 34, fill=C['accLL'] if k == 0 else '#FFFDFB', r=14, outline=C['acc'] if k == 0 else '#EFE6E4')
        cv.t(cx, cy, st, 28, '400', [C['acc'], '#E9A93A', C['green'], C['sun']][k % 4], 'mm')
    cv.t(x0, y1 - 8, '꾹 누르면 크기·색 바꾸기 · 지우개로 안 지워져요', 12, '400', C['mute'], 'lm')


@bscreen('팝업_종이양식')
def b_paper(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['팝업_종이양식'](cv)


@bscreen('상태_하루마무리')
def b_dayclose(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['상태_하루마무리'](cv)


# ---------- 6회차 ----------
SETS = [('글쓰기', FAV),
        ('꾸미기', [('볼펜', 'ball', C['acc'], 0.5, 3), ('형광펜', 'hl', '#F2A7BE', 5, 9), ('만년필', 'fountain', C['green'], 0.7, 3.5), ('형광펜', 'hl', C['hl'], 5, 9), ('연필', 'pencil', '#8C6A4F', 1.0, 5)]),
        ('공부', [('볼펜', 'ball', C['ink'], 0.4, 2), ('볼펜', 'ball', C['sun'], 0.4, 2.5), ('형광펜', 'hl', C['yellow'], 5, 9), ('형광펜', 'hl', '#9FD3B0', 5, 9), ('볼펜', 'ball', C['blue'], 0.4, 2.5)])]


@bscreen('상태_펜묶음고치기')
def b_penset(cv):
    # 옛 '펜 묶음 3개'를 L17 즐겨찾는 펜 5칸에 맞춤: 묶음마다 5칸, 순서 끌기, 묶음 바꾸기
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 1, hint=False)):
        s_daily(cv)
    dim(cv, 120)
    f0, f4 = cv._tb['fav'][0][0], cv._tb['fav'][4][1]
    ax = (f0 + f4) / 2
    cv.rect(f0 - 6, 62 + 4, f4 + 6, 62 + 48, outline=C['acc'], w=1.6, r=14)
    pw = 500 if land else 470
    x0 = max(16, min(ax - pw / 2, W - 16 - pw))
    y0 = 128
    ph = 560
    cv.card(x0, y0, x0 + pw, y0 + ph, r=22)
    pointer(cv, ax, y0)
    L, R = x0 + 22, x0 + pw - 22
    cv.t(L, y0 + 32, '즐겨찾는 펜 묶음', 17, '700', C['ink'], 'lm')
    cv.seg(R - 214, y0 + 15, ['글쓰기', '꾸미기', '공부'], 0, h=34, size=13)
    for k, f in enumerate(FAV):
        nm, kd, col, mm, wd = f
        yy = y0 + 62 + k * 62
        sel = k == 1
        cv.rect(L - 6, yy, R + 6, yy + 54, fill=C['accLL'] if sel else '#FFFFFF', r=14, outline=C['acc'] if sel else '#EFE6E4')
        for a in range(3):
            cv.line([(L + 6, yy + 19 + a * 8), (L + 18, yy + 19 + a * 8)], '#C9BDBD', 1.6)
        cv.t(L + 32, yy + 27, str(k + 1), 13, '700', C['mute'], 'mm')
        fav_slot(cv, L + 46, yy + 9, 36, f, sel=False)
        cv.t(L + 96, yy + 19, nm, 15, '700', C['ink'], 'lm')
        cname = {C['ink']: '검정', C['blue']: '파랑', '#C2413B': '빨강', C['yellow']: '노랑', C['green']: '초록'}.get(col, '')
        cv.t(L + 96, yy + 39, f'{cname} · 굵기 {mm}' + (' · 지금 쓰는 펜' if sel else ''), 12, '500' if sel else '400', C['acc'] if sel else C['mute'], 'lm')
        cv.pill(R - 62, yy + 11, '고치기', 12, '500', '#FFFFFF', h=32, outline='#E3D5D5')
    yy = y0 + 62 + 5 * 62 + 8
    cv.line([(L, yy), (R, yy)], '#F1EAEA', 1)
    cv.t(L, yy + 26, '묶음 바꾸기', 14, '700', C['acc2'], 'lm')
    cv.t(R, yy + 26, '바꾸면 다음에도 그대로', 12, '400', C['mute'], 'rm')
    bw = (R - L - 16) / 3
    for k, (nm, fs) in enumerate(SETS):
        bx = L + k * (bw + 8)
        sel = k == 0
        cv.rect(bx, yy + 44, bx + bw, yy + 128, fill=C['accLL'] if sel else '#FFFFFF', r=14, outline=C['acc'] if sel else '#EFE6E4', w=1.6 if sel else 1)
        cv.t(bx + 14, yy + 64, nm, 14, '700' if sel else '500', C['ink'], 'lm')
        if sel:
            cv.t(bx + bw - 12, yy + 64, '✓', 14, '700', C['acc'], 'rm')
        sw = (bw - 20) / 5
        for j, f in enumerate(fs):
            cx = bx + 10 + sw * j + sw / 2
            if f[1] == 'hl':
                cv.rect(cx - 9, yy + 96, cx + 9, yy + 108, fill=f[2], r=3)
            else:
                cv.circle(cx, yy + 102, 8, f[2])
    cv.t((L + R) / 2, y0 + ph - 18, '줄 왼쪽 ≡ 을 끌어 순서 바꾸기 · 칸을 길게 누르면 펜 설정', 12, '400', C['mute'], 'mm')


@bscreen('상태_사진붙이기')
def b_photo(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['상태_사진붙이기'](cv)


@bscreen('상태_놓친일정')
def b_missed(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17()):
        S0.REG['상태_놓친일정'](cv)


@bscreen('상태_놓친일옮김')
def b_moved(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['상태_놓친일옮김'](cv)


@bscreen('팝업_할일상태')
def b_todostate(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['팝업_할일상태'](cv)


# ---------- 7회차: 달력 머리 [<][오늘][>]를 남은 달력 화면에 ----------
@bscreen('달력_연간')
def b_year(cv):
    # 12회차: 세로에서 달 사이 빈 띠 → 날짜 줄 간격·글씨를 키워 칸을 채움 (가로는 그대로)
    W, H = cv.W, cv.H
    if W > 1000:
        with patched(cal_header=cal_header_v2):
            S0.REG['달력_연간'](cv)
        return
    import datetime
    cal_header_v2(cv, '연간', '2026', 'Calendar', '2026 · 대한민국 공휴일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.t(x0 + 12, y0 + 22, '빨간 날 = 공휴일 · 점 = 기록 있는 날 · 진한 칸 = 기록 많은 날', 12, '400', C['mute'], 'lm')
    hol = {(1, 1), (2, 16), (2, 17), (2, 18), (3, 1), (3, 2), (5, 5), (5, 24), (5, 25), (6, 3), (6, 6), (8, 15), (8, 17), (9, 24), (9, 25), (9, 26), (10, 3), (10, 5), (10, 9), (12, 25)}
    cols, rows = 3, 4
    mw = (x1 - x0 - 20) / cols
    mh = (y1 - y0 - 110) / rows
    for m in range(1, 13):
        r, c = divmod(m - 1, cols)
        mx, my = x0 + 10 + c * mw, y0 + 40 + r * mh
        e = cv.t(mx + 8, my + 12, str(m), 19, '700', C['acc'], 'lm')
        e = cv.t(e + 2, my + 13, '월', 12, '700', C['acc'], 'lm')
        cv.t(e + 6, my + 14, datetime.date(2026, m, 1).strftime('%B'), 11, '400', C['mute'], 'lm')
        cw = (mw - 16) / 7
        ch = (mh - 54) / 6.15
        for k, dn in enumerate(DOW):
            cv.t(mx + 8 + k * cw + cw / 2, my + 36, dn, 10, '500', C['sun'] if k == 0 else C['sat'] if k == 6 else C['mute'], 'mm')
        first = (datetime.date(2026, m, 1).weekday() + 1) % 7
        nd = (datetime.date(2026 + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
        for dd in range(1, nd + 1):
            i = first + dd - 1
            rr, cc = divmod(i, 7)
            cx, cy = mx + 8 + cc * cw + cw / 2, my + 56 + rr * ch
            h_ = (m, dd) in hol
            rad = min(ch, cw) / 2 - 2
            if h_:
                cv.circle(cx, cy, rad, '#F7E1E1')
            if m == 12 and dd == 14:
                cv.circle(cx, cy, rad, outline=C['acc'], w=1.6)
            if m == 12 and dd in REC and dd < 14 and REC[dd] >= 2:
                cv.circle(cx, cy + rad - 1, 1.8, C['acc'])
            col = C['sun'] if cc == 0 or h_ else C['sat'] if cc == 6 else C['ink']
            cv.t(cx, cy, str(dd), 13, '700' if h_ else '400', col, 'mm')
    by = y1 - 54
    cv.line([(x0 + 10, by), (x1 - 10, by)], C['line'], 1)
    xx = x0 + 14
    for s_ in ['12.25 금 · 성탄절', '1.1 목 · 신정 (2027)', '2.6~2.9 · 설날 (2027)']:
        xx = cv.t(xx, by + 26, s_, 12, '500', C['ink'], 'lm') + 26
    cv.t(x1 - 16, by + 26, '공휴일 모두 보기 ›', 12, '700', C['acc'], 'rm')


@bscreen('상태_손글씨찾기')
def b_hwsearch(cv):
    with patched(cal_header=cal_header_v2):
        S0.REG['상태_손글씨찾기'](cv)


@bscreen('팝업_디데이')
def b_dday(cv):
    with patched(cal_header=cal_header_v2):
        S0.REG['팝업_디데이'](cv)


# ---------- 8회차: 설정 창 — 내용 높이에 맞춘 창, 세로는 위쪽 탭 줄 + 넓은 내용 ----------
import numpy as _np
_SBOX = {}


def _set_shell(cv, tab, h=None, probe=False):
    W, H = cv.W, cv.H
    land = W > 1000
    S0.s_month(cv)
    S0.dim(cv)
    if land:
        dw = 860
        dh = h or 2000
    else:
        dw = W - 72
        dh = h or 2000
    x0 = (W - dw) / 2
    # 탭을 바꿔도 창 위쪽(제목·탭 줄)은 같은 자리, 아래 끝만 내용에 맞춰 늘고 줄어요
    y0 = 64 if land else 104
    x1, y1 = x0 + dw, y0 + dh
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    cv.t(x0 + 28, y0 + 34, '설정', 22 if land else 24, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 36, y0 + 36, 'x', r=18, fill='#FFFFFF')
    cv.rect(x0 + 24, y0 + 64, x1 - 24, y0 + 104, fill='#FFF6E5', r=12, outline='#F1DDB0')
    cv.circle(x0 + 44, y0 + 84, 5, '#D99A2B')
    cv.t(x0 + 58, y0 + 84, '이 기기에만 저장 · 마지막 백업 3일 전 · 구글 연결 안 됨', 13 if land else 14, '500', '#7A5410', 'lm')
    cv.pill(x1 - 150, y0 + 70, '지금 백업', 12 if land else 13, '700', C['ink'], '#FFFFFF', h=28)
    if land:
        ty = y0 + 124
        tw_ = 170
        for k, tb in enumerate(S0.SET_TABS):
            yy = ty + k * 46
            if tb == tab:
                cv.rect(x0 + 16, yy, x0 + 16 + tw_, yy + 38, fill='#FFFFFF', r=12)
                cv.rect(x0 + 16, yy + 9, x0 + 19, yy + 29, fill=C['acc'], r=1.5)
            cv.t(x0 + 34, yy + 19, tb, 14, '700' if tb == tab else '500', C['ink'] if tb == tab else C['mute'], 'lm')
            if tb == '휴지통':
                cv.badge(x0 + 16 + tw_ - 36, yy + 9, '3', C['accL'], C['acc2'], 10)
        cx0 = x0 + 32 + tw_
        if not probe:
            cv.line([(cx0 - 12, ty), (cx0 - 12, y1 - 24)], C['line'], 1)
        box = (cx0 + 8, ty, x1 - 28, y1 - 24)
        _SBOX.update(top=y0, cx0=cx0 + 8, cx1=x1 - 28, cy=ty, tabs_end=ty + 7 * 46)
    else:
        # 세로: 탭을 위쪽 한 줄로 → 내용이 창 너비를 다 씀
        ty = y0 + 118
        cv.rect(x0 + 24, ty, x1 - 24, ty + 44, fill='#F1E9E6', r=22)
        ws = [cv.tw(tb, 14, '700') + (46 if tb == '휴지통' else 26) for tb in S0.SET_TABS]
        gap = (x1 - x0 - 56 - sum(ws)) / (len(ws) - 1)
        xx = x0 + 28
        for tb, w_ in zip(S0.SET_TABS, ws):
            on = tb == tab
            if on:
                cv.rect(xx, ty + 4, xx + w_, ty + 40, fill='#FFFFFF', r=18)
                cv.rect(xx + 12, ty + 36, xx + w_ - 12, ty + 39, fill=C['acc'], r=1.5)
            cv.t(xx + 13, ty + 22, tb, 14, '700' if on else '500', C['ink'] if on else C['mute'], 'lm')
            if tb == '휴지통':
                cv.badge(xx + w_ - 30, ty + 12, '3', C['accL'], C['acc2'], 10)
            xx += w_ + gap
        box = (x0 + 32, ty + 64, x1 - 32, y1 - 24)
        _SBOX.update(top=y0, cx0=x0 + 32, cx1=x1 - 32, cy=ty + 64, tabs_end=ty + 64)
    return box


def _field_v2(cv, x0, y, x1, label, value, sub=None):
    if cv.W > 1000:
        return _FIELD0(cv, x0, y, x1, label, value, sub)
    dy = -2 if sub else 0
    cv.t(x0, y + dy, label, 16, '500', C['ink'], 'lm')
    if sub:
        cv.t(x0, y + 21, sub, 12.5, '400', C['mute'], 'lm')
    if value is True or value is False:
        cv.toggle(x1 - 44, y - 13, value)
    elif isinstance(value, list):
        wd = sum(cv.tw(q, 13, '500') + 26 for q in value[0]) + 8
        cv.seg(x1 - wd, y - 16, value[0], value[1], h=32, size=13)
    elif value:
        cv.t(x1, y, value, 14, '500', C['mute'], 'rm')


def _group_v2(cv, x0, y, x1, title, n):
    if cv.W > 1000:
        return _GROUP0(cv, x0, y, x1, title, n)
    rh = 62
    cv.t(x0, y + 8, title, 13, '700', C['acc'], 'lm')
    cv.card(x0, y + 24, x1, y + 24 + n * rh, r=14, shadow=False, outline='#EFE6E4')
    for k in range(1, n):
        cv.line([(x0 + 16, y + 24 + k * rh), (x1 - 16, y + 24 + k * rh)], '#F1EAEA', 1)
    return [y + 24 + k * rh + rh / 2 for k in range(n)]


_FIELD0, _GROUP0 = S0.field, S0.group


def _content_bottom(cv):
    a = _np.asarray(cv.im).astype(int)
    bg = _np.array([int(C['dlg'][i:i + 2], 16) for i in (1, 3, 5)])
    x0, x1 = int(_SBOX['cx0'] * 2) - 20, int(_SBOX['cx1'] * 2) + 20
    y0 = int(_SBOX['cy'] * 2)
    reg = a[y0:, x0:x1]
    diff = (_np.abs(reg - bg).sum(axis=2) > 18).any(axis=1)
    rows = _np.nonzero(diff)[0]
    # 내용 아래에 따로 뜬 알림 띠(큰 빈 틈 뒤)는 창 높이에 넣지 않아요
    last = 0
    for r in rows:
        if last and r - last > 150:
            break
        last = r
    last = y0 + last
    return max(last / 2, _SBOX['tabs_end'])


def _settings_v2(name, tab, fixed_land=None):
    def fn(cv):
        land = cv.W > 1000
        if land and fixed_land:
            h = fixed_land
        else:
            pr = Cv(cv.W, cv.H)
            with patched(settings_shell=lambda c, t: _set_shell(c, t, None, True), field=_field_v2, group=_group_v2):
                S0.REG[name](pr)
            bot = _content_bottom(pr)
            h = bot - _SBOX['top'] + 28
        with patched(settings_shell=lambda c, t: _set_shell(c, t, h), field=_field_v2, group=_group_v2):
            S0.REG[name](cv)
    return fn


for _n, _t, _fl in [('설정_디자인', '디자인', None), ('설정_쓰기', '쓰기', 680), ('설정_쓰기도우미', '쓰기', None),
                    ('설정_구글계정', '구글 계정', None), ('설정_반복할일', '반복 할 일', None),
                    ('설정_저장백업', '저장·백업', None), ('설정_휴지통', '휴지통', None), ('설정_도움말진단', '도움말·진단', None)]:
    REGB[_n] = _settings_v2(_n, _t, _fl)


# ---------- 9회차: 빠른 메모함 아래 빈 곳 · 놓친 일정 설명 글자 · 사진 메뉴 하나로 ----------
@bscreen('상태_빠른메모함')
def b_inbox9(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.s_daily(cv)
    S0.dim(cv, 0.22)
    if land:
        x0, y0, x1, y1 = W - 410, 16, W - 16, H - 16
    else:
        x0, y0, x1, y1 = 16, H - 600, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 20, y0 + 36, '빠른 메모함', 18, '700', C['ink'], 'lm')
    cv.badge(x0 + 132, y0 + 26, '4', C['accL'], C['acc2'], 11)
    cv.iconbtn(x1 - 32, y0 + 36, 'x', r=16, fill='#FFFFFF')
    cv.rect(x0 + 16, y0 + 62, x1 - 16, y0 + 146, fill='#FFFFFF', r=14, outline=C['acc'], w=1.4)
    cv.t(x0 + 30, y0 + 80, '여기에 펜으로 바로 쓰기', 12, '400', C['faint'], 'lm')
    cv.hand(x0 + 30, y0 + 94, '우유, 계란, 빵', 28, C['ink'])
    memos = [('엄마 생일 선물 알아보기', '2시간 전'), ('책 「작은 습관」 메모', '어제'), ('블로그 주제: 아이패드 플래너', '어제'), ('세탁소 맡긴 코트', '3일 전')]
    yy = y0 + 160
    for txt, when in memos:
        cv.rect(x0 + 16, yy, x1 - 16, yy + 74, fill='#FFFFFF', r=14, outline='#EFE6E4')
        cv.hand(x0 + 28, yy + 6, txt, 24, C['ink'])
        cv.t(x0 + 30, yy + 56, when, 12, '400', C['mute'], 'lm')
        xx = x1 - 28
        for lab in ['내일 할 일로', '오늘에 붙이기']:
            wdt = cv.tw(lab, 12, '700') + 22
            xx -= wdt
            cv.pill(xx, yy + 42, lab, 12, '700', C['accLL'], C['acc2'], h=26, padx=11)
            xx -= 6
        yy += 82
    # 아래: 오늘 옮긴 메모 (되돌리기) + 끌어 놓기 도움말
    yy += 8
    cv.t(x0 + 20, yy, '오늘 옮긴 메모', 13, '700', C['acc'], 'lm')
    cv.t(x1 - 20, yy, '7일 뒤 사라져요', 12, '400', C['mute'], 'rm')
    yy += 16
    moved = [('장보기 목록', '12/14 데일리에 붙임'), ('택배 반품 접수', '오늘 할 일로')]
    if land:
        cv.rect(x0 + 16, yy, x1 - 16, yy + len(moved) * 52, fill='#FBF7F5', r=14, outline='#EFE6E4')
        for k, (txt, where) in enumerate(moved):
            ry = yy + 26 + k * 52
            if k:
                cv.line([(x0 + 30, ry - 26), (x1 - 30, ry - 26)], '#F1EAEA', 1)
            cv.hand(x0 + 28, ry - 18, txt, 22, C['faint'])
            cv.t(x0 + 160, ry + 1, '→ ' + where, 12, '500', C['mute'], 'lm')
            cv.t(x1 - 30, ry, '되돌리기', 12, '700', C['acc'], 'rm')
        yy += len(moved) * 52 + 14
    else:
        txt, where = moved[0]
        cv.rect(x0 + 16, yy, x1 - 16, yy + 48, fill='#FBF7F5', r=14, outline='#EFE6E4')
        cv.hand(x0 + 28, yy + 6, txt, 22, C['faint'])
        cv.t(x0 + 170, yy + 25, '→ ' + where + ' · 외 1개', 12, '500', C['mute'], 'lm')
        cv.t(x1 - 30, yy + 24, '되돌리기', 12, '700', C['acc'], 'rm')
        yy += 62
    cv.t((x0 + x1) / 2, min(yy + 4, y1 - 22), '메모를 길게 눌러 페이지에 바로 끌어 놓을 수도 있어요', 12, '400', C['mute'], 'mm')


@bscreen('상태_놓친일정')
def b_missed9(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17()):
        S0.s_daily(cv)
    g = S0.tl_geom(W, H)
    S0.tl_header(cv, g, '놓친 일 1개 옮기기')
    S0.tick(cv, g['R'] - 30, g['y'](7, 0) + 21, True)
    S0.tick(cv, g['R'] - 30, g['y'](13, 0) + 21, True)
    S0.missed_block(cv, g, 9, 30, 11, 0, '블로그 초안')
    ny = g['y'](14, 20)
    nx0 = g['gx'] + 10
    lab = '지난 일정은 ◯ 눌러 했음 표시'
    lw = cv.tw(lab, 12, '500') + 24
    cv.rect(nx0, ny + 5, nx0 + lw, ny + 29, fill='#FFFFFF', r=12, outline='#EADFDF')
    cv.t(nx0 + 12, ny + 17, lab, 12, '500', C['ink2'] if 'ink2' in C else C['mute'], 'lm')
    if not land:
        by0 = H - 120
        cv.card(40, by0, W - 40, by0 + 56, r=28, fill=C['ink'])
        cv.t(66, by0 + 28, '오전 9:30 블로그 초안을 놓쳤어요', 15, '700', '#FFFFFF', 'lm')
        cv.pill(W - 40 - 124, by0 + 11, '옮기기', 14, '700', '#FFFFFF', C['ink'], h=34)


@bscreen('상태_사진붙이기')
def b_photo9(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.s_daily(cv)
    fx0, fy0 = (820, 470) if land else (W - 330, 560)
    fw, fh = 250, 290
    cv.rect(fx0 + 4, fy0 + 6, fx0 + fw + 4, fy0 + fh + 6, fill='#E3D6D3', r=4)
    cv.rect(fx0, fy0, fx0 + fw, fy0 + fh, fill='#FFFFFF', r=4, outline='#EADFDC')
    S0.photo(cv, fx0 + 14, fy0 + 14, fx0 + fw - 14, fy0 + fh - 66)
    cv.hand(fx0 + 20, fy0 + fh - 56, '친구 생일 케이크', 24, C['ink'])
    cv.rect(fx0 + fw / 2 - 46, fy0 - 12, fx0 + fw / 2 + 46, fy0 + 14, fill='#F2B8C8')
    for k in range(6):
        cv.line([(fx0 + fw / 2 - 40 + k * 16, fy0 - 12), (fx0 + fw / 2 - 48 + k * 16, fy0 + 14)], '#F7CFDA', 3)
    ex0, ey0, ex1, ey1 = fx0 - 8, fy0 - 20, fx0 + fw + 8, fy0 + fh + 8
    cv.dash(ex0, ey0, ex1, ey0, C['acc'], 1.4)
    cv.dash(ex0, ey1, ex1, ey1, C['acc'], 1.4)
    for xx in (ex0, ex1):
        for yy0 in range(int(ey0), int(ey1), 8):
            cv.line([(xx, yy0), (xx, min(yy0 + 4, ey1))], C['acc'], 1.4)
    for cx, cy in [(ex0, ey0), (ex1, ey0), (ex0, ey1), (ex1, ey1)]:
        cv.circle(cx, cy, 7, '#FFFFFF', outline=C['acc'], w=1.6)
    # 돌리기 손잡이는 오른쪽 아래 모서리 밖으로 (메뉴 꼬리와 안 겹치게)
    cv.line([(ex1, ey1), (ex1 + 18, ey1 + 18)], C['acc'], 1.4)
    cv.iconbtn(ex1 + 24, ey1 + 24, 'redo', r=11, fill=C['acc'], fg='#FFFFFF')
    # 메뉴 하나: 위 줄 = 동작, 아래 줄 = 지금 고른 '틀'의 선택지
    labels = [('틀', True), ('자르기', False), ('테이프', False), ('맨 앞', False), ('지우기', False)]
    mw = sum(cv.tw(l, 14, '700') + 32 for l, _ in labels) + 18
    mh = 120
    mx = max(16, min(fx0 + fw / 2 - mw / 2, W - 16 - mw))
    my = ey0 - 14 - mh
    cv.card(mx, my, mx + mw, my + mh, r=20, fill='#FFFFFF', outline='#E3D8D6')
    ax = fx0 + fw / 2
    cv.d.polygon(cv.p(ax - 11, my + mh - 1, ax, my + mh + 10, ax + 11, my + mh - 1), fill='#FFFFFF', outline='#E3D8D6')
    cv.line([(ax - 10, my + mh - 1), (ax + 10, my + mh - 1)], '#FFFFFF', 2)
    xx = mx + 9
    for lab, sel in labels:
        xx = cv.pill(xx, my + 9, lab, 14, '700', C['ink'] if sel else '#FFFFFF',
                     '#FFFFFF' if sel else (C['sun'] if lab == '지우기' else C['ink']), h=36, padx=15) + 2
    cv.line([(mx + 14, my + 54), (mx + mw - 14, my + 54)], '#F1EAEA', 1)
    bw = (mw - 18 - 16) / 3
    for k, nm in enumerate(['폴라로이드', '둥근 모서리', '틀 없이']):
        bx = mx + 9 + k * (bw + 8)
        on = k == 0
        cv.rect(bx, my + 64, bx + bw, my + mh - 10, fill=C['accLL'] if on else '#FBF7F5', r=12,
                outline=C['acc'] if on else '#EFE6E4', w=1.4 if on else 1)
        cv.t(bx + bw / 2, my + 64 + (mh - 74) / 2, nm, 13, '700' if on else '500', C['ink'], 'mm')


# ---------- 10회차: 옛 머리·옛 도구 줄이 남은 화면을 새 머리 [<][오늘][>] + L17로 ----------
def _wrap_l17(name, hint=False):
    def fn(cv):
        with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=hint)):
            S0.REG[name](cv)
    return fn


for _n in ['플래너_월간계획', '상태_돌아왔을때', '상태_습관돌아보기', '상태_페이지한눈에']:
    REGB[_n] = _wrap_l17(_n)
# 휴지통 되살림 알림도 8회차 설정 창(세로 위쪽 탭 줄·내용 높이)으로
REGB['상태_휴지통되살림'] = _settings_v2('상태_휴지통되살림', '휴지통')


# ---------- 11회차: 백업 상태 점을 새 머리·L17 도구 줄 옆으로, 집중 모드 도구를 즐겨찾는 펜으로 ----------
DOTC_B = {'저장됨': C['green'], '저장 중': C['blue'], '오프라인': '#9A9496', '실패': '#C0392B'}


def status_dot(cv, dot='저장됨', on=False, y=62):
    # 도구 줄 오른쪽 끝에 백업 상태 점 (A41 내용 그대로, 자리만 새 배치에 맞춤)
    W = cv.W
    land = W > 1000
    lab = dot if land or dot != '저장됨' else dot
    dw = cv.tw(lab, 13, '700') + 42
    d1 = W - 16
    d0 = d1 - dw
    cv.rect(d0, y + 8, d1, y + 44, fill=C['accLL'] if on else '#FFFFFF', r=18, outline=C['acc'] if on else '#E5DAD7', w=1.5 if on else 1)
    cv.circle(d0 + 18, y + 26, 6, DOTC_B[dot])
    cv.t(d0 + 30, y + 26, lab, 13, '700', DOTC_B[dot] if dot != '저장됨' else C['ink'], 'lm')
    return d0, dw


def _day_base(cv, py0=126):
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar_v2(cv, '데일리')
    toolbar_l17(cv, 62, hint=False)
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    daily_paper_v2(cv, px0, py0, px1, H + 600)
    if land:
        S0.side_arrows(cv, py0, H, px0, px1)


@bscreen('상태_백업상태점')
def b_backupdot(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    _day_base(cv)
    S0.dim(cv, 0.12)
    d0, dw = status_dot(cv, '저장됨', True)
    pw, ph = (400, 524) if land else (420, 524)
    x0 = W - 16 - pw
    y0 = 124
    cv.card(x0, y0, x0 + pw, y0 + ph, r=20, fill='#FFFFFF')
    ax = d0 + dw / 2
    cv.d.polygon(cv.p(ax, y0 - 10, ax - 11, y0 + 1, ax + 11, y0 + 1), fill='#FFFFFF')
    cv.t(x0 + 22, y0 + 32, '백업 상태', 18, '700', C['ink'], 'lm')
    cv.circle(x0 + 30, y0 + 66, 6, C['green'])
    cv.t(x0 + 44, y0 + 66, '마지막 백업 오늘 오후 2:17 · 3분 전', 14, '500', C['ink'], 'lm')
    cv.t(x0 + 44, y0 + 90, '구글 드라이브 · 페이지 412장', 13, '500', C['mute'], 'lm')
    cv.rect(x0 + 22, y0 + 112, x0 + pw - 22, y0 + 156, fill=C['ink'], r=14)
    cv.t(x0 + pw / 2, y0 + 134, '지금 백업', 15, '700', '#FFFFFF', 'mm')
    yy = y0 + 188
    cv.t(x0 + 22, yy, '최근 기록', 14, '700', C['acc2'], 'lm')
    cv.t(x0 + pw - 22, yy, '문제만 보기', 13, '500', C['acc'], 'rm')
    rows = [('2:17', '페이지 3장 백업됨', C['green'], C['ink']), ('1:05', '페이지 1장 백업됨', C['green'], C['ink']),
            ('11:42', '다시 시도해서 백업됨', C['green'], C['ink']), ('11:40', '연결이 끊겨 다시 시도했어요', '#C0392B', '#A8323A')]
    for i, (t_, txt, dc, fc) in enumerate(rows):
        cy = yy + 34 + i * 36
        cv.circle(x0 + 28, cy, 4, dc)
        cv.t(x0 + 42, cy, t_, 13, '700', C['mute'], 'lm')
        cv.t(x0 + 98, cy, txt, 14, '500', fc, 'lm')
    yy += 34 + 4 * 36
    cv.line([(x0 + 20, yy), (x0 + pw - 20, yy)], '#EFE6E4', 1)
    for i, lab in enumerate(['지운 페이지 (휴지통)', '이전 버전']):
        cy = yy + 28 + i * 40
        cv.t(x0 + 22, cy, lab, 14, '500', C['ink'], 'lm')
        cv.chev(x0 + pw - 30, cy, 'r', 5, C['mute'], 1.6)
    ly = y0 + ph - 38
    cv.rect(x0 + 12, ly - 16, x0 + pw - 12, ly + 22, fill=C['accLL'], r=12)
    x = x0 + 26
    for k, v in DOTC_B.items():
        cv.circle(x, ly + 3, 5, v)
        x = cv.t(x + 10, ly + 3, k, 12.5, '500', C['ink'], 'lm') + 18


@bscreen('상태_오프라인띠')
def b_offline(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    _day_base(cv, 182)
    status_dot(cv, '오프라인')
    cv.rect(16, 124, W - 16, 170, fill='#ECE8E7', r=14)
    cv.circle(38, 147, 6, '#9A9496')
    cv.t(54, 147, '오프라인이에요. 이 기기에는 저장돼 있고, 연결되면 백업해요.' if land else '오프라인 · 이 기기에 저장돼 있어요. 연결되면 백업해요', 14, '500', C['ink'], 'lm')
    cv.t(W - 34, 147, '닫기', 13, '700', C['mute'], 'rm')


@bscreen('상태_백업실패띠')
def b_backupfail(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    _day_base(cv)
    status_dot(cv, '실패')
    bw = 660 if land else W - 48
    bx0 = (W - bw) / 2
    by0 = H - (112 if land else 150)
    cv.card(bx0, by0, bx0 + bw, by0 + 74, r=18, fill='#FCEDEC', outline='#E7B5B0')
    cv.circle(bx0 + 26, by0 + 25, 7, '#C0392B')
    cv.t(bx0 + 42, by0 + 25, '하루 넘게 백업하지 못했어요', 15, '700', '#A8323A', 'lm')
    cv.t(bx0 + 42, by0 + 52, '마지막 백업 어제 오후 1:10 · 드라이브 공간이 부족해요', 13, '500', '#A8323A', 'lm')
    cv.pill(bx0 + bw - 222, by0 + 21, '다시 시도', 13, '700', '#C0392B', '#FFFFFF', h=32)
    cv.pill(bx0 + bw - 114, by0 + 21, '공간 확인', 13, '700', '#FFFFFF', '#A8323A', h=32, outline='#E7B5B0')


@bscreen('상태_집중모드')
def b_focus(cv):
    # 집중 중 작은 도구: 즐겨찾는 펜 5칸(L17과 같은 칸) + 지우개 + 실행 취소 + 집중 끝내기
    W, H = cv.W, cv.H
    land = W > 1000
    cv.rect(0, 0, W, H, fill='#EFE3E0')
    px0, px1 = (110, W - 110) if land else (24, W - 24)
    daily_paper_v2(cv, px0, 76, px1, H + 600)
    sz = 34
    ew = cv.tw('집중 끝내기', 13, '700') + 28
    bw = 14 + 5 * (sz + 6) + 8 + 2 * 38 + 10 + ew + 10
    bx1 = W - 16
    bx0 = bx1 - bw
    cv.rect(bx0, 12, bx1, 64, fill=C['cream'], r=26, outline='#EFE3DC')
    x = bx0 + 14
    for i, f in enumerate(FAV):
        fav_slot(cv, x, 38 - sz / 2, sz, f, sel=(i == 1))
        x += sz + 6
    x += 2
    cv.line([(x, 25), (x, 51)], '#E1D3CC', 1.2)
    x += 8
    cv.iconbtn(x + 19, 38, 'eraser', r=0, fill=None)
    cv.iconbtn(x + 57, 38, 'undo', r=0, fill=None)
    x += 86
    cv.pill(x, 22, '집중 끝내기', 13, '700', C['ink'], '#FFFFFF', h=32)
    cv.t(20, 38, '집중 중 · 24분', 13, '700', C['acc2'], 'lm')
    cv.t(20, 58, '화면 위쪽을 쓸어내리면 메뉴가 잠깐 나와요', 12, '400', C['mute'], 'lm') if land else None



# ---------- 13회차: 분할 화면(반쪽·좁은 창)도 새 머리 [<][오늘][>] + L17 도구 ----------
def compact_app_v2(w, H, narrow=False):
    c = Cv(w, H)
    tight = w < 360
    c.iconbtn(26 if tight else 30, 34, 'back', r=18 if tight else 20)
    tc, x = datenav(c, 50 if tight else 56, 14, h=40, small=True)
    pw = c.tw('데일리', 14, '700') + (36 if tight else 46)
    c.rect(x + 8, 14, x + 8 + pw, 54, fill='#FFFFFF', r=12, outline=C['acc'], w=1.5)
    c.t(x + 22, 34, '데일리', 14, '700', C['acc2'], 'lm')
    c.chev(x + pw - 6, 33, 'd', 4, C['acc2'], 1.6)
    c.iconbtn(w - 26 if tight else w - 30, 34, 'more', r=16 if tight else 20)
    if not narrow:
        c.iconbtn(w - 76, 34, 'panel', r=20)
        # L17 한 줄: 도구 5개(글자 없이) · 즐겨찾는 펜 3칸 · [더보기]
        y = 62
        c.rect(12, y, w - 12, y + 52, fill=C['cream'], r=26, outline='#EFE3DC')
        bx = 22
        tools = ['pen', 'hl', 'eraser', 'lasso', 'undo']
        for k, kind in enumerate(tools):
            cx = bx + 21
            if k == 0:
                c.rect(bx, y + 7, bx + 42, y + 45, fill='#FFFFFF', r=19, outline=C['acc'], w=1.5)
                c.pen(cx, y + 26, 'ball', FAV[1][2], 0.9)
            elif kind == 'hl':
                c.pen(cx, y + 26, 'hl', C['yellow'], 0.85)
            else:
                c.iconbtn(cx, y + 26, kind, r=0, fill=None)
            bx += 44
        bx += 6
        c.line([(bx, y + 13), (bx, y + 39)], '#E1D3CC', 1.2)
        bx += 10
        sz = 34
        mw = c.tw('더보기', 13, '700') + 40
        nf = max(0, min(3, int((w - 22 - mw - 8 - bx + 6) // (sz + 6))))
        for i in [1, 0, 2][:nf]:   # 지금 쓰는 펜(파랑)이 먼저
            fav_slot(c, bx, y + 26 - sz / 2, sz, FAV[i], sel=(i == 1))
            bx += sz + 6
        c.rect(w - 22 - mw, y + 10, w - 22, y + 42, fill='#FFFFFF', r=16, outline='#E3D5D5')
        c.t(w - 22 - mw + 14, y + 26, '더보기', 13, '700', C['acc2'], 'lm')
        c.chev(w - 22 - 16, y + 25, 'd', 4, C['acc2'], 1.6)
        top = 126
    else:
        top = 66
    S0.narrow_daily(c, 10, top, w - 10, H - (112 if narrow else 0), two=(not narrow and w >= 500))
    if narrow:
        # 아래 떠 있는 막대: 같은 L17 도구 5개 + 더 보기(즐겨찾는 펜·도장·자 등)
        bw = w - 32
        bx0, by0 = 16, H - 84
        c.card(bx0, by0, bx0 + bw, by0 + 58, r=29, fill=C['ink'])
        xx = bx0 + 12
        for k, kind in enumerate(['pen', 'hl', 'eraser', 'lasso', 'undo']):
            cx = xx + 20
            if k == 0:
                c.circle(cx, by0 + 29, 20, '#4A3F42')
                c.pen(cx, by0 + 29, 'ball', '#FFFFFF', 0.9)
                c.circle(cx + 13, by0 + 41, 5, FAV[1][2], outline='#FFFFFF', w=1.4)
            elif kind == 'hl':
                c.pen(cx, by0 + 29, 'hl', C['yellow'], 0.8)
            else:
                c.iconbtn(cx, by0 + 29, kind, r=0, fill=None, fg='#FFFFFF')
            xx += 42
        if tight:
            c.iconbtn(bx0 + bw - 28, by0 + 29, 'more', r=17, fill='#FFFFFF')
        else:
            mw = c.tw('더 보기', 13, '700') + 28
            c.pill(bx0 + bw - mw - 12, by0 + 13, '더 보기', 13, '700', '#FFFFFF', C['ink'], h=32)
    return c.im


@bscreen('상태_분할화면반쪽')
def b_split_half(cv):
    W, H = cv.W, cv.H
    aw = W // 2 - 5
    cv.im.paste(compact_app_v2(aw, H), (0, 0))
    cv.d = S0._Dr.Draw(cv.im)
    S0.divider(cv, aw + 5, H)
    S0.other_app(cv, aw + 10, W, H)
    S0.note_card(cv, aw + 34, H - 190, W - 24, ['플래너 탭 5개 → [데일리] 한 칸 메뉴', '도구 5개는 글자 없이, 즐겨찾는 펜 3칸', '나머지 펜·도장은 [더보기]'], '반쪽 창일 때')


@bscreen('상태_분할화면좁은창')
def b_split_narrow(cv):
    W, H = cv.W, cv.H
    aw = 375 if W > 1000 else 320
    S0.other_app(cv, 0, W - aw - 10, H)
    S0.divider(cv, W - aw - 5, H)
    cv.im.paste(compact_app_v2(aw, H, narrow=True), (int((W - aw) * S), 0))
    cv.d = S0._Dr.Draw(cv.im)
    S0.note_card(cv, 24, H - 190, W - aw - 34, ['종이만 남기고 도구 5개는 아래 막대로', '더 보기에 즐겨찾는 펜·도장·자', '창을 넓히면 원래 배치로 돌아가요'], '좁은 창일 때')



# ---------- 13회차: 월간 계획 세로 작은 글씨 ----------
def b_mplan(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        px0, py0, px1 = planner_page(cv, '월간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 56, '12', 64, 'serif', C['acc'], 'lm')
    cv.t(L + 86, py0 + 40, 'December 2026', 26, 'serifi', C['ink'], 'lm')
    cv.t(L + 88, py0 + 72, '월간 계획', 14, '500', C['mute'], 'lm')
    xx = R
    for w in ['W53', 'W52', 'W51', 'W50', 'W49']:
        xx = xx - cv.tw(w, 12, '700') - 18
        cv.pill(xx, py0 + 40, w, 12, '700', C['accL'] if w == 'W51' else '#F6F1F0', C['acc2'], h=26, padx=9)
        xx -= 6
    gy = py0 + 108
    cw = (R - L) / 7
    cv.rect(L, gy, R, gy + 30, fill=C['accLL'])
    for i, dn in enumerate(DOW):
        cv.t(L + i * cw + cw / 2, gy + 15, dn, 13, '700', C['sun'] if i == 0 else C['sat'] if i == 6 else C['acc2'], 'mm')
    rh = (H - 40 - gy - 30) / 6
    ds = 13 if land else 15           # 날짜 글씨 (전 12)
    hs = 20 if land else 22           # 손글씨 (전 19 / 17)
    plans = {1: ['월세'], 4: ['보고서 1차'], 15: ['치과 3시'], 18: ['친구 생일', '케이크'], 22: ['연차'], 25: ['파티'], 31: ['한 해 정리']}
    for i, (dd, mm) in enumerate(dec_cells()):
        r, c = divmod(i, 7)
        cx0, cy0 = L + c * cw, gy + 30 + r * rh
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rh, outline='#EDE5E5')
        # 쓰는 줄 (아주 옅게): 빈 칸이 넓어 보이지 않게, 손글씨 자리를 보여 줌
        for k in range(5):
            ly = cy0 + 30 + k * (hs + 6) + hs + 2
            if ly < cy0 + rh - 8:
                cv.line([(cx0 + 8, ly), (cx0 + cw - 8, ly)], '#F3EDED', 1)
        col = C['sun'] if c == 0 or (dd == 25 and mm == 12) else C['sat'] if c == 6 else C['ink']
        if mm != 12:
            col = '#B3A6A8'
        if dd == 14 and mm == 12:
            cv.circle(cx0 + 18, cy0 + 18, 13, C['acc'])
            cv.t(cx0 + 18, cy0 + 18, '14', ds - 1, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx0 + 9, cy0 + 18, str(dd), ds, '500', col, 'lm')
        if mm == 12 and dd in plans:
            for k, txt in enumerate(plans[dd]):
                cv.hand(cx0 + 8, cy0 + 30 + k * (hs + 6), txt, hs, C['acc2'] if dd in (15, 18, 25) else C['ink'])


REGB['플래너_월간계획'] = b_mplan


# ---------- 14회차: 설정 창 위에 뜨는 팝업도 새 설정 창(8회차)으로, 놓친 일 옮기기 도구 줄 L17 ----------
def _settings_pop(name, base, tab):
    # 팝업 밑 설정 창 높이는 팝업 없이 밑 화면만 그려 재요
    def fn(cv):
        pr = Cv(cv.W, cv.H)
        with patched(settings_shell=lambda c, t: _set_shell(c, t, None, True), field=_field_v2, group=_group_v2):
            S0.REG[base](pr)
        h = _content_bottom(pr) - _SBOX['top'] + 28
        with patched(settings_shell=lambda c, t: _set_shell(c, t, h), field=_field_v2, group=_group_v2):
            S0.REG[name](cv)
    return fn


REGB['상태_휴지통여러개'] = _settings_v2('상태_휴지통여러개', '휴지통')
REGB['팝업_영구삭제확인'] = _settings_pop('팝업_영구삭제확인', '상태_휴지통여러개', '휴지통')
REGB['팝업_가져오기겹침'] = _settings_pop('팝업_가져오기겹침', '설정_저장백업', '저장·백업')
REGB['팝업_획사라짐도움말'] = _settings_v2('팝업_획사라짐도움말', '도움말·진단')


@bscreen('팝업_놓친일옮기기')
def b_movemissed(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        S0.REG['팝업_놓친일옮기기'](cv)


if __name__ == '__main__':
    names = sys.argv[1:] or list(REGB)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REGB[n](cv)
            cv.save(f'{OUT}{n}_{suf}_v2.png')
            print('ok', n, suf)
