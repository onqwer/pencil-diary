# 상태 화면 C: 페이지마다 빈 상태·불러오는 중·오류·아주 긴 내용
# 실행: python3 screens_c.py [이름 ...] → screens/full/이름_가로.png, 이름_세로.png
# screens.py / screens_b.py 는 읽기만 (import)
import sys, math
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from screens import *  # noqa
import screens as S0

REGC = {}
ERR = '#C0392B'
ERRL = '#FDECEA'
SK = '#EFE6E5'   # 뼈대(불러오는 중) 막대
SK2 = '#F6F0EF'


def cscreen(name):
    def deco(fn):
        REGC[name] = fn
        return fn
    return deco


def fit(cv, s, maxw, size, w='400'):
    if cv.tw(s, size, w) <= maxw:
        return s
    while s and cv.tw(s + '...', size, w) > maxw:
        s = s[:-1]
    return s.rstrip() + '...'


def spinner(cv, cx, cy, r=9, col=None):
    col = col or C['acc']
    cv.circle(cx, cy, r, outline='#EADCDC', w=2.2)
    cv.d.arc(cv.p(cx - r, cy - r, cx + r, cy + r), -90, 30, fill=col, width=int(2.4 * S))


def bar(cv, x0, y0, x1, h=12, col=SK):
    cv.rect(x0, y0, x1, y0 + h, fill=col, r=h / 2)


def num(cv, cx, cy, n, r=11, fill=None):
    cv.circle(cx, cy, r, fill or C['acc'])
    cv.t(cx, cy, str(n), 12, '700', '#FFFFFF', 'mm')


def toast(cv, text, btn=None, y=None, w=None, dark=True):
    W, H = cv.W, cv.H
    bw = w or min(560, W - 48)
    bx0 = (W - bw) / 2
    by0 = y if y is not None else H - 76
    cv.card(bx0, by0, bx0 + bw, by0 + 56, r=20, fill=C['ink'] if dark else '#FFFFFF')
    cv.t(bx0 + 22, by0 + 28, text, 14, '700', '#FFFFFF' if dark else C['ink'], 'lm')
    if btn:
        bw2 = cv.tw(btn, 13, '700') + 28
        cv.pill(bx0 + bw - 14 - bw2, by0 + 12, btn, 13, '700', '#FFFFFF' if dark else C['acc'], C['ink'] if dark else '#FFFFFF', h=32)


def month_grid(cv, records=True, loading=False, hi_today=False, loaded=()):
    # 달력_월 바탕 (기록 없이 / 불러오는 중)
    W, H = cv.W, cv.H
    cal_header(cv, '월', '12', 'December', '2026')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    gy = y0 + 46
    cw = (x1 - x0) / 7
    cv.line([(x0, gy + 36), (x1, gy + 36)], C['line'], 1)
    for i, dn in enumerate(DOW):
        cv.t(x0 + i * cw + 16, gy + 18, dn, 12, '500', C['sun'] if i == 0 else C['sat'] if i == 6 else C['mute'], 'lm')
    rh = (y1 - gy - 36) / 6
    cells = []
    for i, (dd, mm) in enumerate(dec_cells()):
        r, c = divmod(i, 7)
        cx0, cy0 = x0 + c * cw, gy + 36 + r * rh
        cells.append((cx0, cy0, dd, mm, r, c))
        if mm == 12 and dd in loaded:
            cv.rect(cx0 + 1, cy0 + 1, cx0 + cw - 1, cy0 + rh - 1, fill=['#FFFFFF', '#FDF4F6', '#F9E6EB', '#F3D3DD'][REC[dd]])
        if c:
            cv.line([(cx0, cy0), (cx0, cy0 + rh)], C['line'], 1)
        if r:
            cv.line([(x0, cy0), (x1, cy0)], C['line'], 1)
        col = C['sun'] if c == 0 or (dd == 25 and mm == 12) else C['sat'] if c == 6 else C['ink']
        if mm != 12:
            col = {C['sun']: '#EBA9A6', C['sat']: '#A9B9E8'}.get(col, '#B4A9AA')
        if dd == 14 and mm == 12:
            if hi_today:
                cv.circle(cx0 + 22, cy0 + 22, 22, C['accL'])
            cv.circle(cx0 + 22, cy0 + 22, 15, C['acc'])
            cv.t(cx0 + 22, cy0 + 22, '14', 16, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx0 + 10, cy0 + 22, str(dd), 18, '500', col, 'lm')
        if c == 1:
            cv.t(cx0 + 44 if dd >= 10 else cx0 + 36, cy0 + 23, f'W{[49,50,51,52,53,1][r]}', 10, '500', C['faint'], 'lm')
        if dd == 25 and mm == 12:
            cv.t(cx0 + 40, cy0 + 23, '성탄절', 10, '500', C['sun'], 'lm')
        if loading and mm == 12 and dd not in loaded:
            k = (dd * 7) % 5
            if k < 3:
                bar(cv, cx0 + 10, cy0 + 44, cx0 + cw * (0.55 + 0.1 * k), 10)
            if k == 0 or k == 3:
                bar(cv, cx0 + 10, cy0 + 62, cx0 + cw * 0.4, 10, SK2)
            if dd < 14 and k != 4:
                cv.circle(cx0 + cw - 16, cy0 + 20, 7, SK)
    return x0, y0, x1, y1, cw, rh, cells


# ---------------- 1회차 ----------------
@cscreen('달력_월_첫실행')
def c_month_first(cv):
    # 처음 열었을 때: 기록 없음, 오늘 칸 강조, 시작 안내 카드 (달력은 그대로 보임)
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1, cw, rh, cells = month_grid(cv, hi_today=True)
    # 칸에 보이기 자리: 기록이 없으니 안내 한 줄
    cv.t(x0 + 18, y0 + 24, '아직 기록이 없어요 · 날짜를 누르면 그날 데일리가 열려요', 12, '500', C['mute'], 'lm')
    # 오늘 칸 말풍선
    tc = [c for c in cells if c[2] == 14 and c[3] == 12][0]
    bx, by = tc[0] + 4, tc[1] + 48
    tw_ = cv.tw('여기서 시작', 13, '700') + 28
    cv.d.polygon(cv.p(bx + 18, by - 6, bx + 12, by + 1, bx + 24, by + 1), fill=C['acc'])
    cv.rect(bx, by, bx + tw_, by + 30, fill=C['acc'], r=15)
    cv.t(bx + tw_ / 2, by + 15, '여기서 시작', 13, '700', '#FFFFFF', 'mm')
    # 시작 안내 카드
    cwid = 520 if land else 560
    ch = 300
    if land:
        cx0, cy0 = x1 - cwid - 24, y1 - ch - 24
    else:
        cx0, cy0 = (W - cwid) / 2, y1 - ch - 40
    cv.card(cx0, cy0, cx0 + cwid, cy0 + ch, r=22, fill=C['dlg'], outline='#EADFDB')
    cv.t(cx0 + 26, cy0 + 36, '펜슬 다이어리를 시작해요', 20, '700', C['ink'], 'lm')
    cv.iconbtn(cx0 + cwid - 30, cy0 + 34, 'x', r=16, fill='#FFFFFF')
    cv.t(cx0 + 26, cy0 + 66, '기록은 이 아이패드에 저장돼요. 구글 연결은 나중에 해도 돼요.', 13, '400', C['mute'], 'lm')
    steps = [('오늘(14일)을 눌러 데일리 열기', '펜으로 바로 써요'),
             ('도구 상자에서 지금 펜 고르기', '볼펜 · 형광펜 · 만년필'),
             ('설정 › 디자인에서 색·글꼴 바꾸기', '언제든 바꿀 수 있어요')]
    for i, (a, b) in enumerate(steps):
        yy = cy0 + 104 + i * 44
        num(cv, cx0 + 38, yy, i + 1, 12)
        e = cv.t(cx0 + 60, yy, a, 15, '500', C['ink'], 'lm')
        cv.t(e + 10, yy, b, 12, '400', C['faint'], 'lm')
    by0 = cy0 + ch - 62
    e = cv.pill(cx0 + 26, by0, '오늘 데일리 쓰기', 15, '700', C['acc'], '#FFFFFF', h=44, padx=20)
    cv.pill(e + 10, by0, '둘러보기만 할게요', 14, '500', '#FFFFFF', C['ink'], h=44, padx=18, outline='#E5DAD7')


@cscreen('달력_월_불러오는중')
def c_month_loading(cv):
    # 날짜 칸은 바로, 기록(글씨 미리보기·기분)은 뼈대 막대로 → 다 오면 자리 그대로 채움
    W, H = cv.W, cv.H
    x0, y0, x1, y1, cw, rh, cells = month_grid(cv, loading=True, loaded=range(1, 13))
    spinner(cv, x0 + 28, y0 + 24, 8)
    cv.t(x0 + 44, y0 + 24, '12월 기록 불러오는 중 · 31일 중 12일', 12, '700', C['acc2'], 'lm')
    pw = 180
    px = x1 - 18 - pw
    cv.rect(px, y0 + 20, px + pw, y0 + 28, fill='#F1E6E8', r=4)
    cv.rect(px, y0 + 20, px + pw * 12 / 31, y0 + 28, fill=C['acc'], r=4)
    # 불러온 앞쪽 날짜는 이미 채워짐 (1~12일)
    shade = ['#FFFFFF', '#FDF4F6', '#F9E6EB', '#F3D3DD']
    for (cx0, cy0, dd, mm, r, c) in cells:
        if mm == 12 and dd <= 12:
            if dd in MOOD:
                cv.face(cx0 + cw - 16, cy0 + 20, 7, MOOD[dd], '#B36A82')
            if dd in (9, 12):
                cv.badge(cx0 + 8, cy0 + rh - 28, {9: '넘김 1', 12: '넘김 2'}[dd], '#FFFFFF', C['acc2'], 10)
    toast(cv, '처음 한 번만 조금 걸려요. 그동안에도 날짜를 누를 수 있어요', None, w=min(600, W - 48))


def daily_head(cv, x0, y0, x1):
    pw = x1 - x0
    sc = pw / 1000
    pad = 40 * min(1, sc + 0.05)
    L, R = x0 + pad, x1 - pad
    yy = y0 + 46
    cv.t(L - 4, yy + 44, '14', 82, 'serif', C['acc'], 'lm')
    cv.t(L + 104, yy + 20, 'December', 32, 'serifi', C['ink'], 'lm')
    cv.t(L + 106, yy + 58, '2026 · 월요일 · WEEK 51', 14, '400', C['mute'], 'lm', sp=0.6)
    cv.t(L + 106, yy + 80, '날짜를 누르면 달력 ›', 11, '500', C['acc'], 'lm')
    mini_month(cv, R - 7 * 26, yy - 4, 26, 11)
    yy += 132
    cv.line([(L, yy), (R, yy)], '#ECE6E6', 1)
    cv.line([(L, yy), (L + 56, yy)], C['acc'], 2)
    return L, R, yy + 18


def wmw_row(cv, L, R, yy, empty=True):
    third = (R - L - 20) / 3
    for i, lab in enumerate(['날씨', '기분', '물']):
        bx0 = L + i * (third + 10)
        cv.rect(bx0, yy, bx0 + third, yy + 44, fill='#FFFFFF', r=22, outline='#ECE3E3')
        cv.t(bx0 + 18, yy + 22, lab, 12, '500', C['acc2'], 'lm')
        n = [5, 5, 8][i]
        sx = bx0 + 62
        step = (third - 80) / n
        for k in range(n):
            cx = sx + k * step + step / 2
            if i == 0:
                cv.t(cx, yy + 22, ['☀', '☁', '☂', '◇', '≈'][k], 15, '400', C['faint'], 'mm')
            elif i == 1:
                cv.face(cx, yy + 22, 9, [0, 1, 2, 3, 3][k], '#C9BCBE')
            else:
                cv.d.polygon(cv.p(cx, yy + 13, cx - 5, yy + 24, cx, yy + 30, cx + 5, yy + 24), outline='#B9CCE2')
    return yy + 62


@cscreen('플래너_데일리_빈날')
def c_daily_empty(cv):
    # 아무것도 안 쓴 날: 칸마다 흐린 안내, 할 일은 '반복 할 일·어제 남은 일' 가져오기
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '데일리')
    cv.card(px0, py0, px1, H + 40, r=0)
    L, R, yy = daily_head(cv, px0, py0, px1)
    yy = wmw_row(cv, L, R, yy)
    colL1 = L + (R - L) * 0.47
    colR0 = colL1 + 18
    by = box(cv, L, yy, colL1, yy + 150, '오늘의 우선순위')
    for i in range(3):
        cy = by + 26 + i * 38
        cv.circle(L + 26, cy, 11, outline=C['acc'], w=1.4)
        cv.t(L + 26, cy, str(i + 1), 12, '500', C['acc'], 'mm')
        if i == 0:
            cv.t(L + 48, cy, '오늘 꼭 할 한 가지를 써 보세요', 13, '400', '#CDBFC1', 'lm')
        cv.line([(L + 44, cy + 13), (colL1 - 18, cy + 13)], '#ECE6E6', 1)
    yy2 = yy + 166
    by = box(cv, L, yy2, colL1, yy2 + 300, '할 일', '0개')
    # 빈 할 일
    mx = (L + colL1) / 2
    cv.rect(L + 22, by + 24, L + 40, by + 42, outline='#D9CDCD', w=1.4, r=4)
    cv.dash(L + 50, by + 46, colL1 - 24, by + 46, '#E3D7D7', 1, 4, 4)
    cv.t(L + 52, by + 33, '펜으로 바로 쓰면 할 일이 돼요', 13, '400', '#CDBFC1', 'lm')
    for k in range(1, 4):
        cv.line([(L + 46, by + 46 + k * 36), (colL1 - 40, by + 46 + k * 36)], '#F3EDED', 1)
    cy = by + 168
    cv.t(mx, cy, '가져올 수 있는 할 일', 12, '700', C['mute'], 'mm')
    bw1 = cv.tw('반복 할 일 3개', 13, '700') + 30
    bw2 = cv.tw('어제 남은 일 2개', 13, '700') + 30
    gx = mx - (bw1 + bw2 + 10) / 2
    e = cv.pill(gx, cy + 18, '반복 할 일 3개', 13, '700', '#FFFFFF', C['acc2'], h=36, padx=15, outline='#E8CBD3')
    cv.pill(e + 10, cy + 18, '어제 남은 일 2개', 13, '700', '#FFFFFF', C['acc2'], h=36, padx=15, outline='#E8CBD3')
    yy3 = yy2 + 316
    by = box(cv, L, yy3, colL1, yy3 + 110, '내일 할 일', '미룬 일이 여기로')
    cv.t(L + 22, by + 36, '오늘 못 끝낸 일을 \'내일로\' 보내면 여기에 모여요', 12, '400', '#CDBFC1', 'lm')
    yy4 = yy3 + 126
    by = box(cv, L, yy4, colL1, yy4 + 200, '메모')
    for gy_ in range(int(by + 14), int(yy4 + 190), 18):
        for gx_ in range(int(L + 16), int(colL1 - 10), 18):
            cv.circle(gx_, gy_, 0.9, '#DCCFD0')
    # 오른쪽 타임 트래커 (빈)
    th = 12 * 40
    by = box(cv, colR0, yy, R, yy + th + 50, '하루 흐름 · 타임 트래커', '비어 있음')
    hh = 40
    gx = colR0 + 54
    bands = [('오전', 6, 12, C['p2']), ('오후', 12, 18, C['p4'])]
    for hr in range(6, 18):
        yh = by + (hr - 6) * hh
        band = [b for b in bands if b[1] <= hr < b[2]][0]
        if hr == band[1]:
            cv.rect(colR0 + 1, yh, colR0 + 22, yh + hh * 6, fill=band[3])
            for k, ch in enumerate(band[0]):
                cv.t(colR0 + 11, yh + 18 + k * 16, ch, 11, '700', C['mute'], 'mm')
        lab = hr if hr <= 12 else hr - 12
        cv.t(colR0 + 38, yh + 16, str(lab), 13, '500', C['mute'], 'mm')
        cv.line([(colR0 + 22, yh + hh), (R, yh + hh)], '#ECE6E6', 1)
        for k in range(1, 6):
            cv.dash(gx + (R - gx) * k / 6, yh, gx + (R - gx) * k / 6, yh + hh, '#F1ECEC', 1, 2, 3)
    cv.line([(gx, by), (gx, by + th)], '#E6DEDE', 1)
    # 그어 보기 안내 (점선 블록 + 펜)
    ya, yb = by + 3 * hh + 4, by + 5 * hh - 4
    for a in [(gx + 8, ya, R - 12, ya), (R - 12, ya, R - 12, yb), (R - 12, yb, gx + 8, yb), (gx + 8, yb, gx + 8, ya)]:
        cv.dash(*a, '#D7B5C0', 1.4, 6, 4)
    cv.t((gx + R) / 2, (ya + yb) / 2 - 10, '9시에서 11시까지 펜으로 그어 보세요', 13, '500', C['acc2'], 'mm')
    cv.t((gx + R) / 2, (ya + yb) / 2 + 12, '일정 칸이 생기고 글씨를 쓸 수 있어요', 12, '400', C['mute'], 'mm')
    ny = by + (14 - 6 + 20 / 60) * hh
    cv.line([(gx - 4, ny), (R, ny)], C['acc'], 1.8)
    cv.circle(gx - 4, ny, 4, C['acc'])
    cv.badge(R - 80, ny - 22, '지금 2:20', C['acc'], '#FFFFFF', 10)
    qy = yy + th + 66
    by = box(cv, colR0, qy, R, qy + 160, '아침 3줄 · 저녁 3줄', '질문은 흐리게만')
    for i, q in enumerate(['오늘 가장 하고 싶은 한 가지는?', '오늘 고마운 사람은?', '내일의 나에게 한마디']):
        cy2 = by + 26 + i * 40
        cv.t(colR0 + 18, cy2, q, 13, '400', '#CDBFC1', 'lm')
        cv.line([(colR0 + 16, cy2 + 14), (R - 16, cy2 + 14)], '#ECE6E6', 1)
    if land:
        side_arrows(cv, py0, H, px0, px1)
    else:
        cv.rect(W / 2 - 150, H - 58, W / 2 + 150, H - 16, fill='#FFFFFF', r=21)
        cv.chev(W / 2 - 126, H - 37, 'l', 6, C['acc'], 2)
        cv.chev(W / 2 + 126, H - 37, 'r', 6, C['acc'], 2)
        cv.t(W / 2, H - 37, '13일   ·   12월 14일   ·   15일', 13, '500', C['ink'], 'mm')


@cscreen('플래너_데일리_저장실패')
def c_daily_savefail(cv):
    # 이 기기 저장 공간이 모자라 방금 쓴 글씨가 저장되지 않음 (백업과 다른, 이 기기 저장 오류)
    W, H = cv.W, cv.H
    land = W > 1000
    S0.s_daily(cv)
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    pw = px1 - px0
    pad = 40 * min(1, pw / 1000 + 0.05)
    L = px0 + pad
    y0 = 126
    cy = y0 + 294 + 26 + 76
    # 저장 안 된 글씨 (3번 우선순위)
    e = cv.hand(L + 46, cy - 15, '마감 메일 보내기', 22, C['ink'])
    bx0, bx1 = L + 40, e + 10
    for a in [(bx0, cy - 18, bx1, cy - 18), (bx1, cy - 18, bx1, cy + 12), (bx1, cy + 12, bx0, cy + 12), (bx0, cy + 12, bx0, cy - 18)]:
        cv.dash(*a, ERR, 1.5, 5, 4)
    cv.badge(bx1 + 6, cy - 10, '저장 안 됨', ERR, '#FFFFFF', 10)
    # 위쪽 오류 카드 (종이 위에 떠 있음, 쓰기는 막지 않음)
    cwd = min(760, W - 48)
    cx0 = (W - cwd) / 2
    cy0 = 132
    ch = 112
    cv.card(cx0, cy0, cx0 + cwd, cy0 + ch, r=18, fill='#FFFFFF', outline='#F0C9C6')
    cv.rect(cx0 + 8, cy0 + 16, cx0 + 12, cy0 + ch - 16, fill=ERR, r=2)
    cv.circle(cx0 + 36, cy0 + 34, 13, ERRL)
    cv.t(cx0 + 36, cy0 + 34, '!', 16, '700', ERR, 'mm')
    cv.t(cx0 + 60, cy0 + 26, '방금 쓴 글씨 3획을 저장하지 못했어요', 16, '700', C['ink'], 'lm')
    cv.t(cx0 + 60, cy0 + 50, '아이패드 저장 공간이 거의 찼어요. 화면의 글씨는 그대로 있고, 공간이 생기면 다시 저장해요.', 12, '400', C['mute'], 'lm')
    by = cy0 + ch - 46
    e = cv.pill(cx0 + 60, by, '다시 저장', 13, '700', C['acc'], '#FFFFFF', h=34, padx=16)
    e = cv.pill(e + 8, by, '공간 늘리는 방법', 13, '500', '#FFFFFF', C['ink'], h=34, padx=14, outline='#E5DAD7')
    cv.pill(e + 8, by, '백업 파일로 내보내기', 13, '500', '#FFFFFF', C['ink'], h=34, padx=14, outline='#E5DAD7')
    cv.t(cx0 + cwd - 18, cy0 + 26, '오후 2:21', 11, '500', C['faint'], 'rm')
    # 쪽 넘김·뒤로 누르면 묻기 안내
    if not land:
        pass


@cscreen('플래너_할일_긴목록')
def c_todo_long(cv):
    # 할 일 52개: 묶음 머리 고정, 긴 글은 한 줄 줄임, 완료는 접기, 오른쪽 빠른 이동 막대
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '할 일')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 44
    cv.t(L, py0 + 40, 'TO DO LIST', 13, '700', C['mute'], 'lm', sp=2)
    e = cv.t(L, py0 + 74, '할 일 목록', 26, '700', C['ink'], 'lm')
    cv.badge(e + 10, py0 + 64, '52개', C['accL'], C['acc2'], 12)
    segi = ['전체 52', '진행 중 6', '넘어온 일 9']
    wd = sum(cv.tw(s, 12, '500') + 24 for s in segi) + 8
    cv.seg(R - wd, py0 + 56, segi, 0, h=32, size=12)
    long = [
        ('연말정산 서류 모으기: 의료비·교육비 영수증, 기부금 영수증 출력해서 한 봉투에', 1, 3, '오늘', None),
        ('블로그 글 마무리', 2, 3, '오늘', None),
        ('택배 반품 접수 (겨울 코트, 사이즈 교환 안 되면 환불로)', 0, 2, '오늘', '어제에서'),
        ('운동 30분', 0, 1, '오늘', None),
        ('부모님 댁 보일러 점검 예약 전화하고 날짜 정해서 알려 드리기', 0, 2, '오늘', '지난주에서'),
        ('장보기 목록 정리', 0, 1, '오늘', None),
        ('보고서 표 고치기', 0, 3, '12/15', None),
        ('연말 카드 12장 쓰기: 팀, 친구, 선생님', 0, 2, '12/16', None),
        ('책 3권 반납', 0, 1, '12/17', '지난주에서'),
        ('사진 정리 (11월 여행)', 0, 1, '12/18', None),
        ('새해 계획 노트 준비', 0, 1, '12/20', None),
        ('자동차 보험 갱신 서류 확인', 0, 2, '12/22', None),
        ('대청소: 베란다, 냉장고, 옷장 겨울옷 정리', 0, 1, '12/27', None),
        ('치과 정기 검진 예약', 0, 2, '1/5', None),
        ('여권 만료일 확인', 0, 1, '1/8', None),
        ('새해 첫 주 운동 계획 세우기', 0, 1, '1/10', None),
        ('가계부 앱 정리', 0, 1, '1/12', None),
    ]
    groups = [('오늘', 6), ('이번 주', 5), ('다음 주부터', 6)]
    hy = py0 + 108
    y = hy
    rowh = 46
    yclip = H - 100
    imp_x = R - (230 if land else 200)
    due_x = R - (140 if land else 120)
    i = 0
    for gi, (g, n) in enumerate(groups):
        if y > yclip - 40:
            break
        total = {'오늘': 12, '이번 주': 18, '다음 주부터': 13}[g]
        cv.rect(L, y, R, y + 34, fill=C['accLL'] if gi else '#F7E3E9', r=8)
        cv.chev(L + 18, y + 17, 'd', 4, C['acc2'], 1.6)
        e = cv.t(L + 32, y + 17, g, 13, '700', C['acc2'], 'lm')
        cv.t(e + 8, y + 17, f'{total}개', 12, '500', C['acc'], 'lm')
        if gi == 0:
            cv.t(R - 14, y + 17, '맨 위에 붙어 있어요', 11, '400', C['acc'], 'rm')
        y += 34 + 26
        for k in range(n):
            if y > yclip:
                break
            tx, st, imp, due, tag = long[i]
            i += 1
            maxw = imp_x - (L + 56) - (130 if tag else 50)
            todo_row(cv, L - 4, y, imp_x - 10, fit(cv, tx, maxw, 22, 'pen'), st, tag)
            for kk in range(3):
                cx = imp_x + 8 + kk * 16
                cv.circle(cx, y, 5.5, C['acc'] if kk < imp else None, outline=C['acc'] if kk >= imp else None, w=1.1)
            cv.t(due_x, y, due, 13, '700' if due == '오늘' else '500', C['acc'] if due == '오늘' else C['ink'], 'lm')
            for dx_ in (-3, 3):
                for dy_ in (-5, 0, 5):
                    cv.circle(R - 16 + dx_, y + dy_, 1.5, '#C9BABD')
            y += rowh
        if gi == 0:
            cv.t(L + 56, y - 14, '+ 6개 더 보기', 12, '700', C['acc'], 'lm')
            y += 18
    # 완료 접힘 줄
    fy = H - 62
    cv.rect(L, fy, R, fy + 40, fill='#F7F2F1', r=10)
    cv.chev(L + 18, fy + 20, 'r', 4, C['mute'], 1.6)
    cv.t(L + 32, fy + 20, '완료한 일 23개 · 접혀 있음', 13, '500', C['mute'], 'lm')
    cv.t(R - 14, fy + 20, '완료한 일 30일 뒤 자동 정리', 11, '400', C['faint'], 'rm')
    # 오른쪽 빠른 이동 막대 + 스크롤
    sx = px1 - 20
    cv.rect(sx - 3, hy, sx + 3, H - 20, fill='#F1EAEA', r=3)
    cv.rect(sx - 3, hy, sx + 3, hy + (H - 20 - hy) * 0.28, fill='#CBB4BB', r=3)


