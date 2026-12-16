# A 15회차: 디자인개선 감점 점검(23:50) A 몫 → 빠진 세트(플래너 탭 메뉴, 도구 상자 설정, 메모 검색 기본, 쪽 바닥줄)
#           + 플래너_데일리_아래, 디자인개선 우선순위 2·3 (잠금 PIN·가리기 / 펜만 쓰기 자동)
# 실행: python3 screens_a15.py [이름 ...]  → screens/full/이름_가로.png, 이름_세로.png
import sys
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from screens_b import *
import screens as S0
import screens_b as SB
import pd as PD
from screens_a14 import daily_l17

REG15 = {}


def a15(name):
    def deco(fn):
        REG15[name] = fn
        return fn
    return deco


def bg_band(cv, y0, y1):
    cv.rect(0, y0, cv.W, y1, fill=C['bg'])
    for y in range(10, int(y1) + 1, 20):
        if y < y0:
            continue
        for x in range(10, cv.W, 20):
            cv.circle(x, y, 0.9, C['dot'])


def paper_geo(cv, y0):
    W = cv.W
    land = W > 1000
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    pw = px1 - px0
    pad = 40 * min(1, pw / 1000 + 0.05)
    L, R = px0 + pad, px1 - pad
    yy = y0 + 46 + 132 + 18 + 62
    colL1 = L + (R - L) * 0.47
    return px0, px1, L, R, yy, colL1


def page_footer(cv, L, R, fy):
    # 쪽 바닥줄: 쪽 번호 · 종이 양식 ▾ · 복제 · 이 쪽 비우기 · + 쪽 추가
    cv.line([(L, fy), (R, fy)], '#ECE6E6', 1)
    y = fy + 18
    pos = {}
    cv.t(L, y + 19, '이 날 1 / 1쪽', 13, '700', C['mute'], 'lm')
    x = L + cv.tw('이 날 1 / 1쪽', 13, '700') + 18
    lab = '종이 양식: 기본 데일리'
    w = cv.tw(lab, 13, '500') + 48
    cv.rect(x, y, x + w, y + 38, fill='#FFFFFF', r=19, outline='#E6DADA')
    cv.t(x + 16, y + 19, lab, 13, '500', C['ink'], 'lm')
    cv.chev(x + w - 18, y + 20, 'd', 4, C['acc'], 1.6)
    pos['paper'] = (x, x + w)
    x += w + 8
    x1 = cv.pill(x, y, '복제', 13, '500', '#FFFFFF', C['ink'], h=38, padx=16, outline='#E6DADA')
    pos['dup'] = (x, x1)
    x = x1 + 8
    x1 = cv.pill(x, y, '이 쪽 비우기', 13, '500', '#FFFFFF', '#C2332D', h=38, padx=16, outline='#E6DADA')
    pos['clear'] = (x, x1)
    aw = cv.tw('+ 쪽 추가', 13, '700') + 32
    cv.pill(R - aw, y, '+ 쪽 추가', 13, '700', C['acc'], '#FFFFFF', h=38, padx=16)
    pos['add'] = (R - aw, R)
    pos['y'] = y
    return pos


def daily_scrolled(cv, tool=0, fav=1):
    # 데일리를 맨 아래까지 내린 모습: 할 일 끝·트래커 5시·아침 3줄·메모·쪽 바닥줄이 다 보임
    W, H = cv.W, cv.H
    land = W > 1000
    end = 1072
    y0 = (H - 20 - end) if land else 36
    px0, px1, L, R, yy, colL1 = paper_geo(cv, y0)
    PD.daily_paper(cv, px0, y0, px1, y0 + end - 40)
    # 메모 (왼쪽 열 아래 빈 자리)
    my0, my1 = yy + 580, yy + 706
    by = box(cv, L, my0, colL1, my1, '메모', '손글씨 · 글자 모두 찾기')
    cv.hand(L + 18, by + 6, '송년회 장소 3곳 비교', 21)
    cv.line([(L + 16, by + 36), (colL1 - 16, by + 36)], '#ECE6E6', 1)
    cv.hand(L + 18, by + 42, '→ 금요일까지 예약', 21, C['blue'])
    cv.line([(L + 16, by + 72), (colL1 - 16, by + 72)], '#ECE6E6', 1)
    pos = page_footer(cv, L, R, yy + 706 + 28)
    # 스크롤 위치 막대 (맨 아래)
    sx = px1 - 6
    cv.rect(sx - 3, H - (230 if land else 300), sx + 3, H - (40 if land else 110), fill='#D8CBCB', r=3)
    # 위쪽 줄은 그대로 떠 있음
    bg_band(cv, 0, 120)
    cv.line([(px0, 120), (px1, 120)], '#E9DEDC', 1)
    planner_bar_v2(cv, '데일리')
    toolbar_l17(cv, 62, tool, fav, hint=False)
    if land:
        side_arrows(cv, 130, H, px0, px1)
    else:
        cv.rect(W / 2 - 150, H - 58, W / 2 + 150, H - 16, fill='#FFFFFF', r=21)
        cv.chev(W / 2 - 126, H - 37, 'l', 6, C['acc'], 2)
        cv.chev(W / 2 + 126, H - 37, 'r', 6, C['acc'], 2)
        cv.t(W / 2, H - 37, '13일   ·   12월 14일   ·   15일', 13, '500', C['ink'], 'mm')
    return pos


