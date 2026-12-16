# 학습 교훈 D: 디자인학습 채널 교훈(18차~)을 화면으로 반영
# 실행: python3 screens_d.py [이름 ...] → screens/full/이름_가로_L.png, 이름_세로_L.png
# screens.py / screens_b.py 는 읽기만 (import)
import sys
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from screens_b import *  # noqa  (pd 부품 + B의 [<][오늘][>]·L17 도구 줄)
import screens_b as SB
from PIL import Image

REGD = {}


def dscreen(name):
    def deco(fn):
        REGD[name] = fn
        return fn
    return deco


def dim_all(cv, a=0.32):
    ov = Image.new('RGB', cv.im.size, '#2A2224')
    cv.im.paste(Image.blend(cv.im, ov, a))
    cv.d = ImageDraw.Draw(cv.im)


def mark(cv, x, y, st, sz=16):
    # 할 일 상태: 0 할 일 · 1 진행 중 · 2 완료 · 3 미룸(→)
    x1, y1 = x + sz, y + sz
    if st == 2:
        cv.rect(x, y, x1, y1, fill=C['acc'], outline=C['acc'], r=4, w=1.3)
        cv.line([(x + 4, y + sz * .52), (x + sz * .42, y + sz * .74), (x + sz * .8, y + sz * .28)], '#FFFFFF', 1.8)
    elif st == 1:
        cv.rect(x, y, x1, y1, fill='#FFFFFF', outline=C['acc'], r=4, w=1.3)
        cv.rect(x + 2, y + 2, x + sz / 2, y1 - 2, fill=C['acc'], r=2)
    elif st == 3:
        cv.rect(x, y, x1, y1, fill='#FFFFFF', outline=C['faint'], r=4, w=1.3)
        cv.t(x + sz / 2, y + sz / 2, '→', 11, '700', C['mute'], 'mm')
    else:
        cv.rect(x, y, x1, y1, fill='#FFFFFF', outline=C['acc'], r=4, w=1.3)


# ---------- L18 주간 홈 머리: [← 뒤로][마지막으로 쓴 쪽] · [<][오늘][>] · 제목 · [하루][주간][월간] ----------
def week_header_d(cv, mode=1, back_on=False):
    W = cv.W
    land = W > 1000
    x = 16
    if land:
        x = cv.pill(x, 15, '← 뒤로', 14, '700', '#FFFFFF', C['ink'], h=40, padx=14, outline='#E3D5D5') + 6
        lw = cv.tw('마지막으로 쓴 쪽', 13, '700') + cv.tw('12/14 데일리', 11, '500') + 48
        cv.rect(x, 15, x + lw, 55, fill=C['accLL'], r=20, outline=C['acc'], w=1.2)
        cv.pen(x + 18, 35, 'ball', C['blue'], 0.7)
        e = cv.t(x + 32, 35, '마지막으로 쓴 쪽', 13, '700', C['acc2'], 'lm')
        cv.t(e + 6, 35, '12/14 데일리', 11, '500', C['mute'], 'lm')
        x += lw + 12
    else:
        cv.iconbtn(36, 35, 'back', r=20)
        x = 62
        lw = cv.tw('마지막 쪽', 12, '700') + 40
        cv.rect(x, 15, x + lw, 55, fill=C['accLL'], r=20, outline=C['acc'], w=1.2)
        cv.pen(x + 16, 35, 'ball', C['blue'], 0.6)
        cv.t(x + 28, 35, '마지막 쪽', 12, '700', C['acc2'], 'lm')
        x += lw + 8
    small = not land
    tc, x = datenav(cv, x, 15, 40, small)
    cv._today_x = tc
    ttl = 'W51 · 12월 14–20일' if land else 'W51 14–20일'
    fs = 15 if land else 13
    tw_ = cv.tw(ttl, fs, '700') + (40 if land else 38)
    cv.rect(x + 8, 15, x + 8 + tw_, 55, fill='#FFFFFF', r=14, outline='#E3D5D5')
    cv.t(x + 20, 35, ttl, fs, '700', C['ink'], 'lm')
    cv.chev(x + 8 + tw_ - 15, 36, 'd', 4, C['acc'], 1.6)
    x += tw_ + 16
    # 하루·주간·월간 세 칸
    items = ['하루', '주간', '월간']
    wds = [cv.tw(s, 15, '700') + (30 if land else 22) for s in items]
    sx0 = x
    cv.rect(sx0, 15, sx0 + sum(wds) + 8, 55, fill=C['seg'], r=20)
    xx = sx0 + 4
    for i, (s_, wd) in enumerate(zip(items, wds)):
        if i == mode:
            cv.rect(xx, 19, xx + wd, 51, fill=C['acc'], r=16)
        cv.t(xx + wd / 2, 35, s_, 15, '700', '#FFFFFF' if i == mode else C['mute'], 'mm')
        xx += wd
    cv._seg = (sx0, xx + 4)
    xx += 12
    # 로드맵·연간·회고는 [보기 ⌄] 안으로
    if land:
        bw = cv.tw('보기', 13, '500') + 40
        cv.rect(xx, 19, xx + bw, 51, fill='#FFFFFF', r=16)
        cv.t(xx + 14, 35, '보기', 13, '500', C['ink'], 'lm')
        cv.chev(xx + bw - 15, 35, 'd', 4, C['ink'], 1.5)
    gx = W - 32
    cv.iconbtn(gx, 35, 'gear', r=20, fill=None)
    cv.iconbtn(gx - 42, 35, 'search', r=20, fill=None)


DAYS = [('MON · 월', 14), ('TUE · 화', 15), ('WED · 수', 16), ('THU · 목', 17), ('FRI · 금', 18), ('SAT · 토', 19), ('SUN · 일', 20)]
# 하루 쪽에서 체크한 할 일 (상태) → 주간 칸에 모임
GATHER = {14: [('블로그 글 마무리', 2), ('치과 예약 전화', 1), ('운동 30분', 0), ('보고서 표 고치기', 3)],
          15: [('치과 3시', 0)], 17: [('보고서 회의', 0), ('자료 출력', 0)], 18: [('케이크 픽업', 0)], 20: [('대청소', 0)]}
NOTES = {14: ['물 많이!'], 15: ['우산 챙기기'], 18: ['친구 생일']}


def week_home(cv, toast=True, callouts=True):
    W, H = cv.W, cv.H
    land = W > 1000
    week_header_d(cv, 1)
    toolbar_l17(cv, 62, tool=0, fav=1, hint=False)
    tb_end = cv._tb['end']
    if toast:
        msg = '앱을 열면 오늘이 든 주간이 바로 보여요' if land else '열면 이번 주가 바로'
        tx0 = tb_end + 14
        tw_ = cv.tw(msg, 12, '500') + cv.tw('바꾸기 ›', 12, '700') + 46
        cv.rect(tx0, 70, tx0 + tw_, 106, fill=C['ink'], r=18)
        e = cv.t(tx0 + 16, 88, msg, 12, '500', '#FFFFFF', 'lm')
        cv.t(e + 12, 88, '바꾸기 ›', 12, '700', '#F3B9C8', 'lm')
        cv._toast = (tx0, tx0 + tw_)
    x0, y0, x1, y1 = 16, 124, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    # 이번 주 목표 띠 (A27 유지)
    gy0 = y0 + 10
    cv.rect(x0 + 10, gy0, x1 - 10, gy0 + 42, fill=C['accLL'], r=12)
    cv.t(x0 + 24, gy0 + 21, '이번 주 목표', 12, '700', C['acc2'], 'lm')
    goals = [('블로그 글 2편', True), ('치과 다녀오기', False), ('대청소', False)]
    gx = x0 + 116
    gw = (x1 - 10 - gx - 10) / 3
    for k, (g, done) in enumerate(goals):
        bx = gx + k * gw
        mark(cv, bx + 4, gy0 + 13, 2 if done else 0, 16)
        cv.hand(bx + 28, gy0 + 4, g, 20, C['faint'] if done else C['ink'])
    # 다음 주로 넘길 일 칸
    bh = 96 if land else 104
    by0 = y1 - 10 - bh
    cv.rect(x0 + 10, by0, x1 - 10, by0 + bh, fill='#FFF6EA', r=12, outline='#E9B77A', w=1.3)
    cv.t(x0 + 26, by0 + 24, '다음 주로 넘길 일', 14, '700', '#9A5A12', 'lm')
    cv.t(x0 + 26, by0 + 48, '못 끝낸 일을 여기로 끌어 놓으면' if not land else '못 끝낸 일을 여기로 끌어 놓으면 다음 주 첫날(12/21 월)로 넘어가요', 12, '400', '#8A6A44', 'lm')
    if not land:
        cv.t(x0 + 26, by0 + 68, '다음 주 첫날(12/21 월)로 넘어가요', 12, '400', '#8A6A44', 'lm')
    # 넘긴 항목 카드
    ix0 = x0 + (560 if land else 330)
    iw = 190
    iy = by0 + (28 if land else 30)
    cv.card(ix0, iy, ix0 + iw, iy + 44, r=10, fill='#FFFFFF', outline='#E9B77A')
    mark(cv, ix0 + 12, iy + 14, 3, 16)
    cv.hand(ix0 + 36, iy + 6, '보고서 표 고치기', 21, C['ink'])
    cv.pill(ix0 + iw + 10, iy + 9, '12/21 월로', 11, '700', '#F4D8B3', '#7A4A10', h=26, padx=9)
    # 빈 자리 (점선)
    ex0 = ix0 + iw + 110
    if ex0 + 150 < x1 - 20:
        dx1 = min(ex0 + 190, x1 - 24)
        for (a, b, c2, d2) in [(ex0, iy, dx1, iy), (dx1, iy, dx1, iy + 44), (dx1, iy + 44, ex0, iy + 44), (ex0, iy + 44, ex0, iy)]:
            cv.dash(a, b, c2, d2, '#E0B784', 1.2, 5, 4)
        cv.t((ex0 + dx1) / 2, iy + 22, '여기로 끌어 놓기', 12, '500', '#B9915F', 'mm')
    cv._carry = (ix0, iy)
    # 요일 칸
    cy_top = gy0 + 52
    cols, rows = (7, 1) if land else (4, 2)
    cw = (x1 - x0 - 20) / cols
    rhh = (by0 - 10 - cy_top) / rows
    cells = {}
    for i, (lab, dd) in enumerate(DAYS):
        r, c = divmod(i, cols)
        cx0 = x0 + 10 + c * cw
        cy0 = cy_top + r * rhh
        today = dd == 14
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'] if today else '#FFFFFF', outline=C['acc'] if today else '#EADFDF', w=1.6 if today else 1)
        cv.t(cx0 + 12, cy0 + 18, lab, 10, '700', C['acc'], 'lm')
        cv.t(cx0 + 12, cy0 + 46, str(dd), 30, 'serif', C['acc'] if today else C['sun'] if dd == 20 else C['ink'], 'lm')
        if today:
            cv.badge(cx0 + 54, cy0 + 36, '오늘', C['acc'], '#FFFFFF', 10)
        # 하루 쪽으로 확대 단추
        cv.circle(cx0 + cw - 20, cy0 + 22, 12, '#FFFFFF', outline='#E3D5D5')
        cv.chev(cx0 + cw - 19, cy0 + 22, 'r', 4, C['acc'], 1.6)
        ly = cy0 + 70
        cv.line([(cx0, ly), (cx0 + cw, ly)], C['acc'] if today else C['line'], 2 if today else 1)
        g = GATHER.get(dd, [])
        gy = ly + 8
        if g:
            gh = 14 + 30 * len(g)
            cv.rect(cx0 + 6, gy, cx0 + cw - 6, gy + gh + 6, fill='#FBF3F5' if not today else '#FFFFFF', r=8)
            cv.t(cx0 + 14, gy + 10, '하루 쪽에서', 10, '700', C['faint'], 'lm')
            for k, (tx, st) in enumerate(g):
                ry = gy + 20 + k * 30
                mark(cv, cx0 + 14, ry + 5, st, 15)
                maxw = cw - 50
                s_ = tx
                while cv.tw(s_, 19, 'pen') > maxw and len(s_) > 2:
                    s_ = s_[:-1]
                cv.hand(cx0 + 36, ry - 1, s_, 19, C['faint'] if st in (2, 3) else C['ink'])
                if st == 2:
                    cv.line([(cx0 + 36, ry + 13), (cx0 + 36 + cv.tw(s_, 19, 'pen'), ry + 13)], C['faint'], 1.2)
            gy += gh + 14
        # 손글씨 줄
        k = 0
        lyy = gy + 4
        while lyy + 30 < cy0 + rhh - 6:
            lyy += 30
            cv.line([(cx0 + 1, lyy), (cx0 + cw - 1, lyy)], '#F0E9E9', 1)
            if dd in NOTES and k < len(NOTES[dd]):
                cv.hand(cx0 + 12, lyy - 28, NOTES[dd][k], 20, C['blue'])
            k += 1
        cells[dd] = (cx0, cy0, cx0 + cw, cy0 + rhh, gy)
    if not land:
        cx0 = x0 + 10 + 3 * cw
        cy0 = cy_top + rhh
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'], outline='#EADFDF')
        cv.t(cx0 + 14, cy0 + 22, '이번 주 메모', 13, '700', C['acc2'], 'lm')
        cv.hand(cx0 + 14, cy0 + 40, '일찍 자기', 21)
    cv._cells = cells
    cv._cw = cw
    if callouts:
        c14 = cells[14]
        num(cv, c14[2] - 20, c14[1] + 50, 1)  # 확대 단추
        num(cv, c14[2] - 20, c14[4] - 14 if False else c14[1] + 88, 2, r=10)  # 모임
        num(cv, cv._carry[0] - 16, cv._carry[1] + 22, 3)
        num(cv, cv._seg[0] + 4, 14, 4, r=9)
        items = ['요일 칸 › 를 누르면 그날 하루 쪽으로', '하루 쪽에서 체크한 할 일이 여기 모여요',
                 '못 끝낸 일은 다음 주로 넘길 일 칸에', '하루 · 주간 · 월간 한 번에 바꾸기']
        if land:
            a = cells[16]
            b = cells[17]
            legend(cv, a[0] + 8, H - 16 - 10 - bh - 18 - 176, b[2] + cw * 0.85, '주간 화면에서 하는 일', items)
        else:
            a = cells[19]
            b = cells[20]
            legend(cv, a[0] + 8, a[3] - 190, b[2] - 8, '주간 화면에서 하는 일', items)


