# A 14회차: 디자인개선 우선순위 목록(23:50 갱신) 3~6번 → 도구 줄 고치기·펜 설정·접은 도구 줄·펜 팔레트·쪽마다 펜 기억
# 실행: python3 screens_a14.py [이름 ...]  → screens/full/이름_가로.png, 이름_세로.png
import sys
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from screens_b import *
from screens import note_tip  # noqa  (screens + B의 L17 도구 줄)
import screens as S0
import screens_b as SB

REGA = {}


def ascreen(name):
    def deco(fn):
        REGA[name] = fn
        return fn
    return deco


def daily_l17(cv, tool=0, fav=1, **kw):
    with patched(planner_bar=planner_bar_v2, toolbar=l17(tool, fav, hint=False, **kw)):
        s_daily(cv)
    return cv._tb


def minus_badge(cv, x, y):
    cv.circle(x, y, 10, '#D9403A', outline='#FFFFFF', w=2)
    cv.line([(x - 4.5, y), (x + 4.5, y)], '#FFFFFF', 2.2)


def plus_badge(cv, x, y):
    cv.circle(x, y, 10, C['green'], outline='#FFFFFF', w=2)
    cv.line([(x - 4.5, y), (x + 4.5, y)], '#FFFFFF', 2.2)
    cv.line([(x, y - 4.5), (x, y + 4.5)], '#FFFFFF', 2.2)


def tool_icon(cv, cx, cy, kind):
    if kind == 'pen':
        cv.pen(cx, cy, 'ball', C['blue'], 0.9)
    elif kind == 'hl':
        cv.pen(cx, cy, 'hl', C['yellow'], 0.85)
    elif kind == 'ruler':
        cv.rect(cx - 12, cy - 5, cx + 12, cy + 5, outline=C['ink'], w=1.6, r=2)
        for k in range(5):
            cv.line([(cx - 8 + k * 4, cy - 5), (cx - 8 + k * 4, cy - (1 if k % 2 else -1))], C['ink'], 1.2)
    else:
        cv.iconbtn(cx, cy, kind, r=0, fill=None)


def chip(cv, x, y, w, h, kind, lab, badge=None, lifted=False, ghost=False):
    if ghost:
        dash_box(cv, x, y, x + w, y + h, C['acc'], 1.4, 5, 4)
        return
    if lifted:
        cv.card(x, y, x + w, y + h, r=14, outline=C['acc'])
    else:
        cv.rect(x, y, x + w, y + h, fill='#FFFFFF', r=14, outline='#E6DADA')
    tool_icon(cv, x + 24, y + h / 2, kind)
    cv.t(x + 44, y + h / 2, lab, 13, '700', C['ink'], 'lm')
    # 끌기 손잡이 (세 줄)
    for k in range(3):
        cv.line([(x + w - 22, y + h / 2 - 5 + k * 5), (x + w - 12, y + h / 2 - 5 + k * 5)], '#B9AEAE', 1.4)
    if badge == '-':
        minus_badge(cv, x + 2, y + 2)
    elif badge == '+':
        plus_badge(cv, x + 2, y + 2)