@a15('플래너_데일리_아래')
def a_daily_bottom(cv):
    daily_scrolled(cv)


@a15('메뉴_쪽바닥줄')
def a_footer_menu(cv):
    # 쪽 바닥줄의 [+ 쪽 추가]를 누르면 위로 작은 메뉴: 어떤 쪽을 더할지
    W, H = cv.W, cv.H
    land = W > 1000
    pos = daily_scrolled(cv)
    ax0, ax1 = pos['add']
    y = pos['y']
    cv.rect(ax0 - 3, y - 3, ax1 + 3, y + 41, outline=C['acc2'], w=2, r=22)
    pw, ph = 380, 372
    x0 = min(ax1 - pw, W - 16 - pw)
    y1 = y - 14
    y0 = y1 - ph
    cv.card(x0, y0, x0 + pw, y1, r=22)
    axc = (ax0 + ax1) / 2
    cv.d.polygon(cv.p(axc - 11, y1 - 1, axc, y1 + 10, axc + 11, y1 - 1), fill='#FFFFFF')
    cv.t(x0 + 22, y0 + 30, '12월 14일에 쪽 더하기', 16, '700', C['ink'], 'lm')
    cv.t(x0 + 22, y0 + 54, '날짜는 그대로, 이 쪽 뒤에 붙어요', 12, '500', C['mute'], 'lm')
    rows = [('같은 양식 빈 쪽', '기본 데일리', True), ('줄 노트', '긴 글·일기', False), ('모눈', '표·그림', False),
            ('빈 종이', '자유롭게', False), ('지난 쪽 복제', '어제 데일리 그대로', False)]
    for i, (a, b, on) in enumerate(rows):
        ry = y0 + 76 + i * 52
        cv.rect(x0 + 12, ry, x0 + pw - 12, ry + 46, fill=C['accLL'] if on else None, r=14)
        # 작은 종이 그림
        tx0 = x0 + 26
        cv.rect(tx0, ry + 8, tx0 + 24, ry + 38, fill='#FFFFFF', r=3, outline='#D9CBCB')
        if i == 1:
            for k in range(4):
                cv.line([(tx0 + 4, ry + 15 + k * 6), (tx0 + 20, ry + 15 + k * 6)], '#CDBFC1', 1)
        elif i == 2:
            for k in range(1, 4):
                cv.line([(tx0 + k * 6, ry + 10), (tx0 + k * 6, ry + 36)], '#E2D6D6', 1)
                cv.line([(tx0 + 2, ry + 9 + k * 7), (tx0 + 22, ry + 9 + k * 7)], '#E2D6D6', 1)
        elif i == 0 or i == 4:
            cv.rect(tx0 + 4, ry + 12, tx0 + 12, ry + 20, fill=C['accL'])
            cv.line([(tx0 + 14, ry + 24), (tx0 + 20, ry + 24)], '#CDBFC1', 1)
            cv.line([(tx0 + 4, ry + 30), (tx0 + 20, ry + 30)], '#CDBFC1', 1)
        cv.t(x0 + 64, ry + 23, a, 14, '700' if on else '500', C['ink'], 'lm')
        cv.t(x0 + pw - 28, ry + 23, b, 12, '500', C['mute'], 'rm')
    cv.t(x0 + 22, y1 - 22, '쪽 순서는 쪽 목록에서 끌어 바꿔요', 12, '500', C['mute'], 'lm')