@dscreen('상태_주간홈')
def d_weekhome(cv):
    week_home(cv)


# ---------- 앱을 열 때 · 주 시작 요일 · 모아 보기 설정 ----------
@dscreen('팝업_처음열때')
def d_openset(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    week_home(cv, toast=True, callouts=False)
    tx0, tx1 = cv._toast
    dim_all(cv, 0.30)
    dw = 520 if land else 500
    dx0 = (tx0 + tx1) / 2 - dw / 2 if land else (W - dw) / 2
    dx0 = min(max(16, dx0), W - 16 - dw)
    dy0 = 120
    dh = 636
    cv.card(dx0, dy0, dx0 + dw, dy0 + dh, r=22, fill=C['dlg'])
    # 꼬리 (토스트 쪽)
    ax = min(max((tx0 + tx1) / 2, dx0 + 40), dx0 + dw - 40)
    cv.d.polygon(cv.p(ax - 12, dy0, ax, dy0 - 14, ax + 12, dy0), fill=C['dlg'])
    L, R = dx0 + 26, dx0 + dw - 26
    cv.t(L, dy0 + 34, '앱을 열 때', 20, '700', C['ink'], 'lm')
    cv.pill(R - 70, dy0 + 18, '완료', 14, '700', C['acc'], '#FFFFFF', h=34, padx=18)
    y = dy0 + 66
    opts = [('오늘이 든 주간', '이번 주 7일과 넘길 일을 한눈에', True, 'week'),
            ('마지막으로 쓴 쪽', '지금은 12/14 데일리 · 오후 2:20', False, 'pen'),
            ('오늘 하루 쪽', '데일리 한 장부터', False, 'day')]
    for lab, sub, on, ic in opts:
        cv.rect(L, y, R, y + 68, fill='#FFFFFF', r=14, outline=C['acc'] if on else '#E8DCDC', w=1.6 if on else 1)
        # 작은 미리보기
        px, py = L + 14, y + 14
        cv.rect(px, py, px + 52, py + 40, fill=C['accLL'], r=6, outline='#E6D3D8')
        if ic == 'week':
            for k in range(7):
                cv.rect(px + 4 + k * 6.6, py + 8, px + 9 + k * 6.6, py + 34, fill=C['acc'] if k == 0 else '#E6D3D8', r=1)
        elif ic == 'pen':
            cv.pen(px + 26, py + 20, 'ball', C['blue'], 0.8)
        else:
            cv.t(px + 26, py + 20, '14', 18, 'serif', C['acc'], 'mm')
        cv.t(px + 68, y + 24, lab, 16, '700', C['ink'], 'lm')
        cv.t(px + 68, y + 47, sub, 12, '400', C['mute'], 'lm')
        cv.circle(R - 24, y + 34, 11, '#FFFFFF', outline=C['acc'] if on else '#C9BABB', w=1.6)
        if on:
            cv.circle(R - 24, y + 34, 6, C['acc'])
        y += 78
    y += 8
    cv.line([(L, y), (R, y)], '#E8DEDC', 1)
    y += 26
    cv.t(L, y, '주 시작 요일', 15, '700', C['ink'], 'lm')
    cv.seg(R - 150, y - 17, ['일요일', '월요일'], 1, h=34, size=13)
    y += 24
    cv.t(L, y + 8, '주간 칸과 달력의 첫 칸이 이 요일로 바뀌어요', 12, '400', C['mute'], 'lm')
    y += 34
    cv.line([(L, y), (R, y)], '#E8DEDC', 1)
    y += 26
    cv.t(L, y, '주간 칸에 모아 보기', 15, '700', C['ink'], 'lm')
    rows_ = [('하루 쪽에서 체크한 할 일', True), ('끝낸 일(✓)도 흐리게 보이기', True), ('다음 주로 넘길 일 칸', True)]
    y += 22
    for lab, on in rows_:
        cv.t(L, y + 18, lab, 14, '500', C['ink'], 'lm')
        cv.toggle(R - 44, y + 5, on)
        y += 40
    # 상태 표시 안내
    y += 4
    cv.rect(L, y, R, y + 40, fill='#FFFFFF', r=10, outline='#EADFDF')
    xx = L + 14
    for st, lab in [(0, '할 일'), (1, '진행 중'), (3, '미룸'), (2, '완료')]:
        mark(cv, xx, y + 12, st, 16)
        xx = cv.t(xx + 22, y + 20, lab, 12, '500', C['mute'], 'lm') + 16
    cv.t(R - 12, y + 20, '네모를 누를 때마다 바뀜', 11, '400', C['faint'], 'rm')


# ---------- 쪽 사이 링크를 따라간 뒤 돌아오는 길 ----------
@dscreen('상태_돌아오는길')
def d_return(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=lambda c, y=62, cur=0: toolbar_l17(c, y, hint=False)):
        s_daily(cv)
    # 뒤로 단추 강조
    cv.circle(38, 34, 25, outline=C['acc'], w=2)
    # 지나온 쪽 목록 (뒤로 길게 누름)
    pw = 400 if land else 380
    px0, py0 = 16, 66
    rows = [('W51 주간 · 12월 14–20일', '14일 칸 › 를 눌러 여기로 왔어요', True),
            ('12월 월간 달력', '그 전에 본 쪽', False),
            ('12/11 금 데일리', '앱을 열기 전 마지막으로 쓴 쪽', False)]
    ph = 74 + 62 * len(rows) + 14
    cv.card(px0, py0 + 12, px0 + pw, py0 + 12 + ph, r=18, fill=C['dlg'])
    cv.d.polygon(cv.p(30, py0 + 12, 38, py0, 46, py0 + 12), fill=C['dlg'])
    cv.t(px0 + 20, py0 + 40, '뒤로 가면', 16, '700', C['ink'], 'lm')
    cv.t(px0 + pw - 18, py0 + 40, '지나온 쪽 3개', 12, '500', C['mute'], 'rm')
    yy = py0 + 62
    for i, (a, b, hi) in enumerate(rows):
        cv.rect(px0 + 12, yy, px0 + pw - 12, yy + 54, fill='#FFFFFF' if not hi else C['accLL'], r=12, outline=C['acc'] if hi else '#EADFDF', w=1.5 if hi else 1)
        cv.circle(px0 + 36, yy + 27, 13, C['acc'] if hi else '#F1E8E8')
        cv.t(px0 + 36, yy + 27, str(i + 1), 12, '700', '#FFFFFF' if hi else C['mute'], 'mm')
        cv.t(px0 + 60, yy + 18, a, 14, '700', C['ink'], 'lm')
        cv.t(px0 + 60, yy + 38, b, 12, '400', C['acc2'] if hi else C['mute'], 'lm')
        cv.chev(px0 + pw - 34, yy + 27, 'r', 5, C['acc'] if hi else C['faint'], 1.8)
        yy += 62
    cv.t(px0 + 20, yy + 14, '짧게 누르면 바로 한 쪽 뒤로 · 길게 누르면 이 목록', 12, '400', C['mute'], 'lm')
    # 아래 돌아가기 띠 (링크로 온 쪽에만)
    bw = 460 if land else 440
    bx0 = (W - bw) / 2
    by0 = H - (70 if land else 124)
    cv.card(bx0, by0, bx0 + bw, by0 + 50, r=25, fill=C['ink'])
    cv.chev(bx0 + 24, by0 + 25, 'l', 6, '#FFFFFF', 2)
    cv.t(bx0 + 40, by0 + 25, 'W51 주간으로 돌아가기', 14, '700', '#FFFFFF', 'lm')
    cv.t(bx0 + 222, by0 + 25, '14일 칸에서 열었어요', 12, '400', '#D9C8CC', 'lm')
    cv.circle(bx0 + bw - 26, by0 + 25, 13, '#4A3F42')
    cv.iconbtn(bx0 + bw - 26, by0 + 25, 'x', r=0, fill=None, fg='#FFFFFF')
    # 이 쪽의 할 일은 주간에도 모여요 (할 일 상자 위)
    lg = ['뒤로를 길게 누르면 지나온 쪽', '아래 띠로 들어온 칸에 바로 돌아가기', '체크한 할 일은 주간 칸에도 모여요']
    # 번호
    num(cv, 70, 20, 1)
    num(cv, bx0 - 4, by0 + 6, 2)
    num(cv, (112 if not land else 172), 126 + 46 + 132 + 18 + 62 + 166 + 17, 3)
    if land:
        legend(cv, W - 70 - 360, H - 200 - 70, W - 90, '돌아오는 길', lg)
    else:
        legend(cv, W - 16 - 360, by0 - 186, W - 30, '돌아오는 길', lg)



# ================= D2: 디자인학습 19차 손글씨 검색 (L19) =================
def search_bg(cv):
    SB.REGB['달력_월'](cv)
    dim_all(cv, 0.26)


def search_box(cv, query, read_as, rng=1):
    # 검색 창 틀 + 검색 칸 + 범위. 반환: (L, R, 다음 y, 아래 끝)
    W, H = cv.W, cv.H
    land = W > 1000
    x0, x1 = (96, W - 96) if land else (16, W - 16)
    y0, y1 = 70, H - 20
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    L, R = x0 + 22, x1 - 22
    # 검색 칸
    fy = y0 + 20
    cv.rect(L, fy, R, fy + 64, fill='#FFFFFF', r=16, outline=C['acc'], w=1.6)
    cv.iconbtn(L + 28, fy + 32, 'search', r=0, fill=None, fg=C['acc'])
    e = cv.hand(L + 50, fy + 10, query, 32, C['ink'])
    if read_as:
        cv.t(e + 18, fy + 33, f'→ "{read_as}"로 읽었어요', 13, '400', C['mute'], 'lm')
    sx = cv.seg(R - 196 if land else R - 186, fy + 15, ['손글씨', '글자'], 0, h=34, size=13)
    cv.t(R - 18, fy + 32, '취소', 14, '500', C['acc'], 'rm')
    # 범위
    ry = fy + 80
    cv.t(L, ry + 18, '찾는 범위', 13, '700', C['acc2'], 'lm')
    items = ['이번 주', '이번 달', '전체']
    wds = [cv.tw(t_, 14, '700') + 34 for t_ in items]
    rx = L + 80
    cv.rect(rx, ry, rx + sum(wds) + 8, ry + 36, fill='#FFFFFF', r=18, outline='#E3D5D5')
    xx = rx + 4
    for i, (t_, wd) in enumerate(zip(items, wds)):
        if i == rng:
            cv.rect(xx, ry + 3, xx + wd, ry + 33, fill=C['acc'], r=15)
        cv.t(xx + wd / 2, ry + 18, t_, 14, '700', '#FFFFFF' if i == rng else C['mute'], 'mm')
        xx += wd
    span = ['12월 14–20일', '12월 1–31일', '2026년 3월부터'][rng]
    cv.t(xx + 14, ry + 18, span, 12, '500', C['mute'], 'lm')
    if land:
        cv.t(R, ry + 18, '"지난주" "12월 3일"처럼 날짜 말로도 찾아요', 12, '400', C['faint'], 'rm')
    return L, R, ry + 50, y1


def progress_band(cv, L, R, y, left=3, done=28, tot=31):
    cv.rect(L, y, R, y + 58, fill='#F3EEEA', r=12, outline='#E4DAD4')
    # 도는 표시
    cx, cy = L + 26, y + 29
    cv.circle(cx, cy, 11, outline='#D8CBC6', w=3)
    cv.d.arc(cv.p(cx - 11, cy - 11, cx + 11, cy + 11), -90, 40, fill=C['acc'], width=int(3 * S))
    cv.t(L + 48, y + 19, f'이 기기에서 손글씨 읽는 중 · {left}쪽 남음', 14, '700', C['ink'], 'lm')
    cv.t(L + 48, y + 41, '다 읽으면 결과가 더 나올 수 있어요 · 인터넷 없이도 돼요', 12, '400', C['mute'], 'lm')
    bw = 150
    bx = R - 16 - bw
    cv.rect(bx, y + 25, bx + bw, y + 33, fill='#E2D6D1', r=4)
    cv.rect(bx, y + 25, bx + bw * done / tot, y + 33, fill=C['acc'], r=4)
    cv.t(bx - 10, y + 29, f'{done}/{tot}쪽', 12, '700', C['acc2'], 'rm')
    return y + 70


def thumb(cv, x, y, w, h, kind, lines, cur=False, pending=False, ps=18):
    # 쪽 썸네일: lines = [(앞, 찾은 글자, 뒤)] — 찾은 글자에 노란 형광
    cv.rect(x, y, x + w, y + h, fill='#FFFFFF' if not pending else '#F7F2F1', r=8,
            outline=C['acc'] if cur else ('#D9CDCD' if not pending else None), w=2.6 if cur else 1)
    if pending:
        for (a, b, c2, d2) in [(x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)]:
            cv.dash(a, b, c2, d2, '#C9BCBC', 1.2, 5, 4)
    cv.rect(x + 1, y + 1, x + w - 1, y + 20, fill=C['accLL'] if not pending else '#EFE8E6', r=7)
    cv.t(x + 9, y + 11, kind, 10, '700', C['acc2'] if not pending else C['faint'], 'lm')
    lh = ps + 10
    ly = y + 28
    for pre, hit, post in lines:
        if ly + lh - 4 > y + h - 4:
            break
        xx = x + 10
        if pre:
            xx = cv.t(xx, ly, pre, ps, 'pen', C['ink'] if not pending else '#BDB2B2')
        if hit:
            hw = cv.tw(hit, ps, 'pen')
            cv.rect(xx - 1, ly + ps * 0.12, xx + hw + 2, ly + ps * 1.12, fill='#F7D84A', r=3)
            xx = cv.t(xx, ly, hit, ps, 'pen', C['ink'])
        if post:
            cv.t(xx, ly, post, ps, 'pen', C['ink'] if not pending else '#BDB2B2')
        cv.line([(x + 8, ly + lh - 3), (x + w - 8, ly + lh - 3)], '#F0E9E9', 1)
        ly += lh


GROUPS = [('12월 14일 월 · 오늘', [('데일리', [('10시 ', '회의', ''), ('자료 출력', '', ''), ('', '', '')], True),
                                ('주간 W51', [('보고서 ', '회의', ''), ('케이크 픽업', '', '')], False)]),
          ('12월 9일 수', [('데일리', [('팀 ', '회의', ' 메모'), ('다음 주 일정', '', '')], False)]),
          ('12월 3일 목', [('데일리', [('', '회의', '실 예약'), ('점심 약속', '', '')], False),
                         ('할 일', [('', '회의', '록 정리'), ('', '', '')], False)]),
          ('11월 26일 목', [('월간 계획', [('연말 ', '회의', ' 준비'), ('송년회', '', '')], False)])]


def results(cv, L, R, y, y1, n=12, cur=2):
    land = cv.W > 1000
    cv.t(L, y + 14, f'{n}건 · 날짜별', 15, '700', C['ink'], 'lm')
    # 이전·다음
    nx = R
    nx = R - cv.pill(0, -999, '다음 ›', 13, '700', h=32, padx=12)  # 폭 계산
    cv.pill(nx, y - 2, '다음 ›', 13, '700', '#FFFFFF', C['acc'], h=32, padx=12, outline='#E3D5D5')
    cv.t(nx - 12, y + 14, f'{cur} / {n}', 14, '700', C['ink'], 'rm')
    pw = cv.tw('‹ 이전', 13, '700') + 24
    cv.pill(nx - 12 - cv.tw(f'{cur} / {n}', 14, '700') - 12 - pw, y - 2, '‹ 이전', 13, '700', '#FFFFFF', C['acc'], h=32, padx=12, outline='#E3D5D5')
    y += 40
    tw_, th = (196, 130) if land else (230, 196)
    pos = {}
    gx = L
    rowh = 24 + th + 18
    for gi, (date, pages) in enumerate(GROUPS):
        gw = len(pages) * (tw_ + 14) - 14
        if gx > L and gx + gw > R:
            gx = L
            y += rowh
        if y + rowh > y1:
            break
        cv.t(gx, y + 10, date, 13, '700', C['acc2'], 'lm')
        cv.line([(gx + cv.tw(date, 13, '700') + 10, y + 10), (gx + max(gw, 150), y + 10)], '#E9DFDC', 1)
        for pi, (kind, lines, cur_) in enumerate(pages):
            tx = gx + pi * (tw_ + 14)
            thumb(cv, tx, y + 24, tw_, th, kind, lines, cur=cur_)
            pos[(gi, pi)] = (tx, y + 24, tx + tw_, y + 24 + th)
        pos[('g', gi)] = (gx, y, gx + gw, y + rowh)
        gx += gw + 30
    return y + rowh, pos


@dscreen('상태_손글씨검색_읽는중')
def d_search_reading(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    search_bg(cv)
    L, R, y, y1 = search_box(cv, '회의', '회의', 1)
    y = progress_band(cv, L, R, y, 3, 28, 31)
    y_end, pos = results(cv, L, R, y + 4, y1 - 96)
    # 아직 못 읽은 쪽
    py = y1 - 100
    num(cv, L + 8, py + 10, 4, r=10)
    cv.t(L + 26, py + 10, '검색 준비 중 · 3쪽', 13, '700', C['faint'], 'lm')
    cv.t(L + 152, py + 10, '아직 읽지 못한 쪽은 따로 모아 둬요', 12, '400', C['faint'], 'lm')
    for i, d in enumerate(['12/11 데일리', '12/12 데일리', '12/13 데일리']):
        thumb(cv, L + i * 160, py + 24, 148, 62, d, [('물 마시기', '', '')], pending=True, ps=16)
    items = ['찾는 범위: 이번 주 · 이번 달 · 전체', '이 기기에서 읽는 중, 남은 쪽 수', '날짜별 쪽에 찾은 글자 노란 형광',
             '아직 못 읽은 쪽은 따로']
    num(cv, L + 70, y - 70 - 50 + 2, 1, r=10)
    num(cv, L - 2, y - 66, 2, r=10)
    a = pos.get((0, 0))
    if a:
        num(cv, a[2] - 4, a[1] - 2, 3, r=10)
    if land:
        g = pos[('g', 2)]
        legend(cv, g[2] + 30, g[1] + 6, R, '손글씨 검색', items)
    else:
        legend(cv, L, y_end + 6, L + 440, '손글씨 검색', items)


@dscreen('상태_손글씨검색_0건')
def d_search_none(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    search_bg(cv)
    L, R, y, y1 = search_box(cv, '보고서', '보고서', 1)
    y = progress_band(cv, L, R, y, 4, 27, 31)
    by = y + 20
    bw = min(660, R - L)
    bx0 = (L + R) / 2 - bw / 2
    ch = 352
    cv.card(bx0, by, bx0 + bw, by + ch, r=18, fill='#FFFFFF', outline='#EBC79C')
    # 그림: 빈 쪽 + 돋보기
    ix, iy = bx0 + 28, by + 24
    cv.rect(ix, iy, ix + 52, iy + 64, fill=C['accLL'], r=8, outline='#E6D3D8')
    for k in range(3):
        cv.line([(ix + 10, iy + 18 + k * 13), (ix + 42, iy + 18 + k * 13)], '#E6D3D8', 2)
    cv.circle(ix + 52, iy + 58, 15, '#FFFFFF', outline=C['acc'], w=3)
    cv.line([(ix + 63, iy + 69), (ix + 74, iy + 80)], C['acc'], 4)
    tx = bx0 + 116
    cv.t(tx, by + 42, '이번 달에서 "보고서"를 찾지 못했어요', 18, '700', C['ink'], 'lm')
    cv.t(tx, by + 70, '31쪽 중 27쪽을 읽었고, 그 안에는 없었어요', 13, '400', C['mute'], 'lm')
    reasons = [('아직 읽는 쪽 4개', '다 읽으면 자동으로 다시 찾아요'),
               ('찾는 범위가 이번 달', '11월 이전 쪽은 빠져 있어요'),
               ('인식 언어 한국어 + 영어', '다른 언어로 쓴 글씨는 못 읽어요')]
    ry = by + 120
    for a_, b_ in reasons:
        cv.circle(bx0 + 34, ry, 4, '#D98A3A')
        e = cv.t(bx0 + 48, ry, a_, 14, '700', C['ink'], 'lm')
        cv.t(e + 10, ry, b_, 13, '400', C['mute'], 'lm')
        ry += 30
    ry += 2
    bx = bx0 + 28
    bx = cv.pill(bx, ry, '전체에서 찾기', 14, '700', C['acc'], '#FFFFFF', h=40, padx=18) + 10
    bx = cv.pill(bx, ry, '날짜로 찾기', 14, '700', '#FFFFFF', C['acc'], h=40, padx=16, outline=C['acc']) + 10
    cv.pill(bx, ry, '인식 언어 확인', 14, '700', '#FFFFFF', C['acc'], h=40, padx=16, outline=C['acc'])
    btn_y = ry
    hy = ry + 58
    cv.line([(bx0 + 24, hy), (bx0 + bw - 24, hy)], '#F0E6E3', 1)
    cv.t(bx0 + 28, hy + 32, '이렇게도 찾아요', 13, '700', C['acc2'], 'lm')
    xx = bx0 + 140
    for c_ in ['지난주', '12월 3일', '회의', '글자로 치기']:
        xx = cv.pill(xx, hy + 15, c_, 13, '500', '#FFFFFF', C['ink'], h=34, padx=14, outline='#E3D5D5') + 8
    num(cv, bx0 + 4, by + 4, 1, r=10)
    num(cv, bx0 + 14, btn_y + 20, 2, r=10)
    num(cv, bx0 + 14, hy + 32, 3, r=10)
    lg = ['무엇을 못 찾았는지와 이유 후보', '바로 할 수 있는 일 단추', '날짜 말·비슷한 말로 다시 찾기']
    legend(cv, bx0, by + ch + 14, bx0 + 360, '결과가 없을 때', lg)
    if not land:
        hy0 = by + ch + 14 + 46 + 90 + 24
        cv.card(bx0, hy0, bx0 + bw, hy0 + 190, r=14, fill='#FFFFFF', outline='#EADFDF')
        cv.t(bx0 + 18, hy0 + 24, '최근 찾은 말', 14, '700', C['acc2'], 'lm')
        cv.t(bx0 + bw - 18, hy0 + 24, '모두 지우기', 12, '500', C['acc'], 'rm')
        recent = [('회의', '12건 · 이번 달'), ('치과', '4건 · 전체'), ('지난주', '6쪽 · 날짜로 찾기')]
        yy = hy0 + 48
        for a_, b_ in recent:
            cv.line([(bx0 + 16, yy), (bx0 + bw - 16, yy)], '#F2EAEA', 1)
            cv.iconbtn(bx0 + 30, yy + 22, 'search', r=0, fill=None, fg=C['faint'])
            cv.hand(bx0 + 50, yy + 4, a_, 24, C['ink'])
            cv.t(bx0 + bw - 46, yy + 22, b_, 12, '500', C['mute'], 'rm')
            cv.chev(bx0 + bw - 26, yy + 22, 'r', 5, C['faint'], 1.6)
            yy += 44


@dscreen('팝업_인식글자고치기')
def d_fixword(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    search_bg(cv)
    L, R, y, y1 = search_box(cv, '회의', '회의', 1)
    # 다 읽음 띠
    cv.rect(L, y, R, y + 40, fill='#EEF5EF', r=12, outline='#CFE3D4')
    cv.t(L + 16, y + 20, '✓ 이번 달 31쪽을 모두 읽었어요', 13, '700', C['green'], 'lm')
    y_end, pos = results(cv, L, R, y + 52, y1 - 10, n=13, cur=4)
    t_ = pos[(2, 0)]
    # 길게 누른 썸네일 강조
    cv.rect(t_[0] - 4, t_[1] - 4, t_[2] + 4, t_[3] + 4, outline=C['acc'], w=2, r=10)
    # 고치기 팝오버
    pw = 440 if land else 420
    px0 = t_[2] + 18 if land else max(L, min(t_[0] + 40, R - pw))
    py0 = t_[1] - 150 if land else t_[1] - 330
    ph = 290
    cv.card(px0, py0, px0 + pw, py0 + ph, r=18, fill='#FFFFFF', outline='#E3D5D5')
    if land:
        my = (t_[1] + t_[3]) / 2
        cv.d.polygon(cv.p(px0 + 1, my - 12, px0 - 14, my, px0 + 1, my + 12), fill='#FFFFFF')
    PL, PR = px0 + 20, px0 + pw - 20
    cv.t(PL, py0 + 28, '이 글자를 이렇게 읽었어요', 15, '700', C['ink'], 'lm')
    cv.iconbtn(PR - 10, py0 + 28, 'x', r=14, fill='#F3ECEC')
    # 확대한 손글씨
    zy = py0 + 50
    cv.rect(PL, zy, PR, zy + 70, fill=C['cream'], r=10, outline='#EEE3DC')
    hw = cv.tw('회의실 예약', 34, 'pen')
    hx = PL + 16
    cv.rect(hx - 2, zy + 16, hx + cv.tw('회의', 34, 'pen') + 3, zy + 50, fill='#F7D84A', r=4)
    cv.hand(hx, zy + 10, '회의실 예약', 34, C['ink'])
    cv.t(PR - 12, zy + 58, '12월 3일 데일리', 11, '500', C['faint'], 'rm')
    # 읽은 결과
    ry = zy + 88
    cv.t(PL, ry, '읽은 글자', 12, '700', C['mute'], 'lm')
    e = cv.t(PL + 70, ry, '회 의', 15, '500', C['ink'], 'lm')
    e = cv.t(e + 4, ry, '길', 15, '700', '#C0392B', 'lm')
    e = cv.t(e + 4, ry, '예약', 15, '500', C['ink'], 'lm')
    cv.t(e + 10, ry, '"길"로 잘못 읽었어요', 12, '500', '#C0392B', 'lm')
    cv.t(PL + 70, ry + 22, '띄어쓰기는 무시하고 찾아요', 11, '400', C['faint'], 'lm')
    # 고치는 칸
    iy = ry + 42
    cv.t(PL, iy + 20, '고친 글자', 12, '700', C['acc2'], 'lm')
    cv.rect(PL + 70, iy, PR, iy + 40, fill='#FFFFFF', r=10, outline=C['acc'], w=1.6)
    e = cv.t(PL + 84, iy + 20, '회의실 예약', 16, '500', C['ink'], 'lm')
    cv.line([(e + 2, iy + 9), (e + 2, iy + 31)], C['acc'], 2)
    # 단추
    by = iy + 56
    cv.t(PL, by + 18, '고친 글자는 다음 검색부터 · 이 기기에만 저장', 11, '400', C['mute'], 'lm')
    cv.pill(PR - 74, by, '저장', 14, '700', C['acc'], '#FFFFFF', h=36, padx=20)
    num(cv, px0 + 4, py0 + 4, 1, r=10)
    # 고친 글자 모음
    cy0 = (t_[3] + 22) if land else 800
    cw_ = 540 if land else R - L
    cv.card(L, cy0, L + cw_, cy0 + 132, r=14, fill='#FFFFFF', outline='#EADFDF')
    cv.t(L + 18, cy0 + 24, '고친 글자 모음', 14, '700', C['acc2'], 'lm')
    cv.t(L + cw_ - 18, cy0 + 24, '설정 › 쓰기에서도 볼 수 있어요', 11, '400', C['faint'], 'rm')
    fixes = [('12/9 데일리', '팀회이', '팀 회의'), ('12/14 주간', '보고서 회외', '보고서 회의')]
    yy = cy0 + 50
    for d_, a_, b_ in fixes:
        cv.line([(L + 16, yy - 6), (L + cw_ - 16, yy - 6)], '#F2EAEA', 1)
        cv.t(L + 18, yy + 16, d_, 12, '500', C['mute'], 'lm')
        e = cv.t(L + 112, yy + 16, a_, 14, '400', C['faint'], 'lm')
        cv.line([(L + 112, yy + 17), (e, yy + 17)], C['faint'], 1)
        e = cv.t(e + 10, yy + 16, '→', 13, '700', C['acc'], 'lm')
        cv.t(e + 10, yy + 16, b_, 14, '700', C['ink'], 'lm')
        cv.pill(L + cw_ - 104, yy + 2, '되돌리기', 12, '700', '#FFFFFF', C['acc'], h=28, padx=12, outline='#E3D5D5')
        yy += 40
    num(cv, L + 4, cy0 + 4, 2, r=10)
    lg = ['길게 누르면 읽은 글자와 고치는 칸', '고친 글자 모음에서 되돌리기']
    if land:
        legend(cv, L + cw_ + 24, cy0, R, '인식 글자 고치기', lg)
    else:
        legend(cv, L, cy0 + 150, L + 400, '인식 글자 고치기', lg)

# ================= 3회차: 디자인학습 20차 쪽 양식 (L20) =================
def daily_bg(cv):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(hint=False)):
        s_daily(cv)


HW = ['치과 예약 3시', '보고서 표 고치기', '산책 30분']


def tpl_thumb(cv, x, y, w, h, kind, date='12월 14일 월', hand=False, sel=False, hs=18, hw=None):
    cv.rect(x, y, x + w, y + h, fill='#FFFFFF', r=10, outline=C['acc'] if sel else '#E6DCDA', w=2.4 if sel else 1)
    # 실제 날짜 머리글 (빈 종이처럼 안 보이게)
    cv.t(x + 10, y + 16, date, 11, '700', C['ink'], 'lm')
    cv.line([(x + 10, y + 28), (x + w - 10, y + 28)], '#EFE6E4', 1)
    top, bot, L, R = y + 34, y + h - 8, x + 10, x + w - 10
    if kind == 'flow':
        for k, (lab, col) in enumerate([('오전', '#F3DDE3'), ('오후', '#E3EEF6'), ('저녁', '#FBEBD3')]):
            yy = top + k * (bot - top) * 0.27
            cv.rect(L, yy, L + 8, yy + (bot - top) * 0.22, fill=col, r=2)
            for j in range(3):
                cv.line([(L + 14, yy + 6 + j * 9), (R, yy + 6 + j * 9)], '#F0E8E8', 1)
        cv.rect(L, bot - (bot - top) * 0.16, R, bot, fill='#FAF1F4', r=3)
    elif kind == 'line':
        yy = top + 6
        while yy < bot:
            cv.line([(L, yy), (R, yy)], '#E8DEDE', 1)
            yy += 13
    elif kind == 'grid':
        yy = top
        while yy <= bot:
            cv.line([(L, yy), (R, yy)], '#F0E9E9', 1)
            yy += 9
        xx = L
        while xx <= R:
            cv.line([(xx, top), (xx, bot)], '#F0E9E9', 1)
            xx += 9
    elif kind == 'dot':
        yy = top + 6
        while yy < bot:
            xx = L + 4
            while xx < R:
                cv.circle(xx, yy, 1.1, '#CDBFBF')
                xx += 11
            yy += 11
    elif kind == 'todo':
        mid = L + (R - L) * 0.42
        cv.line([(mid, top), (mid, bot)], '#EDE3E3', 1)
        yy = top + 4
        while yy + 10 < bot:
            cv.rect(L, yy, L + 9, yy + 9, outline='#CDBFBF', r=2, w=1)
            cv.line([(L + 13, yy + 8), (mid - 4, yy + 8)], '#F0E8E8', 1)
            yy += 15
        for k in range(int((bot - top) // 18)):
            cv.t(mid + 4, top + 6 + k * 18, str(9 + k), 8, '400', C['faint'], 'lm')
    elif kind == 'w7':
        cw = (R - L) / 4
        for k in range(8):
            r_, c_ = divmod(k, 4)
            ch = (bot - top) / 2
            cv.rect(L + c_ * cw + 1, top + r_ * ch + 1, L + (c_ + 1) * cw - 1, top + (r_ + 1) * ch - 1, outline='#EDE3E3', r=3, w=1)
            if k < 7:
                cv.t(L + c_ * cw + 5, top + r_ * ch + 8, '월화수목금토일'[k], 8, '700', C['acc'] if k == 0 else C['mute'], 'lm')
    elif kind == 'wv':
        rh = (bot - top) / 7
        for k in range(7):
            cv.line([(L, top + (k + 1) * rh), (R, top + (k + 1) * rh)], '#EDE3E3', 1)
            cv.t(L + 2, top + k * rh + rh / 2, '월화수목금토일'[k], 8, '700', C['mute'], 'lm')
    elif kind == 'wmemo':
        mid = L + (R - L) * 0.55
        rh = (bot - top) / 7
        for k in range(7):
            cv.line([(L, top + (k + 1) * rh), (mid - 4, top + (k + 1) * rh)], '#EDE3E3', 1)
        cv.rect(mid, top, R, bot, fill='#FFF9EC', r=4)
        cv.t(mid + 5, top + 9, '메모', 8, '700', '#B7852F', 'lm')
    if hand:
        for k, t_ in enumerate(hw or HW):
            cv.hand(L + (14 if hs >= 16 else 6), top + (14 if hs >= 16 else 6) + k * ((bot - top) / 3.2), t_, hs, C['blue'] if k == 1 else C['ink'])


def range_btns(cv, x0, x1, y, opts, sel, cols):
    gap = 10
    bw = (x1 - x0 - gap * (cols - 1)) / cols
    bh = 58
    for k, (a, b) in enumerate(opts):
        r_, c_ = divmod(k, cols)
        bx, by = x0 + c_ * (bw + gap), y + r_ * (bh + gap)
        on = k == sel
        cv.rect(bx, by, bx + bw, by + bh, fill=C['acc'] if on else '#FFFFFF', r=12, outline=C['acc'] if on else '#DCCFCF', w=1.2)
        cv.circle(bx + 20, by + bh / 2, 8, '#FFFFFF' if on else None, outline='#FFFFFF' if on else C['faint'], w=1.5)
        if on:
            cv.circle(bx + 20, by + bh / 2, 4, C['acc'])
        cv.t(bx + 36, by + 21, a, 14, '700', '#FFFFFF' if on else C['ink'], 'lm')
        cv.t(bx + 36, by + 41, b, 11, '400', '#F6DDE4' if on else C['mute'], 'lm')
    rows = (len(opts) + cols - 1) // cols
    return y + rows * (bh + gap) - gap


def tpl_dialog(cv, tab, cards, selk, rlabel, ropts, rsel, compare=None, defaults=False, sub='12월 14일 월 · 하루 쪽', apply='적용', top=None):
    W, H = cv.W, cv.H
    land = W > 1000
    dw = 920 if land else W - 32
    x0 = (W - dw) / 2
    x1 = x0 + dw
    L, R = x0 + 24, x1 - 24
    n = len(cards)
    gap = 14
    tw = (R - L - gap * (n - 1)) / n
    th = tw * (1.18 if land else 1.3)
    # 높이 계산
    h = 82 + 34 + th + 52 + 34 + (58 if land else 126) + 14
    if compare:
        h += (196 if land else 250) + 14
    else:
        h += 44
    if defaults:
        h += 120 if land else 150
    h += 66
    y0 = (top if land else top + 90) if top is not None else max(30, (H - h) / 2)
    cv.card(x0, y0, x1, y0 + h, r=24, fill=C['dlg'])
    cv.t(L, y0 + 34, '쪽 양식', 18, '700', C['ink'], 'lm')
    cv.t(L, y0 + 60, sub, 12, '400', C['mute'], 'lm')
    cv.iconbtn(R - 10, y0 + 34, 'x', r=16, fill='#FFFFFF')
    sx = R - 40 - (cv.tw('하루', 13, '500') + cv.tw('주간', 13, '500') + cv.tw('월간', 13, '500') + 72 + 8)
    cv.seg(sx, y0 + 18, ['하루', '주간', '월간'], tab)
    cv._sx = sx
    y = y0 + 82
    cv.t(L, y + 8, '기본 양식 · 최근 쓴 양식', 12, '500', C['mute'], 'lm')
    y += 34
    for k, (kind, nm, tag) in enumerate(cards):
        cx = L + k * (tw + gap)
        tpl_thumb(cv, cx, y, tw, th, kind, date=('W51 · 14–20일' if tab == 1 else '12월 14일 월'), sel=k == selk)
        if tag:
            cv.badge(cx + 8, y - 10, tag, C['ink'] if tag == '기본' else '#FFFFFF', '#FFFFFF' if tag == '기본' else C['mute'], 10)
        if k == selk:
            cv.circle(cx + tw - 15, y + 15, 10, C['acc'])
            cv.t(cx + tw - 15, y + 15, '✓', 11, '700', '#FFFFFF', 'mm')
        cv.t(cx + 2, y + th + 18, nm, 13, '700' if k == selk else '500', C['ink'], 'lm')
    y += th + 52
    cv.t(L, y, '어디에 적용할까요?', 14, '700', C['ink'], 'lm')
    cv.t(L + cv.tw('어디에 적용할까요?', 14, '700') + 12, y, rlabel, 12, '400', C['mute'], 'lm')
    y += 22
    yb = range_btns(cv, L, R, y, ropts, rsel, 4 if land else 2)
    y = yb + 14
    if compare:
        ch = (196 if land else 250)
        cv.rect(L, y, R, y + ch, fill='#FFFFFF', r=14, outline='#EADFDD')
        pw = (150 if land else 170)
        ph = ch - 40
        a0 = L + 18
        cv.t(a0, y + 18, '지금', 11, '700', C['mute'], 'lm')
        tpl_thumb(cv, a0, y + 30, pw, ph - 4, compare[0], hand=True)
        ax = a0 + pw + 12
        cv.t(ax + 14, y + 30 + ph / 2, '→', 22, '700', C['acc'], 'mm')
        b0 = ax + 30
        cv.t(b0, y + 18, '바꾼 뒤', 11, '700', C['acc'], 'lm')
        tpl_thumb(cv, b0, y + 30, pw, ph - 4, compare[1], hand=True, sel=True)
        tx = b0 + pw + 24
        ty = y + 30
        for k, (t_, sz, wt, col) in enumerate(compare[2]):
            if tx + 20 > R:
                break
            cv.t(tx, ty, t_, sz, wt, col, 'lm')
            ty += sz + 12
        y += ch + 14
    else:
        cv.rect(L, y, R, y + 34, fill='#F1ECE4', r=10)
        cv.t(L + 14, y + 17, 'ⓘ  필기는 그대로 두고 배경 양식만 바뀌어요', 12, '500', C['ink'], 'lm')
        y += 44
    if defaults:
        dh = (110 if land else 140)
        cv.rect(L, y, R, y + dh, fill='#FFFFFF', r=14, outline='#EADFDD')
        cv.t(L + 16, y + 22, '종류마다 기본 양식은 하나', 13, '700', C['ink'], 'lm')
        cv.t(L + 16, y + 44, '새 날짜는 앞 쪽을 따라가지 않고 그 종류의 기본 양식으로 시작해요', 11, '400', C['mute'], 'lm')
        items = [('하루 쪽', '하루 흐름'), ('주간 쪽', '7칸 → 날짜 + 메모'), ('월간 쪽', '달력')]
        cw_ = (R - L - 32 - 20) / 3
        for k, (a, b) in enumerate(items):
            bx = L + 16 + k * (cw_ + 10)
            on = k == 1
            cv.rect(bx, y + 62, bx + cw_, y + dh - 12, fill=C['accLL'] if on else '#F8F4F2', r=10, outline=C['acc'] if on else None, w=1.2)
            cv.t(bx + 12, y + 62 + (dh - 74) / 2, a, 12, '500', C['mute'], 'lm')
            cv.t(bx + cw_ - 12, y + 62 + (dh - 74) / 2, b, 13, '700', C['acc'] if on else C['ink'], 'rm')
        y += dh + 14
    by = y0 + h - 54
    cv.pill(L, by, '+ 내 이미지 · 다음에', 12, '500', '#F6F1F0', C['faint'], h=36, outline='#E8DEDC')
    aw = cv.tw(apply, 13, '700') + 28
    cv.pill(R - aw, by, apply, 13, '700', C['ink'], '#FFFFFF', h=36)
    cv.pill(R - aw - 80, by, '취소', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    cv._dlg = (x0, y0, x1, y0 + h, L, R)
    return cv._dlg


DAY_CARDS = [('flow', '하루 흐름', '기본'), ('line', '줄 노트', '최근'), ('grid', '모눈', '최근'), ('dot', '점 노트', '최근'), ('todo', '할 일 + 시간', None)]
DAY_RANGE = [('오늘 쪽만', '12월 14일 한 쪽'), ('이번 주 하루 쪽들', '14–20일 · 7쪽'), ('모든 하루 쪽', '지금까지 쓴 48쪽'), ('앞으로 새 날짜 기본값', '15일부터 새로 여는 쪽')]


@dscreen('팝업_쪽양식_적용범위')
def d_tpl_range(cv):
    land = cv.W > 1000
    daily_bg(cv)
    dim_all(cv, 0.3)
    x0, y0, x1, y1, L, R = tpl_dialog(cv, 0, DAY_CARDS, 1, '처음엔 가장 좁은 범위', DAY_RANGE, 0, top=22)
    num(cv, cv._sx - 16, y0 + 34, 1, r=10)
    num(cv, L + cv.tw('기본 양식 · 최근 쓴 양식', 12, '500') + 14, y0 + 90, 2, r=10)
    tw = (R - L - 14 * 4) / 5
    th = tw * (1.18 if land else 1.3)
    ry = y0 + 82 + 34 + th + 52
    num(cv, L + 300, ry, 3, r=10)
    lg = ['쪽 종류(하루·주간·월간)마다 따로 고르기', '기본 양식 + 최근 쓴 3개, 미리보기에 실제 날짜', '적용 범위, 기본은 [오늘 쪽만]']
    if land:
        legend(cv, x0, y1 + 12, x0 + 560, '쪽 양식 고르기', lg)
    else:
        legend(cv, 24, y1 + 16, 520, '쪽 양식 고르기', lg)


@dscreen('상태_쪽양식_모든하루쪽')
def d_tpl_all(cv):
    land = cv.W > 1000
    daily_bg(cv)
    dim_all(cv, 0.3)
    txt = [('48쪽의 배경만 줄 노트로 바뀌어요', 15, '700', C['ink']),
           ('쓴 글씨·스티커·사진은 자리 그대로예요', 12, '400', C['mute']),
           ('바꾼 뒤 아래 알림에서 바로 되돌릴 수 있어요', 12, '400', C['mute'])]
    x0, y0, x1, y1, L, R = tpl_dialog(cv, 0, DAY_CARDS, 1, '넓은 범위는 미리 보여 줘요', DAY_RANGE, 2,
                                      compare=('flow', 'line', txt), apply='48쪽 바꾸기', top=22)
    tw = (R - L - 14 * 4) / 5
    th = tw * (1.18 if land else 1.3)
    ry = y0 + 82 + 34 + th + 52 + 22
    rb = ry + (58 if land else 126) + 14
    num(cv, L + 2, rb + 2, 1, r=10)
    aw = cv.tw('48쪽 바꾸기', 13, '700') + 28
    num(cv, R - aw - 2, y1 - 56, 2, r=10)
    # 적용 뒤 알림 (예고)
    bw = 520 if land else 560
    bx0 = (cv.W - bw) / 2
    byy = y1 + 14 if y1 + 60 < cv.H else cv.H - 56
    if not land:
        cv.t(bx0 + 6, byy - 2, '누른 뒤', 11, '700', '#FFFFFF', 'lm')
        byy += 10
        cv.card(bx0, byy, bx0 + bw, byy + 46, r=23, fill=C['ink'])
        cv.t(bx0 + 22, byy + 23, '하루 쪽 48개 배경을 줄 노트로 바꿨어요', 13, '500', '#FFFFFF', 'lm')
        cv.t(bx0 + bw - 22, byy + 23, '되돌리기', 13, '700', '#F3B6C6', 'rm')
        legend(cv, 24, byy + 66, 560, '넓게 바꿀 때', ['모든 하루 쪽을 고르면 지금 → 바꾼 뒤 미리보기', '단추에 바뀌는 쪽 수, 바꾼 뒤 되돌리기 알림'])


WEEK_CARDS = [('w7', '7칸', '기본'), ('wv', '세로 7줄', '최근'), ('wmemo', '날짜 + 메모', None), ('line', '줄 노트', None)]
WEEK_RANGE = [('이번 주 쪽만', 'W51 한 쪽'), ('모든 주간 쪽', '지금까지 쓴 7쪽'), ('앞으로 새 주 기본값', 'W52부터 새로 여는 주'), ('기본값 + 이번 주', '이번 주도 함께 바꾸기')]


@dscreen('팝업_쪽양식_주간기본')
def d_tpl_week(cv):
    land = cv.W > 1000
    week_home(cv, toast=False, callouts=False)
    dim_all(cv, 0.3)
    x0, y0, x1, y1, L, R = tpl_dialog(cv, 1, WEEK_CARDS, 2, '주간 쪽만 바뀌어요', WEEK_RANGE, 2,
                                      defaults=True, sub='W51 · 12월 14–20일 · 주간 쪽')
    num(cv, R - 210, y0 + 34, 1, r=10)
    num(cv, R - 4, y1 - 54 - (120 if land else 150) - 4, 2, r=10)
    if not land:
        legend(cv, 24, y1 + 16, 560, '종류별 기본 양식', ['주간 탭에서 주간 쪽 기본 양식만 바꾸기', '새 날짜는 앞 쪽이 아니라 종류별 기본 양식으로'])


# ================= 4회차: 디자인학습 21차 필압 (L21) =================
import math
import screens as S0


def wave(cv, x, y, w, amp=9, w0=1.6, w1=3.4, col=None, taper=True, n=140):
    # 손으로 쓴 물결 획: 앞뒤는 가늘게, 가운데 눌렀을 때 굵게(필압). 바깥선을 다각형으로 채움
    col = col or C['ink']
    pts = [(x + w * i / n, y + amp * math.sin(i / n * math.pi * 4)) for i in range(n + 1)]
    up, dn = [], []
    for i in range(n + 1):
        t = i / n
        p_ = math.sin(t * math.pi) if taper else 1
        wd = (w0 + (w1 - w0) * p_) / 2
        a = pts[max(0, i - 1)]
        b = pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        up.append((pts[i][0] + nx * wd, pts[i][1] + ny * wd))
        dn.append((pts[i][0] - nx * wd, pts[i][1] - ny * wd))
    poly = up + dn[::-1]
    cv.d.polygon([(px * S, py * S) for px, py in poly], fill=col)
    for e in (0, n):
        cv.circle(pts[e][0], pts[e][1], (w0 if taper else w1) / 2, col)


def dash_rect(cv, x0, y0, x1, y1, col, w=1.2, on=6, off=5):
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1))]:
        cv.dash(a[0], a[1], b[0], b[1], col, w, on, off)


PRESS = {0: (2.6, 2.6), 1: (2.0, 3.8), 2: (1.4, 5.6)}


def try_box(cv, x0, y0, x1, y1, pr=1, compare=False, kind='fountain'):
    cv.rect(x0, y0, x1, y1, fill='#FFFFFF', r=14)
    dash_rect(cv, x0 + 4, y0 + 4, x1 - 4, y1 - 4, '#D7C9C9')
    cv.t(x0 + 16, y0 + 22, '써 보기', 14, '700', C['ink'], 'lm')
    cv.t(x1 - 16, y0 + 22, '지우기', 12, '700', C['acc'], 'rm')
    L, R = x0 + 20, x1 - 20
    y = y0 + 52
    if compare:
        rows = [('끔', 0), ('약하게', 1), ('보통', 2)]
        rh = (y1 - 40 - y) / 3
        for k, (nm, v) in enumerate(rows):
            yy = y + k * rh
            on = v == pr
            if on:
                cv.rect(L - 8, yy, R + 8, yy + rh - 6, fill=C['accLL'], r=10, outline=C['acc'], w=1.2)
            cv.t(L + 2, yy + 18, nm + (' · 지금' if on else ''), 12, '700' if on else '500', C['acc'] if on else C['mute'], 'lm')
            a, b = PRESS[v] if kind == 'fountain' else PRESS[0]
            wave(cv, L + 6, yy + rh / 2 + 6, R - L - 16, 8, a, b, C['blue'])
    else:
        rh = (y1 - 46 - y) / 2
        for k, (nm, sc) in enumerate([('살짝 눌러 쓰기', 0.55), ('세게 눌러 쓰기', 1.0)]):
            yy = y + k * rh
            cv.t(L, yy + 6, nm, 11, '500', C['mute'], 'lm')
            a, b = PRESS[pr]
            wave(cv, L + 4, yy + rh / 2 + 8, R - L - 10, 10, a * (0.9 if k == 0 else 1), a + (b - a) * sc, C['blue'])
    cv.t(L, y1 - 18, '바꾸면 바로 보여요 · 저장 안 돼요', 11, '400', C['mute'], 'lm')


def big_choice(cv, x, y, w, h, title, sub, on, sample):
    cv.rect(x, y, x + w, y + h, fill=C['accL'] if on else '#F6F1F0', r=12, outline=C['acc'] if on else None, w=1.6)
    cv.t(x + 14, y + 20, title, 14, '700', C['ink'], 'lm')
    cv.t(x + 14, y + 40, sub, 11, '400', C['mute'], 'lm')
    a, b = sample
    wave(cv, x + 14, y + h - 18, w - 28, 5, a, b, C['blue'], n=40)
    if on:
        cv.circle(x + w - 16, y + 18, 9, C['acc'])
        cv.t(x + w - 16, y + 18, '✓', 10, '700', '#FFFFFF', 'mm')


def pen_feel(cv, pr=1, compare=False, toast=False):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 1, hint=False)):
        s_daily(cv)
    pos = cv._tb
    px0, px1 = pos['pen']
    ax = (px0 + px1) / 2
    pw = 440
    ph = 470
    X0 = 16
    x0, y0, x1, y1 = SB.popover_b(cv, X0, 128, pw, ph, '펜 · 만년필', ax)
    cv.seg(x1 - 190, y0 - 44, ['색·굵기', '쓰는 느낌'], 1, h=30, size=12)
    yy = y0 + 6
    cv.t(x0, yy, '펜 종류', 13, '700', C['acc2'], 'lm')
    yy += 16
    bw = (x1 - x0 - 10) / 2
    big_choice(cv, x0, yy, bw, 84, '볼펜', '누르는 힘과 상관없이 일정', False, (2.4, 2.4))
    big_choice(cv, x0 + bw + 10, yy, bw, 84, '만년필', '누르는 힘 따라 굵기', True, (1.4, 3.6))
    yy += 104
    cv.t(x0, yy, '필압 세기', 13, '700', C['acc2'], 'lm')
    cv.t(x1, yy, '만년필에만', 11, '500', C['mute'], 'rm')
    yy += 16
    names = ['끔', '약하게', '보통']
    gw = (x1 - x0 - 16) / 3
    for k, nm in enumerate(names):
        bx = x0 + k * (gw + 8)
        on = k == pr
        cv.rect(bx, yy, bx + gw, yy + 46, fill=C['acc'] if on else '#FFFFFF', r=12, outline=C['acc'] if on else '#DCCFCF', w=1.2)
        cv.t(bx + gw / 2, yy + 23, nm, 14, '700' if on else '500', '#FFFFFF' if on else C['ink'], 'mm')
        if k == 1:
            cv.badge(bx + gw - 38, yy - 10, '기본', C['ink'], '#FFFFFF', 10)
    yy += 60
    cv.t(x0, yy, '너무 민감하지 않게 처음엔 약하게', 11, '400', C['mute'], 'lm')
    yy += 22
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    yy += 30
    cv.t(x0, yy, '흔들림 보정', 14, '500', C['ink'], 'lm')
    cv.t(x0, yy + 20, '약하게 켬 · 획이 늦게 따라오지 않게', 11, '400', C['mute'], 'lm')
    cv.toggle(x1 - 44, yy - 3, True)
    yy += 50
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    yy += 26
    cv.t(x0, yy, '손가락으로 쓸 땐 필압 없이 보통 굵기', 12, '500', C['ink'], 'lm')
    cv.t(x0, yy + 22, '연필은 살짝 눌러도 읽히는 진하기부터 시작', 12, '500', C['ink'], 'lm')
    # 써 보기 칸: 가로는 바로 오른쪽, 세로는 팝오버 아래
    if land:
        tx0, ty0, tx1, ty1 = X0 + pw + 18, 128, X0 + pw + 18 + 380, 128 + (420 if compare else 330)
    else:
        tx0, ty0, tx1, ty1 = X0, 128 + ph + 16, W - 16, 128 + ph + 16 + (340 if compare else 250)
    cv.card(tx0 - 6, ty0 - 6, tx1 + 6, ty1 + 6, r=20, fill='#FFFFFF')
    try_box(cv, tx0, ty0, tx1, ty1, pr, compare)
    lg_y = ty1 + 20
    if toast:
        f0, f1 = pos['fav'][1]
        cx = (f0 + f1) / 2
        cv.badge(f1 - 14, 64, '만', C['acc'], '#FFFFFF', 9)
        tw_ = 420
        bx0 = min(max(16, cx - 60), W - 16 - tw_) if land else W - 16 - tw_
        if land:
            bx0, byy = tx0, ty1 + 18
        else:
            byy = ty1 + 18
        cv.card(bx0, byy, bx0 + tw_, byy + 44, r=22, fill=C['ink'])
        cv.t(bx0 + 20, byy + 22, '즐겨찾는 펜 2번에 만년필 · 보통까지 저장했어요', 12, '500', '#FFFFFF', 'lm')
        lg_y = byy + 62
    return (x0, y0, x1, y1, tx0, ty0, tx1, ty1, lg_y)


@dscreen('팝업_펜설정_쓰는느낌')
def d_penfeel(cv):
    land = cv.W > 1000
    x0, y0, x1, y1, tx0, ty0, tx1, ty1, lg_y = pen_feel(cv, 1)
    num(cv, x1 - 200, y0 - 44 + 15, 1, r=10)
    num(cv, x0 + 70, y0 + 6, 2, r=10)
    num(cv, x0 + 82, y0 + 126, 3, r=10)
    num(cv, tx0 + 82, ty0 + 22, 4, r=10)
    lg = ['펜 설정 안에 [쓰는 느낌] 칸', '펜 종류는 볼펜·만년필 두 가지', '필압 [끔][약하게][보통], 기본 약하게', '바로 옆 써 보기 칸에서 확인']
    if land:
        legend(cv, tx0, lg_y, tx1, '필압 설정', lg)
    else:
        legend(cv, 24, lg_y, 560, '필압 설정', lg)


@dscreen('상태_필압_세기비교')
def d_penfeel2(cv):
    land = cv.W > 1000
    x0, y0, x1, y1, tx0, ty0, tx1, ty1, lg_y = pen_feel(cv, 2, compare=True, toast=True)
    num(cv, tx0 + 82, ty0 + 22, 1, r=10)
    f0, f1 = cv._tb['fav'][1]
    num(cv, f0 - 4, 60, 2, r=9)
    lg = ['세기마다 같은 획을 나란히 비교', '즐겨찾는 펜 칸에 펜 종류·세기까지 저장']
    if land:
        if lg_y + 110 < cv.H:
            legend(cv, tx0, lg_y, tx1, '세기 비교 · 저장', lg)
    else:
        legend(cv, 24, lg_y, 560, '세기 비교 · 저장', lg)


def _write_l21(cv):
    land = cv.W > 1000
    x0, y0, x1, y1 = S0.write_shell(cv, 0)
    lx1 = x0 + (x1 - x0) * (0.6 if land else 1)
    rows = S0.group(cv, x0, y0, lx1, '펜', 3)
    S0.field(cv, x0 + 16, rows[0] - 8, lx1 - 16, '기본 펜 종류', [['볼펜', '만년필'], 1], '볼펜 일정 · 만년필 필압')
    S0.field(cv, x0 + 16, rows[1] - 8, lx1 - 16, '필압 세기', [['끔', '약하게', '보통'], 1], '처음엔 약하게')
    S0.field(cv, x0 + 16, rows[2] - 8, lx1 - 16, '흔들림 보정', True, '약하게 · 늦게 따라오지 않게')
    rows = S0.group(cv, x0, rows[2] + 40, lx1, '손바닥', 2)
    S0.field(cv, x0 + 16, rows[0] - 8, lx1 - 16, '펜슬로만 쓰기', True, '손가락은 넘기기·고르기만')
    S0.field(cv, x0 + 16, rows[1], lx1 - 16, '손 놓는 쪽', [['오른손', '왼손'], 0])
    cv.t(x0 + 4, rows[1] + 48, '손가락으로 쓸 땐 필압 없이 보통 굵기예요', 12, '400', C['mute'], 'lm')
    if land:
        tx0, ty0, tx1, ty1 = lx1 + 16, y0 + 8, x1, y1 - 10
    else:
        tx0, ty0, tx1, ty1 = x0, rows[1] + 76, x1, min(y1 - 24, rows[1] + 76 + 262)
    try_box(cv, tx0, ty0, tx1, ty1, 1, compare=True)
    cv._wb = (x0, y0, lx1, tx0, ty0, tx1, ty1)


@dscreen('설정_쓰기_필압')
def d_set_write(cv):
    land = cv.W > 1000
    old = S0.REG['설정_쓰기']
    S0.REG['설정_쓰기'] = _write_l21
    try:
        SB.REGB['설정_쓰기'](cv)
    finally:
        S0.REG['설정_쓰기'] = old
    x0, y0, lx1, tx0, ty0, tx1, ty1 = cv._wb
    num(cv, x0 + 40, y0 + 12, 1, r=10)
    num(cv, tx0 + 82, ty0 + 22, 2, r=10)


# ================= 5회차: 디자인학습 22차 내보내기·인쇄 (L22) =================
WD = '월화수목금토일'
HWS = [['치과 3시', '표 고치기', '산책'], ['회의 준비', '보고서', '장보기'], ['운동 30분', '블로그', '빨래'],
       ['독서', '정리', '물 8잔'], ['영화', '산책', '일기'], ['청소', '장보기', '요리'], ['쉬기', '계획', '산책']]


def chips(cv, x, y, items, sel, h=34, size=13):
    for k, it in enumerate(items):
        on = k == sel
        x = cv.pill(x, y, it, size, '700' if on else '500', C['acc'] if on else '#FFFFFF', '#FFFFFF' if on else C['ink'], h=h,
                    outline=None if on else '#DCCFCF') + 8
    return x


def opt_row(cv, L, y, label):
    cv.t(L, y, label, 13, '700', C['acc2'], 'lm')
    return y + 16


def export_dialog(cv, mode='week'):
    W, H = cv.W, cv.H
    land = W > 1000
    daily_bg(cv)
    dim_all(cv, 0.32)
    dw = 1010 if land else W - 32
    dh = (690 if mode == 'custom' else 640) if land else 1080
    x0, y0 = (W - dw) / 2, (H - dh) / 2 + (0 if land else 10)
    x1, y1 = x0 + dw, y0 + dh
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    L = x0 + 24
    cv.t(L, y0 + 34, '내보내기 · 인쇄', 18, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 34, y0 + 34, 'x', r=16, fill='#FFFFFF')
    oR = (x0 + 540) if land else x1 - 24
    y = y0 + 70
    # [이 쪽][기간 고르기]
    tw_ = (oR - L - 10) / 2
    for k, (a, b) in enumerate([('이 쪽', '12월 14일 하루 쪽 1장'), ('기간 고르기', '날짜로 여러 쪽')]):
        bx = L + k * (tw_ + 10)
        on = k == 1
        cv.rect(bx, y, bx + tw_, y + 54, fill=C['accL'] if on else '#FFFFFF', r=12, outline=C['acc'] if on else '#DCCFCF', w=1.4 if on else 1)
        cv.t(bx + 16, y + 19, a, 14, '700', C['ink'], 'lm')
        cv.t(bx + 16, y + 38, b, 11, '400', C['mute'], 'lm')
    y += 76
    y = opt_row(cv, L, y, '기간')
    rsel = {'week': 1, 'custom': 3, 'month': 2}[mode]
    chips(cv, L, y, ['오늘', '이번 주', '이번 달', '직접 고르기'], rsel)
    span = {'week': '12월 14–20일 · 하루 쪽 7개', 'custom': '12월 1–10일 · 하루 쪽 10개', 'month': '12월 1–31일 · 하루 쪽 31개'}[mode]
    cv.t(L, y + 52, span, 12, '500', C['mute'], 'lm')
    y += 78
    cal_bot = y
    if mode == 'custom':
        # 작은 달력: 1–10 범위
        cw_ = min(44, (oR - L) / 7)
        rh_ = 24 if land else 30
        cv.rect(L, y, L + cw_ * 7 + 16, y + 30 + 5 * rh_, fill='#FFFFFF', r=12, outline='#EADFDD')
        for k in range(7):
            cv.t(L + 8 + cw_ * k + cw_ / 2, y + 16, WD[k], 11, '700', C['mute'], 'mm')
        for d in range(1, 32):
            idx = d + 0  # 12월 1일 = 화요일 → 월요일 시작에서 1칸 밀림
            r_, c_ = divmod(idx, 7)
            cx, cy = L + 8 + cw_ * c_ + cw_ / 2, y + 40 + r_ * rh_
            inr = 1 <= d <= 10
            if inr:
                cv.rect(cx - (0 if d == 1 else cw_ / 2), cy - 11, cx + (0 if d == 10 else cw_ / 2), cy + 11, fill=C['accL'])
            if d in (1, 10):
                cv.circle(cx, cy, 12, C['acc'])
            cv.t(cx, cy, str(d), 12, '700' if d in (1, 10) else '500', '#FFFFFF' if d in (1, 10) else C['ink'], 'mm')
        y += 30 + 5 * rh_ + 12
    y = opt_row(cv, L, y, '형식')
    fsel = 1 if mode == 'custom' else 0
    e = chips(cv, L, y, ['PDF', '이미지 (쪽마다 한 장)'], fsel)
    y += 52
    y = opt_row(cv, L, y, '화질')
    e = chips(cv, L, y, ['작게', '보통', '크게'], 1)
    size = {'week': '약 3MB', 'custom': '약 4MB', 'month': '약 12MB'}[mode]
    cv.t(e + 6, y + 17, size, 12, '500', C['mute'], 'lm')
    y += 54
    tpl_on = mode != 'custom'
    cv.t(L, y + 6, '쪽 양식(줄·칸) 넣기', 14, '500', C['ink'], 'lm')
    cv.t(L, y + 26, '끄면 쓴 글씨만 · 인쇄할 때 잉크 아끼기', 11, '400', C['mute'], 'lm')
    cv.toggle(oR - 44, y - 6, tpl_on)
    y += 48
    cv._fy = y + 37
    cv.t(L, y + 6, '파일 이름', 13, '700', C['acc2'], 'lm')
    fname = {'week': '2026-12-14~20_하루쪽.pdf', 'custom': '2026-12-01~10_하루쪽 (10장)', 'month': '2026-12_하루쪽.pdf'}[mode]
    cv.rect(L, y + 20, oR, y + 54, fill='#FFFFFF', r=10, outline='#E3D7D5')
    cv.t(L + 12, y + 37, fname, 13, '500', C['ink'], 'lm')
    cv.badge(oR - 84, y + 27, '날짜로 자동', C['accLL'], C['acc2'], 10)
    y += 64
    # 미리 보기
    if land:
        px0, py0, px1, py1 = x0 + 564, y0 + 70, x1 - 24, y1 - 84
    else:
        px0, py0, px1, py1 = L, y + 6, oR, y1 - 84
    cv.rect(px0, py0, px1, py1, fill='#EFE8E4', r=14)
    cv.t(px0 + 16, py0 + 22, '미리 보기', 13, '700', C['ink'], 'lm')
    cv.t(px1 - 16, py0 + 22, '종이 한 장 = 하루 쪽 하나', 11, '500', C['acc2'], 'rm')
    days = {'week': [(14 + i, WD[i]) for i in range(7)], 'custom': [(1 + i, WD[(1 + i) % 7]) for i in range(10)], 'month': [(1 + i, WD[(1 + i) % 7]) for i in range(31)]}[mode]
    n = len(days)
    # 큰 두 장 + 아래 작은 줄
    bw = (px1 - px0 - 48) / 2
    bh = min(bw * 1.41, (py1 - py0) * 0.62)
    bw = bh / 1.41
    gx = (px1 - px0 - 2 * bw) / 3
    for k in range(2):
        d, wd = days[k]
        sx, sy = px0 + gx + k * (bw + gx), py0 + 44
        cv.rect(sx + 3, sy + 4, sx + bw + 3, sy + bh + 4, fill='#D9CDC9', r=3)
        tpl_thumb(cv, sx, sy, bw, bh, 'flow' if tpl_on else 'none', date=f'12월 {d}일 {wd}', hand=True, hs=18 if land else 22, hw=HWS[k % 7])
        cv.t(sx + bw / 2, sy + bh + 16, f'{k + 1} / {n}', 11, '500', C['mute'], 'mm')
    ty = py0 + 44 + bh + 36
    sw = 34
    shw = sw * 1.41
    cnt = int((px1 - px0 - 24) // (sw + 6))
    for k in range(min(n, cnt)):
        sx = px0 + 14 + k * (sw + 6)
        if ty + shw > py1 - 30:
            break
        cv.rect(sx, ty, sx + sw, ty + shw, fill='#FFFFFF', r=2, outline=C['acc'] if k < 2 else '#DCCFCF', w=1.2 if k < 2 else 1)
        cv.t(sx + sw / 2, ty + 9, str(days[k][0]), 8, '700', C['ink'], 'mm')
        if tpl_on:
            for j in range(3):
                cv.line([(sx + 4, ty + 18 + j * 8), (sx + sw - 4, ty + 18 + j * 8)], '#EADFDF', 1)
    if n > cnt and ty + shw <= py1 - 30:
        cv.t(px1 - 16, ty + shw + 14, f'+{n - cnt}쪽', 11, '700', C['mute'], 'rm')
    cv.t(px0 + 16, py1 - 16, '날짜 머리말은 자동, 한 쪽이 두 장으로 갈라지지 않아요', 11, '400', C['mute'], 'lm')
    # 단추
    by = y1 - 60
    lab = {'week': '7쪽 내보내기', 'custom': '이미지 10장 내보내기', 'month': '31쪽 내보내기'}[mode]
    aw = cv.tw(lab, 14, '700') + 32
    cv.pill(x1 - 24 - aw, by, lab, 14, '700', C['ink'], '#FFFFFF', h=40, padx=16)
    cv.pill(x1 - 24 - aw - 150, by, '인쇄하기', 14, '500', '#FFFFFF', h=40, padx=16, outline='#E3DADA')
    cv._ex = (x0, y0, x1, y1, L, oR, px0, py0, px1, py1, by)
    return cv._ex


@dscreen('팝업_내보내기_기간')
def d_export(cv):
    land = cv.W > 1000
    x0, y0, x1, y1, L, oR, px0, py0, px1, py1, by = export_dialog(cv, 'week')
    num(cv, L + 4, y0 + 70 + 4, 1, r=10)
    num(cv, L + 42, y0 + 146 + 8, 2, r=10)
    num(cv, oR - 104, cv._fy - 18, 3, r=10)
    num(cv, px0 + 92, py0 + 22, 4, r=10)
    lg = ['공유에서 [이 쪽] [기간 고르기] 바로 보이기', '기간은 날짜 단추, 검색 범위와 같은 모양', '파일 이름은 날짜로 자동', '하루 쪽 하나 = 종이 한 장 미리 보기']
    if not land:
        pass
    cv._lg = lg


@dscreen('팝업_내보내기_직접고르기')
def d_export_custom(cv):
    x0, y0, x1, y1, L, oR, px0, py0, px1, py1, by = export_dialog(cv, 'custom')
    num(cv, L + 130, y0 + 146 + 8, 1, r=10)
    num(cv, px0 + 92, py0 + 22, 2, r=10)


def export_progress(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    export_dialog(cv, 'month')
    dim_all(cv, 0.35)
    cw = 520
    cx0 = (W - cw) / 2
    cy0 = H / 2 - (170 if land else 200)
    cv.card(cx0, cy0, cx0 + cw, cy0 + 150, r=20, fill=C['dlg'])
    cv.t(cx0 + 22, cy0 + 32, '내보내는 중 · 18 / 31쪽', 16, '700', C['ink'], 'lm')
    cv.t(cx0 + 22, cy0 + 56, '2026-12_하루쪽.pdf · 다른 쪽을 써도 돼요', 12, '400', C['mute'], 'lm')
    cv.rect(cx0 + 22, cy0 + 80, cx0 + cw - 22, cy0 + 90, fill='#EADCDC', r=5)
    cv.rect(cx0 + 22, cy0 + 80, cx0 + 22 + (cw - 44) * 18 / 31, cy0 + 90, fill=C['acc'], r=5)
    cv.pill(cx0 + cw - 90, cy0 + 104, '취소', 13, '500', '#FFFFFF', h=34, outline='#E3DADA')
    # 끝난 뒤 한 줄
    dy0 = cy0 + 180
    cv.t(cx0 + 4, dy0 - 10, '다 되면', 11, '700', '#FFFFFF', 'lm')
    cv.card(cx0, dy0, cx0 + cw, dy0 + 128, r=20, fill='#FFFFFF')
    cv.circle(cx0 + 36, dy0 + 34, 14, C['green'])
    cv.t(cx0 + 36, dy0 + 34, '✓', 14, '700', '#FFFFFF', 'mm')
    cv.t(cx0 + 60, dy0 + 26, '31쪽 · 12MB로 만들었어요', 15, '700', C['ink'], 'lm')
    cv.t(cx0 + 60, dy0 + 46, '2026-12_하루쪽.pdf', 12, '500', C['mute'], 'lm')
    bx = cv.pill(cx0 + 22, dy0 + 76, '파일 앱에 저장', 13, '700', C['ink'], '#FFFFFF', h=36) + 8
    bx = cv.pill(bx, dy0 + 76, '인쇄하기', 13, '500', '#FFFFFF', h=36, outline='#E3DADA') + 8
    cv.pill(bx, dy0 + 76, '다른 앱으로', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    return cx0, cy0, cw, dy0


@dscreen('상태_내보내기_진행')
def d_export_prog(cv):
    land = cv.W > 1000
    cx0, cy0, cw, dy0 = export_progress(cv)
    num(cv, cx0 + cw - 10, cy0 + 10, 1, r=10)
    num(cv, cx0 + cw - 10, dy0 + 10, 2, r=10)
    lg = ['긴 기간은 진행 막대와 [취소]', '끝나면 "31쪽 · 12MB" 한 줄과 저장·인쇄']
    legend(cv, cx0, dy0 + 148, cx0 + cw, '긴 기간 내보내기', lg)


# ================= 6회차: 디자인학습 23차 지우개 설정 (L23-1~8) =================
ER_SIZES = [('작게', 6), ('보통', 11), ('크게', 17)]


def erase_demo(cv, x0, y0, x1, y1, size=0, keep_hl=True, title='지우는 모습'):
    # 형광펜 위 글씨를 부분 지우개로 지우는 모습: 형광펜은 남고 글씨만 지워짐
    cv.rect(x0, y0, x1, y1, fill='#FFFFFF', r=14, outline='#EADFDF')
    cv.t(x0 + 16, y0 + 22, title, 14, '700', C['ink'], 'lm')
    L = x0 + 20
    ys = [y0 + 66, y0 + 118, y0 + 170]
    for yy in ys:
        cv.line([(L, yy + 20), (x1 - 20, yy + 20)], '#EFE6E4', 1)
    # 1줄: 형광펜 + 글씨, 가운데 일부 지움
    cv.rect(L - 4, ys[0] - 9, L + 196, ys[0] + 13, fill=C['hl'] if 'hl' in C else '#FFF1A6', r=3)
    cv.t(L, ys[0] + 2, '회의 자료 보내기', 22, 'pen', C['ink'], 'lm')
    r = ER_SIZES[size][1]
    pts = [(L + 62 + k * 8, ys[0] + 2 + (3 if k % 2 else -3)) for k in range(7)]
    hlc = C['hl'] if 'hl' in C else '#FFF1A6'
    for a, b in zip(pts, pts[1:]):
        cv.line([a, b], hlc if keep_hl else '#FFFFFF', r * 2 + 2)
    for (px, py) in pts:
        cv.circle(px, py, r + 1, hlc if keep_hl else '#FFFFFF')
    ex, ey = pts[-1]
    cv.circle(ex, ey, r, None, outline=C['blue'], w=2)
    cv.t(ex + r + 8, ey - 24, '펜 끝 크기 원', 11, '700', C['blue'], 'lm')
    # 2줄: 획 전체 지우개 비교용 글씨 (그대로)
    cv.t(L, ys[1] + 2, '치과 예약 3시', 22, 'pen', C['ink'], 'lm')
    cv.t(L, ys[2] + 2, '산책 30분', 22, 'pen', C['blue'], 'lm')
    cv.t(L, y1 - 20, '형광펜은 남고 글씨만 지워져요', 12, '500', C['mute'], 'lm')


def eraser_pop(cv, size=0, mode=0):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(2, 1, hint=False)):
        s_daily(cv)
    pos = cv._tb
    ex0, ex1 = pos['eraser']
    ax = (ex0 + ex1) / 2
    # 길게 누름 표시
    cv.rect(ex0 - 4, 62 + 3, ex1 + 4, 62 + 49, fill=None, outline=C['acc'], w=2, r=23)
    pw, ph = 440, 402
    X0 = max(16, min(ax - 150, W - 16 - pw)) if not land else 16
    x0, y0, x1, y1 = SB.popover_b(cv, X0, 128, pw, ph, '지우개', ax)
    cv.t(x0 + 64, y0 - 28, '길게 눌러 열었어요', 11, '500', C['mute'], 'lm')
    yy = y0 + 6
    cv.t(x0, yy, '방식', 13, '700', C['acc2'], 'lm')
    yy += 16
    bw = (x1 - x0 - 10) / 2
    for k, (nm, sub) in enumerate([('부분', '지나간 곳만'), ('획 전체', '닿은 획 한 번에')]):
        bx = x0 + k * (bw + 10)
        on = k == mode
        cv.rect(bx, yy, bx + bw, yy + 56, fill=C['accL'] if on else '#F6F1F0', r=12, outline=C['acc'] if on else None, w=1.6)
        cv.t(bx + 14, yy + 20, nm, 14, '700', C['ink'], 'lm')
        cv.t(bx + 14, yy + 40, sub, 11, '400', C['mute'], 'lm')
        if on:
            cv.circle(bx + bw - 16, yy + 18, 9, C['acc'])
            cv.t(bx + bw - 16, yy + 18, '✓', 10, '700', '#FFFFFF', 'mm')
    yy += 76
    cv.t(x0, yy, '크기', 13, '700', C['acc2'], 'lm')
    cv.t(x1, yy, '고른 크기 기억', 11, '500', C['mute'], 'rm')
    yy += 16
    gw = (x1 - x0 - 16) / 3
    for k, (nm, r) in enumerate(ER_SIZES):
        bx = x0 + k * (gw + 8)
        on = k == size
        cv.rect(bx, yy, bx + gw, yy + 64, fill=C['accL'] if on else '#FFFFFF', r=12, outline=C['acc'] if on else '#DCCFCF', w=1.4 if on else 1.1)
        cv.circle(bx + gw / 2, yy + 24, r, C['acc'] if on else None, outline=None if on else '#9C8F90', w=1.6)
        cv.t(bx + gw / 2, yy + 52, nm, 12, '700' if on else '500', C['acc'] if on else C['ink'], 'mm')
        if k == 0:
            cv.badge(bx + gw - 38, yy - 10, '기본', C['ink'], '#FFFFFF', 10)
    yy += 92
    cv.line([(x0, yy - 14), (x1, yy - 14)], '#F1EAEA', 1)
    cv.t(x0, yy + 6, '형광펜은 남기기', 14, '500', C['ink'], 'lm')
    cv.t(x0, yy + 26, '손글씨만 지우고 형광펜 칠은 그대로', 11, '400', C['mute'], 'lm')
    cv.toggle(x1 - 44, yy + 3, True)
    yy += 52
    cv.t(x0, yy + 6, '지우고 나면 펜으로 돌아가기', 14, '500', C['ink'], 'lm')
    cv.t(x0, yy + 26, '펜슬을 떼면 쓰던 펜으로', 11, '400', C['mute'], 'lm')
    cv.toggle(x1 - 44, yy + 3, True)
    yy += 54
    cv.line([(x0, yy - 8), (x1, yy - 8)], '#F1EAEA', 1)
    cv.t(x0, yy + 14, '이 쪽 비우기…', 14, '700', '#B23A3A', 'lm')
    cv.t(x0 + 112, yy + 14, '한 번 확인 · 휴지통에서 되돌림', 11, '400', C['mute'], 'lm')
    if land:
        tx0, ty0, tx1, ty1 = X0 + pw + 18, 128, X0 + pw + 18 + 380, 128 + 250
    else:
        tx0, ty0, tx1, ty1 = 24, 128 + ph + 16, 560, 128 + ph + 16 + 250
    cv.card(tx0 - 6, ty0 - 6, tx1 + 6, ty1 + 6, r=20, fill='#FFFFFF')
    erase_demo(cv, tx0, ty0, tx1, ty1, size)
    return x0, y0, x1, y1, tx0, ty0, tx1, ty1


@dscreen('팝업_지우개설정')
def d_eraser(cv):
    land = cv.W > 1000
    x0, y0, x1, y1, tx0, ty0, tx1, ty1 = eraser_pop(cv)
    num(cv, x0 + 46, y0 + 6, 1, r=10)
    num(cv, x0 + 46, y0 + 98, 2, r=10)
    num(cv, x0 + 128, y0 + 212, 3, r=10)
    num(cv, tx0 + 112, ty0 + 22, 4, r=10)
    lg = ['방식은 [부분][획 전체] 두 가지만', '크기 3단계, 기본 작게 · 고른 크기 기억', '형광펜 남기기·펜으로 돌아가기 기본 켬', '펜 끝에 지우개 크기 원 표시']
    if land:
        legend(cv, tx0, ty1 + 20, tx1, '지우개 설정 (L17 지우개 길게 누름)', lg)
    else:
        legend(cv, 24, ty1 + 20, 600, '지우개 설정 (L17 지우개 길게 누름)', lg)


def scribble(cv, x, y, w, h, col, wd=2.2):
    pts = []
    n = 14
    for k in range(n + 1):
        pts.append((x + w * k / n, y + (h if k % 2 else 0) + (k % 3) * 2))
    cv.line(pts, col, wd)


@dscreen('상태_지우개_긁어지우기')
def d_scratch(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(0, 1, hint=False)):
        s_daily(cv)
    pos = cv._tb
    # 오른쪽(가로) / 아래(세로)에 확대 카드: 긁기 전 → 긁은 뒤
    if land:
        cx0, cy0, cx1 = W - 16 - 420, 128, W - 16
    else:
        cx0, cy0, cx1 = 16, 610, W - 16
    ch = 250
    if land:
        # 쪽 위 「장보기 목록 정리」 줄 글씨가 지워진 모습
        cv.rect(150, 736, 528, 762, fill='#FFFFFF')
    cv.card(cx0, cy0, cx1, cy0 + ch, r=20, fill='#FFFFFF')
    cv.t(cx0 + 20, cy0 + 28, '펜으로 글씨 위를 지그재그로 긁으면', 14, '700', C['ink'], 'lm')
    L = cx0 + 24
    half = (cx1 - cx0 - 60) / 2
    for k, lab in enumerate(['긁는 중', '지운 뒤']):
        bx = L + k * (half + 12)
        cv.rect(bx, cy0 + 50, bx + half, cy0 + 130, fill='#FBF8F5', r=12, outline='#EFE6E4')
        cv.t(bx + 12, cy0 + 66, lab, 11, '700', C['mute'], 'lm')
        cv.line([(bx + 12, cy0 + 114), (bx + half - 12, cy0 + 114)], '#EFE6E4', 1)
        if k == 0:
            cv.t(bx + 14, cy0 + 98, '장보기 목록 정리', 18, 'pen', C['ink'], 'lm')
            scribble(cv, bx + 12, cy0 + 88, min(half - 30, 150), 18, C['blue'], 2.4)
        else:
            cv.t(bx + half / 2, cy0 + 98, '(빈 줄)', 12, '400', C['faint'], 'mm')
    yy = cy0 + 162
    cv.t(L, yy, '지우개로 바꾸지 않아도 지워져요', 13, '500', C['ink'], 'lm')
    cv.t(L, yy + 24, '설정 > 쓰기에서 켰을 때만 · 기본 꺼짐', 12, '500', C['acc'], 'lm')
    cv.t(L, yy + 48, '실수로 지워도 알림에서 바로 되돌려요', 12, '400', C['mute'], 'lm')
    # 알림
    bw = 470
    bx0 = (W - bw) / 2 if not land else 16 + 60
    by0 = H - (124 if not land else 74)
    cv.card(bx0, by0, bx0 + bw, by0 + 48, r=24, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 24, '긁어서 지웠어요 · 「장보기 목록 정리」', 14, '500', '#FFFFFF', 'lm')
    cv.pill(bx0 + bw - 108, by0 + 8, '실행 취소', 13, '700', '#FFFFFF', C['ink'], h=32)
    num(cv, cx1 - 18, cy0 + 28, 1, r=10)
    num(cv, bx0 - 16, by0 + 24, 2, r=10)
    lg = ['긁어서 지우기 (켰을 때만)', '지울 때마다 [실행 취소] 알림']
    if land:
        legend(cv, cx0, cy0 + ch + 20, cx1, '긁어서 지우기', lg)
    else:
        legend(cv, 24, cy0 + ch + 20, 560, '긁어서 지우기', lg)


def _write_l23(cv):
    land = cv.W > 1000
    x0, y0, x1, y1 = S0.write_shell(cv, 0)
    lx1 = x0 + (x1 - x0) * (0.6 if land else 1)
    rows = S0.group(cv, x0, y0, lx1, '지우개', 5)
    S0.field(cv, x0 + 16, rows[0] - 8, lx1 - 16, '기본 방식', [['부분', '획 전체'], 0], '지우개를 길게 눌러도 바꿔요')
    S0.field(cv, x0 + 16, rows[1] - 8, lx1 - 16, '크기', [['작게', '보통', '크게'], 0], '마지막에 고른 크기 기억')
    S0.field(cv, x0 + 16, rows[2] - 8, lx1 - 16, '형광펜은 남기기', True, '손글씨만 지워요')
    S0.field(cv, x0 + 16, rows[3] - 8, lx1 - 16, '지우고 나면 펜으로 돌아가기', True, '펜슬을 떼면 쓰던 펜')
    S0.field(cv, x0 + 16, rows[4] - 8, lx1 - 16, '긁어서 지우기', False, '켜면 지울 때마다 실행 취소 알림')
    rows2 = S0.group(cv, x0, rows[4] + 40, lx1, '애플 펜슬', 1)
    S0.field(cv, x0 + 16, rows2[0] - 8, lx1 - 16, '두 번 톡', 'iPad 설정 따름 ›', '지금: 지우개로 바꾸기')
    cv.t(x0 + 4, rows2[0] + 52, '펜·손바닥 설정은 이 위에 있어요 (아래로 내린 모습)', 12, '400', C['mute'], 'lm')
    if land:
        tx0, ty0, tx1, ty1 = lx1 + 16, y0 + 8, x1, y0 + 8 + 256
    else:
        tx0, ty0, tx1, ty1 = x0, rows2[0] + 76, x1, rows2[0] + 76 + 150
    cv.rect(tx0, ty0, tx1, ty1, fill='#FFFFFF', r=14, outline='#EADFDF')
    cv.t(tx0 + 16, ty0 + 24, '펜슬 두 번 톡', 14, '700', C['ink'], 'lm')
    cv.t(tx0 + 16, ty0 + 46, 'iPad 설정 > Apple Pencil에서 바꿔요', 11, '400', C['mute'], 'lm')
    opts = [('지우개로 바꾸기', True), ('이전 도구로', False), ('아무것도 안 함', False)]
    if land:
        for k, (nm, on) in enumerate(opts):
            yy = ty0 + 82 + k * 44
            cv.rect(tx0 + 14, yy - 18, tx1 - 14, yy + 18, fill=C['accLL'] if on else '#F8F3F2', r=10, outline=C['acc'] if on else None, w=1.2)
            cv.t(tx0 + 28, yy, nm, 13, '700' if on else '500', C['acc'] if on else C['ink'], 'lm')
            if on:
                cv.t(tx1 - 28, yy, '지금', 11, '700', C['acc'], 'rm')
        cv.t(tx0 + 16, ty1 - 44, '앱 안에서 따로 정하지 않아요', 12, '500', C['ink'], 'lm')
        cv.t(tx0 + 16, ty1 - 22, '다른 앱과 같은 동작', 11, '400', C['mute'], 'lm')
    else:
        bx = tx0 + 14
        for k, (nm, on) in enumerate(opts):
            w = cv.tw(nm, 12, '700') + 28
            cv.rect(bx, ty0 + 66, bx + w, ty0 + 100, fill=C['accLL'] if on else '#F8F3F2', r=10, outline=C['acc'] if on else None, w=1.2)
            cv.t(bx + w / 2, ty0 + 83, nm, 12, '700' if on else '500', C['acc'] if on else C['ink'], 'mm')
            bx += w + 8
        cv.t(tx0 + 16, ty1 - 26, '앱 안에서 따로 정하지 않아요 · 다른 앱과 같은 동작', 12, '500', C['ink'], 'lm')
    cv._wb = (x0, y0, lx1, tx0, ty0, tx1, ty1, rows)


@dscreen('설정_쓰기_지우개')
def d_set_eraser(cv):
    old = S0.REG['설정_쓰기']
    S0.REG['설정_쓰기'] = _write_l23
    try:
        SB.REGB['설정_쓰기'](cv)
    finally:
        S0.REG['설정_쓰기'] = old
    x0, y0, lx1, tx0, ty0, tx1, ty1, rows = cv._wb
    num(cv, x0 + 64, y0 + 8, 1, r=10)
    num(cv, x0 + 132, rows[4] - 8, 2, r=10)
    num(cv, tx0 + 140, ty0 + 24, 3, r=10)


if __name__ == '__main__':
    names = sys.argv[1:] or list(REGD)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REGD[n](cv)
            cv.save(f'{OUT}{n}_{suf}_L.png')
            print('ok', n, suf)