@ascreen('상태_도구줄편집')
def a_toolbar_edit(cv):
    # A54 (우선순위 3): −로 숨기기·+로 꺼내기, 끌어서 순서, 실행 취소 자리 왼쪽·오른쪽, 기본값으로
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    SB.dim(cv, 0)
    cw = 880 if land else 780
    x0 = (W - cw) / 2
    y0 = 96 if land else 150
    ch = 668 if land else 728
    cv.card(x0, y0, x0 + cw, y0 + ch, r=24)
    L, R = x0 + 28, x0 + cw - 28
    cv.t(L, y0 + 36, '도구 줄 고치기', 19, '700', C['ink'], 'lm')
    cv.t(L, y0 + 64, '−를 누르면 숨기고, +를 누르면 꺼내요. 칸을 끌어서 순서를 바꿔요.', 13, '500', C['mute'], 'lm')
    cv.pill(R - 76, y0 + 20, '완료', 14, '700', C['acc'], '#FFFFFF', h=36, padx=20)

    # 1) 보이는 도구
    yy = y0 + 104
    cv.t(L, yy, '도구 줄에 보이는 것  5', 13, '700', C['acc2'], 'lm')
    yy += 20
    cols = 3 if land else 2
    gap = 14
    cwid = (R - L - gap * (cols - 1)) / cols
    chh = 52
    shown = [('pen', '펜'), ('hl', '형광펜'), ('eraser', '지우개'), ('undo', '실행 취소'), ('lasso', '올가미')]
    rows_ = (len(shown) + cols - 1) // cols
    cv.rect(L - 8, yy - 6, R + 8, yy + rows_ * (chh + 12) + 20, fill='#FBF6F4', r=16)
    for i, (k, lab) in enumerate(shown):
        r, c = divmod(i, cols)
        cx0 = L + c * (cwid + gap)
        cy0 = yy + 6 + r * (chh + 12)
        if k == 'undo':
            # 끌어서 옮기는 중: 원래 자리는 점선, 들린 칸은 그림자
            chip(cv, cx0, cy0, cwid, chh, k, lab, ghost=True)
            lx, ly = cx0 + 10, cy0 + 16
            chip(cv, lx, ly, cwid, chh, k, lab, badge='-', lifted=True)
            finger(cv, lx + cwid - 30, ly + chh - 8)
        else:
            chip(cv, cx0, cy0, cwid, chh, k, lab, badge='-')
    # 들어갈 자리 줄 (올가미 뒤)
    i = len(shown)
    r, c = divmod(i, cols)
    ix = L + c * (cwid + gap) - gap / 2 if c else L - 6
    iy = yy + 6 + r * (chh + 12)
    if c == 0:
        r2, c2 = divmod(i - 1, cols)
        ix = L + c2 * (cwid + gap) + cwid + gap / 2
        iy = yy + 6 + r2 * (chh + 12)
    cv.line([(ix, iy - 4), (ix, iy + chh + 4)], C['acc'], 3)
    yy += rows_ * (chh + 12) + 42

    # 2) 숨겨 둔 도구
    cv.t(L, yy, '숨겨 둔 도구  6', 13, '700', C['acc2'], 'lm')
    cv.t(R, yy, '+를 누르면 도구 줄 끝에 붙어요', 12, '500', C['mute'], 'rm')
    yy += 20
    hidden = [('redo', '다시 하기'), ('star', '도장'), ('inbox', '사진 붙이기'), ('panel', '글상자'), ('focus', '확대 칸'), ('ruler', '자')]
    hc = 3
    hw = (R - L - gap * (hc - 1)) / hc
    for i, (k, lab) in enumerate(hidden):
        r, c = divmod(i, hc)
        chip(cv, L + c * (hw + gap), yy + 6 + r * (chh + 12), hw, chh, k, lab, badge='+')
    yy += 2 * (chh + 12) + 26

    # 3) 실행 취소 자리 · 기본값
    cv.line([(L, yy - 8), (R, yy - 8)], '#F1EAEA', 1)
    cv.t(L, yy + 18, '실행 취소 자리', 15, '700', C['ink'], 'lm')
    cv.t(L, yy + 42, '왼손으로 쓰면 왼쪽이 손에 가려지지 않아요', 12, '500', C['mute'], 'lm')
    cv.seg(R - 240, yy + 12, ['왼쪽 (왼손)', '오른쪽'], 1, h=36, size=13)
    yy += 70
    cv.t(L, yy + 18, '즐겨찾는 펜 5칸은 늘 보여요', 15, '700', C['ink'], 'lm')
    cv.t(L, yy + 42, '펜 칸은 숨길 수 없고, 칸을 길게 눌러 바꿔요', 12, '500', C['mute'], 'lm')
    for i, f in enumerate(FAV):
        fav_slot(cv, R - 5 * 40 + 6 + i * 40, yy + 12, 34, f)
    yy += 70
    bw = 200
    cv.rect(L, yy, L + bw, yy + 44, fill='#FFFFFF', r=16, outline='#E3D5D5')
    cv.t(L + bw / 2, yy + 22, '기본값으로 되돌리기', 13, '700', C['ink'], 'mm')
    cv.t(L + bw + 16, yy + 22, '기본: 펜 · 형광펜 · 지우개 · 올가미 · 실행 취소', 12, '400', C['mute'], 'lm')