@a15('메뉴_플래너')
def a_planner_menu(cv):
    # 옛 '플래너 ▾' 메뉴 → 지금 보고 있는 탭을 한 번 더 누르면 플래너 쪽 다섯 개를 한눈에, 탭에 보일 쪽도 여기서
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    SB.dim(cv, 120)
    tx1 = cv._title_x[1]
    tabs = [('월간', '12월'), ('주간', 'W51'), ('데일리', '12/14'), ('습관', '12월'), ('할 일', '')]
    labels = [(a if not land or not b else f'{b} {a}') for a, b in tabs]
    sz = 13 if land else 12
    sx = tx1 + 10 + 4
    wds = [cv.tw(s, sz, '500') + 24 for s in labels]
    ax0 = sx + sum(wds[:2])
    ax1 = ax0 + wds[2]
    cv.rect(ax0 - 2, 17, ax1 + 2, 51, outline=C['acc2'], w=2, r=17)
    pw = 430 if land else 420
    axc = (ax0 + ax1) / 2
    X0 = max(16, min(axc - pw / 2, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 66, pw, 486, '플래너 쪽', axc)
    rows = [('월간 계획', '12월 · 일정 14개', False, '#F3DDE3'), ('주간 플래너', 'W51 · 12월 14일~20일', False, '#DCE8F5'),
            ('데일리', '12월 14일 · 지금 보는 쪽', True, '#FBE7C9'), ('습관 트래커', '12월 · 이번 달 68%', False, '#D9EEDF'),
            ('할 일', '남은 일 4개 · 미룬 일 1개', False, '#ECE3F3')]
    for i, (a, b, on, col) in enumerate(rows):
        ry = y0 + i * 58
        cv.rect(x0 - 10, ry, x1 + 10, ry + 52, fill=C['accLL'] if on else None, r=14)
        cv.rect(x0, ry + 10, x0 + 32, ry + 42, fill=col, r=9)
        cv.t(x0 + 16, ry + 26, a[0], 14, '700', C['acc2'], 'mm')
        cv.t(x0 + 46, ry + 17, a, 15, '700' if on else '500', C['ink'], 'lm')
        cv.t(x0 + 46, ry + 37, b, 12, '500', C['acc2'] if on else C['mute'], 'lm')
        if on:
            cv.t(x1 - 6, ry + 26, '✓', 16, '700', C['acc'], 'rm')
        else:
            cv.chev(x1 - 8, ry + 26, 'r', 5, C['faint'], 1.6)
    yy = y0 + 5 * 58 + 8
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 24, '위 탭에 보일 쪽', 13, '700', C['acc2'], 'lm')
    xx = x0
    for k, (a, on) in enumerate([('월간', True), ('주간', True), ('데일리', True), ('습관', True), ('할 일', True), ('연간', False)]):
        f = C['accL'] if on else '#FFFFFF'
        xx = cv.pill(xx, yy + 42, ('✓ ' if on else '+ ') + a, 12, '700' if on else '500', f, C['acc2'] if on else C['mute'],
                     h=30, padx=10, outline=None if on else '#E6DADA') + 6
    cv.t(x0, yy + 100, '쪽을 길게 누르면 탭 순서를 바꿔요', 12, '500', C['mute'], 'lm')
    cv.t(x1, yy + 100, '연간·로드맵·회고는 달력에', 12, '500', C['mute'], 'rm')