# ---------------- 2회차: 주·로드맵·연간 ----------------
def week_view(cv, wk, sub, days, today=None, notes=None, goals=None, hab=None, more=None, hint=None, memo=None):
    W, H = cv.W, cv.H
    land = W > 1000
    cal_header(cv, '주', str(wk), 'Week', sub)
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cols, rows = (7, 1) if land else (4, 2)
    cw = (x1 - x0 - 20) / cols
    notes = notes or {}
    more = more or {}
    gy0 = y0 + 10
    cv.rect(x0 + 10, gy0, x1 - 10, gy0 + 46, fill=C['accLL'], r=12)
    cv.t(x0 + 26, gy0 + 23, '이번 주 목표', 12, '700', C['acc2'], 'lm')
    gx = x0 + 118
    if goals:
        shown = goals[:3]
        gw = (x1 - 10 - gx - 10 - (70 if len(goals) > 3 else 0)) / 3
        for k, (g, done) in enumerate(shown):
            bx = gx + k * gw
            cv.rect(bx + 4, gy0 + 15, bx + 20, gy0 + 31, fill=C['acc'] if done else '#FFFFFF', outline=C['acc'], r=4, w=1.4)
            if done:
                cv.t(bx + 12, gy0 + 23, '✓', 11, '700', '#FFFFFF', 'mm')
            cv.hand(bx + 28, gy0 + 6, fit(cv, g, gw - 40, 21, 'pen'), 21, C['faint'] if done else C['ink'])
        if len(goals) > 3:
            cv.badge(x1 - 70, gy0 + 13, f'+{len(goals) - 3}개', '#FFFFFF', C['acc2'], 11)
    else:
        gw = (x1 - 10 - gx - 10) / 3
        for k in range(3):
            bx = gx + k * gw
            cv.rect(bx + 4, gy0 + 15, bx + 20, gy0 + 31, fill='#FFFFFF', outline='#D9C3CA', r=4, w=1.4)
            cv.dash(bx + 28, gy0 + 32, bx + gw - 16, gy0 + 32, '#E2C9D1', 1, 4, 4)
        cv.t(gx + 30, gy0 + 22, '이번 주에 꼭 할 3가지', 12, '400', '#C4AEB5', 'lm')
    y0 = gy0 + 46
    rhh = (y1 - y0 - 20) / rows
    cells = []
    for i, (lab, dd, red) in enumerate(days):
        r, c = divmod(i, cols)
        cx0 = x0 + 10 + c * cw
        cy0 = y0 + 10 + r * rhh
        cells.append((cx0, cy0, dd))
        td = dd == today
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'] if td else None, outline=C['acc'] if td else '#EADFDF', w=1.4 if td else 1)
        cv.t(cx0 + 12, cy0 + 20, lab, 10, '700', C['acc'], 'lm')
        cv.t(cx0 + 12, cy0 + 50, str(dd), 32, 'serif', C['acc'] if td else C['sun'] if red else C['ink'], 'lm')
        sub2 = '12월 · 오늘' if td else ('성탄절' if dd == 25 else '12월')
        cv.t(cx0 + 12, cy0 + 78, sub2, 11, '500' if td or dd == 25 else '400', C['acc'] if td else C['sun'] if dd == 25 else C['mute'], 'lm')
        cv.line([(cx0, cy0 + 96), (cx0 + cw, cy0 + 96)], C['acc'] if td else C['line'], 2 if td else 1)
        if hab is not None:
            for j, on in enumerate(hab.get(dd, [0, 0, 0])):
                hx = cx0 + 14 + j * 16
                col = [C['blue'], C['green'], C['acc']][j]
                cv.circle(hx, cy0 + rhh - 16, 5, col if on else None, outline=col, w=1.2)
        ly = cy0 + 96
        lim = cy0 + rhh - (34 if hab is not None else 8)
        cap = int((lim - ly) // 28)
        lines = notes.get(dd, [])
        over = len(lines) > cap
        show = lines[:cap - 1] if over else lines
        for k in range(cap):
            ly += 28
            cv.line([(cx0 + 1, ly), (cx0 + cw - 1, ly)], '#F0E9E9', 1)
            if k < len(show):
                cv.hand(cx0 + 10, ly - 26, fit(cv, show[k], cw - 22, 20, 'pen'), 20, C['ink'] if k % 3 else C['acc2'])
            elif over and k == cap - 1:
                cv.badge(cx0 + 10, ly - 24, f'+{len(lines) - cap + 1}줄 더', C['accL'], C['acc2'], 10)
    if not land:
        cx0 = x0 + 10 + 3 * cw
        cy0 = y0 + 10 + rhh
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'], outline='#EADFDF')
        cv.t(cx0 + 14, cy0 + 22, '이번 주 메모', 13, '700', C['acc2'], 'lm')
        if memo:
            for k, m_ in enumerate(memo):
                cv.hand(cx0 + 14, cy0 + 40 + k * 30, fit(cv, m_, cw - 28, 20, 'pen'), 20)
        else:
            cv.t(cx0 + 14, cy0 + 50, '자유롭게 써요', 12, '400', '#C4AEB5', 'lm')
    if hint:
        hint(cells, cw, rhh)
    return cells, cw, rhh


WEEK52 = [('MON · 월', 21, 0), ('TUE · 화', 22, 0), ('WED · 수', 23, 0), ('THU · 목', 24, 0), ('FRI · 금', 25, 1), ('SAT · 토', 26, 0), ('SUN · 일', 27, 1)]
WEEK51 = [('MON · 월', 14, 0), ('TUE · 화', 15, 0), ('WED · 수', 16, 0), ('THU · 목', 17, 0), ('FRI · 금', 18, 0), ('SAT · 토', 19, 0), ('SUN · 일', 20, 1)]


@cscreen('달력_주_빈주')
def c_week_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000

    def hint(cells, cw, rhh):
        cx0, cy0, _ = cells[0]
        cv.t(cx0 + 12, cy0 + 116, '펜으로 바로 쓰기', 12, '500', '#C4AEB5', 'lm')
        cv.t(cx0 + 12, cy0 + 144, '날짜를 누르면 데일리', 12, '500', '#C4AEB5', 'lm')
        # 가져오기 카드
        cwd = 470 if land else 520
        bx0 = (W - cwd) / 2
        by0 = H - (150 if land else 170)
        cv.card(bx0, by0, bx0 + cwd, by0 + 118, r=18, fill='#FFFFFF', outline='#EADFDB')
        cv.t(bx0 + 22, by0 + 28, '다음 주가 아직 비어 있어요', 15, '700', C['ink'], 'lm')
        cv.t(bx0 + 22, by0 + 52, '지난주에서 가져올 수 있는 것', 12, '400', C['mute'], 'lm')
        e = cv.pill(bx0 + 22, by0 + 70, '못 한 목표 1개', 13, '700', C['accLL'], C['acc2'], h=34, padx=14, outline='#E8CBD3')
        e = cv.pill(e + 8, by0 + 70, '반복 일정 2개', 13, '700', C['accLL'], C['acc2'], h=34, padx=14, outline='#E8CBD3')
        cv.pill(e + 8, by0 + 70, '그냥 쓸게요', 13, '500', '#FFFFFF', C['mute'], h=34, padx=14, outline='#E5DAD7')
    week_view(cv, 52, '2026 · 12월 21일 – 27일', WEEK52, today=None, hab={}, hint=hint)


@cscreen('달력_주_긴메모')
def c_week_long(cv):
    W = cv.W
    notes = {14: ['블로그 마감 오후 6시', '치과 전화 (오전 중)', '택배 반품 접수', '장보기: 우유 달걀 두부', '은행 들르기', '엄마께 전화', '운동 30분', '책 30쪽'],
             15: ['치과 3시', '보고서 회의 10시', '점심 약속 (민지)', '세탁소 맡기기', '카드 고지서 확인'],
             16: ['자료 출력', '팀 회식 7시', '우체국'],
             17: ['보고서 회의', '연말정산 서류 정리 시작', '헬스 PT 8시', '동생 생일 선물 주문', '분리수거'],
             18: ['친구 생일', '케이크 픽업 5시', '꽃 사기', '저녁 예약 확인', '선물 포장'],
             19: ['대청소', '빨래', '영화 보기'],
             20: ['가족 점심', '다음 주 계획 세우기']}
    land = W > 1000
    extra = ['메일 답장 3통', '영수증 정리', '화분 물 주기', '약국', '가계부 쓰기', '사진 백업', '내일 옷 준비', '일기 쓰기', '스트레칭',
             '회의록 정리', '택시 예약', '편의점 택배', '청구서 내기', '도서관 예약', '이불 빨래', '고양이 사료']
    notes[14] = notes[14] + extra
    notes[15] = notes[15] + extra[3:17]
    notes[17] = notes[17] + extra[5:16]
    notes[18] = notes[18] + extra[:15]
    more = None
    goals = [('블로그 글 2편', True), ('치과 다녀오기', False), ('대청소', False), ('연말 카드 쓰기', False), ('책 한 권 끝내기', False)]
    hab = {14: [1, 1, 0], 15: [1, 0, 1], 16: [1, 1, 1], 17: [0, 1, 0]}
    week_view(cv, 51, '2026 · 12월 14일 – 20일', WEEK51, today=14, notes=notes, goals=goals, hab=hab, more=more, memo=['물 많이 마시기', '연말 카드 명단 정리', '다음 주 휴가 신청', '+ 5줄 더'])


def roadmap_frame(cv, sub='한 해의 목표와 프로젝트'):
    W, H = cv.W, cv.H
    cal_header(cv, '로드맵', '2026', 'Roadmap', sub)
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    gx0 = x0 + (190 if W > 1000 else 150)
    mw = (x1 - 16 - gx0) / 12
    hy = y0 + 70
    for m in range(12):
        cv.t(gx0 + m * mw + mw / 2, hy, f'{m+1}월', 11, '500', C['acc'] if m == 11 else C['mute'], 'mm')
        cv.line([(gx0 + m * mw, hy + 14), (gx0 + m * mw, y1 - 20)], '#F2ECEC', 1)
    tx = gx0 + 11 * mw + mw * 13 / 31
    cv.line([(tx, hy + 14), (tx, y1 - 20)], C['acc'], 1.5)
    cv.badge(tx - 20, hy + 16, '오늘', C['acc'], '#FFFFFF', 10)
    return x0, y0, x1, y1, gx0, mw, hy


@cscreen('달력_로드맵_불러오는중')
def c_road_loading(cv):
    W, H = cv.W, cv.H
    x0, y0, x1, y1, gx0, mw, hy = roadmap_frame(cv)
    cv.rect(x0 + 12, y0 + 14, x0 + 150, y0 + 52, fill=SK2, r=10)
    cv.t(x0 + 81, y0 + 33, '+ 로드맵 항목', 14, '500', '#C9BCBE', 'mm')
    spinner(cv, x0 + 176, y0 + 33, 8)
    cv.t(x0 + 192, y0 + 33, '항목 불러오는 중', 12, '700', C['acc2'], 'lm')
    spans = [(0, 11.9), (2, 7.5), (8, 10.2), (4.4, 4.4), (9.5, 11.5), (1, 3.5), (5, 9), (0.5, 5.5), (10.5, 11.8), (3, 9.3), (6.6, 6.6)]
    nw = [110, 80, 96, 70, 104, 88, 76, 92, 84, 100, 66]
    i = 0
    yy = hy + 46
    while yy + 24 < y1 - 100:
        a, b = spans[i % len(spans)]
        bar(cv, x0 + 18, yy + 6, x0 + 18 + nw[i % len(nw)], 12)
        if a == b:
            cx = gx0 + a * mw
            cv.d.polygon(cv.p(cx, yy, cx + 11, yy + 12, cx, yy + 24, cx - 11, yy + 12), fill=SK)
        else:
            cv.rect(gx0 + a * mw, yy, gx0 + b * mw, yy + 24, fill=SK if i % 2 == 0 else SK2, r=12)
        yy += 54
        i += 1
    toast(cv, '로드맵은 1년 치를 한 번에 불러와요. 잠시만요', None, w=min(480, W - 48))


@cscreen('달력_로드맵_긴항목')
def c_road_long(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1, gx0, mw, hy = roadmap_frame(cv, '항목 36개')
    cv.pill(x0 + 12, y0 + 14, '+ 로드맵 항목', 14, '500', C['nav'], C['ink'], h=38, r=10)
    e = cv.t(x0 + 160, y0 + 33, '보기', 12, '500', C['mute'], 'lm')
    pal = [C['acc'], C['blue'], C['green'], '#C46A2B', '#8C6A4F', '#6B5A9E']
    items = [('블로그 주 2회', 0, 11.9, 0.75), ('영어 회화 (화상 수업 주 3회)', 2, 7.5, 1.0), ('이사 준비: 집 보기 · 계약 · 짐 정리', 8, 10.2, 0.5),
             ('건강검진', 4.4, 4.4, 1), ('여행 계획', 9.5, 11.5, 0.25), ('자격증 공부', 0.5, 5.5, 1.0), ('회사 연말 보고서', 10.5, 11.8, 0.5),
             ('마라톤 10km 준비', 3, 9.3, 1.0), ('독서 24권', 0, 11.9, 0.75), ('사이드 프로젝트 앱 출시', 5.5, 11.0, 0.5),
             ('가족 여행', 6.6, 6.6, 1), ('적금 만기', 11.6, 11.6, 0), ('피아노 다시 배우기', 1, 4, 0.25), ('사진 앨범 만들기', 9, 11.9, 0.25),
             ('정리 정돈 30일 챌린지', 2, 3, 1.0), ('요리 수업', 7, 8.5, 1.0), ('운전 연수', 3.5, 4.2, 1.0), ('블로그 100편', 0, 11.9, 0.5),
             ('수영 등록', 5, 6, 1.0), ('부모님 생신', 7.3, 7.3, 1), ('집 페인트칠', 4, 4.8, 1.0), ('일본어 기초', 8.5, 11.9, 0.25),
             ('명절 준비', 8.7, 8.9, 1.0), ('컴퓨터 바꾸기', 10, 10.5, 0.5), ('연말 모임 정리', 11.2, 11.9, 0.25), ('계절 옷 정리', 3, 3.3, 1.0),
             ('기부 계획', 0, 11.9, 0.5), ('글쓰기 모임', 1.5, 6, 1.0), ('캠핑 장비 사기', 5.5, 5.8, 1.0), ('건강 습관 만들기', 0, 11.9, 0.75),
             ('새해 준비', 11.5, 11.9, 0), ('다이어리 꾸미기', 2.5, 2.5, 1), ('보험 정리', 6, 7, 1.0), ('겨울 여행 예약', 10.8, 11.2, 0.5)]
    nd_ = sum(1 for it in items if it[3] >= 1.0)
    cv.seg(e + 8, y0 + 18, [f'진행 중 {len(items) - nd_}', f'끝난 것 {nd_}', f'모두 {len(items)}'], 2, h=30, size=12)
    rh = 30
    yy = hy + 44
    i = 0
    while yy + rh < y1 - 70 and i < len(items):
        nm, a, b, pr = items[i]
        col = pal[i % len(pal)]
        if i % 2:
            cv.rect(x0 + 8, yy - 2, x1 - 8, yy + rh - 2, fill='#FCF8F8')
        done = pr >= 1.0
        cv.t(x0 + 18, yy + rh / 2 - 2, fit(cv, nm, gx0 - x0 - 30, 13, '500'), 13, '500', C['faint'] if done else C['ink'], 'lm')
        if done and a != b:
            col = '#C9B9BD'
        bh = 18
        by = yy + (rh - bh) / 2 - 2
        if a == b:
            cx = gx0 + a * mw
            cv.d.polygon(cv.p(cx, by - 1, cx + 10, by + bh / 2, cx, by + bh + 1, cx - 10, by + bh / 2), fill=col)
        else:
            xa, xb = gx0 + a * mw, gx0 + b * mw
            cv.rect(xa, by, xb, by + bh, fill='#FFFFFF', r=9, outline=col, w=1.3)
            cv.rect(xa, by, xa + (xb - xa) * pr, by + bh, fill=col, r=9)
            if xb + 40 < x1 - 16:
                cv.t(xb + 6, by + bh / 2, f'{int(pr*100)}%', 10, '700', col, 'lm')
            else:
                cv.t(xb - 8, by + bh / 2, f'{int(pr*100)}%', 10, '700', '#FFFFFF' if pr > 0.9 else col, 'rm')
        yy += rh
        i += 1
    left = len(items) - i
    fy = y1 - 58
    cv.rect(x0 + 10, fy, x1 - 10, fy + 40, fill='#F7F2F1', r=10)
    cv.chev(x0 + 28, fy + 20, 'd', 4, C['mute'], 1.6)
    cv.t(x0 + 42, fy + 20, f'아래로 {left}개 더 · 끝난 항목은 흐리게 보여요', 13, '500', C['mute'], 'lm')
    cv.t(x1 - 24, fy + 20, '항목이 많으면 줄을 좁게 보여요', 11, '400', C['faint'], 'rm')
    sx = x1 - 6
    cv.rect(sx - 3, hy + 30, sx + 1, y1 - 70, fill='#F1EAEA', r=2)
    cv.rect(sx - 3, hy + 30, sx + 1, hy + 30 + (y1 - 100 - hy) * 0.7, fill='#CBB4BB', r=2)


@cscreen('달력_연간_빈해')
def c_year_empty(cv):
    import datetime
    W, H = cv.W, cv.H
    land = W > 1000
    cal_header(cv, '연간', '2027', 'Calendar', '2027 · 대한민국 공휴일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    hol = {(1, 1), (2, 6), (2, 7), (2, 8), (2, 9), (3, 1), (5, 5), (5, 13), (6, 6), (8, 15), (8, 16), (9, 14), (9, 15), (9, 16), (10, 3), (10, 4), (10, 9), (10, 11), (12, 25)}
    # 위 안내 띠
    cv.rect(x0 + 10, y0 + 8, x1 - 10, y0 + 44, fill=C['accLL'], r=12)
    cv.t(x0 + 26, y0 + 26, '2027년은 아직 기록이 없어요 · 공휴일만 보여요', 13, '700', C['acc2'], 'lm')
    e = cv.pill(x1 - 20 - 130, y0 + 13, '‹ 2026년으로', 12, '700', '#FFFFFF', C['acc2'], h=26, padx=12)
    cols = 4 if land else 3
    rows = 12 // cols
    mw = (x1 - x0 - 20) / cols
    mh = (y1 - y0 - 120) / rows
    for m in range(1, 13):
        r, c = divmod(m - 1, cols)
        mx, my = x0 + 10 + c * mw, y0 + 56 + r * mh
        e = cv.t(mx + 8, my + 10, str(m), 16, '700', C['acc'], 'lm')
        e = cv.t(e + 2, my + 11, '월', 11, '700', C['acc'], 'lm')
        en_ = cv.t(e + 6, my + 12, datetime.date(2027, m, 1).strftime('%B'), 10, '400', C['mute'], 'lm')
        cw = (mw - 16) / 7
        ch = min(24 if land else 32, (mh - 44) / 6.4)
        for k, dn in enumerate(DOW):
            cv.t(mx + 8 + k * cw + cw / 2, my + 30, dn, 9, '500', C['sun'] if k == 0 else C['sat'] if k == 6 else C['mute'], 'mm')
        first = (datetime.date(2027, m, 1).weekday() + 1) % 7
        nd = (datetime.date(2027 + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
        for dd in range(1, nd + 1):
            i = first + dd - 1
            rr, cc = divmod(i, 7)
            cx, cy = mx + 8 + cc * cw + cw / 2, my + 46 + rr * ch
            h_ = (m, dd) in hol
            if h_:
                cv.circle(cx, cy, ch / 2 - 1, '#F7E1E1')
            col = C['sun'] if cc == 0 or h_ else C['sat'] if cc == 6 else C['ink']
            cv.t(cx, cy, str(dd), 11 if land else 13, '700' if h_ else '400', col, 'mm')
        if m == 1:
            cv.badge(en_ + 8, my + 1, '쓰기 시작 ›', C['acc'], '#FFFFFF', 10)
    by = y1 - 54
    cv.line([(x0 + 10, by), (x1 - 10, by)], C['line'], 1)
    hl = ['1.1 금 · 신정', '2.6~2.9 · 설날 연휴', '3.1 월 · 삼일절'] if land else ['1.1 금 · 신정', '2.6~2.9 · 설날 연휴']
    xx = x0 + 14
    for s_ in hl:
        xx = cv.t(xx, by + 26, s_, 12, '500', C['ink'], 'lm') + 26
    cv.t(x1 - 16, by + 26, '공휴일 모두 보기 ›', 12, '700', C['acc'], 'rm')


# ---------------- 3회차: 회고·월간 계획·주간 플래너 ----------------
def review_boxes(cv):
    W, H = cv.W, cv.H
    cal_header(cv, '회고', '51', 'Weekly Review', '2026 · 12월 14일 – 20일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.seg(x0 + 12, y0 + 12, ['주간', '월간'], 1, h=32, size=13)
    if W > 1000:
        A = (x0 + 16, y0 + 60, x0 + 16 + (x1 - x0 - 48) * 0.42, y1 - 16)
        B = (A[2] + 16, y0 + 60, x1 - 16, y0 + 60 + 230)
        Cc = (A[2] + 16, B[3] + 16, x1 - 16, y1 - 16)
    else:
        A = (x0 + 16, y0 + 60, x1 - 16, y0 + 60 + 330)
        B = (x0 + 16, A[3] + 16, x1 - 16, A[3] + 16 + 230)
        Cc = (x0 + 16, B[3] + 16, x1 - 16, y1 - 16)
    return x0, y0, x1, y1, A, B, Cc


@cscreen('달력_회고_불러오는중')
def c_review_loading(cv):
    W, H = cv.W, cv.H
    x0, y0, x1, y1, A, B, Cc = review_boxes(cv)
    spinner(cv, x0 + 150, y0 + 28, 8)
    cv.t(x0 + 166, y0 + 28, '지난 기록 찾는 중 · 2025년, 2024년', 12, '700', C['acc2'], 'lm')
    by = box(cv, *A, '이날의 지난 기록', '12월 14일')
    for i in range(2):
        yy = by + 16 + i * 140
        cv.rect(A[0] + 14, yy, A[2] - 14, yy + 124, fill='#FFFDFB', r=12, outline='#EFE6E4')
        bar(cv, A[0] + 28, yy + 14, A[0] + 120, 12)
        cv.circle(A[2] - 36, yy + 20, 9, SK)
        bar(cv, A[0] + 28, yy + 44, A[0] + 28 + (A[2] - A[0] - 80) * 0.75, 16)
        for k in range(3):
            bar(cv, A[0] + 28, yy + 78 + k * 14, A[0] + 28 + (A[2] - A[0] - 80) * [0.9, 0.7, 0.4][k], 8, SK2)
    if A[3] - by > 330:
        cv.t((A[0] + A[2]) / 2, by + 316, '기록이 많을수록 조금 더 걸려요', 12, '400', C['faint'], 'mm')
    by = box(cv, *B, '오늘의 한 줄', '질문 바꾸기 ›')
    cv.t(B[0] + 20, by + 30, '이번 주에 나를 웃게 한 일은?', 16, '500', C['ink'], 'lm')
    cv.rect(B[0] + 18, by + 56, B[2] - 18, by + 150, fill='#FFFFFF', r=12, outline='#EADFDF')
    cv.t(B[0] + 32, by + 80, '여기는 바로 쓸 수 있어요', 13, '400', '#C9B8BD', 'lm')
    by = box(cv, *Cc, '이달 돌아보기 · 12월', '계산 중')
    cw = min(30, (Cc[2] - Cc[0] - 40) / 7)
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        r, c = divmod(i, 7)
        if mm != 12:
            continue
        cx, cy = Cc[0] + 26 + c * cw + cw / 2, by + 24 + r * (cw - 2)
        cv.circle(cx, cy, cw / 2 - 2, SK2)
        cv.t(cx, cy, str(dd), 10, '500', C['faint'], 'mm')
    sx = Cc[0] + 40 + 7 * cw
    for i, a in enumerate(['쓴 날', '끝낸 할 일', '자주 고른 기분']):
        cv.t(sx, by + 22 + i * 40, a, 12, '400', C['mute'], 'lm')
        bar(cv, sx, by + 34 + i * 40, sx + 54, 12)
    gy2 = by + 24 + 5 * (cw - 2) + 10
    if Cc[3] - gy2 > 120:
        cv.t(Cc[0] + 26, gy2 + 10, '기분 흐름', 13, '700', C['acc2'], 'lm')
        n = 14
        stp = (Cc[2] - Cc[0] - 52) / n
        hh = min(140, Cc[3] - gy2 - 60)
        import random
        rnd = random.Random(3)
        for k in range(n):
            bx = Cc[0] + 26 + k * stp
            h_ = hh * (0.3 + 0.6 * rnd.random())
            cv.rect(bx + 3, gy2 + 30 + hh - h_, bx + stp - 3, gy2 + 30 + hh, fill=SK2 if k % 2 else SK, r=4)
        cv.t((Cc[0] + Cc[2]) / 2, gy2 + 30 + hh + 18, '쓴 날 14일을 모으는 중', 12, '400', C['faint'], 'mm')


@cscreen('달력_회고_첫해')
def c_review_first(cv):
    # 쓰기 시작한 지 얼마 안 됨: 1년 전·2년 전 기록 없음, 이달 2일만 씀
    W, H = cv.W, cv.H
    x0, y0, x1, y1, A, B, Cc = review_boxes(cv)
    by = box(cv, *A, '이날의 지난 기록', '12월 14일')
    mx = (A[0] + A[2]) / 2
    # 빈 카드 2장 (점선)
    for i, yr in enumerate(['1년 전 · 2025', '2년 전 · 2024']):
        yy = by + 16 + i * 104
        for a in [(A[0] + 14, yy, A[2] - 14, yy), (A[2] - 14, yy, A[2] - 14, yy + 88), (A[2] - 14, yy + 88, A[0] + 14, yy + 88), (A[0] + 14, yy + 88, A[0] + 14, yy)]:
            cv.dash(*a, '#E3D2D7', 1.2, 5, 4)
        cv.t(A[0] + 28, yy + 22, yr, 12, '700', '#C9A9B4', 'lm')
        cv.t(A[0] + 28, yy + 54, '이날은 아직 기록이 없어요', 14, '500', C['faint'], 'lm')
    yy = by + 16 + 2 * 104 + 6
    if A[3] - yy < 140:
        cv.rect(A[0] + 14, yy, A[2] - 14, A[3] - 14, fill=C['accLL'], r=12)
        cv.t(A[0] + 28, (yy + A[3] - 14) / 2, '내년 이날, 오늘 쓴 데일리가 여기에 보여요', 13, '500', C['acc2'], 'lm')
        bwid = cv.tw('오늘 데일리 쓰기', 12, '700') + 24
        cv.pill(A[2] - 28 - bwid, (yy + A[3] - 14) / 2 - 16, '오늘 데일리 쓰기', 12, '700', C['acc'], '#FFFFFF', h=32, padx=12)
    else:
        cv.rect(A[0] + 14, yy, A[2] - 14, yy + 120, fill=C['accLL'], r=12)
        cv.t(A[0] + 28, yy + 26, '내년 12월 14일', 13, '700', C['acc2'], 'lm')
        cv.t(A[0] + 28, yy + 52, '오늘 쓴 데일리가 여기에 보여요.', 13, '400', C['ink'], 'lm')
        cv.t(A[0] + 28, yy + 74, '한 줄만 써도 돼요.', 13, '400', C['ink'], 'lm')
        cv.pill(A[2] - 28 - cv.tw('오늘 데일리 쓰기', 12, '700') - 24, yy + 76, '오늘 데일리 쓰기', 12, '700', C['acc'], '#FFFFFF', h=32, padx=12)
    by = box(cv, *B, '오늘의 한 줄', '질문 바꾸기 ›')
    cv.t(B[0] + 20, by + 30, '이번 주에 나를 웃게 한 일은?', 16, '500', C['ink'], 'lm')
    cv.rect(B[0] + 18, by + 56, B[2] - 18, by + 150, fill='#FFFFFF', r=12, outline='#EADFDF')
    cv.t(B[0] + 32, by + 80, '펜으로 바로 써요', 13, '400', '#C9B8BD', 'lm')
    by = box(cv, *Cc, '이달 돌아보기 · 12월', '쓴 날만 칠해요')
    cw = min(30, (Cc[2] - Cc[0] - 40) / 7)
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        r, c = divmod(i, 7)
        if mm != 12:
            continue
        cx, cy = Cc[0] + 26 + c * cw + cw / 2, by + 24 + r * (cw - 2)
        if dd in (12, 13):
            cv.circle(cx, cy, cw / 2 - 2, '#F1C5D2')
        if dd == 14:
            cv.circle(cx, cy, cw / 2 - 2, outline=C['acc'], w=1.4)
        cv.t(cx, cy, str(dd), 10, '500', C['ink'] if dd <= 14 else C['faint'], 'mm')
    sx = Cc[0] + 40 + 7 * cw
    for i, (a, b) in enumerate([('쓴 날', '2일'), ('시작한 날', '12월 12일'), ('끝낸 할 일', '4개')]):
        cv.t(sx, by + 22 + i * 40, a, 12, '400', C['mute'], 'lm')
        cv.t(sx, by + 40 + i * 40, b, 17, '700', C['ink'], 'lm')
    gy2 = by + 24 + 5 * (cw - 2) + 10
    if Cc[3] - gy2 > 120:
        cv.t(Cc[0] + 26, gy2 + 10, '기분 흐름', 13, '700', C['acc2'], 'lm')
        hh = min(140, Cc[3] - gy2 - 70)
        bx0, bx1 = Cc[0] + 26, Cc[2] - 26
        for a in [(bx0, gy2 + 30, bx1, gy2 + 30), (bx1, gy2 + 30, bx1, gy2 + 30 + hh), (bx1, gy2 + 30 + hh, bx0, gy2 + 30 + hh), (bx0, gy2 + 30 + hh, bx0, gy2 + 30)]:
            cv.dash(*a, '#E3D2D7', 1.2, 5, 4)
        stp = (bx1 - bx0) / 14
        for k, f in enumerate([2, 1]):
            cv.circle(bx0 + stp * (k + 0.5), gy2 + 30 + hh - 24, 9, C['p%d' % (k + 2)] if ('p%d' % (k + 2)) in C else C['accL'])
        cv.t((bx0 + bx1) / 2, gy2 + 30 + hh / 2, '7일을 쓰면 기분 흐름이 그려져요 · 지금 2일', 13, '500', C['faint'], 'mm')
        cv.t(Cc[0] + 26, gy2 + 30 + hh + 22, '자주 고른 기분과 잘 된 요일도 같이 보여요.', 12, '400', C['mute'], 'lm')


def month_cells(y, m):
    import datetime
    first = datetime.date(y, m, 1)
    st = first - datetime.timedelta(days=(first.weekday() + 1) % 7)
    return [((st + datetime.timedelta(days=i)).day, (st + datetime.timedelta(days=i)).month) for i in range(42)]


def mplan_page(cv, big, title, mon, cells, plans, hol=None, today=None, weeks=None, banner=0):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '월간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 56, big, 64, 'serif', C['acc'], 'lm')
    cv.t(L + 86, py0 + 40, title, 26, 'serifi', C['ink'], 'lm')
    cv.t(L + 88, py0 + 72, '월간 계획', 14, '500', C['mute'], 'lm')
    xx = R
    for w in reversed(weeks or []):
        xx = xx - cv.tw(w, 11, '700') - 18
        cv.pill(xx, py0 + 40, w, 11, '700', '#F6F1F0', C['acc2'], h=24, padx=9)
        xx -= 6
    gy = py0 + 108 + banner
    cw = (R - L) / 7
    cv.rect(L, gy, R, gy + 28, fill=C['accLL'])
    for i, dn in enumerate(DOW):
        cv.t(L + i * cw + cw / 2, gy + 14, dn, 12, '700', C['sun'] if i == 0 else C['sat'] if i == 6 else C['acc2'], 'mm')
    rh = (H - 40 - gy - 28) / 6
    hol = hol or {}
    geo = {}
    for i, (dd, mm) in enumerate(cells):
        r, c = divmod(i, 7)
        cx0, cy0 = L + c * cw, gy + 28 + r * rh
        geo[(dd, mm)] = (cx0, cy0)
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rh, outline='#EDE5E5')
        h_ = mm == mon and dd in hol
        col = C['sun'] if c == 0 or h_ else C['sat'] if c == 6 else C['ink']
        if mm != mon:
            col = '#C9BFC0'
        if today and dd == today and mm == mon:
            cv.circle(cx0 + 16, cy0 + 16, 11, C['acc'])
            cv.t(cx0 + 16, cy0 + 16, str(dd), 11, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx0 + 8, cy0 + 16, str(dd), 12, '500', col, 'lm')
        if h_:
            cv.t(cx0 + 30, cy0 + 16, fit(cv, hol[dd], cw - 36, 10, '500'), 10, '500', C['sun'], 'lm')
        if mm == mon and dd in plans:
            items = plans[dd]
            cap = max(1, int((rh - 36) // 22))
            over = len(items) > cap
            shown = items[:cap - 1] if over else items
            for k, t_ in enumerate(shown):
                cv.hand(cx0 + 8, cy0 + 30 + k * 22, fit(cv, t_, cw - 14, 18 if land else 16, 'pen'), 18 if land else 16, C['acc2'] if k == 0 else C['ink'])
            if over:
                cv.badge(cx0 + 6, cy0 + 34 + (cap - 1) * 22, f'+{len(items) - cap + 1}', C['accL'], C['acc2'], 10)
    return L, R, gy, cw, rh, geo


@cscreen('플래너_월간계획_빈달')
def c_mplan_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    hol = {1: '신정'}
    bh = 64 if land else 96
    L, R, gy, cw, rh, geo = mplan_page(cv, '1', 'January 2027', 1, month_cells(2027, 1), {}, hol=hol,
                                        weeks=['W1', 'W2', 'W3', 'W4', 'W5'], banner=bh + 12)
    by0 = gy - bh - 12
    cv.rect(L, by0, R, by0 + bh, fill=C['accLL'], r=14, outline='#EBD3DA')
    cv.t(L + 18, by0 + 22, '1월이 아직 비어 있어요', 15, '700', C['ink'], 'lm')
    cv.t(L + 18 + cv.tw('1월이 아직 비어 있어요', 15, '700') + 10, by0 + 22, '칸에 바로 쓰거나 골라서 채워요', 12, '400', C['mute'], 'lm')
    rows = [('매달 반복 일정 2개', '월세 · 카드값', True), ('12월에 못 끝낸 계획 1개', '한 해 정리', False)]
    xx, yy = L + 18, by0 + 46
    for k, (a, b, on) in enumerate(rows):
        if not land:
            xx, yy = L + 18, by0 + 48 + k * 30
        cv.rect(xx, yy - 9, xx + 18, yy + 9, fill=C['acc'] if on else '#FFFFFF', outline=C['acc'], r=4, w=1.4)
        if on:
            cv.line([(xx + 4, yy), (xx + 8, yy + 4), (xx + 14, yy - 4)], '#FFFFFF', 2)
        e = cv.t(xx + 28, yy, a, 13, '500', C['ink'], 'lm')
        e = cv.t(e + 6, yy, b, 12, '400', C['faint'], 'lm')
        xx = e + 24
    bw = cv.tw('넣기', 13, '700') + 32
    cv.pill(R - 18 - bw, by0 + bh / 2 - 17, '넣기', 13, '700', C['acc'], '#FFFFFF', h=34, padx=16)
    cv.t(R - 18 - bw - 14, by0 + bh / 2, '나중에', 13, '500', C['mute'], 'rm')


@cscreen('플래너_월간계획_긴일정')
def c_mplan_long(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    plans = {1: ['월세', '관리비'], 4: ['보고서 1차', '점심 약속', '병원'], 8: ['팀 회의', '택배'], 10: ['카드값'],
             11: ['송년회 1', '선물 사기'], 14: ['블로그 마감', '치과 전화', '은행', '장보기'],
             15: ['치과 3시', '보고서 회의', '점심 (민지)', '세탁소', '헬스 PT', '책 반납', '엄마 전화'],
             16: ['팀 회식'], 17: ['보고서 회의', '연말정산'], 18: ['친구 생일', '케이크 픽업', '꽃 사기', '저녁 예약'],
             19: ['대청소', '빨래'], 22: ['연차'], 23: ['송년회 2', '머리 자르기', '선물 포장'], 24: ['이브 저녁', '케이크'],
             25: ['파티'], 28: ['정산'], 29: ['짐 정리', '사진 정리', '다이어리 사기'], 31: ['한 해 정리', '불꽃놀이', '새해 계획']}
    L, R, gy, cw, rh, geo = mplan_page(cv, '12', 'December 2026', 12, dec_cells(), plans, hol={25: '성탄절'}, today=14,
                                        weeks=['W49', 'W50', 'W51', 'W52', 'W53'])
    # 15일 '+5' 눌러 펼친 말풍선
    cx0, cy0 = geo[(15, 12)]
    pw_, ph_ = 250, 270
    px_ = min(cx0 + cw - 10, W - pw_ - 20)
    py_ = cy0 + 20
    if py_ + ph_ > H - 20:
        py_ = H - 20 - ph_
    cv.card(px_, py_, px_ + pw_, py_ + ph_, r=16, fill='#FFFFFF', outline='#E8D6DB')
    cv.t(px_ + 18, py_ + 26, '12월 15일 화요일', 14, '700', C['ink'], 'lm')
    cv.t(px_ + pw_ - 18, py_ + 26, '7개', 12, '700', C['acc'], 'rm')
    cv.line([(px_ + 14, py_ + 46), (px_ + pw_ - 14, py_ + 46)], '#F0E6E8', 1)
    for k, t_ in enumerate(plans[15]):
        cv.hand(px_ + 18, py_ + 50 + k * 26, t_, 20, C['acc2'] if k == 0 else C['ink'])
    cv.t(px_ + 18, py_ + ph_ - 20, '그날 데일리 열기 ›', 12, '700', C['acc'], 'lm')
    # 칸 강조
    cv.rect(cx0 + 1, cy0 + 1, cx0 + cw - 1, cy0 + rh - 1, outline=C['acc'], w=1.6)


@cscreen('플래너_주간플래너_빈주')
def c_wplan_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '주간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 46, 'WEEK', 14, '700', C['mute'], 'lm', sp=2)
    cv.t(L + 70, py0 + 50, '52', 44, 'serif', C['acc'], 'lm')
    cv.t(L, py0 + 86, 'December 21 — December 27, 2026', 14, 'serifi', C['ink'], 'lm')
    mini_month(cv, R - 7 * 24, py0 + 26, 24, 10)
    cv.rect(R - 7 * 24, py0 + 26 + 21 * 3 + 10, R, py0 + 26 + 21 * 4 + 10, outline=C['acc'], r=10)
    top = py0 + 152
    lw = (R - L) * (0.34 if land else 0.4)
    by = box(cv, L, top, L + lw, top + 230, '이번 주 목표', '0 / 5')
    for i in range(4):
        y = by + 22 + i * 36
        cv.rect(L + 18, y - 9, L + 36, y + 9, outline='#D9CDCD', w=1.4, r=4)
        cv.line([(L + 46, y + 13), (L + lw - 18, y + 13)], '#EEE6E5', 1)
        if i == 0:
            cv.t(L + 48, y, '이번 주에 이루고 싶은 것', 13, '400', '#CDBFC1', 'lm')
    cv.t(L + 18, by + 22 + 4 * 36 - 2, '지난주 못 한 목표 1개 가져오기 ›', 12, '700', C['acc'], 'lm')
    hy = top + 246
    by = box(cv, L, hy, L + lw, hy + 222, '습관 · 이번 주')
    for i, hb in enumerate(['물 8잔', '운동', '독서']):
        y = by + 26 + i * 46
        cv.t(L + 16, y, hb, 13, '500', C['ink'], 'lm')
        step = (lw - 96) / 7
        for k in range(7):
            cx = L + 84 + k * step + step / 2
            cv.circle(cx, y, 9, outline='#E2D6D6', w=1.2)
            cv.t(cx, y + 18, '월화수목금토일'[k], 9, '400', C['faint'], 'mm')
    cv.t(L + 16, hy + 204, '습관 트래커와 같이 바뀌어요', 11, '400', C['faint'], 'lm')
    ny = hy + 238
    if H - 40 - ny > 160:
        by = box(cv, L, ny, L + lw, H - 40, '넘어온 할 일', '0')
        cv.t((L + L + lw) / 2, by + 50, '지난주에서 넘어온 할 일이 없어요', 13, '500', C['faint'], 'mm')
        cv.t((L + L + lw) / 2, by + 74, '못 한 일은 주말에 여기로 모여요', 12, '400', C['faint'], 'mm')
        for k in range(1, int((H - 40 - by - 100) // 30)):
            cv.line([(L + 18, by + 92 + k * 30), (L + lw - 18, by + 92 + k * 30)], '#F0E9E9', 1)
    rx0 = L + lw + 18
    dh = (H - 40 - top) / (4 if land else 7)
    if land:
        cw = (R - rx0) / 2
        cells = [(rx0 + (i % 2) * cw, top + (i // 2) * dh) for i in range(8)]
    else:
        cw = R - rx0
        cells = [(rx0, top + i * dh) for i in range(7)]
    names = ['21 월요일', '22 화요일', '23 수요일', '24 목요일', '25 금요일 · 성탄절', '26 토요일', '27 일요일', '메모']
    for i, (cx0, cy0) in enumerate(cells[:len(names) if land else 7]):
        cv.rect(cx0 + 4, cy0, cx0 + cw - 4, cy0 + dh - 8, outline='#EADFDF', r=10)
        cv.t(cx0 + 16, cy0 + 16, names[i], 13, '700', C['sun'] if i in (4, 6) else C['acc2'], 'lm')
        for k in range(1, int((dh - 30) // 26) + 1):
            cv.line([(cx0 + 14, cy0 + 22 + k * 26), (cx0 + cw - 14, cy0 + 22 + k * 26)], '#F0E9E9', 1)
        if i == 0:
            cv.t(cx0 + 18, cy0 + 38, '펜으로 바로 써요', 12, '400', '#CDBFC1', 'lm')


# ---------------- 4회차: 습관·할 일·주간 플래너 ----------------
def habit_head(cv, sub='December 2026', title='12월 습관 기록'):
    W, H = cv.W, cv.H
    px0, py0, px1 = planner_page(cv, '습관')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 30
    cv.t(L, py0 + 40, 'HABIT TRACKER', 13, '700', C['mute'], 'lm', sp=2)
    e = cv.t(L, py0 + 74, title, 26, '700', C['ink'], 'lm')
    cv.t(e + 14, py0 + 76, sub, 18, 'serifi', C['mute'], 'lm')
    return px0, py0, px1, L, R


def habit_legend(cv, R, y):
    lx = R
    for lab, kind in [('안 함', 0), ('쉬는 날', 1), ('완료', 2)]:
        lx -= cv.tw(lab, 12) + 6
        cv.t(lx, y, lab, 12, '400', C['mute'], 'lm')
        lx -= 18
        if kind == 2:
            cv.circle(lx + 7, y, 7, C['acc'])
        elif kind == 1:
            cv.circle(lx + 7, y, 7, outline=C['acc'], w=1.2)
            cv.line([(lx + 3, y), (lx + 11, y)], C['acc'], 1.2)
        else:
            cv.circle(lx + 7, y, 7, outline='#D6C9C9', w=1.2)
        lx -= 14


def habit_days(cv, L, R, top, nameW, days, rows_h):
    dw = (R - L - nameW) / days
    for d in range(1, days + 1):
        cx = L + nameW + (d - 1) * dw + dw / 2
        wd = (d + 1) % 7
        if wd in (0, 6):
            cv.rect(cx - dw / 2, top - 4, cx + dw / 2, top + 30 + rows_h, fill='#FBF1F3')
        cv.t(cx, top + 10, str(d), 10, '700' if d == 14 else '400', C['acc'] if d == 14 else C['mute'], 'mm')
        cv.t(cx, top + 24, DOW[wd], 8, '400', C['faint'], 'mm')
    return dw


@cscreen('플래너_습관트래커_첫습관')
def c_habit_first(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1, L, R = habit_head(cv)
    top = py0 + 110
    days = 31 if land else 16
    nameW = 180 if land else 170
    rows_h = 3 * 56
    dw = habit_days(cv, L, R, top, nameW, days, rows_h)
    # 점선 빈 줄 3개
    for i in range(3):
        y = top + 64 + i * 56
        cv.circle(L + 22, y, 17, outline='#EFE3E6', w=3)
        bar(cv, L + 52, y - 6, L + 52 + [96, 70, 84][i], 12, SK2)
        for d in range(1, days + 1):
            cx = L + nameW + (d - 1) * dw + dw / 2
            cv.circle(cx, y, min(dw / 2 - 3, 8), outline='#F0E8E8', w=1)
        cv.line([(L, y + 28), (R, y + 28)], '#F3EDED', 1)
    # 가운데 카드
    cw_ = 640 if land else 680
    cx0 = (W - cw_) / 2
    cy0 = top + 30 + rows_h + 30
    ch = 300 if land else H - 40 - cy0
    cv.card(cx0, cy0, cx0 + cw_, cy0 + ch, r=20, fill='#FFFFFF', outline='#EADFDB')
    cv.t(cx0 + 28, cy0 + 36, '첫 습관을 정해 볼까요?', 19, '700', C['ink'], 'lm')
    cv.t(cx0 + 28, cy0 + 64, '하나만 골라도 돼요. 나중에 이름과 순서를 바꿀 수 있어요.', 13, '400', C['mute'], 'lm')
    chips = ['물 8잔', '운동 30분', '독서 20쪽', '일기', '영어 단어', '스트레칭', '일찍 자기']
    xx, yy = cx0 + 28, cy0 + 92
    for k, c_ in enumerate(chips):
        wd = cv.tw(c_, 14, '500') + 28
        if xx + wd > cx0 + cw_ - 28:
            xx, yy = cx0 + 28, yy + 46
        sel = k == 0
        cv.pill(xx, yy, c_, 14, '500', C['acc'] if sel else '#F6F1F0', '#FFFFFF' if sel else C['ink'], h=36, padx=14)
        xx += wd + 10
    wd = cv.tw('+ 직접 쓰기', 14, '700') + 28
    if xx + wd > cx0 + cw_ - 28:
        xx, yy = cx0 + 28, yy + 46
    cv.pill(xx, yy, '+ 직접 쓰기', 14, '700', '#FFFFFF', C['acc'], h=36, padx=14, outline=C['acc'])
    # 미리보기 줄
    py_ = yy + 70
    cv.line([(cx0 + 28, py_ - 22), (cx0 + cw_ - 28, py_ - 22)], '#F0E6E8', 1)
    cv.t(cx0 + 28, py_, '이렇게 기록돼요', 12, '700', C['acc2'], 'lm')
    labs = [('누르면 완료', 2), ('꾹 누르면 쉬는 날', 1), ('비우면 안 함', 0)]
    xx = cx0 + 150
    for lab, k in labs:
        if k == 2:
            cv.circle(xx, py_, 9, C['acc'])
        elif k == 1:
            cv.circle(xx, py_, 9, outline=C['acc'], w=1.4)
            cv.line([(xx - 5, py_), (xx + 5, py_)], C['acc'], 1.4)
        else:
            cv.circle(xx, py_, 9, outline='#D6C9C9', w=1.4)
        e = cv.t(xx + 16, py_, lab, 12, '400', C['ink'], 'lm')
        xx = e + 30
    if not land:
        cv.t(cx0 + 28, py_ + 40, '쉬는 날은 연속 기록이 끊기지 않아요.', 12, '400', C['mute'], 'lm')
        cv.t(cx0 + 28, py_ + 62, '주간 플래너의 습관 칸에도 같이 보여요.', 12, '400', C['mute'], 'lm')
        qy = py_ + 100
        cv.line([(cx0 + 28, qy - 14), (cx0 + cw_ - 28, qy - 14)], '#F0E6E8', 1)
        cv.t(cx0 + 28, qy + 6, '묶음으로 한 번에 넣기', 13, '700', C['acc2'], 'lm')
        bundles = [('아침 루틴', '물 8잔 · 스트레칭 · 비타민'), ('자기 전', '일기 · 감사 한 줄 · 12시 전에 자기'), ('공부', '영어 단어 · 독서 20쪽')]
        for k, (a, b) in enumerate(bundles):
            yy2 = qy + 30 + k * 62
            cv.rect(cx0 + 28, yy2, cx0 + cw_ - 28, yy2 + 50, fill='#FFFDFB', r=12, outline='#EFE6E4')
            cv.t(cx0 + 46, yy2 + 25, a, 14, '700', C['ink'], 'lm')
            cv.t(cx0 + 140, yy2 + 25, b, 13, '400', C['mute'], 'lm')
            cv.t(cx0 + cw_ - 46, yy2 + 25, '+ 3개' if k < 2 else '+ 2개', 12, '700', C['acc'], 'rm')
    bw = cv.tw('물 8잔으로 시작', 14, '700') + 36
    cv.pill(cx0 + cw_ - 28 - bw, cy0 + ch - 58, '물 8잔으로 시작', 14, '700', C['acc'], '#FFFFFF', h=38, padx=18)
    cv.t(cx0 + cw_ - 28 - bw - 16, cy0 + ch - 39, '나중에', 13, '500', C['mute'], 'rm')


LONG_HABITS = [('물 8잔', 11, 0.73), ('운동 30분', 4, 0.55), ('독서 20쪽', 7, 0.64), ('일기', 14, 0.93), ('영어 단어', 2, 0.36),
               ('저녁 먹고 30분 산책하기 (비 오면 실내 자전거)', 5, 0.6), ('비타민', 14, 1.0), ('스트레칭 10분', 0, 0.21),
               ('12시 전에 자기', 3, 0.5), ('커피 하루 한 잔만', 6, 0.71), ('명상 5분', 1, 0.29), ('감사 한 줄', 9, 0.86)]


@cscreen('플래너_습관트래커_긴목록')
def c_habit_long(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1, L, R = habit_head(cv)
    habit_legend(cv, R, py0 + 74 if land else py0 + 40)
    top = py0 + 104
    days = 31 if land else 16
    nameW = 200 if land else 190
    rh = 40 if land else 70
    n = len(LONG_HABITS)
    dw = habit_days(cv, L, R, top, nameW, days, n * rh)
    rad = min(dw / 2 - 2, 9 if land else 10)
    import random
    rnd = random.Random(7)
    for h, (nm, streak, pr) in enumerate(LONG_HABITS):
        y = top + 50 + h * rh
        rr = 14 if land else 18
        cv.circle(L + rr + 2, y, rr, outline='#F0E3E6', w=3)
        cv.d.arc(cv.p(L + 2, y - rr, L + 2 + 2 * rr, y + rr), -90, -90 + 360 * pr, fill=C['acc'], width=3 * S)
        cv.t(L + rr + 2, y, f'{int(pr*100)}', 9 if land else 10, '700', C['acc2'], 'mm')
        nx = L + 2 * rr + 12
        if land:
            cv.t(nx, y, fit(cv, nm, nameW - (nx - L) - 50, 13, '500'), 13, '500', C['ink'], 'lm')
            cv.t(L + nameW - 8, y, f'{streak}일', 10, '700' if streak >= 7 else '400', C['acc'] if streak >= 7 else C['mute'], 'rm')
        else:
            cv.t(nx, y - 9, fit(cv, nm, nameW - (nx - L) - 8, 14, '500'), 14, '500', C['ink'], 'lm')
            cv.t(nx, y + 11, f'연속 {streak}일', 11, '700' if streak >= 7 else '400', C['acc'] if streak >= 7 else C['mute'], 'lm')
        for d in range(1, days + 1):
            cx = L + nameW + (d - 1) * dw + dw / 2
            if d > 14:
                cv.circle(cx, y, rad, outline='#EFE7E7', w=1)
                continue
            r_ = rnd.random()
            st = 2 if r_ < pr else 1 if r_ < pr + 0.08 else 0
            if streak and d > 14 - streak:
                st = 2
            if st == 2:
                cv.circle(cx, y, rad, C['acc'] if d != 14 else C['acc2'])
            elif st == 1:
                cv.circle(cx, y, rad, outline=C['acc'], w=1.2)
                cv.line([(cx - rad / 2, y), (cx + rad / 2, y)], C['acc'], 1.2)
            else:
                cv.circle(cx, y, rad, outline='#D6C9C9', w=1.2)
        cv.line([(L, y + rh / 2), (R, y + rh / 2)], '#F3EDED', 1)
    ny = top + 50 + n * rh - rh / 2 + 14
    cv.pill(L, ny, '+ 습관 추가', 13, '500', C['nav'], h=32, r=10)
    e = cv.t(L + 116, ny + 16, '습관 12개 · 쉬고 있는 습관 2개', 12, '500', C['ink'], 'lm')
    cv.t(e + 10, ny + 16, '숨긴 습관 보기 ›', 12, '700', C['acc'], 'lm')
    cv.t(R, ny + 16, '이름이 길면 줄이고, 누르면 전체 이름', 11, '400', C['faint'], 'rm')
    if not land:
        cv.t(R, py0 + 76, '1 ~ 16일 · 옆으로 밀면 17 ~ 31일 ›', 11, '500', C['acc'], 'rm')


def todo_head(cv, seg_sel=0):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '할 일')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 30
    cv.t(L, py0 + 40, 'TO DO LIST', 13, '700', C['mute'], 'lm', sp=2)
    cv.t(L, py0 + 74, '할 일 목록', 26, '700', C['ink'], 'lm')
    ex = cv.t(L + 140, py0 + 76, '2026. 12. 14', 16, 'serifi', C['mute'], 'lm')
    cv.t(ex + 6, py0 + 76, '(월)', 14, '400', C['mute'], 'lm')
    cv.seg(R - 250, py0 + 56, ['전체', '진행 중', '넘어온 일'], seg_sel, h=32, size=12)
    hy = py0 + 110
    cv.rect(L, hy, R, hy + 34, fill=C['accLL'], r=8)
    cols = [('상태', L + 14), ('할 일', L + 90), ('중요도', R - (300 if land else 250)), ('기한', R - (190 if land else 160)), ('', R - 96)]
    for nm, x in cols:
        cv.t(x, hy + 17, nm, 12, '700', C['acc2'], 'lm')
    return px0, py0, px1, L, R, hy, cols


@cscreen('플래너_할일_빈목록')
def c_todo_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1, L, R, hy, cols = todo_head(cv)
    # 바로 쓰는 첫 줄
    y = hy + 62
    cv.rect(L + 14, y - 9, L + 32, y + 9, outline=C['acc'], w=1.6, r=4)
    cv.t(L + 46, y, '할 일을 펜으로 바로 써요', 15, '400', '#C9B8BD', 'lm')
    cv.line([(L + 44, y + 15), (R - 110, y + 15)], C['accL'], 1.4)
    nl = 4 if not land else 3
    for k in range(1, nl):
        cv.line([(L + 44, y + 15 + k * 52), (R - 110, y + 15 + k * 52)], '#F0E9E9', 1)
        cv.rect(L + 14, y + k * 52 - 9, L + 32, y + k * 52 + 9, outline='#E4DADA', w=1.2, r=4)
    # 가운데 안내
    my = y + nl * 52 + (40 if not land else 6)
    mx = (L + R) / 2
    cv.circle(mx, my + 34, 34, C['accLL'])
    cv.rect(mx - 14, my + 20, mx + 14, my + 48, outline=C['acc'], w=2, r=6)
    cv.line([(mx - 7, my + 34), (mx - 2, my + 40), (mx + 8, my + 28)], C['acc'], 2.4)
    cv.t(mx, my + 92, '아직 할 일이 없어요', 18, '700', C['ink'], 'mm')
    cv.t(mx, my + 120, '위 줄에 바로 쓰거나, 아래에서 가져와요', 13, '400', C['mute'], 'mm')
    # 가져오기 카드 2개
    cy = my + 150
    cw_ = (R - L - 16) / 2
    items = [('반복 할 일 3개', '물 마시기 · 비타민 · 분리수거 (월요일)', '오늘에 넣기'),
             ('어제 못 한 일 0개', '어제 할 일을 모두 끝냈어요', None)]
    for k, (a, b, btn) in enumerate(items):
        x0 = L + k * (cw_ + 16)
        cv.rect(x0, cy, x0 + cw_, cy + 92, fill='#FFFDFB', r=14, outline='#EFE6E4')
        cv.t(x0 + 18, cy + 28, a, 14, '700', C['ink'] if btn else C['faint'], 'lm')
        cv.t(x0 + 18, cy + 54, fit(cv, b, cw_ - 36, 12, '400'), 12, '400', C['mute'], 'lm')
        if btn:
            cv.t(x0 + 18, cy + 76, btn + ' ›', 12, '700', C['acc'], 'lm')
    if H - 40 - (cy + 96) > 200:
        by = box(cv, L, cy + 120, R, H - 40, '이번 주 기한', '0개')
        cv.t(mx, by + 60, '이번 주까지 끝낼 일이 없어요', 13, '500', C['faint'], 'mm')
        cv.t(mx, by + 84, '할 일에 기한을 넣으면 여기에 모여요', 12, '400', C['faint'], 'mm')
    fy = H - 34 - 44 if H - 40 - (cy + 96) <= 200 else None
    if fy:
        cv.rect(L, fy, R, fy + 44, fill='#FFFDFB', r=10, outline='#EFE6E4')
        cv.t(L + 16, fy + 22, '못 끝낸 일은 다음 날 아침 자동으로 넘어가요 · 설정 › 쓰기에서 끄기', 12, '400', C['mute'], 'lm')


@cscreen('플래너_할일_다끝냄')
def c_todo_alldone(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1, L, R, hy, cols = todo_head(cv)
    # 다 끝냄 띠
    by = hy + 48
    cv.rect(L, by, R, by + 76, fill=C['accLL'], r=14, outline='#EBD3DA')
    cv.circle(L + 40, by + 38, 20, C['acc'])
    cv.line([(L + 31, by + 38), (L + 37, by + 44), (L + 49, by + 31)], '#FFFFFF', 3)
    cv.t(L + 72, by + 26, '오늘 할 일 8개를 다 끝냈어요', 16, '700', C['ink'], 'lm')
    cv.rect(L + 72, by + 46, L + 72 + (240 if land else 180), by + 54, fill=C['acc'], r=4)
    cv.t(L + 72 + (240 if land else 180) + 10, by + 50, '8 / 8', 12, '700', C['acc2'], 'lm')
    bw = cv.tw('내일 할 일 쓰기', 13, '700') + 32
    cv.pill(R - 18 - bw, by + 21, '내일 할 일 쓰기', 13, '700', C['acc'], '#FFFFFF', h=34, padx=16)
    # 완료 목록 (흐리게)
    rows = [('블로그 글 마무리', '오늘'), ('치과 예약 전화', '오늘'), ('택배 반품 접수', '12/15'), ('운동 30분', '오늘'),
            ('장보기 목록 정리', '12/16'), ('보고서 표 고치기', '12/15'), ('연말 카드 쓰기', '12/20'), ('책 반납', '12/13')]
    ty = by + 100
    cv.t(L + 4, ty, '끝낸 일', 12, '700', C['mute'], 'lm')
    cv.t(R - 4, ty, '끝낸 일 숨기기', 12, '500', C['mute'], 'rm')
    cv.toggle(R - 4 - cv.tw('끝낸 일 숨기기', 12, '500') - 54, ty - 13, False)
    for i, (tx, due) in enumerate(rows):
        y = ty + 40 + i * 48
        if y > H - 70:
            break
        todo_row(cv, L - 4, y, cols[2][1] - 6, tx, 2)
        for k in range(3):
            cx = cols[2][1] + 8 + k * 18
            cv.circle(cx, y, 6, outline='#E2D6D6', w=1.1)
        cv.t(cols[3][1], y, due, 13, '400', C['faint'], 'lm')
        cv.t(R - 96, y, ['9:40', '10:05', '11:30', '13:10', '15:20', '16:45', '18:00', '20:15'][i], 12, '400', C['faint'], 'lm')
    last = ty + 40 + len(rows) * 48
    if H - 40 - last > 140:
        bx = box(cv, L, last, R, H - 40, '오늘 한 줄 돌아보기')
        cv.t(L + 20, bx + 30, '할 일을 다 끝낸 날, 한 줄 남겨 볼까요?', 14, '500', C['ink'], 'lm')
        cv.rect(L + 18, bx + 54, R - 18, min(bx + 140, H - 56), fill='#FFFFFF', r=12, outline='#EADFDF')
        cv.t(L + 32, bx + 78, '펜으로 바로 써요 · 회고에도 모여요', 13, '400', '#C9B8BD', 'lm')



@cscreen('플래너_주간플래너_긴주')
def c_wplan_long(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '주간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 46, 'WEEK', 14, '700', C['mute'], 'lm', sp=2)
    cv.t(L + 70, py0 + 50, '51', 44, 'serif', C['acc'], 'lm')
    cv.t(L, py0 + 86, 'December 14 — December 20, 2026', 14, 'serifi', C['ink'], 'lm')
    mini_month(cv, R - 7 * 24, py0 + 26, 24, 10)
    cv.rect(R - 7 * 24, py0 + 26 + 21 * 2 + 10, R, py0 + 26 + 21 * 3 + 10, outline=C['acc'], r=10)
    top = py0 + 152
    lw = (R - L) * (0.34 if land else 0.4)
    goals = [('블로그 글 2개', 2), ('치과 다녀오기', 0), ('운동 3번', 1), ('연말 카드 10장 쓰기', 0), ('보고서 초안 끝내기', 0),
             ('책 한 권', 0), ('방 정리', 0), ('사진 백업', 0)]
    by = box(cv, L, top, L + lw, top + 230, '이번 주 목표', '1 / 8')
    for i, (g, st) in enumerate(goals[:4]):
        y = by + 22 + i * 36
        todo_row(cv, L, y, L + lw + 4, fit(cv, g, lw - 80, 22, 'pen'), st)
    cv.badge(L + 18, by + 22 + 4 * 36 - 12, '+4개 더 · 펼치기', C['accL'], C['acc2'], 11)
    hy = top + 246
    habs = ['물 8잔', '운동 30분', '독서 20쪽', '일기', '영어 단어', '비타민', '스트레칭']
    hn = 3
    by = box(cv, L, hy, L + lw, hy + 222, '습관 · 이번 주', f'{len(habs)}개')
    pat = [[2, 2, 2, 0, 0, 0, 0], [2, 0, 1, 0, 0, 0, 0], [2, 2, 0, 0, 0, 0, 0]]
    for i, hb in enumerate(habs[:hn]):
        y = by + 26 + i * 46
        cv.t(L + 16, y, fit(cv, hb, 64, 13, '500'), 13, '500', C['ink'], 'lm')
        step = (lw - 96) / 7
        for k in range(7):
            cx = L + 84 + k * step + step / 2
            st = pat[i][k]
            if st == 2:
                cv.circle(cx, y, 9, C['acc'])
            elif st == 1:
                cv.circle(cx, y, 9, outline=C['acc'], w=1.2)
                cv.line([(cx - 5, y), (cx + 5, y)], C['acc'], 1.2)
            else:
                cv.circle(cx, y, 9, outline='#E2D6D6', w=1.2)
            cv.t(cx, y + 18, '월화수목금토일'[k], 9, '400', C['faint'], 'mm')
    cv.t(L + 16, hy + 204, f'+{len(habs) - hn}개 더 · 습관 트래커에서 전부 보기 ›', 11, '700', C['acc'], 'lm')
    ny = hy + 238
    if H - 40 - ny > 160:
        by = box(cv, L, ny, L + lw, H - 40, '넘어온 할 일', '5')
        items = ['택배 반품 접수', '연말 카드 쓰기', '은행 서류', '세탁소 맡기기', '보고서 표 고치기']
        for k, it in enumerate(items):
            y = by + 24 + k * 40
            if y > H - 60:
                break
            todo_row(cv, L, y, L + lw + 4, it, 0)
    rx0 = L + lw + 18
    dh = (H - 40 - top) / (4 if land else 7)
    if land:
        cw = (R - rx0) / 2
        cells = [(rx0 + (i % 2) * cw, top + (i // 2) * dh) for i in range(8)]
    else:
        cw = R - rx0
        cells = [(rx0, top + i * dh) for i in range(7)]
    names = ['14 월요일', '15 화요일', '16 수요일', '17 목요일', '18 금요일', '19 토요일', '20 일요일', '메모']
    notes = [['블로그 마감 9시', '치과 전화 - 오후', '은행', '장보기 (우유, 계란, 사과)', '헬스 PT 7시', '엄마 생신 선물 고르기'],
             ['치과 3시', '보고서 회의 10시', '점심 민지', '세탁소', '책 반납', '택배'],
             ['팀 회식 7시 (강남역)', '회의록 정리'],
             ['보고서 회의', '연말정산 서류', '카드값 확인', '세탁물 찾기', '꽃 주문', '친구 선물 포장', '이메일 답장 5개'],
             ['친구 생일', '케이크 픽업 6시', '꽃 사기', '저녁 예약 확인'],
             ['대청소', '빨래', '옷장 정리', '분리수거'],
             ['늦잠', '영화 보기'],
             ['다음 주 송년회 2번 · 선물 예산 정하기', '연말 카드 10명 명단: 엄마, 아빠, 민지, 수아, 지훈, 팀장님 ...', '사진 백업 꼭!']]
    for i, (cx0, cy0) in enumerate(cells[:8 if land else 7]):
        cv.rect(cx0 + 4, cy0, cx0 + cw - 4, cy0 + dh - 8, outline=C['acc'] if i == 0 else '#EADFDF', r=10, w=1.4 if i == 0 else 1)
        cv.t(cx0 + 16, cy0 + 16, names[i], 13, '700', C['sun'] if i == 6 else C['sat'] if i == 5 else C['acc2'], 'lm')
        cap = int((dh - 50) // 24)
        lines = notes[i]
        over = len(lines) > cap
        shown = lines[:cap - 1] if over else lines
        for k, t_ in enumerate(shown):
            yy = cy0 + 32 + k * 24
            cv.hand(cx0 + 16, yy, fit(cv, t_, cw - 40, 19, 'pen'), 19, C['ink'])
            cv.line([(cx0 + 14, yy + 24), (cx0 + cw - 14, yy + 24)], '#F0E9E9', 1)
        if over:
            cv.badge(cx0 + 14, cy0 + 36 + (cap - 1) * 24, f'+{len(lines) - cap + 1}줄 더', C['accL'], C['acc2'], 10)



# ---------------- 5회차: 설정 (구글 계정·반복 할 일) ----------------
def set_band(cv, text, tone='warn', btn=None):
    # 설정 맨 위 상태 줄을 이 화면 상태에 맞게 다시 그림
    W, H = cv.W, cv.H
    land = W > 1000
    dw, dh = (860, 680) if land else (760, 860)
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    x1 = x0 + dw
    fill, ol, dot, fg = {'warn': ('#FFF6E5', '#F1DDB0', '#D99A2B', '#7A5410'),
                         'err': (ERRL, '#F2C4BE', ERR, '#8E2B20'),
                         'ok': ('#EEF6F0', '#CFE5D6', '#3D8B5A', '#2F6B45')}[tone]
    cv.rect(x0 + 24, y0 + 64, x1 - 24, y0 + 104, fill=fill, r=12, outline=ol)
    cv.circle(x0 + 44, y0 + 84, 5, dot)
    cv.t(x0 + 58, y0 + 84, text, 13, '500', fg, 'lm')
    if btn:
        cv.pill(x1 - 34 - cv.tw(btn, 12, '700') - 28, y0 + 70, btn, 12, '700', C['ink'], '#FFFFFF', h=28)


@cscreen('설정_구글계정_연결오류')
def c_google_fail(cv):
    x0, y0, x1, y1 = settings_shell(cv, '구글 계정')
    land = cv.W > 1000
    cv.t(x0, y0 + 8, '연결', 12, '700', C['acc'], 'lm')
    cy = y0 + 22
    ch = 214
    cv.card(x0, cy, x1, cy + ch, r=14, shadow=False, outline='#F2C4BE', fill='#FFFFFF')
    cv.rect(x0 + 8, cy + 16, x0 + 12, cy + ch - 16, fill=ERR, r=2)
    cv.circle(x0 + 40, cy + 34, 13, ERRL)
    cv.t(x0 + 40, cy + 34, '!', 15, '700', ERR, 'mm')
    cv.t(x0 + 62, cy + 26, '구글에 연결하지 못했어요', 15, '700', C['ink'], 'lm')
    cv.t(x0 + 62, cy + 46, '로그인 창이 열리지 않았어요 · 오후 11:41', 12, '400', ERR, 'lm')
    cv.t(x0 + 28, cy + 80, '이렇게 해 보세요', 12, '700', C['mute'], 'lm')
    steps = ['Safari 설정에서 팝업 차단을 잠깐 끄기', '홈 화면 앱 대신 Safari에서 열어 연결하기', '연결한 뒤에는 홈 화면 앱에서도 그대로 써요']
    for k, st in enumerate(steps):
        yy = cy + 106 + k * 26
        num(cv, x0 + 38, yy, k + 1)
        cv.t(x0 + 56, yy, fit(cv, st, x1 - x0 - 80, 13, '400'), 13, '400', C['ink'], 'lm')
    bw = cv.tw('다시 연결하기', 13, '700') + 32
    cv.pill(x1 - 16 - bw, cy + ch - 46, '다시 연결하기', 13, '700', C['ink'], '#FFFFFF', h=34, padx=16)
    cv.t(x1 - 16 - bw - 14, cy + ch - 29, '나중에', 13, '500', C['mute'], 'rm')
    rows = group(cv, x0, cy + ch + 16, x1, '가져오기', 3)
    for r_, (lab, sub) in zip(rows, [('일정을 달력에 보이기', '연결한 뒤에 켤 수 있어요'), ('새 일정 자동 등록', '연결한 뒤에 켤 수 있어요'), ('보일 캘린더', None)]):
        cv.t(x0 + 16, r_ - (8 if sub else 0), lab, 14, '500', C['faint'], 'lm')
        if sub:
            cv.t(x0 + 16, r_ + 12, sub, 11, '400', C['faint'], 'lm')
            cv.rect(x1 - 60, r_ - 13, x1 - 16, r_ + 13, fill='#EDE6E6', r=13)
            cv.circle(x1 - 47, r_, 10, '#FFFFFF')
        else:
            cv.t(x1 - 16, r_, '연결 후 고르기', 13, '500', C['faint'], 'rm')
    cv.t(x0, rows[2] + 50, '연결하지 못해도 이 기기 기록은 그대로예요.', 12, '400', C['mute'], 'lm')
    iy = rows[2] + 76
    if y1 - iy > 150:
        cv.t(x0, iy + 8, '연결하면 되는 것', 12, '700', C['acc'], 'lm')
        cv.card(x0, iy + 22, x1, iy + 22 + 3 * 44, r=14, shadow=False, outline='#EFE6E4')
        for k, t_ in enumerate(['구글 캘린더 일정이 달력·주에 흐린 글씨로 보여요', '펜으로 쓴 일정을 구글에도 넣을 수 있어요 (처음엔 꺼짐)', '백업 파일을 구글 드라이브에 둘 수 있어요']):
            yy = iy + 22 + 22 + k * 44
            if k:
                cv.line([(x0 + 16, yy - 22), (x1 - 16, yy - 22)], '#F1EAEA', 1)
            cv.circle(x0 + 26, yy, 4, C['accL'])
            cv.t(x0 + 40, yy, t_, 13, '400', C['ink'], 'lm')


@cscreen('설정_구글계정_불러오는중')
def c_google_loading(cv):
    x0, y0, x1, y1 = settings_shell(cv, '구글 계정')
    set_band(cv, '구글 연결됨 · 캘린더 목록 가져오는 중', 'ok')
    rows = group(cv, x0, y0, x1, '연결', 1)
    cv.circle(x0 + 34, rows[0], 14, '#DCE9F7')
    cv.t(x0 + 34, rows[0], 'O', 12, '700', '#3E63C9', 'mm')
    cv.t(x0 + 58, rows[0] - 8, '연결됨 · 구글 계정', 14, '500', C['ink'], 'lm')
    cv.t(x0 + 58, rows[0] + 11, '방금 연결했어요', 11, '400', '#3D8B5A', 'lm')
    cv.t(x1 - 16, rows[0], '연결 끊기', 13, '500', C['mute'], 'rm')
    rows = group(cv, x0, rows[0] + 44, x1, '가져오기', 2)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '일정을 달력에 보이기', True, '목록을 다 가져오면 달력에 보여요')
    field(cv, x0 + 16, rows[1] - 8, x1 - 16, '새 일정 자동 등록', False, '처음엔 꺼 둬요')
    ly = rows[1] + 44
    cv.t(x0, ly + 8, '보일 캘린더', 12, '700', C['acc'], 'lm')
    spinner(cv, x0 + 92, ly + 8, 6)
    cv.t(x0 + 104, ly + 8, '가져오는 중', 12, '500', C['acc2'], 'lm')
    n = 4 if cv.W > 1000 else 6
    cv.card(x0, ly + 22, x1, ly + 22 + n * 50, r=14, shadow=False, outline='#EFE6E4')
    for k in range(n):
        yy = ly + 22 + 25 + k * 50
        if k:
            cv.line([(x0 + 16, yy - 25), (x1 - 16, yy - 25)], '#F1EAEA', 1)
        cv.circle(x0 + 30, yy, 7, SK)
        bar(cv, x0 + 48, yy - 6, x0 + 48 + [150, 110, 180, 90, 130, 160][k], 12)
        cv.rect(x1 - 36, yy - 9, x1 - 18, yy + 9, fill=SK2, r=4)
    cv.t(x0, ly + 22 + n * 50 + 22, '캘린더가 많으면 조금 걸려요. 창을 닫아도 계속 가져와요.', 12, '400', C['mute'], 'lm')


@cscreen('설정_구글계정_다시로그인')
def c_google_expired(cv):
    x0, y0, x1, y1 = settings_shell(cv, '구글 계정')
    set_band(cv, '구글 연결이 끊겼어요 · 12월 12일부터 일정이 안 들어와요', 'err', '다시 로그인')
    cv.t(x0, y0 + 8, '연결', 12, '700', C['acc'], 'lm')
    cy = y0 + 22
    cv.card(x0, cy, x1, cy + 120, r=14, shadow=False, outline='#F2C4BE')
    cv.circle(x0 + 34, cy + 34, 14, '#DCE9F7')
    cv.t(x0 + 34, cy + 34, 'O', 12, '700', '#3E63C9', 'mm')
    cv.t(x0 + 58, cy + 26, '로그인이 만료됐어요', 14, '700', C['ink'], 'lm')
    cv.t(x0 + 58, cy + 45, '구글이 한동안 쓰지 않은 연결을 끊었어요 · 12월 12일', 11, '400', ERR, 'lm')
    cv.t(x0 + 58, cy + 78, '다시 로그인하면 끊긴 동안의 일정도 한 번에 가져와요.', 12, '400', C['mute'], 'lm')
    bw = cv.tw('다시 로그인', 13, '700') + 32
    cv.pill(x1 - 16 - bw, cy + 16, '다시 로그인', 13, '700', C['ink'], '#FFFFFF', h=34, padx=16)
    rows = group(cv, x0, cy + 136, x1, '가져오기', 3)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '일정을 달력에 보이기', True, '12월 11일까지 가져온 일정만 보여요')
    field(cv, x0 + 16, rows[1] - 8, x1 - 16, '새 일정 자동 등록', True, f'그동안 쓴 일정 {3 if cv.W > 1000 else 5}개는 기다리는 중')
    field(cv, x0 + 16, rows[2], x1 - 16, '보일 캘린더', '3개')
    ry = rows[2] + 44
    cv.t(x0, ry + 8, f'구글로 못 보낸 일정 · {3 if cv.W > 1000 else 5}개', 12, '700', C['acc'], 'lm')
    items = [('12/15 치과 3시', '펜으로 씀'), ('12/18 친구 생일', '펜으로 씀'), ('12/23 송년회 2', '펜으로 씀')]
    if cv.W < 1000:
        items += [('12/24 이브 저녁', '펜으로 씀'), ('12/31 한 해 정리', '펜으로 씀')]
    n = len(items)
    cv.card(x0, ry + 22, x1, ry + 22 + n * 44, r=14, shadow=False, outline='#EFE6E4')
    for k, (a, b) in enumerate(items):
        yy = ry + 22 + 22 + k * 44
        if yy + 22 > y1:
            break
        if k:
            cv.line([(x0 + 16, yy - 22), (x1 - 16, yy - 22)], '#F1EAEA', 1)
        cv.circle(x0 + 28, yy, 5, '#D99A2B')
        cv.t(x0 + 42, yy, a, 13, '500', C['ink'], 'lm')
        cv.t(x1 - 16, yy, '로그인하면 보내요', 12, '400', C['mute'], 'rm')


REPEATS = [('물 8잔', '매일', 0), ('비타민', '매일', 0), ('감사 한 줄', '매일', 0), ('운동 30분', '월·수·금', 1), ('블로그 글', '화·토', 1),
           ('분리수거', '월', 1), ('화분 물 주기 (거실 몬스테라, 창가 다육이 셋)', '수·일', 1), ('장보기', '토', 1),
           ('월세', '매달 1일', 2), ('관리비', '매달 25일', 2), ('카드값 확인', '매달 10일', 2), ('부모님께 전화', '매달 첫 일요일', 2),
           ('사진 백업', '매달 마지막 날', 2), ('치과 정기 검진', '6개월마다', 2)]


@cscreen('설정_반복할일_긴목록')
def c_repeat_long(cv):
    x0, y0, x1, y1 = settings_shell(cv, '반복 할 일')
    land = cv.W > 1000
    cv.seg(x0, y0, ['전체 14', '매일 3', '요일 5', '매달 6'], 0, h=32, size=12)
    cv.pill(x1 - cv.tw('+ 추가', 13, '700') - 28, y0, '+ 추가', 13, '700', C['ink'], '#FFFFFF', h=32)
    ly = y0 + 48
    rh = 40 if land else 44
    bottom = y1 - 30
    cv.card(x0, ly, x1, bottom, r=14, shadow=False, outline='#EFE6E4')
    yy = ly + 8
    heads = ['매일', '요일마다', '매달 · 그보다 길게']
    last = -1
    shown = 0
    for k, (nm, when, g) in enumerate(REPEATS):
        if g != last:
            if yy + 26 + rh > bottom - 44:
                break
            cv.t(x0 + 16, yy + 13, heads[g], 11, '700', C['acc'], 'lm')
            yy += 26
            last = g
        if yy + rh > bottom - 44:
            break
        cy = yy + rh / 2
        cv.line([(x0 + 16, yy), (x1 - 16, yy)], '#F1EAEA', 1)
        for dx in (0, 6):
            for dy in (-5, 0, 5):
                cv.circle(x0 + 22 + dx, cy + dy, 1.4, '#C9BDBD')
        cv.t(x0 + 40, cy, fit(cv, nm, x1 - x0 - 230, 14, '500'), 14, '500', C['ink'], 'lm')
        pw = cv.tw(when, 12, '500') + 24
        cv.pill(x1 - 40 - pw, cy - 13, when, 12, '500', C['accLL'], C['acc2'], h=26, padx=12)
        cv.t(x1 - 22, cy, '⋯', 14, '700', C['faint'], 'mm')
        yy += rh
        shown += 1
    rest = len(REPEATS) - shown
    if rest > 0:
        cv.rect(x0 + 1, bottom - 40, x1 - 1, bottom - 1, fill='#FBF6F5', r=13)
        cv.t((x0 + x1) / 2, bottom - 20, f'아래로 밀면 {rest}개 더', 12, '700', C['acc2'], 'mm')
    cv.t(x0, y1 - 12, '왼쪽 점을 끌어 순서를 바꿔요 · 이름이 길면 줄여서 보여요', 11, '400', C['mute'], 'lm')


@cscreen('설정_반복할일_빈목록')
def c_repeat_empty(cv):
    x0, y0, x1, y1 = settings_shell(cv, '반복 할 일')
    rows = group(cv, x0, y0, x1, '만들 때', 2)
    field(cv, x0 + 16, rows[0], x1 - 16, '오늘 할 일에 넣는 때', [['아침', '전날 밤'], 0])
    field(cv, x0 + 16, rows[1], x1 - 16, '넘긴 일 알림', [['띠로', '안 보기'], 0])
    cv.t(x0, rows[1] + 50, '반복 할 일 · 0개', 12, '700', C['acc'], 'lm')
    ly = rows[1] + 64
    ch = min(y1 - 10 - ly, 330) if cv.W > 1000 else y1 - 20 - ly
    cv.rect(x0, ly, x1, ly + ch, fill='#FFFFFF', r=14)
    for a in [(x0, ly, x1, ly), (x1, ly, x1, ly + ch), (x1, ly + ch, x0, ly + ch), (x0, ly + ch, x0, ly)]:
        cv.dash(*a, '#E3D2D7', 1.2, 5, 4)
    mx = (x0 + x1) / 2
    cv.t(mx, ly + 34, '매번 쓰는 할 일을 한 번만 적어 두세요', 15, '700', C['ink'], 'mm')
    cv.t(mx, ly + 58, '정한 날 아침, 오늘 할 일에 알아서 들어가요', 12, '400', C['mute'], 'mm')
    sug = [('물 8잔', '매일'), ('분리수거', '월'), ('월세', '매달 1일'), ('장보기', '토'), ('운동 30분', '월·수·금'), ('부모님께 전화', '매달 첫 일요일'), ('화분 물 주기', '수·일')]
    for k, (a, b) in enumerate(sug):
        yy = ly + 92 + k * 46
        if yy + 20 > ly + ch - 50:
            break
        cv.rect(x0 + 24, yy, x1 - 24, yy + 38, fill='#FFFDFB', r=10, outline='#EFE6E4')
        cv.t(x0 + 40, yy + 19, a, 14, '500', C['ink'], 'lm')
        pw = cv.tw(b, 12, '500') + 24
        cv.pill(x1 - 80 - pw, yy + 6, b, 12, '500', C['accLL'], C['acc2'], h=26, padx=12)
        cv.t(x1 - 40, yy + 19, '+ 넣기', 12, '700', C['acc'], 'mm')
    cv.pill(x0 + 24, ly + ch - 48, '+ 직접 만들기', 13, '700', C['ink'], '#FFFFFF', h=34, padx=16)



# ---------------- 6회차: 데일리 긴 할 일·메모 검색·설정 디자인·도움말 ----------------
import pd as PD


@cscreen('플래너_데일리_할일넘침')
def c_daily_overflow(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    old = PD.TODOS
    long_ = [('블로그 글 마무리', 2, None), ('치과 예약 전화', 2, None), ('운동 30분', 1, None), ('택배 반품 접수', 0, '어제에서'),
             ('장보기 목록 정리', 0, None), ('보고서 표 고치기', 3, None), ('연말 카드 10장', 0, '지난주에서'), ('세탁소 코트 찾기', 0, None),
             ('은행 서류 출력', 0, None), ('엄마 선물 주문', 0, None), ('책 반납 (도서관)', 0, '어제에서'), ('사진 백업', 0, None)]
    PD.TODOS = long_
    try:
        s_daily(cv)
    finally:
        PD.TODOS = old
    # 할 일 상자 머리에 개수
    px0, py0, px1 = (70, 126, W - 70) if land else (16, 126, W - 16)
    pw = px1 - px0
    pad = 40 * min(1, pw / 1000 + 0.05)
    L, R = px0 + pad, px1 - pad
    colL1 = L + (R - L) * 0.47
    yy2 = py0 + 46 + 132 + 18 + 62 + 166
    cv.rect(L + 1, yy2 + 1, colL1 - 1, yy2 + 34, fill=C['accLL'], r=13)
    cv.rect(L + 1, yy2 + 20, colL1 - 1, yy2 + 35, fill=C['accLL'])
    cv.t(L + 16, yy2 + 18, '할 일', 14, '700', C['acc2'], 'lm')
    cv.badge(L + 58, yy2 + 8, '12개 · 2개 끝냄', C['accL'], C['acc2'], 10)
    cv.t(colL1 - 16, yy2 + 18, '끝낸 일 접기', 11, '700', C['acc'], 'rm')
    # 화면 아래 남은 개수 띠 (세로는 한 번에 다 보여서 띠 없음)
    if not land:
        return
    by = H - 58
    bw = min(colL1 - L - 20, 360)
    bx0 = L + 10
    cv.card(bx0, by, bx0 + bw, by + 40, r=20, fill=C['ink'])
    rest = 12 - int((by - (yy2 + 36 + 24)) // 36) - 1
    rest = max(rest, 1)
    cv.t(bx0 + 18, by + 20, f'아래로 {rest}개 더 · 내일 할 일까지', 12, '500', '#FFFFFF', 'lm')
    cv.t(bx0 + bw - 32, by + 20, '내리기', 12, '700', '#FFD6E1', 'rm')
    cv.chev(bx0 + bw - 20, by + 20, 'd', 5, '#FFD6E1', 1.8)


def search_shell(cv, word, hand=True):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    dim(cv, 0.28)
    dw = 760
    x0 = (W - dw) / 2
    y0 = 70
    y1 = H - 40 if land else 900
    cv.card(x0, y0, x0 + dw, y1, r=24, fill=C['dlg'])
    cv.rect(x0 + 20, y0 + 20, x0 + dw - 20, y0 + 96, fill='#FFFFFF', r=16, outline=C['acc'], w=1.5)
    cv.iconbtn(x0 + 46, y0 + 58, 'search', r=0, fill=None, fg=C['acc'])
    if hand:
        cv.hand(x0 + 70, y0 + 34, word, 40, C['ink'])
    cv.seg(x0 + dw - 230, y0 + 43, ['손글씨', '글자'], 0, h=30, size=12)
    return x0, y0, x0 + dw, y1


@cscreen('팝업_메모검색_결과없음')
def c_search_none(cv):
    x0, y0, x1, y1 = search_shell(cv, '세탁')
    cv.t(x0 + 160, y0 + 58, '→ "세탁"으로 읽었어요', 12, '500', C['mute'], 'lm')
    cv.t(x0 + 24, y0 + 124, '찾지 못했어요', 14, '700', C['ink'], 'lm')
    cv.seg(x1 - 260, y0 + 109, ['전체', '데일리', '일정', '할 일'], 0, h=30, size=12)
    mx = (x0 + x1) / 2
    cy = y0 + 210
    cv.circle(mx, cy, 36, C['accLL'])
    cv.circle(mx - 4, cy - 4, 13, outline=C['acc'], w=2.4)
    cv.line([(mx + 6, cy + 6), (mx + 16, cy + 16)], C['acc'], 2.6)
    cv.t(mx, cy + 62, '"세탁"이 들어간 기록이 없어요', 17, '700', C['ink'], 'mm')
    cv.t(mx, cy + 88, '최근 1년 · 데일리 186쪽, 일정 340개, 할 일 512개를 봤어요', 12, '400', C['mute'], 'mm')
    ty = cy + 124
    cv.t(x0 + 24, ty, '이렇게 찾아볼까요?', 13, '700', C['acc2'], 'lm')
    opts = [('비슷한 글씨 "세탁소"', '2곳', '손글씨를 다르게 읽은 것'), ('"세탁"을 글자로 찾기', '', '키보드로 다시 쓰기'),
            ('기간을 전체로 넓히기', '', '2024년 3월부터'), ('글씨를 다시 쓰기', '', '크게 쓰면 더 잘 읽어요')]
    for k, (a, b, c_) in enumerate(opts):
        yy = ty + 20 + k * 62
        if yy + 52 > y1 - 16:
            break
        cv.card(x0 + 20, yy, x1 - 20, yy + 52, r=14, shadow=False, outline='#EFE6E4')
        e = cv.t(x0 + 40, yy + 26, a, 14, '500', C['ink'], 'lm')
        if b:
            cv.badge(e + 8, yy + 16, b, C['accL'], C['acc2'], 10)
        cv.t(x1 - 60, yy + 26, c_, 12, '400', C['mute'], 'rm')
        cv.chev(x1 - 40, yy + 26, 'r', 5, C['faint'], 1.6)
    ry = ty + 20 + len(opts) * 62 + 14
    if ry + 40 < y1 - 16:
        cv.t(x0 + 24, ry, '최근 찾은 말', 13, '700', C['acc2'], 'lm')
        xx = x0 + 24
        for w_ in ['세탁소', '송년회', '치과', '택배 반품', '엄마 선물']:
            xx = cv.pill(xx, ry + 16, w_, 13, '500', '#FFFFFF', C['ink'], h=32, padx=14, outline='#E6DADA') + 8
    if ry + 120 < y1 - 16:
        cv.card(x0 + 20, ry + 70, x1 - 20, ry + 170, r=14, shadow=False, fill=C['accLL'])
        cv.t(x0 + 40, ry + 96, '손글씨 찾기 도움말', 13, '700', C['acc2'], 'lm')
        cv.t(x0 + 40, ry + 122, '· 흘려 쓴 글씨는 비슷한 글씨로 함께 찾아요', 12, '400', C['ink'], 'lm')
        cv.t(x0 + 40, ry + 146, '· 사진·스티커 안의 글자는 아직 찾지 못해요', 12, '400', C['ink'], 'lm')


@cscreen('팝업_메모검색_찾는중')
def c_search_loading(cv):
    x0, y0, x1, y1 = search_shell(cv, '송년회')
    cv.t(x0 + 200, y0 + 58, '→ "송년회"로 읽었어요', 12, '500', C['mute'], 'lm')
    spinner(cv, x0 + 34, y0 + 124, 7)
    cv.t(x0 + 50, y0 + 124, '찾는 중 · 3곳 찾음', 14, '700', C['ink'], 'lm')
    cv.t(x1 - 24, y0 + 124, '손글씨 186쪽 중 112쪽 읽음', 12, '500', C['mute'], 'rm')
    cv.rect(x0 + 24, y0 + 142, x1 - 24, y0 + 148, fill='#EFE3E6', r=3)
    cv.rect(x0 + 24, y0 + 142, x0 + 24 + (x1 - x0 - 48) * 112 / 186, y0 + 148, fill=C['acc'], r=3)
    res = [('12월 23일 · 월간 계획', '송년회 2', '9일 뒤'), ('12월 11일 · 월간 계획', '송년회 1', '3일 전'),
           ('12월 3일 데일리 · 메모', '송년회 장소 알아보기', '11일 전')]
    yy = y0 + 166
    for k, (where, txt, when) in enumerate(res):
        cv.card(x0 + 20, yy, x1 - 20, yy + 96, r=14, shadow=False, outline='#EFE6E4')
        cv.rect(x0 + 34, yy + 12, x0 + 154, yy + 84, fill='#FFFDFB', r=8, outline='#EFE6E4')
        for j in range(3):
            cv.line([(x0 + 42, yy + 30 + j * 18), (x0 + 146, yy + 30 + j * 18)], '#EEE6E6', 2)
        cv.rect(x0 + 44, yy + 34 + 18 * (k % 3) - 10, x0 + 116, yy + 34 + 18 * (k % 3) + 6, fill=C['hl'], r=3)
        cv.t(x0 + 172, yy + 24, where, 12, '500', C['mute'], 'lm')
        cv.hand(x0 + 172, yy + 38, txt, 28, C['ink'])
        cv.rect(x0 + 170, yy + 76, x0 + 170 + cv.tw('송년회', 28, 'pen'), yy + 80, fill=C['hl'])
        cv.t(x1 - 40, yy + 24, when, 12, '500', C['acc'], 'rm')
        cv.t(x1 - 40, yy + 72, '열기 ›', 12, '700', C['acc'], 'rm')
        yy += 108
    while yy + 96 < y1 - 60:
        cv.card(x0 + 20, yy, x1 - 20, yy + 96, r=14, shadow=False, outline='#F1EAEA', fill='#FFFFFF')
        cv.rect(x0 + 34, yy + 12, x0 + 154, yy + 84, fill=SK2, r=8)
        bar(cv, x0 + 172, yy + 18, x0 + 300, 12)
        bar(cv, x0 + 172, yy + 46, x0 + 380, 20)
        yy += 108
    cv.t((x0 + x1) / 2, y1 - 32, '찾은 것부터 바로 열 수 있어요 · 다 읽으면 날짜순으로 정리돼요', 12, '400', C['mute'], 'mm')


FONTS = [('기본 (본고딕)', 'done', 1.0, '가나다 펜슬 다이어리 2026', '400'),
         ('고운돋움', 'load', 0.62, '가나다 펜슬 다이어리 2026', '400'),
         ('나눔명조', 'wait', 0, '가나다 펜슬 다이어리 2026', '400'),
         ('고운바탕', 'wait', 0, '가나다 펜슬 다이어리 2026', '400'),
         ('나눔펜 손글씨', 'fail', 0.3, '가나다 펜슬 다이어리 2026', 'pen')]


@cscreen('설정_디자인_글꼴받는중')
def c_design_fonts(cv):
    x0, y0, x1, y1 = settings_shell(cv, '디자인')
    land = cv.W > 1000
    cv.t(x0, y0 + 8, '글꼴', 12, '700', C['acc'], 'lm')
    spinner(cv, x0 + 44, y0 + 8, 6)
    cv.t(x0 + 56, y0 + 8, '1개 받는 중 · 2개 기다림', 12, '500', C['acc2'], 'lm')
    rh = 58
    cv.card(x0, y0 + 22, x1, y0 + 22 + len(FONTS) * rh, r=14, shadow=False, outline='#EFE6E4')
    for k, (nm, st, pr, sample, fw) in enumerate(FONTS):
        yy = y0 + 22 + k * rh + rh / 2
        if k:
            cv.line([(x0 + 16, yy - rh / 2), (x1 - 16, yy - rh / 2)], '#F1EAEA', 1)
        sel = k == 1
        cv.circle(x0 + 28, yy, 9, outline=C['acc'] if sel else '#CFC3C3', w=1.6)
        if sel:
            cv.circle(x0 + 28, yy, 5, C['acc'])
        cv.t(x0 + 46, yy - 10, nm, 14, '500', C['ink'], 'lm')
        if st == 'done' or st == 'fail':
            cv.t(x0 + 46, yy + 11, sample, 13 if fw != 'pen' else 17, fw if fw != 'pen' else 'pen', C['mute'] if st == 'done' else C['faint'], 'lm')
        else:
            cv.t(x0 + 46, yy + 11, sample, 12, '400', '#CDBFC1', 'lm')
        rx = x1 - 16
        if st == 'done':
            cv.t(rx, yy, '받음', 12, '500', '#3D8B5A', 'rm')
        elif st == 'load':
            cv.t(rx, yy - 9, '받는 중 62%', 12, '700', C['acc2'], 'rm')
            cv.rect(rx - 120, yy + 6, rx, yy + 12, fill='#EFE3E6', r=3)
            cv.rect(rx - 120, yy + 6, rx - 120 + 120 * pr, yy + 12, fill=C['acc'], r=3)
        elif st == 'wait':
            cv.t(rx, yy, '차례 기다림', 12, '400', C['faint'], 'rm')
        else:
            bw = cv.tw('다시 받기', 12, '700') + 24
            cv.pill(rx - bw, yy - 14, '다시 받기', 12, '700', '#FFFFFF', ERR, h=28, padx=12, outline='#F2C4BE')
            cv.t(rx - bw - 10, yy, '받지 못했어요', 12, '500', ERR, 'rm')
    py = y0 + 22 + len(FONTS) * rh + 22
    cv.t(x0, py, '미리 보기 · 다 받기 전에는 기본 글꼴로 보여요', 12, '700', C['acc'], 'lm')
    ph = 150 if land else 220
    cv.card(x0, py + 14, x1, py + 14 + ph, r=14, shadow=False, outline='#EFE6E4')
    cv.t(x0 + 20, py + 44, '12월 14일 월요일', 18, '700', C['ink'], 'lm')
    cv.t(x0 + 20, py + 72, '오늘의 우선순위 · 할 일 · 하루 흐름', 13, '400', C['mute'], 'lm')
    cv.rect(x0 + 20, py + 92, x0 + 220, py + 98, fill='#EFE3E6', r=3)
    cv.rect(x0 + 20, py + 92, x0 + 20 + 200 * 0.62, py + 98, fill=C['acc'], r=3)
    cv.t(x0 + 230, py + 95, '고운돋움으로 바뀌는 중', 11, '500', C['acc2'], 'lm')
    cv.t(x0 + 20, py + 126, '손으로 쓴 글씨는 글꼴과 상관없이 그대로예요.', 12, '400', C['mute'], 'lm')
    if not land:
        cv.t(x0 + 20, py + 160, '받은 글꼴은 이 기기에 남아서, 인터넷이 없어도 써요.', 12, '400', C['mute'], 'lm')
        cv.t(x0 + 20, py + 186, '나눔펜 손글씨는 큰 파일이라 와이파이에서 받는 게 좋아요.', 12, '400', C['mute'], 'lm')


@cscreen('설정_도움말진단_진단기록')
def c_help_log(cv):
    x0, y0, x1, y1 = settings_shell(cv, '도움말·진단')
    land = cv.W > 1000
    rows = group(cv, x0, y0, x1, '입력 진단', 2)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '입력 진단 켜기', True, '펜·손가락 입력을 기록해 문제를 찾아요 · 24분째')
    cv.t(x0 + 16, rows[1], '기록', 14, '500', C['ink'], 'lm')
    cv.t(x1 - 16, rows[1], '186줄 · 끊김 3번 · 손바닥 무시 41번', 12, '500', C['mute'], 'rm')
    ly = rows[1] + 44
    cv.t(x0, ly + 8, '최근 기록', 12, '700', C['acc'], 'lm')
    cv.seg(x1 - 210, ly - 8, ['전체', '문제만 3'], 1, h=28, size=11)
    logs = [('23:41:08', '펜 끊김', '획 중간 92ms 입력 없음 · 데일리', 'err'),
            ('23:38:52', '펜 끊김', '획 중간 110ms 입력 없음 · 주간 플래너', 'err'),
            ('23:30:15', '늦은 반응', '첫 점이 64ms 늦게 그려짐 · 월간 계획', 'warn'),
            ('23:29:47', '손바닥 무시', '큰 접촉 1개 무시함 · 데일리', 'ok'),
            ('23:29:46', '손바닥 무시', '큰 접촉 2개 무시함 · 데일리', 'ok'),
            ('23:27:03', '펜 입력', '압력 0.12 ~ 0.86 · 정상', 'ok'),
            ('23:25:40', '펜 입력', '압력 0.10 ~ 0.91 · 정상', 'ok'),
            ('23:22:11', '손가락 입력', '두 손가락 확대 · 정상', 'ok'),
            ('23:20:58', '펜 입력', '압력 0.14 ~ 0.88 · 정상', 'ok'),
            ('23:19:30', '손바닥 무시', '큰 접촉 1개 무시함 · 주간 플래너', 'ok'),
            ('23:18:02', '펜 입력', '기울기 32° ~ 61° · 정상', 'ok'),
            ('23:17:45', '시작', '입력 진단 켬 · 1.34.0 · iPad', 'ok')]
    lh = 40
    bottom = y1 - 60
    n = int((bottom - ly - 26) // lh)
    cv.card(x0, ly + 22, x1, ly + 22 + n * lh, r=14, shadow=False, outline='#EFE6E4')
    for k, (tm, kind, det, st) in enumerate(logs[:n]):
        yy = ly + 22 + k * lh + lh / 2
        if k:
            cv.line([(x0 + 16, yy - lh / 2), (x1 - 16, yy - lh / 2)], '#F1EAEA', 1)
        col = {'err': ERR, 'warn': '#D99A2B', 'ok': '#9DBFA8'}[st]
        cv.circle(x0 + 24, yy, 4, col)
        cv.t(x0 + 36, yy, tm, 12, '500', C['mute'], 'lm')
        cv.t(x0 + 110, yy, kind, 13, '700' if st != 'ok' else '500', C['ink'], 'lm')
        cv.t(x0 + 200, yy, fit(cv, det, x1 - x0 - 220, 12, '400'), 12, '400', C['mute'], 'lm')
    by = y1 - 42
    cv.pill(x0, by, '진단 정보 복사', 13, '700', C['ink'], '#FFFFFF', h=34, padx=16)
    e = x0 + cv.tw('진단 정보 복사', 13, '700') + 44
    cv.t(e, by + 17, '기록 지우기', 13, '500', C['mute'], 'lm')
    cv.t(x1, by + 17, '끄면 기록도 지워져요', 11, '400', C['faint'], 'rm')



# ---------------- 7회차: 오류 안내 3단계 (A의 백업 실패 띠와 같은 색·자리) ----------------
AF, AO, AD, AT = '#FCEDEC', '#E7B5B0', '#C0392B', '#A8323A'


def err_slot(cv):
    """B 상태_백업실패띠_v2와 같은 자리: 가로 폭 660 가운데, 아래에서 112(세로 150), 높이 74."""
    W, H = cv.W, cv.H
    land = W > 1000
    bw = 660 if land else W - 48
    bx0 = (W - bw) / 2
    by0 = H - (112 if land else 150)
    return bx0, by0, bx0 + bw, by0 + 74


def err_band1(cv, title, sub, n=2):
    x0, y0, x1, y1 = err_slot(cv)
    cv.card(x0, y0, x1, y1, r=18, fill='#FFF8F6', outline=AO)
    spinner(cv, x0 + 26, y0 + 24, 7, AD)
    cv.t(x0 + 42, y0 + 25, title, 15, '700', AT, 'lm')
    cv.t(x0 + 42, y0 + 52, sub, 13, '500', AT, 'lm')
    cv.t(x1 - 64, y0 + 24, f'{n}번째', 12, '700', AT, 'rm')
    cv.circle(x1 - 34, y0 + 35, 15, '#FFFFFF')
    cv.line([(x1 - 39, y0 + 30), (x1 - 29, y0 + 40)], C['mute'], 1.8)
    cv.line([(x1 - 29, y0 + 30), (x1 - 39, y0 + 40)], C['mute'], 1.8)


def step_tag(cv, x, y, n, label):
    cv.pill(x, y, f'{n}단계 · {label}', 11, '700', AD if n == 3 else ('#FFFFFF' if n == 1 else AF), '#FFFFFF' if n == 3 else AT, h=24, padx=10, outline=AO)


@cscreen('플래너_데일리_오류1단계띠')
def c_err1(cv):
    s_daily(cv)
    x0, y0, x1, y1 = err_slot(cv)
    err_band1(cv, '방금 쓴 글씨를 아직 저장하지 못했어요', '저절로 다시 저장하는 중 · 쓴 글씨는 이 기기에 그대로 있어요')


@cscreen('플래너_주간플래너_오류2단계카드')
def c_err2(cv):
    S0.s_wplan(cv)
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = err_slot(cv)
    ch = 176
    cy0 = y1 - ch
    cv.card(x0, cy0, x1, y1, r=18, fill=AF, outline=AO)
    cv.circle(x0 + 26, cy0 + 28, 7, AD)
    cv.t(x0 + 42, cy0 + 28, '주간 플래너를 저장하지 못했어요', 16, '700', AT, 'lm')
    cv.t(x0 + 42, cy0 + 56, '저절로 3번 다시 해 봤지만 안 됐어요 · 오후 2:18부터', 12, '500', AT, 'lm')
    cv.rect(x0 + 20, cy0 + 76, x1 - 20, cy0 + 118, fill='#FFFFFF', r=10)
    cv.t(x0 + 36, cy0 + 97, '✓', 14, '700', '#3D8B5A', 'lm')
    cv.t(x0 + 56, cy0 + 97, fit(cv, '쓴 내용은 이 기기에 그대로 있어요 · 앱을 닫아도 지워지지 않아요', x1 - x0 - 90, 12, '500'), 12, '500', C['ink'], 'lm')
    cv.pill(x0 + 20, cy0 + 130, '다시 시도', 13, '700', AD, '#FFFFFF', h=32)
    e = cv.pill(x0 + 128, cy0 + 130, '나중에', 13, '700', '#FFFFFF', AT, h=32, outline=AO)
    cv.t(x1 - 22, cy0 + 146, '왜 안 됐나요 ›', 12, '700', AT, 'rm')


@cscreen('달력_월_오류3단계막힘')
def c_err3(cv):
    s_month(cv)
    dim(cv, 0.34)
    W, H = cv.W, cv.H
    land = W > 1000
    dw = 620 if land else 660
    x0 = (W - dw) / 2
    x1 = x0 + dw
    rh = 74 if land else 84
    y0 = 70 if land else 190
    y1 = y0 + 170 + 3 * (rh + 8) + 14 + 96 + 20 + 80
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    cv.rect(x0 + 24, y0, x1 - 24, y0 + 6, fill=AD, r=3)
    cv.circle(x0 + 44, y0 + 54, 20, AF)
    cv.t(x0 + 44, y0 + 54, '!', 22, '700', AD, 'mm')
    cv.t(x0 + 76, y0 + 44, '저장 공간이 꽉 차서 더 쓸 수 없어요', 19, '700', C['ink'], 'lm')
    cv.t(x0 + 76, y0 + 70, '지금 쓰는 글씨가 저장되지 않아요 · 이미 쓴 기록은 안전해요', 12, '500', AT, 'lm')
    my = y0 + 104
    cv.t(x0 + 28, my, '필요한 공간', 12, '700', C['mute'], 'lm')
    cv.t(x1 - 28, my, '200MB 중 0MB 만듦', 12, '700', AT, 'rm')
    cv.rect(x0 + 28, my + 14, x1 - 28, my + 22, fill='#F1E3E2', r=4)
    cv.rect(x0 + 28, my + 14, x0 + 36, my + 22, fill=AD, r=4)
    cv.t(x0 + 28, my + 48, '이 순서대로 하면 바로 다시 쓸 수 있어요', 13, '700', C['acc2'], 'lm')
    steps = [('휴지통 비우기', '지운 페이지 3쪽 · 128MB 생겨요', '비우기'),
             ('붙인 사진 줄이기', '사진 46장 310MB → 80MB · 화질은 화면에서 같아요', '줄이기'),
             ('iPad 저장 공간 정리', '설정 앱 › 일반 › iPad 저장 공간', '방법 보기')]
    sy = my + 66
    for k, (a, b, btn) in enumerate(steps):
        yy = sy + k * (rh + 8)
        cv.card(x0 + 24, yy, x1 - 24, yy + rh, r=14, shadow=False, outline='#EFE6E4', fill='#FFFFFF')
        num(cv, x0 + 50, yy + rh / 2, k + 1, 13, AD if k == 0 else '#CDBFC1')
        cv.t(x0 + 74, yy + rh / 2 - 12, a, 15, '700', C['ink'], 'lm')
        cv.t(x0 + 74, yy + rh / 2 + 12, fit(cv, b, dw - 230, 12, '400'), 12, '400', C['mute'], 'lm')
        bw = cv.tw(btn, 13, '700') + 28
        if k == 0:
            cv.pill(x1 - 40 - bw, yy + rh / 2 - 16, btn, 13, '700', AD, '#FFFFFF', h=32)
        else:
            cv.pill(x1 - 40 - bw, yy + rh / 2 - 16, btn, 13, '700', '#FFFFFF', AT, h=32, outline=AO)
    fy = y1 - 60
    cv.line([(x0 + 24, fy - 14), (x1 - 24, fy - 14)], '#EFE6E4', 1)
    cv.pill(x0 + 24, fy, '공간 다시 확인', 14, '700', C['ink'], '#FFFFFF', h=38, padx=18)
    e = x0 + 24 + cv.tw('공간 다시 확인', 14, '700') + 50
    cv.pill(e, fy, '읽기만 하기', 14, '500', '#FFFFFF', C['ink'], h=38, padx=18, outline='#E3DADA')
    cv.t(x1 - 28, fy + 19, '3단계 · 막힌 화면', 11, '700', AT, 'rm')
    if True:
        ty = sy + 3 * (rh + 8) + 14
        cv.card(x0 + 24, ty, x1 - 24, ty + 96, r=14, shadow=False, fill=AF)
        cv.t(x0 + 44, ty + 26, '읽기만 하기를 누르면', 13, '700', AT, 'lm')
        cv.t(x0 + 44, ty + 52, '· 기록은 넘겨 볼 수 있고, 펜은 잠시 쉬어요', 12, '500', C['ink'], 'lm')
        cv.t(x0 + 44, ty + 76, '· 맨 위 빨간 점을 누르면 이 화면으로 돌아와요', 12, '500', C['ink'], 'lm')


@cscreen('상태_오류안내3단계')
def c_err_rule(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    cv.rect(0, 0, W, H, fill=C['bg'])
    cv.t(40, 46, '오류 안내 3단계', 24, '700', C['ink'], 'lm')
    cv.t(40, 78, '같은 빨강(백업 실패 띠)과 같은 자리(화면 아래 가운데)에서 커지기만 해요', 13, '500', C['mute'], 'lm')
    cols = [(1, '가벼운 안내 띠', '저절로 다시 해 볼 수 있을 때', ['띠 한 줄 + 도는 표시', '쓰기를 막지 않아요', '저장되면 저절로 사라짐'], '#FFF8F6'),
            (2, '다시 시도 카드', '3번 다시 해도 안 될 때', ['이유 + 안전한 것 한 줄', '다시 시도 · 나중에', '나중에 → 위 빨간 점'], AF),
            (3, '막힌 화면', '더 쓰면 기록을 잃을 때', ['화면을 덮고 해결 순서', '단계마다 버튼 하나', '읽기만 하기로 빠져나감'], AF)]
    if land:
        gw = (W - 80 - 40) / 3
        boxes = [(40 + k * (gw + 20), 108, 40 + k * (gw + 20) + gw, H - 120) for k in range(3)]
    else:
        gh = (H - 108 - 170 - 40) / 3
        boxes = [(40, 108 + k * (gh + 20), W - 40, 108 + k * (gh + 20) + gh) for k in range(3)]
    for (n, nm, when, pts, fill), (bx0, by0, bx1, by1) in zip(cols, boxes):
        cv.card(bx0, by0, bx1, by1, r=18, fill='#FFFFFF', outline='#EFE6E4')
        step_tag(cv, bx0 + 18, by0 + 16, n, nm)
        cv.t(bx0 + 18, by0 + 60, when, 15, '700', C['ink'], 'lm')
        # 미니 그림
        mx0, my0 = bx0 + 18, by0 + 82
        mx1 = bx1 - 18 if land else bx0 + 300
        my1 = my0 + (150 if land else min(150, by1 - by0 - 100))
        cv.rect(mx0, my0, mx1, my1, fill='#F7F1EF', r=10, outline='#EEE4E2')
        for j in range(4):
            cv.line([(mx0 + 14, my0 + 20 + j * 16), (mx1 - 14, my0 + 20 + j * 16)], '#E9DEDD', 2)
        mw = mx1 - mx0
        if n == 1:
            cv.rect(mx0 + mw * 0.15, my1 - 34, mx1 - mw * 0.15, my1 - 12, fill='#FFF8F6', r=8, outline=AO)
            cv.circle(mx0 + mw * 0.15 + 12, my1 - 23, 3.5, AD)
        elif n == 2:
            cv.rect(mx0 + mw * 0.15, my1 - 62, mx1 - mw * 0.15, my1 - 12, fill=AF, r=8, outline=AO)
            cv.circle(mx0 + mw * 0.15 + 12, my1 - 50, 3.5, AD)
            cv.rect(mx0 + mw * 0.15 + 10, my1 - 30, mx0 + mw * 0.15 + 50, my1 - 18, fill=AD, r=6)
        else:
            cv.rect(mx0, my0, mx1, my1, fill='#B7AEAD', r=10)
            cv.rect(mx0 + mw * 0.2, my0 + 12, mx1 - mw * 0.2, my1 - 12, fill='#FFFFFF', r=8)
            cv.rect(mx0 + mw * 0.2, my0 + 12, mx1 - mw * 0.2, my0 + 16, fill=AD, r=2)
            for j in range(3):
                cv.circle(mx0 + mw * 0.2 + 14, my0 + 36 + j * 22, 5, AD if j == 0 else '#CDBFC1')
                cv.rect(mx0 + mw * 0.2 + 26, my0 + 32 + j * 22, mx1 - mw * 0.2 - 14, my0 + 40 + j * 22, fill='#EFE6E5', r=4)
        tx = bx0 + 18 if land else mx1 + 24
        ty = my1 + 26 if land else my0 + 10
        for j, ptxt in enumerate(pts):
            cv.circle(tx + 4, ty + j * 28, 3, AD)
            cv.t(tx + 16, ty + j * 28, ptxt, 13, '500', C['ink'], 'lm')
        ex = {1: ('방금 쓴 글씨를 아직 저장하지 못했어요', '3번 다시 해도 안 되면 → 2단계'),
              2: ('주간 플래너를 저장하지 못했어요', '공간이 없어 더 쓰면 잃을 때 → 3단계'),
              3: ('저장 공간이 꽉 차서 더 쓸 수 없어요', '공간이 생기면 → 안내 없이 바로 쓰기')}[n]
        ey = ty + 3 * 28 + (14 if land else 0)
        ew = (bx1 - 18) - tx
        if land:
            cv.line([(tx, ey), (bx1 - 18, ey)], '#F1EAEA', 1)
            cv.t(tx, ey + 26, '보기 문구', 12, '700', C['mute'], 'lm')
            cv.rect(tx, ey + 42, bx1 - 18, ey + 84, fill=fill, r=10, outline=AO)
            cv.circle(tx + 16, ey + 63, 4, AD)
            cv.t(tx + 28, ey + 63, fit(cv, ex[0], ew - 40, 12, '700'), 12, '700', AT, 'lm')
            cv.t(tx, ey + 114, '다음으로 넘어가는 때', 12, '700', C['mute'], 'lm')
            cv.t(tx, ey + 140, ex[1], 13, '500', C['ink'], 'lm')
        else:
            cv.rect(tx, ey + 4, bx1 - 18, ey + 40, fill=fill, r=10, outline=AO)
            cv.circle(tx + 14, ey + 22, 4, AD)
            cv.t(tx + 26, ey + 22, fit(cv, ex[0], ew - 36, 12, '700'), 12, '700', AT, 'lm')
            cv.t(tx, ey + 62, ex[1], 12, '500', C['mute'], 'lm')
    # 색 견본
    sy = H - 84 if land else H - 150
    cv.t(40, sy, '색 (A 백업 실패 띠와 같음)', 13, '700', C['acc2'], 'lm')
    sw = [('#FFF8F6', '1단계 바탕'), (AF, '2·3단계 바탕'), (AO, '테두리'), (AD, '점·버튼'), (AT, '글자')]
    xx = 40
    yy = sy + 22
    for k, (col, lab) in enumerate(sw):
        if not land and k == 3:
            xx, yy = 40, yy + 44
        cv.rect(xx, yy, xx + 30, yy + 30, fill=col, r=8, outline='#E3DADA')
        cv.t(xx + 40, yy + 9, lab, 12, '700', C['ink'], 'lm')
        e = cv.t(xx + 40, yy + 24, col, 11, '400', C['mute'], 'lm')
        xx = max(e, xx + 40 + cv.tw(lab, 12, '700')) + 28



# ---------------- 8회차: 팝업의 오류·빈 상태 ----------------
def panel_shell(cv, h_port=600):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    if land:
        dim(cv, 0.12)
        x0, y0, x1, y1 = W - 380, 76, W - 16, H - 16
    else:
        dim(cv, 0.22)
        x0, y0, x1, y1 = 16, H - h_port, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=22, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 20, y0 + 38, '12월 15일 화요일', 17, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 32, y0 + 38, 'x', r=16, fill='#FFFFFF')
    cv.seg(x0 + 20, y0 + 62, ['일정', '메모', '할 일'], 0, h=30, size=12)
    return x0, y0, x1, y1


@cscreen('팝업_일정메모패널_불러오기오류')
def c_panel_err(cv):
    land = cv.W > 1000
    x0, y0, x1, y1 = panel_shell(cv, 640)
    # 2단계 카드 (구글 일정)
    cy = y0 + 106
    ch = 128
    cv.rect(x0 + 16, cy, x1 - 16, cy + ch, fill=AF, r=14, outline=AO)
    cv.circle(x0 + 34, cy + 22, 6, AD)
    cv.t(x0 + 48, cy + 22, '구글 일정을 불러오지 못했어요', 14, '700', AT, 'lm')
    cv.t(x0 + 48, cy + 44, fit(cv, '3번 다시 해 봤어요 · 마지막 성공 오늘 오전 9:02', x1 - x0 - 80, 11, '500'), 11, '500', AT, 'lm')
    cv.t(x0 + 48, cy + 66, fit(cv, '아래 일정은 오전 9:02에 받아 둔 것이에요', x1 - x0 - 80, 11, '500'), 11, '500', C['ink'], 'lm')
    cv.pill(x0 + 32, cy + 84, '다시 시도', 12, '700', AD, '#FFFFFF', h=30)
    cv.pill(x0 + 132, cy + 84, '연결 설정', 12, '700', '#FFFFFF', AT, h=30, outline=AO)
    evs = [('오후 3:00', '치과', C['p4'], '구글 · 오전 9:02 기준'), ('오후 7:30', '동생이랑 저녁', C['p1'], '이 기기')]
    for k, (tm, nm, col, src) in enumerate(evs):
        yy = cy + ch + 14 + k * 66
        cv.rect(x0 + 16, yy, x1 - 16, yy + 56, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.rect(x0 + 16, yy, x0 + 22, yy + 56, fill=col, r=3)
        cv.t(x0 + 36, yy + 18, tm, 11, '500', C['mute'], 'lm')
        cv.hand(x0 + 36, yy + 24, nm, 24)
        cv.t(x1 - 30, yy + 18, src, 10, '500', AT if k == 0 else C['mute'], 'rm')
    ny = cy + ch + 14 + 2 * 66 + 6
    cv.t(x0 + 20, ny + 10, '새 일정', 12, '700', C['acc'], 'lm')
    cv.t(x1 - 20, ny + 10, '이 기기에 먼저 저장 · 연결되면 구글로', 10, '500', C['mute'], 'rm')
    cv.rect(x0 + 16, ny + 24, x1 - 16, ny + 104, fill='#FFFFFF', r=12, outline=C['acc'], w=1.3)
    cv.t(x0 + 30, ny + 42, '펜으로 쓰기', 11, '400', C['faint'], 'lm')
    cv.pill(x0 + 16, ny + 116, '시간 정하기', 12, '500', '#FFFFFF', h=32, outline='#E3DADA')
    cv.pill(x0 + 130, ny + 116, '하루 종일', 12, '500', '#FFFFFF', h=32, outline='#E3DADA')
    cv.pill(x1 - 80, ny + 116, '저장', 12, '700', C['ink'], '#FFFFFF', h=32)
    ty = ny + 168
    if ty + 70 < y1 - 10:
        cv.line([(x0 + 16, ty), (x1 - 16, ty)], '#F1EAEA', 1)
        cv.t(x0 + 20, ty + 24, '구글에 아직 안 보낸 일정', 12, '700', C['acc2'], 'lm')
        cv.badge(x0 + 178, ty + 14, '1개', C['accL'], C['acc2'], 10)
        cv.t(x0 + 20, ty + 48, '12월 16일 · 보고서 회의 · 연결되면 저절로 보내요', 11, '400', C['mute'], 'lm')


@cscreen('팝업_디데이_빈목록')
def c_dday_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    dim(cv, 0.18)
    x0, y0 = 16, 66
    pw = 380 if land else 420
    ph = 470 if land else 560
    cv.d.polygon(cv.p(36, y0, 48, y0 - 10, 60, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + pw, y0 + ph, r=20)
    cv.t(x0 + 20, y0 + 30, '다가오는 날', 16, '700', C['ink'], 'lm')
    cv.pill(x0 + pw - 110, y0 + 15, '+ 날 더하기', 12, '700', C['ink'], '#FFFFFF', h=30)
    mx = x0 + pw / 2
    cv.rect(mx - 46, y0 + 66, mx + 46, y0 + 146, fill=C['accLL'], r=14)
    cv.rect(mx - 46, y0 + 66, mx + 46, y0 + 88, fill=C['acc'], r=14)
    cv.rect(mx - 46, y0 + 80, mx + 46, y0 + 88, fill=C['acc'])
    cv.t(mx, y0 + 118, 'D-?', 22, 'serif', C['acc'], 'mm')
    cv.t(mx, y0 + 172, '기다리는 날이 아직 없어요', 15, '700', C['ink'], 'mm')
    cv.t(mx, y0 + 196, '날을 더하면 며칠 남았는지 세어 드려요', 12, '400', C['mute'], 'mm')
    cv.t(x0 + 20, y0 + 236, '이런 날을 많이 더해요', 12, '700', C['acc2'], 'lm')
    sug = [('생일', '매년'), ('기념일', '매년'), ('시험·마감', '한 번'), ('여행', '한 번')]
    cols = 2
    cw = (pw - 40 - 10) / cols
    for k, (nm, rep) in enumerate(sug):
        r, c = divmod(k, cols)
        bx = x0 + 20 + c * (cw + 10)
        by = y0 + 252 + r * 54
        cv.rect(bx, by, bx + cw, by + 44, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.t(bx + 14, by + 22, '+ ' + nm, 13, '500', C['ink'], 'lm')
        cv.t(bx + cw - 12, by + 22, rep, 11, '400', C['mute'], 'rm')
    yb = y0 + 252 + 2 * 54 + 10
    cv.t(x0 + 20, yb + 14, '달력에 쓴 "생일"을 찾았어요', 12, '700', C['acc2'], 'lm')
    cv.rect(x0 + 20, yb + 30, x0 + pw - 20, yb + 76, fill=C['accLL'], r=12)
    cv.hand(x0 + 34, yb + 32, '친구 생일', 24, C['ink'])
    cv.t(x0 + 150, yb + 54, '12월 18일', 11, '500', C['mute'], 'lm')
    cv.pill(x0 + pw - 90, yb + 38, '더하기', 12, '700', C['ink'], '#FFFFFF', h=30)
    if not land:
        cv.t(x0 + 20, yb + 104, '더한 날은 달력 칸에 D-로 보이고,', 12, '400', C['mute'], 'lm')
        cv.t(x0 + 20, yb + 126, '데일리 맨 위에 가장 가까운 날이 떠요', 12, '400', C['mute'], 'lm')


@cscreen('팝업_도장_내도장없음')
def c_stamp_empty(cv):
    W = cv.W
    land = W > 1000
    s_daily(cv)
    x0, y0, x1, y1 = S0.popover(cv, W - 470, 120, 440, 440, '도장', ax=W - 140)
    cv.seg(x0, y0, ['자주 씀', '기분', '날씨', '표시', '내 도장'], 4, h=30, size=12)
    by = y0 + 46
    for (a, b, c_, d_) in [(x0, by, x1, by), (x0, by + 170, x1, by + 170), (x0, by, x0, by + 170), (x1, by, x1, by + 170)]:
        cv.dash(a, b, c_, d_, fill='#D8C6C9', w=1.2)
    mx = (x0 + x1) / 2
    cv.circle(mx, by + 50, 26, C['accLL'])
    cv.t(mx, by + 50, '나', 32, 'pen', C['acc'], 'mm')
    cv.t(mx, by + 98, '내 도장이 아직 없어요', 15, '700', C['ink'], 'mm')
    cv.t(mx, by + 122, '내 글씨나 그림을 도장으로 만들 수 있어요', 12, '400', C['mute'], 'mm')
    cv.t(mx, by + 144, '만든 도장은 모든 페이지에서 꾹 눌러 찍어요', 12, '400', C['mute'], 'mm')
    oy = by + 188
    opts = [('올가미로 고른 글씨를 도장으로', '데일리에서 고르고 "도장 만들기"'), ('여기에 새로 그리기', '빈 칸에 펜으로 그려요')]
    for k, (a, b) in enumerate(opts):
        yy = oy + k * 60
        cv.rect(x0, yy, x1, yy + 50, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.t(x0 + 16, yy + 17, a, 13, '700', C['ink'], 'lm')
        cv.t(x0 + 16, yy + 35, b, 11, '400', C['mute'], 'lm')
        cv.chev(x1 - 18, yy + 25, 'r', 5, C['faint'], 1.6)



@cscreen('팝업_종이양식_받기실패')
def c_paper_fail(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    S0.pp_paper(cv)
    dw = 820 if land else 760
    cols, gap = 4, 16
    cw = (dw - 48 - gap * (cols - 1)) / cols
    chh = cw * 1.25
    dh = 70 + chh + 64 + 76
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    # 제목 옆 안내
    cv.circle(x0 + 230, y0 + 34, 5, AD)
    cv.t(x0 + 242, y0 + 34, '양식 1개를 받지 못했어요 · 나머지는 바로 쓸 수 있어요', 12, '500', AT, 'lm')
    # 모눈 칸 실패
    k = 2
    cx, cy = x0 + 24 + k * (cw + gap), y0 + 70
    cv.rect(cx, cy, cx + cw, cy + chh, fill=AF, r=12, outline=AO, w=1.4)
    mx = cx + cw / 2
    cv.circle(mx, cy + chh / 2 - 34, 18, '#FFFFFF')
    cv.t(mx, cy + chh / 2 - 34, '!', 18, '700', AD, 'mm')
    cv.t(mx, cy + chh / 2 + 4, '받지 못했어요', 13, '700', AT, 'mm')
    cv.t(mx, cy + chh / 2 + 24, '인터넷이 끊겼어요', 11, '500', AT, 'mm')
    bw = cv.tw('다시 받기', 12, '700') + 24
    cv.pill(mx - bw / 2, cy + chh / 2 + 42, '다시 받기', 12, '700', AD, '#FFFFFF', h=28, padx=12)
    cv.rect(cx + 2, cy + chh + 6, cx + cw, cy + chh + 50, fill=C['dlg'])
    cv.t(cx + 2, cy + chh + 18, '모눈', 14, '500', C['faint'], 'lm')
    cv.t(cx + 2, cy + chh + 40, '고를 수 없어요 · 다시 받기 필요', 11, '500', AT, 'lm')



# ---------------- 9회차: 남은 팝업 상태 + 키보드가 올라올 때 ----------------
@cscreen('팝업_날짜제목달력_쓴날없음')
def c_datecal_empty(cv):
    S0.pp_datecal(cv)
    W = cv.W
    pw, ph = 420, 440
    x0, y0 = min(256, W - pw - 16), 70
    cv.rect(x0 + 1, y0 + 1, x0 + pw - 1, y0 + ph - 1, fill='#FFFFFF', r=20)
    xx = x0 + 20
    for lab in ['2027년', '3월']:
        wd = cv.tw(lab, 14, '700') + 50
        cv.rect(xx, y0 + 18, xx + wd, y0 + 54, fill=C['seg'], r=18)
        cv.t(xx + 16, y0 + 36, lab, 14, '700', C['ink'], 'lm')
        cv.chev(xx + wd - 18, y0 + 34, 'd', 4, C['mute'], 1.5)
        xx += wd + 10
    cv.iconbtn(x0 + pw - 74, y0 + 36, 'back', r=17, fill=C['seg'])
    cv.circle(x0 + pw - 34, y0 + 36, 17, C['seg'])
    cv.chev(x0 + pw - 34, y0 + 36, 'r', 5, C['ink'], 1.8)
    gx0 = x0 + 26
    cw = (pw - 52) / 7
    gy = y0 + 84
    for i, dn in enumerate('일월화수목금토'):
        cv.t(gx0 + cw * i + cw / 2, gy, dn, 13, '500', C['acc'] if i == 0 else C['mute'], 'mm')
    for d in range(1, 32):
        k = d  # 2027년 3월 1일 월요일
        r_, c_ = divmod(k, 7)
        cx = gx0 + cw * c_ + cw / 2
        cy = gy + 38 + r_ * 50
        cv.t(cx, cy, str(d), 15, '500', '#C98E9C' if c_ == 0 else '#9C9093', 'mm')
    # 가운데 안내
    mx = x0 + pw / 2
    cv.card(x0 + 40, y0 + 150, x0 + pw - 40, y0 + 300, r=16, fill='#FFFFFF', outline='#EFE6E4')
    cv.t(mx, y0 + 182, '3월엔 아직 쓴 날이 없어요', 15, '700', C['ink'], 'mm')
    cv.t(mx, y0 + 206, '날짜를 누르면 그날 데일리를 새로 열어요', 12, '400', C['mute'], 'mm')
    bw1 = cv.tw('오늘로', 13, '700') + 28
    bw2 = cv.tw('마지막 쓴 날 · 12월 14일', 13, '700') + 28
    sx = mx - (bw1 + bw2 + 10) / 2
    cv.pill(sx, y0 + 234, '오늘로', 13, '700', C['ink'], '#FFFFFF', h=34)
    cv.pill(sx + bw1 + 10, y0 + 234, '마지막 쓴 날 · 12월 14일', 13, '700', C['accL'], C['acc2'], h=34)
    fy = y0 + ph - 46
    cv.line([(x0 + 20, fy - 12), (x0 + pw - 20, fy - 12)], '#EFE6E4', 1)
    cv.t(x0 + 24, fy + 10, '오늘에서 3달 뒤 · 쓴 날 0일', 13, '500', C['mute'], 'lm')
    cv.t(x0 + pw - 24, fy + 10, '이 달 계획 세우기 ›', 13, '700', C['acc'], 'rm')


@cscreen('팝업_놓친일옮기기_빈시간없음')
def c_move_full(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    S0.st_missed(cv, toast=False)
    dim(cv, 0.28)
    g = S0.tl_geom(W, H)
    pw, ph = (470, 680) if land else (500, 680)
    x0 = g['R'] - pw if land else (W - pw) / 2
    y0 = 132 if land else g['ry'] + 44
    cv.card(x0, y0, x0 + pw, y0 + ph, r=22, fill=C['dlg'])
    cv.t(x0 + 24, y0 + 36, '놓친 일 옮기기', 19, '700', C['ink'], 'lm')
    cv.t(x0 + 24, y0 + 60, '지금(오후 2:20)보다 먼저 끝나야 했던 일정', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x0 + pw - 34, y0 + 36, 'x', r=15, fill='#FFFFFF')
    yy = y0 + 84
    cv.rect(x0 + 20, yy, x0 + pw - 20, yy + 58, fill='#FFFFFF', r=14, outline='#EFE6E4')
    cv.rect(x0 + 32, yy + 12, x0 + 38, yy + 46, fill=C['p2'], r=3)
    cv.hand(x0 + 48, yy + 8, '블로그 초안', 20, C['ink'])
    cv.t(x0 + 50, yy + 44, '오전 9:30 – 11:00 · 1시간 30분', 11, '400', C['mute'], 'lm')
    cv.t(x0 + pw - 36, yy + 29, '사실 했어요', 12, '500', C['acc'], 'rm')
    yy += 78
    cv.t(x0 + 24, yy, '어디로 옮길까요', 13, '700', C['acc2'], 'lm')
    yy += 18
    opts = [('오늘 빈 시간', '오늘은 밤 10시까지 1시간 30분 빈 곳이 없어요', 'off', None),
            ('내일 같은 시간', '12월 15일 화 오전 9:30 – 11:00 · 비어 있어요', True, '추천'),
            ('할 일로 보내기', '시간 없이 오늘 할 일 맨 위로', False, None), ('날짜 고르기', '달력에서 날짜·시간', False, None)]
    for lab, sub, sel, tag in opts:
        off = sel == 'off'
        cv.rect(x0 + 20, yy, x0 + pw - 20, yy + 56, fill='#F7F2F1' if off else '#FFFFFF', r=14, outline=C['acc'] if sel is True else '#EFE6E4', w=1.6 if sel is True else 1)
        cx = x0 + 44
        if sel is True:
            cv.circle(cx, yy + 28, 10, C['acc'])
            cv.circle(cx, yy + 28, 4, '#FFFFFF')
        else:
            cv.circle(cx, yy + 28, 10, outline='#D6CDCD' if off else '#B9AEAE', w=1.4)
        cv.t(cx + 22, yy + 19, lab, 15, '700' if sel is True else '500', C['faint'] if off else C['ink'], 'lm')
        if tag:
            cv.badge(cx + 22 + cv.tw(lab, 15, '700') + 8, yy + 9, tag, C['accL'], C['acc2'], 10)
        cv.t(cx + 22, yy + 40, fit(cv, sub, pw - 110, 12, '400'), 12, '400', C['faint'] if off else C['mute'], 'lm')
        if lab == '날짜 고르기':
            cv.chev(x0 + pw - 42, yy + 28, 'r', 5, C['mute'], 1.8)
        yy += 64
    yy += 6
    cv.t(x0 + 24, yy + 6, '들어갈 자리 · 내일 오전', 12, '700', C['acc2'], 'lm')
    yy += 34
    hh = 28
    tx0, tx1 = x0 + 64, x0 + pw - 24
    for k, hr in enumerate(range(8, 13)):
        y = yy + k * hh
        cv.t(x0 + 44, y, str(hr), 11, '500', C['mute'], 'mm')
        cv.line([(tx0, y), (tx1, y)], '#ECE6E6', 1)
    def yt(h, m=0):
        return yy + (h - 8 + m / 60) * hh
    cv.rect(tx0 + 4, yt(8) + 2, tx1 - 4, yt(9) - 2, fill=C['p3'], r=6)
    cv.t(tx0 + 14, (yt(8) + yt(9)) / 2, '운동', 12, '500', '#5A4E50', 'lm')
    cv.rect(tx0 + 4, yt(9, 30) + 2, tx1 - 4, yt(11) - 2, fill=C['accLL'], r=6, outline=C['acc'], w=1.6)
    cv.t(tx0 + 14, (yt(9, 30) + yt(11)) / 2, '블로그 초안 · 여기로', 12, '700', C['acc2'], 'lm')
    cv.rect(tx0 + 4, yt(11, 30) + 2, tx1 - 4, yt(12, 30) - 2, fill=C['p4'], r=6)
    cv.t(tx0 + 14, (yt(11, 30) + yt(12, 30)) / 2, '팀 회의', 12, '500', '#5A4E50', 'lm')
    by = y0 + ph - 54
    cv.pill(x0 + pw - 112, by, '옮기기', 14, '700', C['ink'], '#FFFFFF', h=38, padx=20)
    cv.pill(x0 + pw - 200, by, '취소', 14, '500', '#FFFFFF', h=38, outline='#E3DADA')


@cscreen('팝업_색고르기_묶음가득')
def c_color_full(cv):
    s_daily(cv)
    x0, y0, x1, y1 = S0.popover(cv, 250, 120, 380, 440, '볼펜 색', ax=268)
    pal = ['#2A2224', '#5B5052', '#A8475F', '#D9403A', '#E9873A', '#F2C94C', '#3D8B5A', '#2E9C9A', '#3E63C9', '#6B5A9E', '#B36A82', '#8C6A4F']
    for k, col in enumerate(pal):
        r, c = divmod(k, 6)
        cx, cy = x0 + 22 + c * 56, y0 + 26 + r * 52
        cv.circle(cx, cy, 19, col)
        if k == 7:
            cv.circle(cx, cy, 24, outline=C['acc'], w=2)
    cv.t(x0, y0 + 132, '최근', 12, '700', C['acc'], 'lm')
    for k, col in enumerate(['#2E9C9A', '#A8475F', '#3E63C9', '#F2C94C']):
        cv.circle(x0 + 60 + k * 36, y0 + 132, 12, col)
    cv.t(x0, y0 + 180, '굵기', 12, '700', C['acc'], 'lm')
    for k, th in enumerate([1, 2, 3, 5, 8]):
        cx = x0 + 70 + k * 52
        cv.rect(cx - 20, y0 + 162, cx + 20, y0 + 198, fill=C['accL'] if th == 3 else '#F6F1F0', r=10)
        cv.circle(cx, y0 + 180, th / 1.4 + 1, C['ink'])
    cv.t(x0, y0 + 236, '이 색을 묶음에 넣기', 13, '500', C['faint'], 'lm')
    cv.toggle(x1 - 44, y0 + 223, False)
    cv.rect(x1 - 44, y0 + 223, x1, y0 + 249, fill='#FFFFFF', r=13)
    cv.rect(x1 - 44, y0 + 223, x1, y0 + 249, fill=None, r=13, outline='#E3DADA')
    cv.circle(x1 - 31, y0 + 236, 9, '#E9E2E2')
    # 가득 안내
    ny = y0 + 262
    cv.rect(x0, ny, x1, ny + 104, fill=C['accLL'], r=14)
    cv.t(x0 + 16, ny + 22, '펜 묶음이 가득 찼어요 · 8/8', 13, '700', C['acc2'], 'lm')
    for k, col in enumerate(['#2A2224', '#A8475F', '#3E63C9', '#F2C94C', '#3D8B5A', '#E9873A', '#6B5A9E', '#5B5052']):
        cv.circle(x0 + 28 + k * 32, ny + 54, 11, col)
    cv.t(x0 + 16, ny + 84, '하나를 빼면 이 색을 넣을 수 있어요', 12, '400', C['mute'], 'lm')
    cv.t(x1 - 16, ny + 84, '묶음 고치기 ›', 12, '700', C['acc'], 'rm')


def keyboard(cv, kh):
    W, H = cv.W, cv.H
    ky = H - kh
    cv.rect(0, ky, W, H, fill='#D3D5DB')
    cv.rect(0, ky, W, ky + 44, fill='#E2E4E8')
    cv.t(16, ky + 22, '치과   치과 예약   치킨', 14, '500', '#3A3C40', 'lm')
    rows = ['ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ', 'ㅁㄴㅇㄹㅎㅗㅓㅏㅣ', 'ㅋㅌㅊㅍㅠㅜㅡ']
    kw = (W - 24 - 10 * 6) / 11
    rh = (kh - 44 - 16 - 5 * 8) / 4
    for r, row in enumerate(rows):
        y = ky + 52 + r * (rh + 8)
        xs = 12 + r * kw * 0.5
        for k, ch in enumerate(row):
            x = xs + k * (kw + 6)
            cv.rect(x, y, x + kw, y + rh, fill='#FFFFFF', r=7)
            cv.t(x + kw / 2, y + rh / 2, ch, 18, '400', '#1C1C1E', 'mm')
        if r == 0:
            x = xs + len(row) * (kw + 6)
            cv.rect(x, y, W - 12, y + rh, fill='#ADB1BA', r=7)
            cv.t((x + W - 12) / 2, y + rh / 2, '지우기', 13, '500', '#1C1C1E', 'mm')
        if r == 1:
            x = xs + len(row) * (kw + 6)
            cv.rect(x, y, W - 12, y + rh, fill='#ADB1BA', r=7)
            cv.t((x + W - 12) / 2, y + rh / 2, '완료', 14, '500', '#1C1C1E', 'mm')
    y = ky + 52 + 3 * (rh + 8)
    cv.rect(12, y, 12 + kw * 1.6, y + rh, fill='#ADB1BA', r=7)
    cv.t(12 + kw * 0.8, y + rh / 2, '123', 14, '500', '#1C1C1E', 'mm')
    cv.rect(12 + kw * 1.6 + 8, y, W - 12 - kw * 1.6 - 8, y + rh, fill='#FFFFFF', r=7)
    cv.t(W / 2, y + rh / 2, '스페이스', 13, '400', '#6B6E74', 'mm')
    cv.rect(W - 12 - kw * 1.6, y, W - 12, y + rh, fill='#ADB1BA', r=7)
    cv.t(W - 12 - kw * 0.8, y + rh / 2, '키보드 ⌄' if False else '내리기', 13, '500', '#1C1C1E', 'mm')
    return ky


@cscreen('팝업_일정메모패널_키보드')
def c_panel_kb(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    dim(cv, 0.16)
    kh = 352 if land else 300
    ky = keyboard(cv, kh)
    if land:
        x0, y0, x1, y1 = W - 380, 76, W - 16, ky - 10
    else:
        x0, x1, y1 = 16, W - 16, ky - 10
        y0 = y1 - 420
    cv.card(x0, y0, x1, y1, r=22, fill=C['dlg'])
    cv.t(x0 + 20, y0 + 34, '12월 15일 화요일', 17, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 32, y0 + 34, 'x', r=16, fill='#FFFFFF')
    cv.t(x0 + 20, y0 + 64, '일정 2개 · 치과 오후 3:00, 동생이랑 저녁 7:30', 11, '500', C['mute'], 'lm')
    cv.t(x1 - 20, y0 + 64, '펼치기 ⌄' if False else '펼치기', 11, '700', C['acc'], 'rm')
    ny = y0 + 84
    cv.t(x0 + 20, ny + 10, '새 일정 · 키보드로 쓰는 중', 12, '700', C['acc'], 'lm')
    cv.rect(x0 + 16, ny + 24, x1 - 16, ny + 86, fill='#FFFFFF', r=12, outline=C['acc'], w=1.6)
    e = cv.t(x0 + 30, ny + 55, '치과 예약 다시 확인', 16, '500', C['ink'], 'lm')
    cv.rect(e + 2, ny + 43, e + 4, ny + 67, fill=C['acc'])
    cv.pill(x0 + 16, ny + 98, '오후 4:00', 12, '700', C['accL'], C['acc2'], h=32)
    cv.pill(x0 + 112, ny + 98, '하루 종일', 12, '500', '#FFFFFF', h=32, outline='#E3DADA')
    cv.pill(x1 - 80, ny + 98, '저장', 12, '700', C['ink'], '#FFFFFF', h=32)
    hy = ny + 150
    cv.rect(x0 + 16, hy, x1 - 16, hy + 54, fill=C['accLL'], r=12)
    cv.t(x0 + 30, hy + 18, '펜으로 쓰고 싶다면', 12, '700', C['acc2'], 'lm')
    cv.t(x0 + 30, hy + 38, fit(cv, '키보드를 내리면 쓴 글자는 그대로, 아래에 펜 칸이 열려요', x1 - x0 - 60, 11, '400'), 11, '400', C['ink'], 'lm')
    if y1 - (hy + 54) > 80:
        ry = hy + 74
        cv.t(x0 + 20, ry, '최근 쓴 일정', 12, '700', C['mute'], 'lm')
        for k, w_ in enumerate(['치과 3시', '보고서 회의', '동생이랑 저녁']):
            yy = ry + 18 + k * 40
            if yy + 34 > y1 - 10:
                break
            cv.rect(x0 + 16, yy, x1 - 16, yy + 34, fill='#FFFFFF', r=10, outline='#EFE6E4')
            cv.t(x0 + 30, yy + 17, w_, 13, '500', C['ink'], 'lm')
            cv.t(x1 - 30, yy + 17, '넣기', 12, '700', C['acc'], 'rm')



# ---------------- 10회차: 처리 중 상태 (사진 줄이기, 쪽 미리보기, 올가미 글씨 읽기, 양식 바꾸기) ----------------
@cscreen('상태_사진붙이기_줄이는중')
def c_photo_shrink(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    fx0, fy0 = (820, 470) if land else (W - 330, 560)
    fw, fh = 250, 290
    cv.rect(fx0 + 4, fy0 + 6, fx0 + fw + 4, fy0 + fh + 6, fill='#E3D6D3', r=4)
    cv.rect(fx0, fy0, fx0 + fw, fy0 + fh, fill='#FFFFFF', r=4, outline='#EADFDC')
    px0, py0, px1, py1 = fx0 + 14, fy0 + 14, fx0 + fw - 14, fy0 + fh - 66
    # 흐린 미리보기: 큰 칸 모자이크
    cols_ = ['#C9DEEF', '#D3E3F0', '#E6E1CF', '#F3E6D2', '#B9D3BF', '#A9C9B2']
    bs = 37
    for i in range(int((px1 - px0) // bs) + 1):
        for j in range(int((py1 - py0) // bs) + 1):
            x, y = px0 + i * bs, py0 + j * bs
            col = cols_[0] if y < py0 + (py1 - py0) * 0.5 else (cols_[4] if (i + j) % 3 == 0 else cols_[3])
            if j == 0 and i == 4:
                col = '#F3D99A'
            cv.rect(x, y, min(x + bs, px1), min(y + bs, py1), fill=col)
    mx, my = (px0 + px1) / 2, (py0 + py1) / 2
    cv.circle(mx, my, 30, '#FFFFFF')
    spinner(cv, mx, my - 4, 12)
    cv.t(mx, my + 18, '62%', 10, '700', C['acc2'], 'mm')
    cv.rect(px0 + 10, py1 - 16, px1 - 10, py1 - 10, fill='#FFFFFF', r=3)
    cv.rect(px0 + 10, py1 - 16, px0 + 10 + (px1 - px0 - 20) * 0.62, py1 - 10, fill=C['acc'], r=3)
    cv.rect(fx0 + 20, fy0 + fh - 50, fx0 + 150, fy0 + fh - 36, fill=SK, r=7)
    cv.rect(fx0 + fw / 2 - 46, fy0 - 12, fx0 + fw / 2 + 46, fy0 + 14, fill='#F2B8C8')
    # 안내 카드
    cw = 330
    cx0 = min(fx0 + fw - cw, W - 16 - cw)
    cy0 = fy0 - 150
    cv.card(cx0, cy0, cx0 + cw, cy0 + 126, r=18, fill='#FFFFFF')
    cv.t(cx0 + 18, cy0 + 26, '큰 사진이라 줄여서 붙이는 중', 14, '700', C['ink'], 'lm')
    cv.t(cx0 + 18, cy0 + 50, '4032×3024 · 6.8MB → 1600×1200 · 0.9MB', 12, '500', C['mute'], 'lm')
    cv.t(cx0 + 18, cy0 + 72, '원본은 사진 앱에 그대로 있어요', 12, '400', C['mute'], 'lm')
    cv.pill(cx0 + cw - 82, cy0 + 84, '그만두기', 12, '500', '#FFFFFF', h=30, outline='#E3DADA')
    cv.t(cx0 + 18, cy0 + 99, '그동안 계속 써도 돼요', 12, '700', C['acc'], 'lm')


@cscreen('상태_쪽목록_미리보기만드는중')
def c_pages_thumbs(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar(cv, '데일리')
    x0, y0, x1 = 16, 72, W - 16
    cv.card(x0, y0, x1, H - 16, r=20)
    e = cv.t(x0 + 20, y0 + 30, '페이지 한눈에 · 12월', 17, '700', C['ink'], 'lm')
    cv.pill(x1 - 330, y0 + 15, '쓴 날만 보기', 12, '500', '#FFFFFF', h=30, outline='#E3DADA')
    cv.pill(x1 - 210, y0 + 15, '오늘로', 12, '700', C['ink'], '#FFFFFF', h=30)
    cv.t(x1 - 20, y0 + 30, '두 손가락 오므리기', 11, '400', C['mute'], 'rm')
    spinner(cv, e + 26, y0 + 30, 7)
    cv.t(e + 40, y0 + 30, '미리보기 14쪽 중 6쪽', 12, '700', C['acc'], 'lm')
    th = snap(lambda c: daily_paper(c, 0, 0, 1194, 1600), 1194, 1500)
    cols = 5 if land else 4
    gap = 16
    tw_ = (x1 - x0 - 40 - gap * (cols - 1)) / cols
    thh = tw_ * 1.25
    n = 0
    done = 0
    for dd in range(14, 0, -1):
        r, c = divmod(n, cols)
        tx, ty = x0 + 20 + c * (tw_ + gap), y0 + 64 + r * (thh + 40)
        if ty + 60 > H - 30:
            break
        clip = ty + thh + 30 > H - 30
        hh_ = min(thh, H - 30 - ty)
        if REC.get(dd, 0) == 0:
            cv.rect(tx, ty, tx + tw_, ty + hh_, fill='#FBF7F6', r=10, outline='#EFE6E4')
            cv.t(tx + tw_ / 2, ty + hh_ / 2, '안 쓴 날', 12, '400', C['faint'], 'mm')
        elif done < 6:
            crop = th.crop((0, 0, th.size[0], int(th.size[0] * 1.25)))
            paste_img(cv, crop, tx, ty, tw_, thh)
            cv.rect(tx, ty, tx + tw_, ty + thh, outline=C['acc'] if dd == 14 else '#EFE6E4', w=2 if dd == 14 else 1, r=10)
            done += 1
        else:
            cv.rect(tx, ty, tx + tw_, ty + hh_, fill=SK2, r=10, outline='#EFE6E4')
            cv.rect(tx + 12, ty + 14, tx + 12 + tw_ * 0.45, ty + 26, fill=SK, r=6)
            for k in range(4 if not clip else 2):
                cv.rect(tx + 12, ty + 44 + k * 22, tx + tw_ - 12 - (k % 2) * 30, ty + 52 + k * 22, fill=SK, r=4)
            if clip:
                pass
            elif done == 6:
                spinner(cv, tx + tw_ / 2, ty + thh * 0.68, 10)
                cv.t(tx + tw_ / 2, ty + thh * 0.68 + 24, '그리는 중', 11, '500', C['mute'], 'mm')
            else:
                cv.t(tx + tw_ / 2, ty + thh * 0.72, '차례 기다림', 11, '400', C['faint'], 'mm')
            done += 1
        if not clip:
            cv.t(tx + 4, ty + thh + 16, f'12월 {dd}일', 12, '700' if dd == 14 else '500', C['acc'] if dd == 14 else C['ink'], 'lm')
        n += 1
    toast(cv, '그림이 없어도 날짜를 눌러 바로 열 수 있어요', y=H - 92, w=min(520, W - 48))


@cscreen('상태_올가미_글씨못읽음')
def c_lasso_unread(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    S0.st_lasso(cv)
    tmp = Cv(W, H)
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    x0, y0, x1, y1 = daily_paper(tmp, px0, 126, px1, H + 600, lasso=True)
    mx, my = x0, y1 + 10
    mw = 420
    cv.rect(mx + 14, my + 92, mx + 14 + cv.tw('할 일로', 13, '700') + 26, my + 130, fill=None, r=19, outline=C['acc'], w=2)
    nx = mx + mw + 16 if land else mx
    ny = min(my, H - 16 - 218) if land else my + 164
    nw = 330
    cv.card(nx - 2, ny - 2, nx + nw, ny + 214, r=16, fill='#FFFFFF')
    cv.t(nx + 16, ny + 22, '할 일로 바꾸면', 12, '700', C['acc2'], 'lm')
    cv.badge(nx + nw - 100, ny + 12, '1줄 못 읽음', AF, AT, 11)
    todo_row(cv, nx - 4, ny + 56, nx + nw - 10, '블로그 글 올리기', 0)
    ry = ny + 80
    cv.rect(nx + 12, ry, nx + nw - 12, ry + 78, fill=AF, r=12, outline=AO)
    cv.rect(nx + 24, ry + 10, nx + 130, ry + 42, fill='#FFFFFF', r=6)
    cv.hand(nx + 30, ry + 8, '치과 예약', 22, '#9C8C8F')
    cv.t(nx + 142, ry + 26, '글씨를 읽지 못했어요', 12, '700', AT, 'lm')
    cv.rect(nx + 24, ry + 48, nx + nw - 24, ry + 70, fill='#FFFFFF', r=6, outline=AO)
    cv.t(nx + 34, ry + 59, '여기에 키보드로 쓰기', 11, '400', C['faint'], 'lm')
    by = ny + 172
    cv.pill(nx + 12, by, '읽은 것만 넣기 · 1개', 12, '700', C['ink'], '#FFFFFF', h=32)
    cv.t(nx + nw - 16, by + 16, '다시 읽기', 12, '700', C['acc'], 'rm')


@cscreen('플래너_데일리_양식바꾸는중')
def c_paper_apply(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    bx0, by0, bx1, by1 = err_slot(cv)
    by0 -= 30
    cv.card(bx0, by0, bx1, by1, r=18, fill='#FFFFFF', outline='#EFE6E4')
    spinner(cv, bx0 + 30, by0 + 30, 9)
    cv.t(bx0 + 50, by0 + 24, '모든 하루 쪽 양식을 "모눈"으로 바꾸는 중', 14, '700', C['ink'], 'lm')
    cv.t(bx0 + 50, by0 + 46, '48쪽 중 31쪽 · 필기는 그대로, 배경만 바뀌어요', 12, '400', C['mute'], 'lm')
    bw = cv.tw('멈추기', 13, '700') + 30
    cv.pill(bx1 - 16 - bw, by0 + 18, '멈추기', 13, '700', '#FFFFFF', C['ink'], h=34, outline='#E3DADA')
    cv.rect(bx0 + 20, by1 - 22, bx1 - 20, by1 - 14, fill='#EFE3E6', r=4)
    cv.rect(bx0 + 20, by1 - 22, bx0 + 20 + (bx1 - bx0 - 40) * 31 / 48, by1 - 14, fill=C['acc'], r=4)
    cv.t(bx1 - 20, by1 - 34, '멈춰도 바뀐 31쪽은 되돌릴 수 있어요', 11, '500', C['acc2'], 'rm')



# ---------------- 11회차: 빠른 메모함·습관 돌아보기·하루 마무리·되돌리기 기록의 빈 상태 ----------------
@cscreen('상태_빠른메모함_빈함')
def c_inbox_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    dim(cv, 0.22)
    if land:
        x0, y0, x1, y1 = W - 400, 16, W - 16, H - 16
    else:
        x0, y0, x1, y1 = 16, H - 560, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 20, y0 + 36, '빠른 메모함', 17, '700', C['ink'], 'lm')
    cv.badge(x0 + 128, y0 + 26, '0', '#FFFFFF', C['mute'], 11)
    cv.iconbtn(x1 - 32, y0 + 36, 'x', r=16, fill='#FFFFFF')
    cv.rect(x0 + 16, y0 + 62, x1 - 16, y0 + 150, fill='#FFFFFF', r=14, outline=C['acc'], w=1.4)
    cv.t(x0 + 30, y0 + 80, '여기에 펜으로 바로 쓰기', 12, '400', C['faint'], 'lm')
    cv.rect(x0 + 30, y0 + 98, x0 + 32, y0 + 134, fill=C['acc'])
    mx = (x0 + x1) / 2
    cy = y0 + 230
    # 빈 메모 그림: 겹친 쪽지 두 장
    cv.rect(mx - 40, cy - 34, mx + 36, cy + 30, fill='#FFFFFF', r=8, outline='#E3D6D3')
    cv.rect(mx - 30, cy - 44, mx + 46, cy + 20, fill=C['accLL'], r=8, outline=C['accL'])
    for k in range(3):
        cv.line([(mx - 18, cy - 26 + k * 14), (mx + 32 - k * 10, cy - 26 + k * 14)], '#E7C9D1', 2)
    cv.t(mx, cy + 58, '메모함이 비었어요', 16, '700', C['ink'], 'mm')
    cv.t(mx, cy + 82, '떠오른 걸 날짜 고민 없이 여기 던져 두세요', 12, '400', C['mute'], 'mm')
    yy = cy + 112
    cv.t(x0 + 22, yy, '이럴 때 쓰기 좋아요', 12, '700', C['acc2'], 'lm')
    ex = [('장볼 것', '우유, 계란, 빵'), ('갑자기 떠오른 생각', '블로그 주제 하나'), ('나중에 읽을 것', '책 제목, 기사')]
    for k, (a, b) in enumerate(ex):
        ry = yy + 18 + k * 50
        if ry + 42 > y1 - 70:
            break
        cv.rect(x0 + 16, ry, x1 - 16, ry + 42, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.t(x0 + 30, ry + 21, a, 13, '700', C['ink'], 'lm')
        cv.t(x1 - 30, ry + 21, b, 12, '400', C['mute'], 'rm')
    ry = yy + 18 + 3 * 50 + 20
    if ry + 170 < y1 - 70:
        cv.t(x0 + 22, ry, '최근에 옮긴 메모', 12, '700', C['mute'], 'lm')
        for k, (a, b) in enumerate([('엄마 생일 선물 알아보기', '→ 12월 13일 할 일'), ('책 「작은 습관」 메모', '→ 12월 12일 메모'), ('세탁소 맡긴 코트', '→ 12월 11일 할 일')]):
            yy2 = ry + 18 + k * 46
            cv.rect(x0 + 16, yy2, x1 - 16, yy2 + 38, fill='#FBF7F6', r=10)
            cv.hand(x0 + 28, yy2 + 4, a, 20, '#8F8285')
            cv.t(x1 - 28, yy2 + 19, b, 11, '500', C['mute'], 'rm')
    fy = y1 - 44
    cv.line([(x0 + 16, fy - 16), (x1 - 16, fy - 16)], '#EFE6E4', 1)
    cv.t(x0 + 22, fy + 2, '옮긴 메모 12개는 날짜 쪽에 붙어 있어요', 12, '400', C['mute'], 'lm')
    cv.t(x1 - 22, fy + 2, '보기 ›', 12, '700', C['acc'], 'rm')


@cscreen('상태_습관돌아보기_지난달없음')
def c_habitstat_none(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_habit(cv)
    dim(cv, 0.22)
    if land:
        x0, y0, x1, y1 = W - 440, 16, W - 16, H - 16
    else:
        x0, y0, x1, y1 = 16, H - 640, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 22, y0 + 38, '11월 돌아보기', 18, '700', C['ink'], 'lm')
    cv.t(x0 + 22, y0 + 62, '지난달 · 쓴 날만 세요', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x1 - 34, y0 + 38, 'x', r=16, fill='#FFFFFF')
    cv.seg(x0 + 20, y0 + 84, ['지난달', '이번 달'], 0, h=32, size=12)
    mx = (x0 + x1) / 2
    cy = y0 + 190
    # 빈 막대 그림
    for k, hgt in enumerate([30, 46, 22, 54, 38]):
        bx = mx - 70 + k * 30
        cv.rect(bx, cy + 30 - hgt, bx + 18, cy + 30, fill=None, r=5, outline='#DCCDD0')
    cv.line([(mx - 84, cy + 31), (mx + 84, cy + 31)], '#DCCDD0', 1.4)
    cv.t(mx, cy + 64, '11월엔 습관 기록이 없어요', 16, '700', C['ink'], 'mm')
    cv.t(mx, cy + 88, '습관 트래커를 12월 1일에 시작했어요', 12, '400', C['mute'], 'mm')
    bw = cv.tw('12월 돌아보기', 13, '700') + 30
    cv.pill(mx - bw / 2, cy + 108, '12월 돌아보기', 13, '700', C['ink'], '#FFFFFF', h=36)
    yy = cy + 172
    cv.rect(x0 + 16, yy, x1 - 16, yy + 168, fill='#FFFFFF', r=14, outline='#EFE6E4')
    cv.t(x0 + 32, yy + 24, '한 달을 채우면 여기에 나와요', 12, '700', C['acc2'], 'lm')
    items = [('가장 긴 연속', '며칠 이어서 했는지'), ('습관별 완료', '습관마다 한 비율'), ('잘 된 요일', '요일별로 많이 한 날')]
    for k, (a, b) in enumerate(items):
        ry = yy + 52 + k * 38
        num(cv, x0 + 42, ry + 4, k + 1, r=10)
        cv.t(x0 + 62, ry + 4, a, 13, '700', C['ink'], 'lm')
        cv.t(x1 - 32, ry + 4, b, 12, '400', C['mute'], 'rm')
    ty2 = yy + 188
    if ty2 + 150 < y1:
        cv.rect(x0 + 16, ty2, x1 - 16, ty2 + 96, fill=C['accLL'], r=14)
        cv.t(x0 + 32, ty2 + 24, '이번 달은 14일까지 썼어요', 13, '700', C['acc2'], 'lm')
        cv.t(x0 + 32, ty2 + 50, '가장 긴 연속 14일 · 일기', 13, '500', C['ink'], 'lm')
        cv.t(x0 + 32, ty2 + 74, '잘 된 요일 화요일', 13, '500', C['ink'], 'lm')
        cv.t(x1 - 32, ty2 + 74, '12월 보기 ›', 12, '700', C['acc'], 'rm')
        ty2 += 116
    if ty2 + 30 < y1:
        cv.t(x0 + 22, ty2 + 8, '쉬는 날은 빼고 세요. 빈 날은 표시만 하고 탓하지 않아요', 11, '400', C['mute'], 'lm')


@cscreen('상태_하루마무리_빈하루')
def c_dayclose_empty(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    c_daily_empty(cv)
    dim(cv, 0.3)
    dw = 640
    x0 = (W - dw) / 2
    y0 = 110 if land else 220
    dh = 510
    cv.card(x0, y0, x0 + dw, y0 + dh, r=24, fill=C['dlg'])
    cv.t(x0 + 26, y0 + 40, '오늘 마무리', 20, '700', C['ink'], 'lm')
    cv.t(x0 + 26, y0 + 66, '12월 14일 월요일 · 저녁 9시 알림', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x0 + dw - 36, y0 + 40, 'x', r=16, fill='#FFFFFF')
    yy = y0 + 96
    cv.rect(x0 + 20, yy, x0 + dw - 20, yy + 92, fill='#FFFFFF', r=14, outline='#EFE6E4')
    cv.t(x0 + 40, yy + 30, '오늘은 쓴 기록이 없어요', 15, '700', C['ink'], 'lm')
    cv.t(x0 + 40, yy + 56, '그런 날도 있어요. 기분이나 한 줄만 남겨도 돼요', 12, '400', C['mute'], 'lm')
    cv.t(x0 + 40, yy + 76, '못 끝낸 할 일 · 없음', 11, '500', C['faint'], 'lm')
    yy += 122
    cv.t(x0 + 26, yy, '오늘 기분', 13, '700', C['acc2'], 'lm')
    for k in range(5):
        cx = x0 + 130 + k * 52
        cv.face(cx, yy, 14, [0, 1, 2, 3, 3][k], '#B36A82')
    cv.t(x0 + dw - 26, yy, '안 골라도 돼요', 11, '400', C['mute'], 'rm')
    yy += 40
    cv.t(x0 + 26, yy, '한 줄 남기기', 13, '700', C['acc2'], 'lm')
    cv.rect(x0 + 20, yy + 16, x0 + dw - 20, yy + 80, fill='#FFFFFF', r=12, outline='#E3DADA')
    cv.t(x0 + 36, yy + 48, '펜으로 쓰기 · 비워 둬도 돼요', 13, '400', C['faint'], 'lm')
    yy += 104
    cv.t(x0 + 26, yy + 18, '내일 아침에 할 일 3개 먼저 묻기', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + dw - 76, yy + 5, True)
    yy += 46
    cv.t(x0 + 26, yy + 18, '빈 날로 표시해 달력에서 흐리게 보이기', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + dw - 76, yy + 5, False)
    by = y0 + dh - 60
    cv.pill(x0 + dw - 252, by, '나중에', 14, '500', '#FFFFFF', h=40, outline='#E3DADA')
    cv.pill(x0 + dw - 158, by, '하루 닫기', 14, '700', C['ink'], '#FFFFFF', h=40)


@cscreen('상태_되돌리기기록_빈기록')
def c_undo_empty(cv):
    W, H = cv.W, cv.H
    s_daily(cv)
    pw = 360
    ax = 558 if W > 1000 else 566
    x0 = min(ax - 80, W - 16 - pw)
    x1 = x0 + pw
    y0 = 128
    cv.d.polygon(cv.p(ax - 12, y0, ax, y0 - 10, ax + 12, y0), fill='#FFFFFF')
    cv.card(x0, y0, x1, y0 + 330, r=20)
    cv.t(x0 + 20, y0 + 30, '되돌리기 기록', 16, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 70, y0 + 30, 'undo', r=15, fill='#F6F1F0', fg=C['faint'])
    cv.iconbtn(x1 - 34, y0 + 30, 'redo', r=15, fill='#F6F1F0', fg=C['faint'])
    mx = (x0 + x1) / 2
    cy = y0 + 112
    cv.circle(mx, cy, 30, C['accLL'])
    cv.iconbtn(mx, cy, 'undo', r=0, fill=None, fg=C['acc'])
    cv.t(mx, cy + 52, '아직 되돌릴 게 없어요', 15, '700', C['ink'], 'mm')
    cv.t(mx, cy + 76, '이 쪽을 연 뒤 한 일이 여기 쌓여요', 12, '400', C['mute'], 'mm')
    cv.t(mx, cy + 96, '쪽을 닫았다 열어도 30개까지 남아요', 12, '400', C['mute'], 'mm')
    cv.line([(x0 + 16, y0 + 256), (x1 - 16, y0 + 256)], '#F1EAEA', 1)
    cv.t(x0 + 20, y0 + 280, '두 손가락 톡 = 되돌리기', 12, '500', C['ink'], 'lm')
    cv.t(x0 + 20, y0 + 304, '세 손가락 톡 = 다시 하기', 12, '500', C['ink'], 'lm')



# ---------------- 12회차: 집중 모드·펜 묶음·날짜 이동·좁은 창의 상태 ----------------
@cscreen('상태_집중모드_시간다됨')
def c_focus_done(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    S0.st_focus(cv)
    cv.rect(14, 22, 200, 54, fill='#EFE3E0')
    cv.circle(30, 38, 6, C['acc'])
    cv.t(44, 38, '집중 25분 끝', 12, '700', C['acc2'], 'lm')
    cw = 520 if land else W - 48
    x0 = (W - cw) / 2
    y0 = 84
    cv.card(x0, y0, x0 + cw, y0 + 150, r=20, fill='#FFFFFF')
    cv.circle(x0 + 44, y0 + 46, 22, C['accLL'])
    cv.circle(x0 + 44, y0 + 46, 12, outline=C['acc'], w=2)
    cv.line([(x0 + 44, y0 + 46), (x0 + 44, y0 + 38)], C['acc'], 2)
    cv.line([(x0 + 44, y0 + 46), (x0 + 50, y0 + 50)], C['acc'], 2)
    cv.t(x0 + 80, y0 + 36, '25분 집중했어요', 16, '700', C['ink'], 'lm')
    cv.t(x0 + 80, y0 + 60, '소리 없이 알려요 · 쓰던 글씨는 그대로예요', 12, '400', C['mute'], 'lm')
    xx = x0 + 20
    for lab, prim in [('5분 더', False), ('5분 쉬기', False), ('집중 끝내기', True)]:
        xx = cv.pill(xx, y0 + 96, lab, 13, '700', C['ink'] if prim else '#F6F1F0', '#FFFFFF' if prim else C['ink'], h=36, padx=16) + 10
    cv.t(x0 + cw - 20, y0 + 114, '오늘 집중 2번 · 50분', 11, '500', C['mute'], 'rm')


@cscreen('상태_펜묶음고치기_빈묶음')
def c_penset_empty(cv):
    W, H = cv.W, cv.H
    s_daily(cv)
    x0, y0 = 200, 120
    pw = 520 if W > 1000 else 500
    cv.d.polygon(cv.p(352, y0, 364, y0 - 10, 376, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + pw, y0 + 430, r=20)
    cv.t(x0 + 20, y0 + 30, '펜 묶음', 16, '700', C['ink'], 'lm')
    cv.seg(x0 + pw - 220, y0 + 15, ['글쓰기', '꾸미기', '공부'], 2, h=30, size=12)
    cv.t(x0 + 20, y0 + 64, '"공부" 묶음이 비었어요 · 펜을 3개까지 넣을 수 있어요', 12, '500', C['acc2'], 'lm')
    for k in range(3):
        yy = y0 + 82 + k * 74
        cv.rect(x0 + 16, yy, x0 + pw - 16, yy + 62, fill='#FFFFFF', r=14)
        for xs in range(int(x0 + 22), int(x0 + pw - 22), 14):
            cv.line([(xs, yy), (xs + 7, yy)], '#D9C9CC', 1.3)
            cv.line([(xs, yy + 62), (xs + 7, yy + 62)], '#D9C9CC', 1.3)
        cv.line([(x0 + 16, yy + 8), (x0 + 16, yy + 54)], '#D9C9CC', 1.3)
        cv.line([(x0 + pw - 16, yy + 8), (x0 + pw - 16, yy + 54)], '#D9C9CC', 1.3)
        cv.circle(x0 + 50, yy + 31, 16, C['accLL'])
        cv.t(x0 + 50, yy + 31, '+', 18, '700', C['acc'], 'mm')
        cv.t(x0 + 78, yy + 31, f'{k + 1}번째 펜 넣기', 14, '500', C['ink'] if k == 0 else C['mute'], 'lm')
        if k == 0:
            cv.t(x0 + pw - 34, yy + 31, '지금 쓰는 볼펜 넣기 ›', 12, '700', C['acc'], 'rm')
    cv.t(x0 + 20, y0 + 330, '다른 묶음에서 가져오기', 12, '700', C['acc'], 'lm')
    for k, (nm, cols) in enumerate([('글쓰기', [C['ink'], C['yellow'], C['blue']]), ('꾸미기', [C['acc'], '#F2A7BE', C['green']])]):
        bx = x0 + 20 + k * ((pw - 40) / 3)
        cv.rect(bx, y0 + 346, bx + (pw - 40) / 3 - 10, y0 + 410, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.t(bx + 14, y0 + 366, nm + ' 복사', 13, '500', C['ink'], 'lm')
        for j, cc in enumerate(cols):
            cv.circle(bx + 20 + j * 20, y0 + 390, 7, cc)
    bx = x0 + 20 + 2 * ((pw - 40) / 3)
    cv.rect(bx, y0 + 346, bx + (pw - 40) / 3 - 10, y0 + 410, fill='#FBF7F6', r=12, outline='#EFE6E4')
    cv.t(bx + 14, y0 + 366, '펜 서랍', 13, '500', C['ink'], 'lm')
    cv.t(bx + 14, y0 + 390, '끌어서 넣기', 11, '400', C['mute'], 'lm')


@cscreen('상태_날짜이동_처음달')
def c_datejump_first(cv):
    s_daily(cv)
    x0, y0 = 40, 60
    cv.d.polygon(cv.p(120, y0, 132, y0 - 10, 144, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + 330, y0 + 382, r=20)
    cv.circle(x0 + 26, y0 + 30, 14, '#F6F1F0')
    cv.chev(x0 + 26, y0 + 30, 'l', 6, '#D3C7C9', 1.8)
    cv.t(x0 + 165, y0 + 30, '2024년 3월', 15, '700', C['ink'], 'mm')
    cv.chev(x0 + 304, y0 + 30, 'r', 6, C['ink'], 1.8)
    cw = 42
    for i, dn in enumerate(DOW):
        cv.t(x0 + 18 + i * cw + cw / 2, y0 + 64, dn, 11, '500', C['sun'] if i == 0 else C['sat'] if i == 6 else C['mute'], 'mm')
    first = 5  # 2024-03-01 금요일
    wrote = {11, 12, 13, 15, 18, 19, 20, 22, 25, 26, 27, 28}
    for d in range(1, 32):
        k = first + d - 1
        r, c = divmod(k, 7)
        cx, cy = x0 + 18 + c * cw + cw / 2, y0 + 92 + r * 36
        before = d < 11
        if d == 11:
            cv.circle(cx, cy, 15, C['accLL'], outline=C['acc'], w=1.4)
        if d in wrote:
            cv.circle(cx, cy + 12, 1.8, C['acc'])
        col = '#D3C7C9' if before else (C['sun'] if c == 0 else C['sat'] if c == 6 else C['ink'])
        cv.t(cx, cy, str(d), 13, '700' if d == 11 else '400', col, 'mm')
    by = y0 + 92 + 5 * 36 - 4
    cv.rect(x0 + 16, by, x0 + 314, by + 56, fill=C['accLL'], r=12)
    cv.t(x0 + 30, by + 19, '3월 11일에 처음 썼어요', 13, '700', C['acc2'], 'lm')
    cv.t(x0 + 30, by + 40, '이보다 앞으로는 넘어가지 않아요', 11, '400', C['mute'], 'lm')
    cv.pill(x0 + 18, y0 + 336, '첫 쪽 열기', 12, '700', C['ink'], '#FFFFFF', h=30)
    cv.pill(x0 + 116, y0 + 336, '오늘로', 12, '500', '#FFFFFF', h=30, outline='#E3DADA')
    cv.t(x0 + 312, y0 + 351, '점 = 쓴 날', 11, '400', C['mute'], 'rm')


@cscreen('상태_분할화면좁은창_오류띠')
def c_split_narrow_err(cv):
    W, H = cv.W, cv.H
    aw = 375 if W > 1000 else 320
    S0.other_app(cv, 0, W - aw - 10, H)
    S0.divider(cv, W - aw - 5, H)
    im = S0.compact_app(aw, H, narrow=True)
    cv.im.paste(im, (int((W - aw) * S), 0))
    cv.d = S0._Dr.Draw(cv.im)
    x0, x1 = W - aw + 10, W - 10
    y1 = H - 86
    y0 = y1 - 92
    cv.card(x0, y0, x1, y1, r=16, fill='#FFF8F6', outline=AO)
    spinner(cv, x0 + 22, y0 + 22, 7, AD)
    cv.t(x0 + 38, y0 + 22, '아직 저장하지 못했어요', 14, '700', AT, 'lm')
    cv.t(x0 + 38, y0 + 46, '저절로 다시 저장하는 중', 12, '500', AT, 'lm')
    cv.t(x0 + 38, y0 + 68, '쓴 글씨는 이 기기에 그대로 있어요', 12, '500', AT, 'lm')
    cv.t(x1 - 16, y0 + 22, '2번째', 11, '700', AT, 'rm')
    S0.note_card(cv, 24, H - 190, W - aw - 34, ['좁은 창에서도 오류 띠는 같은 색·같은 단계', '글이 길면 줄을 나눠 3줄까지', '아래 도구 막대 바로 위, 종이는 가리지 않게'], '좁은 창의 오류 1단계')


if __name__ == '__main__':
    OUTC = '/mnt/project-files/pencil-diary/screens/full/'
    names = sys.argv[1:] or list(REGC)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REGC[n](cv)
            cv.save(f'{OUTC}{n}_{suf}.png')
            print('ok', n, suf)