def eyedrop(cv, cx, cy, col=None):
    col = col or C['ink']
    cv.line([(cx - 8, cy + 8), (cx + 3, cy - 3)], col, 2.4)
    cv.circle(cx + 6, cy - 6, 5, col)
    cv.circle(cx - 9, cy + 9, 1.8, col)


@ascreen('팝업_펜설정')
def a_pen_pop(cv):
    # A55 (우선순위 4): 굵기 5단계 + 미세 조절, 빠른 색 8 + 스포이트 + 내 색, 큰 팔레트는 '더 많은 색'으로
    W, H = cv.W, cv.H
    land = W > 1000
    pos = daily_l17(cv, 0, 1)
    px0, px1 = pos['pen']
    ax = (px0 + px1) / 2
    pw = 440
    X0 = max(16, min(ax - 60, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 128, pw, 500, '펜 · 볼펜', ax)
    # 미리 보기
    cv.rect(x0, y0, x1, y0 + 64, fill='#FBF6F4', r=14)
    cv.hand(x0 + 18, y0 + 14, '오늘 할 일 정리', 30, C['blue'])
    cv.t(x1 - 14, y0 + 50, '미리 보기', 11, '500', C['faint'], 'rm')
    yy = y0 + 92
    cv.t(x0, yy, '굵기', 13, '700', C['acc2'], 'lm')
    cv.t(x1, yy, '0.5 mm', 13, '700', C['ink'], 'rm')
    yy += 18
    th = [0.3, 0.5, 0.7, 1.0, 1.5]
    bw = (x1 - x0 - 4 * 8) / 5
    for k, t in enumerate(th):
        bx = x0 + k * (bw + 8)
        sel = t == 0.5
        cv.rect(bx, yy, bx + bw, yy + 52, fill=C['accL'] if sel else '#F6F1F0', r=12, outline=C['acc'] if sel else None, w=1.6)
        cv.line([(bx + 16, yy + 22), (bx + bw - 16, yy + 18)], C['blue'], 1.2 + t * 3)
        cv.t(bx + bw / 2, yy + 40, f'{t}', 11, '700' if sel else '500', C['ink'], 'mm')
    yy += 70
    # 미세 조절 슬라이더
    cv.t(x0, yy, '가늘게', 11, '500', C['mute'], 'lm')
    cv.t(x1, yy, '굵게', 11, '500', C['mute'], 'rm')
    sx0, sx1 = x0 + 48, x1 - 40
    cv.rect(sx0, yy - 3, sx1, yy + 3, fill='#EADCDC', r=3)
    kx = sx0 + (sx1 - sx0) * 0.2
    cv.rect(sx0, yy - 3, kx, yy + 3, fill=C['acc'], r=3)
    cv.circle(kx, yy, 13, '#FFFFFF', outline=C['acc'], w=2)
    yy += 36
    cv.line([(x0, yy - 8), (x1, yy - 8)], '#F1EAEA', 1)
    cv.t(x0, yy + 10, '빠른 색', 13, '700', C['acc2'], 'lm')
    yy += 30
    quick = ['#2A2224', '#3E63C9', '#D9403A', '#A8475F', '#3D8B5A', '#E9873A', '#F2C94C', '#6B5A9E']
    gw = (x1 - x0) / 9
    for k, col in enumerate(quick):
        cx = x0 + gw * k + gw / 2
        cv.circle(cx, yy + 18, 17, col)
        if k == 1:
            cv.circle(cx, yy + 18, 22, outline=C['acc'], w=2)
    ex = x0 + gw * 8 + gw / 2
    cv.circle(ex, yy + 18, 19, '#FFFFFF', outline='#E3D5D5')
    eyedrop(cv, ex, yy + 18)
    yy += 52
    cv.t(x0, yy + 10, '내 색', 13, '700', C['acc2'], 'lm')
    cv.t(x1, yy + 10, '스포이트로 집은 색이 여기 남아요', 11, '500', C['mute'], 'rm')
    yy += 30
    mine = ['#B36A82', '#2E9C9A', '#8C6A4F']
    for k in range(6):
        cx = x0 + gw * k + gw / 2
        if k < len(mine):
            cv.circle(cx, yy + 18, 17, mine[k])
        else:
            cv.circle(cx, yy + 18, 17, '#FFFFFF', outline='#D9CBCB')
            if k == len(mine):
                cv.line([(cx - 6, yy + 18), (cx + 6, yy + 18)], C['faint'], 1.8)
                cv.line([(cx, yy + 12), (cx, yy + 24)], C['faint'], 1.8)
    yy += 52
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 26, '더 많은 색', 14, '500', C['ink'], 'lm')
    cv.chev(x0 + cv.tw('더 많은 색', 14, '500') + 14, yy + 26, 'r', 5, C['acc'], 1.8)
    cv.t(x1, yy + 26, '팔레트에서 직접 고르기', 12, '400', C['mute'], 'rm')
    # 안내
    tx = x0 - 22 + pw + 24
    if land and tx + 300 < W:
        note_tip(cv, tx, 150, 300, ['자주 쓰는 것만 한 장에', '굵기 5단계 · 빠른 색 8개', '스포이트로 쪽 안의 색 집기'])
    elif not land:
        note_tip(cv, 40, H - 170, W - 80, ['자주 쓰는 것만 한 장에', '굵기 5단계와 미세 조절 · 빠른 색 8개 · 스포이트 · 내 색 6칸',
                                           '큰 팔레트는 기본 화면에서 빼고 \'더 많은 색\'으로'])