@a15('메뉴_도구상자설정')
def a_toolbox_settings(cv):
    # 옛 '도구 상자 설정(…)' → L17 [더보기] 안 '도구 상자 자리·크기'. 자리 5가지 그림, 크기, 접기
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    pos = cv._tb
    mx0, mx1 = pos['more']
    cv.rect(mx0 - 2, 62 + 5, mx1 + 2, 62 + 47, outline=C['acc2'], w=2, r=21)
    pw = 470 if land else 440
    axc = (mx0 + mx1) / 2
    X0 = max(16, min(axc - pw + 60, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 128, pw, 500, '도구 상자 자리 · 크기', axc)
    cv.t(x0, y0 + 8, '자리', 13, '700', C['acc2'], 'lm')
    spots = ['위에 붙이기', '아래 가운데', '왼쪽', '오른쪽', '떠 있기']
    gw = (x1 - x0 - 4 * 10) / 5
    for k, nm in enumerate(spots):
        gx = x0 + k * (gw + 10)
        gy = y0 + 24
        on = k == 0
        cv.rect(gx, gy, gx + gw, gy + 92, fill=C['accLL'] if on else '#FFFFFF', r=12, outline=C['acc'] if on else '#E6DADA', w=2 if on else 1)
        # 작은 아이패드
        ix0, iy0, ix1, iy1 = gx + 10, gy + 10, gx + gw - 10, gy + 58
        cv.rect(ix0, iy0, ix1, iy1, fill='#FFFFFF', r=5, outline='#CDBFC1')
        bar = C['acc'] if on else '#B9AEAE'
        if k == 0:
            cv.rect(ix0 + 4, iy0 + 4, ix1 - 4, iy0 + 9, fill=bar, r=2)
        elif k == 1:
            cv.rect((ix0 + ix1) / 2 - 14, iy1 - 9, (ix0 + ix1) / 2 + 14, iy1 - 4, fill=bar, r=2)
        elif k == 2:
            cv.rect(ix0 + 4, iy0 + 8, ix0 + 9, iy1 - 8, fill=bar, r=2)
        elif k == 3:
            cv.rect(ix1 - 9, iy0 + 8, ix1 - 4, iy1 - 8, fill=bar, r=2)
        else:
            cv.rect(ix0 + 12, iy0 + 18, ix0 + 36, iy0 + 24, fill=bar, r=2)
        cv.t(gx + gw / 2, gy + 76, nm, 11, '700' if on else '500', C['acc2'] if on else C['ink'], 'mm')
    yy = y0 + 136
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 30, '크기', 14, '500', C['ink'], 'lm')
    sx0 = x0 + 110
    cv.rect(sx0, yy + 14, sx0 + 34, yy + 46, fill='#FFFFFF', r=10, outline='#E6DADA')
    cv.t(sx0 + 17, yy + 30, '−', 18, '500', C['ink'], 'mm')
    cv.t(sx0 + 80, yy + 30, '100%', 15, '700', C['ink'], 'mm')
    cv.rect(sx0 + 126, yy + 14, sx0 + 160, yy + 46, fill='#FFFFFF', r=10, outline='#E6DADA')
    cv.t(sx0 + 143, yy + 30, '+', 18, '500', C['ink'], 'mm')
    cv.t(x1, yy + 30, '80~130%', 12, '500', C['mute'], 'rm')
    yy += 60
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 22, '쓰는 동안 접기', 14, '500', C['ink'], 'lm')
    cv.t(x0, yy + 44, '펜이 종이에 닿으면 실행 취소·펜 3칸만 남겨요', 12, '500', C['mute'], 'lm')
    cv.toggle(x1 - 52, yy + 18, False)
    yy += 68
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 22, '끌어서 옮기기', 14, '500', C['ink'], 'lm')
    cv.t(x0, yy + 44, '왼쪽 끝 점 손잡이를 끌면 자리가 바뀌어요', 12, '500', C['mute'], 'lm')
    cv.toggle(x1 - 52, yy + 18, True)
    yy += 68
    cv.line([(x0, yy), (x1, yy)], '#F1EAEA', 1)
    cv.t(x0, yy + 26, '보일 도구 고치기', 14, '500', C['ink'], 'lm')
    cv.chev(x1 - 6, yy + 26, 'r', 5, C['acc'], 1.8)
    cv.t(x1 - 22, yy + 26, '5개 보임 · 6개 숨김', 12, '500', C['mute'], 'rm')
    cv.pill(x0, y1 - 40, '기본 자리로', 13, '700', '#FFFFFF', C['acc'], h=36, padx=16, outline='#E6DADA')


@a15('팝업_메모검색')
def a_search_home(cv):
    # 메모 검색 기본 화면 (입력 전): 쓰는 칸, 찾을 곳, 최근 찾은 말, 자주 쓴 말, 최근 메모
    import screens_c as SC
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = SC.search_shell(cv, '', hand=False)
    cv.t(x0 + 72, y0 + 58, '여기에 펜으로 쓰거나, 눌러서 글자로', 16, '500', '#8A7B7E', 'lm')
    cv.t(x0 + 24, y0 + 124, '찾을 곳', 13, '700', C['acc2'], 'lm')
    cv.seg(x0 + 90, y0 + 109, ['전체', '데일리', '메모', '일정', '할 일'], 0, h=30, size=12)
    cv.t(x1 - 38, y0 + 124, '최근 1년', 12, '700', C['acc'], 'rm')
    cv.chev(x1 - 28, y0 + 125, 'd', 4, C['acc'], 1.6)
    yy = y0 + 166
    cv.t(x0 + 24, yy, '최근 찾은 말', 13, '700', C['acc2'], 'lm')
    cv.t(x1 - 24, yy, '모두 지우기', 12, '500', C['mute'], 'rm')
    xx = x0 + 24
    for w_ in ['송년회', '치과', '택배 반품', '엄마 선물']:
        xx = cv.pill(xx, yy + 16, w_, 13, '500', '#FFFFFF', C['ink'], h=34, padx=14, outline='#E6DADA') + 8
    yy += 74
    cv.t(x0 + 24, yy, '자주 쓴 말', 13, '700', C['acc2'], 'lm')
    xx = x0 + 24
    for w_, n in [('운동', 42), ('블로그', 31), ('보고서', 18), ('독서', 12)]:
        xx = cv.pill(xx, yy + 16, f'{w_}  {n}', 13, '500', C['accLL'], C['acc2'], h=34, padx=14) + 8
    yy += 74
    cv.t(x0 + 24, yy, '최근 메모', 13, '700', C['acc2'], 'lm')
    items = [('12월 14일 데일리 · 메모', '송년회 장소 3곳 비교'), ('12월 13일 데일리 · 저녁 3줄', '오늘 고마운 사람은 엄마'),
             ('W51 주간 · 메모', '금요일까지 예약하기'), ('12월 월간 · 로드맵', '블로그 연재 마무리'),
             ('12월 11일 데일리 · 할 일', '보고서 표 고치기')]
    for k, (a, b) in enumerate(items):
        ry = yy + 18 + k * 68
        if ry + 60 > y1 - 56:
            break
        cv.card(x0 + 20, ry, x1 - 20, ry + 60, r=14, shadow=False, outline='#EFE6E4')
        cv.t(x0 + 40, ry + 16, a, 11, '700', C['mute'], 'lm')
        cv.hand(x0 + 40, ry + 27, b, 21)
        cv.chev(x1 - 40, ry + 30, 'r', 5, C['faint'], 1.6)
    ny = yy + 18 + len(items) * 68 + 6
    if ny + 90 <= y1 - 50:
        cv.card(x0 + 20, ny, x1 - 20, ny + 90, r=14, shadow=False, fill=C['accLL'])
        cv.t(x0 + 40, ny + 24, '이렇게도 찾아요', 13, '700', C['acc2'], 'lm')
        cv.t(x0 + 40, ny + 48, '· 날짜를 쓰면 그날 쪽으로 바로 가요 (예: 12월 24일)', 12, '500', C['ink'], 'lm')
        cv.t(x0 + 40, ny + 70, '· 흘려 쓴 글씨는 비슷한 글씨까지 함께 찾아요', 12, '500', C['ink'], 'lm')
    cv.t((x0 + x1) / 2, y1 - 34, '손글씨도 글자도 찾아요 · 이 기기 안에서만 읽어요', 12, '500', C['mute'], 'mm')


# ---------- 디자인개선 우선순위 6: 잠금 ----------
def lock_icon(cv, cx, cy, col, sz=1.0):
    w, h = 22 * sz, 17 * sz
    cv.rect(cx - w / 2, cy - h / 2 + 4 * sz, cx + w / 2, cy + h / 2 + 4 * sz, fill=col, r=4 * sz)
    cv.d.arc(cv.p(cx - 7 * sz, cy - 13 * sz, cx + 7 * sz, cy + 3 * sz), 180, 360, fill=col, width=int(2.6 * sz * 2))
    cv.line([(cx - 7 * sz, cy - 5 * sz), (cx - 7 * sz, cy + 1 * sz)], col, 2.6 * sz)
    cv.line([(cx + 7 * sz, cy - 5 * sz), (cx + 7 * sz, cy + 1 * sz)], col, 2.6 * sz)
    cv.circle(cx, cy + 5 * sz, 2.4 * sz, '#FFFFFF')


def blur_all(cv, rad=16):
    from PIL import ImageFilter, Image
    cv.im = cv.im.filter(ImageFilter.GaussianBlur(rad * 2))
    ov = Image.new('RGB', cv.im.size, (244, 230, 228))
    cv.im = Image.blend(cv.im, ov, 0.55)
    cv.d = __import__('PIL.ImageDraw', fromlist=['Draw']).Draw(cv.im)


@a15('상태_잠금화면')
def a_lock(cv):
    # 앱을 다시 열면 PIN. 뒤 내용은 흐리게 가려 보이지 않음. 틀려도 기록은 지우지 않음
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    blur_all(cv)
    cw, ch = 400, 640
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    cv.card(x0, y0, x0 + cw, y0 + ch, r=28)
    mx = W / 2
    cv.circle(mx, y0 + 62, 30, C['accLL'])
    lock_icon(cv, mx, y0 + 60, C['acc'])
    cv.t(mx, y0 + 116, '펜슬 다이어리가 잠겨 있어요', 18, '700', C['ink'], 'mm')
    cv.t(mx, y0 + 142, 'PIN 4자리를 눌러 주세요', 13, '500', C['mute'], 'mm')
    for k in range(4):
        cx = mx - 54 + k * 36
        if k < 2:
            cv.circle(cx, y0 + 182, 8, C['acc'])
        else:
            cv.circle(cx, y0 + 182, 8, outline=C['acc'], w=1.8)
    keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', '⌫']
    kw = 84
    for i, k in enumerate(keys):
        r_, c_ = divmod(i, 3)
        cx = mx + (c_ - 1) * (kw + 18)
        cy = y0 + 250 + r_ * 84
        if not k:
            continue
        if k == '⌫':
            cv.t(cx, cy, '지우기', 14, '700', C['acc'], 'mm')
            continue
        cv.circle(cx, cy, 36, '#F6EEEC')
        cv.t(cx, cy, k, 26, '500', C['ink'], 'mm')
    cv.t(mx, y0 + ch - 66, 'PIN을 잊었어요', 14, '700', C['acc'], 'mm')
    cv.line([(mx - 50, y0 + ch - 55), (mx + 50, y0 + ch - 55)], C['acc'], 1)
    cv.t(mx, y0 + ch - 30, '여러 번 틀려도 기록은 지우지 않아요', 13, '500', C['mute'], 'mm')