@ascreen('상태_도구줄접음')
def a_toolbar_folded(cv):
    # A56 (우선순위 5): 도구 줄을 접어도 실행 취소·즐겨찾는 펜 바꾸기는 남김
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar_v2(cv, '데일리')
    y = 66
    # 접힌 도구 줄: 손잡이 · 실행 취소 · 다시 하기 · 지금 펜 · 다음 펜 · 펼치기
    x = 16
    sz = 38
    w = 28 + 44 * 2 + 10 + 3 * (sz + 6) + 10 + 44
    cv.rect(x, y, x + w, y + 52, fill=C['cream'], r=26, outline='#EFE3DC')
    for i in range(2):
        for j in range(3):
            cv.circle(x + 16 + i * 6, y + 18 + j * 8, 1.4, '#B9AEAE')
    bx = x + 34
    cv.iconbtn(bx + 18, y + 26, 'undo', r=19, fill='#FFFFFF')
    cv.iconbtn(bx + 62, y + 26, 'redo', r=0, fill=None)
    bx += 96
    cv.line([(bx, y + 13), (bx, y + 39)], '#E1D3CC', 1.2)
    bx += 8
    for i, k in enumerate([0, 1, 3]):
        fav_slot(cv, bx + i * (sz + 6), y + 7, sz, FAV[k], sel=(k == 1))
    bx += 3 * (sz + 6) + 4
    cv.line([(bx, y + 13), (bx, y + 39)], '#E1D3CC', 1.2)
    cv.rect(bx + 8, y + 9, bx + 44, y + 43, fill='#FFFFFF', r=17, outline='#E3D5D5')
    cv.chev(bx + 26, y + 26, 'r', 5, C['acc2'], 1.8)
    end = x + w
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    daily_paper(cv, px0, 130, px1, H + 600)
    if land:
        side_arrows(cv, 130, H, px0, px1)
    # 설명
    if land:
        note_tip(cv, end + 20, 60, 430, ['접어도 실행 취소와 즐겨찾는 펜은 남아요',
                                          '펜 3칸은 최근에 쓴 순서 · ›를 누르면 다시 펼쳐요',
                                          '도구 줄 고치기에서 실행 취소를 왼쪽에 둘 수 있어요'])
    else:
        note_tip(cv, 40, H - 148, W - 80, ['접어도 실행 취소와 즐겨찾는 펜은 남아요',
                                           '펜 3칸은 최근에 쓴 순서 · ›를 누르면 다시 펼쳐요',
                                           '도구 줄 고치기에서 실행 취소를 왼쪽에 둘 수 있어요'])
    # 펼친 도구 줄과 견주기: 오른쪽 위 작은 표시


@ascreen('상태_펜팔레트')
def a_pen_ring(cv):
    # A57 (우선순위 5, 검토): 빈 곳을 길게 누르면 펜 끝 근처에 즐겨찾는 펜 5개가 둥글게 뜸
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    cx, cy = (720, 540) if land else (W / 2 + 40, 760)
    tint(cv, 0, 120, W, H, '#2A2224', 0.10)
    # 누른 자리 표시
    cv.circle(cx, cy, 30, C['accLL'])
    cv.circle(cx, cy, 30, outline=C['acc'], w=1.4)
    cv.circle(cx, cy, 4, C['acc'])
    # 둥근 판
    R0 = 96
    cv.circle(cx, cy, R0 + 34, '#FFFFFF')
    cv.circle(cx, cy, R0 + 34, outline='#E6DADA', w=1)
    import math
    angs = [-150, -110, -70, -30, 10]
    for i, (f, a) in enumerate(zip(FAV, angs)):
        fx = cx + R0 * math.cos(math.radians(a))
        fy = cy + R0 * math.sin(math.radians(a))
        sel = i == 3
        if sel:
            cv.circle(fx, fy, 30, C['accL'])
        fav_slot(cv, fx - 21, fy - 21, 42, f, sel=sel)
    # 누른 자리(가운데) → 고르는 칸까지 끈 길
    a = math.radians(angs[3])
    cv.circle(cx, cy, 6, C['acc'])
    cv.dash(cx, cy, cx + (R0 - 34) * math.cos(a), cy + (R0 - 34) * math.sin(a), C['acc'], 2, 5, 4)
    finger(cv, cx + (R0 - 30) * math.cos(a), cy + (R0 - 30) * math.sin(a))
    cv.t(cx, cy + 62, '끌어서 놓으면 바뀌어요', 12, '700', C['acc2'], 'mm')
    # 이름표
    f = FAV[3]
    lx = cx + R0 * math.cos(a) + 34
    ly = cy + R0 * math.sin(a) - 12
    cv.card(lx, ly - 4, lx + 150, ly + 30, r=12, fill=C['ink'])
    cv.t(lx + 12, ly + 13, f'{f[0]} · 노랑 {f[3]}mm', 12, '700', '#FFFFFF', 'lm')
    if land:
        note_tip(cv, 40, H - 148, 470, ['빈 곳을 길게 누르면 펜 끝 옆에 즐겨찾는 펜이 떠요',
                                         '도구 줄까지 손을 옮기지 않고 쓰던 자리에서 바꿔요',
                                         '검토 중 · 설정 › 쓰기에서 끌 수 있어요'])
    else:
        note_tip(cv, 40, H - 148, W - 80, ['빈 곳을 길게 누르면 펜 끝 옆에 즐겨찾는 펜이 떠요',
                                           '도구 줄까지 손을 옮기지 않고 쓰던 자리에서 바꿔요',
                                           '검토 중 · 설정 › 쓰기에서 끌 수 있어요'])