@a15('설정_잠금')
def a_lock_settings(cv):
    # 설정 › 저장·백업 안 '잠금' 묶음: PIN, 잠금까지 시간, 앱 전환 화면 가리기, 잊었을 때
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = SB._set_shell(cv, '저장·백업', 700 if land else 840)
    G = SB._group_v2
    rows = G(cv, x0, y0, x1, '잠금', 4)
    rh = (rows[1] - rows[0])
    big = not land
    fs, ss = (16, 12.5) if big else (14, 12)
    cv.t(x0 + 16, rows[0], '앱 잠금 (PIN 4자리)', fs, '500', C['ink'], 'lm')
    cv.toggle(x1 - 60, rows[0] - 13, True)
    cv.t(x0 + 16, rows[1] - 9, '잠그기까지', fs, '500', C['ink'], 'lm')
    cv.t(x0 + 16, rows[1] + 13, '다른 앱을 쓰다 돌아올 때', ss, '400', C['mute'], 'lm')
    lab = ['바로', '1분', '5분']
    wd = sum(cv.tw(q, 13, '500') + 24 for q in lab) + 8
    cv.seg(x1 - 16 - wd, rows[1] - 16, lab, 1, h=32, size=13)
    cv.t(x0 + 16, rows[2] - 9, '앱 전환 화면에서 내용 가리기', fs, '500', C['ink'], 'lm')
    cv.t(x0 + 16, rows[2] + 13, '여러 앱을 넘겨 볼 때 표지만 보여요', ss, '400', C['mute'], 'lm')
    cv.toggle(x1 - 60, rows[2] - 13, True)
    cv.t(x0 + 16, rows[3], 'PIN 바꾸기', fs, '500', C['ink'], 'lm')
    cv.chev(x1 - 22, rows[3], 'r', 5, C['acc'], 1.8)
    yy = rows[3] + rh / 2 + 22
    # 앱 전환 화면 미리 보기
    cv.t(x0, yy + 8, '앱 전환 화면에서는 이렇게 보여요', 13, '700', C['acc'], 'lm')
    py = yy + 28
    pw_, ph_ = (180, 126) if land else ((x1 - x0 - 44) / 3, 168)
    for k, (nm, hide) in enumerate([('메모', False), ('펜슬 다이어리', True), ('사진', False)]):
        px = x0 + k * (pw_ + 22)
        cv.rect(px, py, px + pw_, py + ph_, fill='#FFFFFF' if not hide else C['accLL'], r=12, outline='#E6DADA')
        if hide:
            lock_icon(cv, px + pw_ / 2, py + ph_ / 2 - 8, C['acc'], 0.9)
            cv.t(px + pw_ / 2, py + ph_ / 2 + 26, '내용 가림', 12, '700', C['acc2'], 'mm')
        else:
            for j in range(4):
                cv.rect(px + 14, py + 18 + j * 24, px + pw_ - 14 - (j % 2) * 40, py + 28 + j * 24, fill='#EFE6E4', r=4)
        cv.t(px + pw_ / 2, py + ph_ + 16, nm, 12, '700' if hide else '500', C['ink'] if hide else C['mute'], 'mm')
    iy = py + ph_ + 42
    cv.card(x0, iy, x1, iy + 92, r=14, shadow=False, fill='#EEF6EF')
    cv.t(x0 + 18, iy + 26, 'PIN을 잊어도 기록은 지우지 않아요', 14, '700', '#2F6B45', 'lm')
    cv.t(x0 + 18, iy + 52, '잠금은 화면만 가려요. 마지막 백업 파일이나 복구 코드로', 12.5, '500', C['ink'], 'lm')
    cv.t(x0 + 18, iy + 72, '새 PIN을 만들면 쓴 그대로 다시 열려요', 12.5, '500', C['ink'], 'lm')
    cv.pill(x1 - 150, iy + 12, '복구 코드 보기', 12, '700', '#FFFFFF', '#2F6B45', h=30, padx=12)


@a15('팝업_PIN잊음')
def a_pin_forgot(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    daily_l17(cv, 0, 1)
    blur_all(cv)
    dw, dh = 560, 468
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    x1 = x0 + dw
    cv.card(x0, y0, x1, y0 + dh, r=24, fill=C['dlg'])
    cv.circle(x0 + 52, y0 + 52, 24, '#E3F1E6')
    lock_icon(cv, x0 + 52, y0 + 50, '#2F6B45', 0.8)
    cv.t(x0 + 90, y0 + 42, 'PIN을 잊었어도 기록은 그대로예요', 18, '700', C['ink'], 'lm')
    cv.t(x0 + 90, y0 + 68, '잠금은 화면만 가려요. 쓴 쪽은 이 기기에 그대로 있어요', 12.5, '500', C['mute'], 'lm')
    opts = [('복구 코드로 새 PIN 만들기', 'PIN을 만들 때 받은 12자리 코드', True),
            ('백업 파일로 새 PIN 만들기', '마지막 백업 12월 11일 · 3일 전', False)]
    for k, (a, b, on) in enumerate(opts):
        oy = y0 + 104 + k * 84
        cv.card(x0 + 24, oy, x1 - 24, oy + 72, r=16, shadow=False, fill='#FFFFFF', outline=C['acc'] if on else '#EFE6E4')
        cv.circle(x0 + 52, oy + 36, 9, outline=C['acc'] if on else '#CDBFC1', w=2)
        if on:
            cv.circle(x0 + 52, oy + 36, 4.5, C['acc'])
        cv.t(x0 + 74, oy + 26, a, 15, '700', C['ink'], 'lm')
        cv.t(x0 + 74, oy + 50, b, 12.5, '500', C['mute'], 'lm')
    ry = y0 + 290
    cv.t(x0 + 28, ry, '복구 코드', 13, '700', C['acc2'], 'lm')
    for k in range(3):
        bx = x0 + 28 + k * 172
        cv.rect(bx, ry + 16, bx + 160, ry + 62, fill='#FFFFFF', r=12, outline=C['acc'] if k == 1 else '#E6DADA', w=1.5 if k == 1 else 1)
        cv.t(bx + 80, ry + 39, ['K7PD', 'R2', ''][k], 18, '700', C['ink'], 'mm')
        if k == 1:
            cv.line([(bx + 102, ry + 26), (bx + 102, ry + 52)], C['acc'], 1.6)
    cv.t(x0 + 28, ry + 86, '틀려도 기록은 지우지 않아요 · 5번 틀리면 1분 쉬었다가 다시', 12, '500', C['mute'], 'lm')
    by = y0 + dh - 62
    cv.pill(x1 - 268, by, '취소', 14, '500', '#FFFFFF', C['ink'], h=42, padx=26, outline='#E6DADA')
    cv.pill(x1 - 170, by, '새 PIN 만들기', 14, '700', C['acc'], '#FFFFFF', h=42, padx=20)


# ---------- 디자인개선 우선순위 7: 펜만 쓰기 자동 ----------
def pen_only_badge(cv, x, y, on=True, sel=False):
    lab = '펜만 쓰기' if on else '손으로 쓰기 중'
    w = cv.tw(lab, 13, '700') + 50
    fill = C['ink'] if on else '#FFF6E5'
    fg = '#FFFFFF' if on else '#7A5410'
    cv.rect(x, y, x + w, y + 38, fill=fill, r=19, outline=C['acc2'] if sel else None, w=2)
    cv.pen(x + 20, y + 19, 'ball', fg, 0.7)
    cv.t(x + 36, y + 19, lab, 13, '700', fg, 'lm')
    return x + w


@a15('상태_펜만쓰기켜짐')
def a_pen_only_on(cv):
    # 펜이 처음 닿으면 '펜만 쓰기'가 저절로 켜지고 도구 줄 끝에 작은 표시. 처음 한 번만 안내
    W, H = cv.W, cv.H
    land = W > 1000
    tb = daily_l17(cv, 0, 1)
    ex = tb['end'] + 12
    bx1 = pen_only_badge(cv, ex, 69)
    # 처음 한 번 안내 (말풍선)
    tw_ = 420 if land else 380
    tx0 = min(ex - 20, W - 16 - tw_)
    ty0 = 124
    cv.card(tx0, ty0, tx0 + tw_, ty0 + 168, r=18, fill=C['ink'])
    ax = ex + 40
    cv.d.polygon(cv.p(ax - 10, ty0 + 1, ax, ty0 - 9, ax + 10, ty0 + 1), fill=C['ink'])
    cv.t(tx0 + 20, ty0 + 30, '펜이 닿아서 펜만 쓰기를 켰어요', 15, '700', '#FFFFFF', 'lm')
    cv.t(tx0 + 20, ty0 + 58, '손가락·손바닥은 이제 그리지 않고 넘기기만 해요', 12.5, '500', '#E9DCDD', 'lm')
    cv.t(tx0 + 20, ty0 + 80, '펜을 15분 쓰지 않으면 저절로 꺼져요', 12.5, '500', '#E9DCDD', 'lm')
    cv.pill(tx0 + 20, ty0 + 108, '알겠어요', 13, '700', '#FFFFFF', C['ink'], h=38, padx=18)
    cv.pill(tx0 + 128, ty0 + 108, '손으로 쓰기', 13, '700', C['ink'], '#FFD6E1', h=38, padx=16, outline='#8C6F75')
    # 손바닥이 닿아 있지만 획이 생기지 않음: 손 자리 점선
    W2 = W
    hx, hy, hh = (860, 530, 25) if land else (210, 1010, 32)
    cv.rect(hx - 80, hy - hh, hx + 80, hy + hh, fill='#FFFFFF', r=10)
    dash_box(cv, hx - 80, hy - hh, hx + 80, hy + hh, '#B9AEAE', 1.5, 6, 5)
    cv.t(hx, hy, '손바닥 닿음 · 그리지 않음', 12, '700', C['mute'], 'mm')


@a15('팝업_펜만쓰기')
def a_pen_only_pop(cv):
    # 표시를 누르면: 지금 상태, 남은 시간, [손으로 쓰기](다음 펜까지), 끄기
    W, H = cv.W, cv.H
    land = W > 1000
    tb = daily_l17(cv, 0, 1)
    ex = tb['end'] + 12
    bx1 = pen_only_badge(cv, ex, 69, sel=True)
    pw = 400
    axc = ex + 50
    X0 = max(16, min(axc - 80, W - 16 - pw))
    x0, y0, x1, y1 = popover_b(cv, X0, 128, pw, 384, '펜만 쓰기', axc)
    cv.t(x0, y0 + 10, '켜짐 · 펜이 12월 14일 2:18에 닿았어요', 13, '500', C['mute'], 'lm')
    cv.toggle(x1 - 92, y0 - 41, True)
    # 남은 시간 막대
    cv.t(x0, y0 + 44, '펜을 안 쓰면 저절로 꺼져요', 14, '500', C['ink'], 'lm')
    cv.t(x1, y0 + 44, '12분 남음', 14, '700', C['acc'], 'rm')
    cv.rect(x0, y0 + 62, x1, y0 + 70, fill='#EFE6E4', r=4)
    cv.rect(x0, y0 + 62, x0 + (x1 - x0) * 0.8, y0 + 70, fill=C['acc'], r=4)
    cv.t(x0, y0 + 86, '펜이 닿을 때마다 15분부터 다시 세요', 12, '500', C['mute'], 'lm')
    cv.line([(x0, y0 + 108), (x1, y0 + 108)], '#F1EAEA', 1)
    yy = y0 + 126
    cv.card(x0 - 6, yy, x1 + 6, yy + 76, r=16, shadow=False, fill=C['accLL'])
    cv.t(x0 + 12, yy + 26, '손으로 쓰기', 15, '700', C['acc2'], 'lm')
    cv.t(x0 + 12, yy + 52, '다음에 펜이 닿을 때까지만 손가락으로 그려요', 12, '500', C['ink'], 'lm')
    cv.chev(x1 - 8, yy + 38, 'r', 5, C['acc'], 1.8)
    yy += 96
    for k, t_ in enumerate(['켜져 있으면 창이 열려 있어도 손가락은 그리지 않아요',
                            '손바닥이 닿아도 이 설정은 바뀌지 않아요',
                            '끄고 켜기는 이 표시를 눌러 언제든']):
        cv.circle(x0 + 6, yy + k * 28, 3, C['acc'])
        cv.t(x0 + 18, yy + k * 28, t_, 12.5, '500', C['ink'], 'lm')


if __name__ == '__main__':
    names = sys.argv[1:] or list(REG15)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REG15[n](cv)
            cv.save(f'{OUT}{n}_{suf}.png')
            print('ok', n, suf)