@ascreen('상태_쪽마다펜기억')
def a_pen_memory(cv):
    # A58 (우선순위 6): 쪽 종류(데일리·주간·습관…)마다 마지막 펜·즐겨찾기를 기억해서 그대로 열기
    W, H = cv.W, cv.H
    land = W > 1000
    with patched(planner_bar=planner_bar_v2, toolbar=l17(1, 3, hint=False)):
        s_habit(cv)
    pos = cv._tb
    f = FAV[3]
    # 도구 줄 옆 알림
    tx = pos['end'] + 14
    if land:
        cv.circle(tx + 5, 88, 5, f[2])
        cv.t(tx + 16, 88, '습관 쪽은 지난번 형광펜으로 열었어요', 12, '700', C['ink'], 'lm')
    # 아래 토스트
    tw_ = 600 if land else W - 60
    bx0 = (W - tw_) / 2
    by0 = H - (68 if land else 86)
    cv.card(bx0, by0, bx0 + tw_, by0 + 54, r=27, fill=C['ink'])
    cv.circle(bx0 + 26, by0 + 27, 7, f[2])
    cv.t(bx0 + 42, by0 + 27, '습관 쪽: 형광펜 노랑 5mm 그대로', 14, '700', '#FFFFFF', 'lm')
    cv.pill(bx0 + tw_ - 150, by0 + 11, '데일리 펜으로', 12, '700', '#FFFFFF', C['ink'], h=32)
    # 쪽마다 기억하는 펜 카드
    rows_ = [('월간', FAV[2], '만년필 빨강 0.7'), ('주간', FAV[0], '볼펜 검정 0.5'), ('데일리', FAV[1], '볼펜 파랑 0.5'),
             ('습관', FAV[3], '형광펜 노랑 5'), ('할 일', FAV[0], '볼펜 검정 0.5')]
    if land:
        # 가로: 습관 표를 가리지 않게 표 아래 빈 곳에 한 줄 카드
        cx0, cx1 = 100, W - 100
        cy0, cy1 = by0 - 104, by0 - 8
        cv.card(cx0, cy0, cx1, cy1, r=20)
        cv.t(cx0 + 20, cy0 + 22, '쪽마다 마지막 펜', 15, '700', C['ink'], 'lm')
        cv.t(cx0 + 160, cy0 + 22, '쪽을 바꾸면 그 쪽에서 마지막에 쓴 펜으로 열려요', 12, '500', C['mute'], 'lm')
        cv.toggle(cx1 - 64, cy0 + 9, True)
        ew = (cx1 - cx0 - 24) / 5
        for i, (nm, ff, desc) in enumerate(rows_):
            ex = cx0 + 12 + i * ew
            on = nm == '습관'
            cv.rect(ex, cy0 + 42, ex + ew - 8, cy0 + 88, fill=C['accLL'] if on else '#FBF6F4', r=12, outline=C['acc'] if on else None)
            fav_slot(cv, ex + 8, cy0 + 49, 32, ff, sel=on)
            cv.t(ex + 50, cy0 + 57, nm, 13, '700', C['ink'], 'lm')
            cv.t(ex + 50, cy0 + 75, desc, 11, '500', C['mute'], 'lm')
        return
    cw = 330
    ch = 56 + len(rows_) * 46 + 16
    cx0 = W - 16 - cw
    cy0 = by0 - 20 - ch
    cv.card(cx0, cy0, cx0 + cw, cy0 + ch, r=20)
    cv.t(cx0 + 20, cy0 + 28, '쪽마다 마지막 펜', 15, '700', C['ink'], 'lm')
    cv.toggle(cx0 + cw - 64, cy0 + 15, True)
    for i, (nm, ff, desc) in enumerate(rows_):
        yy = cy0 + 56 + i * 46
        on = nm == '습관'
        cv.rect(cx0 + 12, yy, cx0 + cw - 12, yy + 40, fill=C['accLL'] if on else None, r=12)
        cv.t(cx0 + 26, yy + 20, nm, 13, '700' if on else '500', C['ink'], 'lm')
        fav_slot(cv, cx0 + 96, yy + 4, 32, ff, sel=on)
        cv.t(cx0 + 140, yy + 20, desc, 12, '500', C['mute'], 'lm')

if __name__ == '__main__':
    names = sys.argv[1:] or list(REGA)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REGA[n](cv)
            cv.save(f'{OUT}{n}_{suf}.png')
            print('ok', n, suf)
