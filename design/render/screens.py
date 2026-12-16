# 메뉴·페이지별 시안 이미지: 화면마다 가로 1194×834, 세로 834×1194 한 세트
import sys
sys.path.insert(0, '/mnt/project-files/pencil-diary/render')
from pd import *

OUT = '/mnt/project-files/pencil-diary/screens/full/'
SIZES = {'가로': (1194, 834), '세로': (834, 1194)}
REG = {}


def screen(name):
    def deco(fn):
        REG[name] = fn
        return fn
    return deco


# ---------------- 달력 보기 ----------------
@screen('달력_월')
def s_month(cv):
    W, H = cv.W, cv.H
    cal_header(cv, '월', '12', 'December', '2026')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    # A21 칸에 보이기
    cv.t(x0 + 18, y0 + 24, '칸에 보이기', 12, '500', C['mute'], 'lm')
    cv.seg(x0 + 92, y0 + 10, ['기록량', '기분', '없음'], 0, h=28, size=12)
    lx = x1 - 18
    for lab, a in [('많이', 3), ('조금', 1)]:
        lx = lx - cv.tw(lab, 11) - 4
        cv.t(lx, y0 + 24, lab, 11, '400', C['mute'], 'lm')
        lx -= 16
        cv.rect(lx, y0 + 18, lx + 12, y0 + 30, fill=['#FFFFFF', '#FBEEF1', '#F6DDE4', '#EFC6D2'][a], r=3, outline='#EADADD')
        lx -= 8
    gy = y0 + 46
    cw = (x1 - x0) / 7
    cv.line([(x0, gy + 36), (x1, gy + 36)], C['line'], 1)
    for i, dn in enumerate(DOW):
        cv.t(x0 + i * cw + 16, gy + 18, dn, 12, '500', C['sun'] if i == 0 else C['sat'] if i == 6 else C['mute'], 'lm')
    rh = (y1 - gy - 36) / 6
    shade = ['#FFFFFF', '#FDF4F6', '#F9E6EB', '#F3D3DD']
    for i, (dd, mm) in enumerate(dec_cells()):
        r, c = divmod(i, 7)
        cx0, cy0 = x0 + c * cw, gy + 36 + r * rh
        if mm == 12 and dd in REC and dd < 14:
            cv.rect(cx0 + 1, cy0 + 1, cx0 + cw - 1, cy0 + rh - 1, fill=shade[REC[dd]])
        if c:
            cv.line([(cx0, cy0), (cx0, cy0 + rh)], C['line'], 1)
        if r:
            cv.line([(x0, cy0), (x1, cy0)], C['line'], 1)
        col = C['sun'] if c == 0 or (dd == 25 and mm == 12) else C['sat'] if c == 6 else C['ink']
        if mm != 12:
            col = {C['sun']: '#EBA9A6', C['sat']: '#A9B9E8'}.get(col, '#B4A9AA')
        if dd == 14 and mm == 12:
            cv.circle(cx0 + 22, cy0 + 22, 15, C['acc'])
            cv.t(cx0 + 22, cy0 + 22, '14', 16, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx0 + 10, cy0 + 22, str(dd), 18, '500', col, 'lm')
        if c == 1:
            cv.t(cx0 + 44 if dd >= 10 else cx0 + 36, cy0 + 23, f'W{[49,50,51,52,53,1][r]}', 10, '500', C['faint'], 'lm')
        if dd == 25 and mm == 12:
            cv.t(cx0 + 40, cy0 + 23, '성탄절', 10, '500', C['sun'], 'lm')
        if mm == 12 and dd in MOOD and dd <= 14:
            cv.face(cx0 + cw - 16, cy0 + 20, 7, MOOD[dd], '#B36A82')
        if mm == 12 and dd in (9, 12, 14):
            cv.badge(cx0 + 8, cy0 + rh - 28, {9: '넘김 1', 12: '넘김 2', 14: '할 일 6'}[dd], '#FFFFFF' if dd != 14 else C['accL'], C['acc2'], 10)
        if mm == 12 and dd in (15, 18):
            cv.hand(cx0 + 10, cy0 + 34, {15: '치과 3시', 18: '친구 생일'}[dd], 19 if W > 1000 else 17, C['acc2'])


@screen('달력_주')
def s_week(cv):
    W, H = cv.W, cv.H
    cal_header(cv, '주', '51', 'Week', '2026 · 12월 14일 – 20일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    land = W > 1000
    days = [('MON · 월', 14), ('TUE · 화', 15), ('WED · 수', 16), ('THU · 목', 17), ('FRI · 금', 18), ('SAT · 토', 19), ('SUN · 일', 20)]
    if land:
        cols, rows = 7, 1
    else:
        cols, rows = 4, 2
    cw = (x1 - x0 - 20) / cols
    rhh = (y1 - y0 - 20) / rows
    notes = {14: ['블로그 마감', '치과 전화'], 15: ['치과 3시'], 17: ['보고서 회의'], 18: ['친구 생일', '케이크 픽업'], 20: ['대청소']}
    # A27 이번 주 목표 띠
    gy0 = y0 + 10
    cv.rect(x0 + 10, gy0, x1 - 10, gy0 + 46, fill=C['accLL'], r=12)
    cv.t(x0 + 26, gy0 + 23, '이번 주 목표', 12, '700', C['acc2'], 'lm')
    goals = [('블로그 글 2편', True), ('치과 다녀오기', False), ('대청소', False)]
    gx = x0 + 118
    gw = (x1 - 10 - gx - 10) / 3
    for k, (g, done) in enumerate(goals):
        bx = gx + k * gw
        cv.rect(bx + 4, gy0 + 15, bx + 20, gy0 + 31, fill=C['acc'] if done else '#FFFFFF', outline=C['acc'], r=4, w=1.4)
        if done:
            cv.t(bx + 12, gy0 + 23, '✓', 11, '700', '#FFFFFF', 'mm')
        cv.hand(bx + 28, gy0 + 6, g, 21, C['faint'] if done else C['ink'])
    y0 = gy0 + 56 - 10
    rhh = (y1 - y0 - 20) / rows
    hab = {14: [1, 1, 0], 15: [0, 0, 0], 16: [0, 0, 0], 17: [0, 0, 0], 18: [0, 0, 0], 19: [0, 0, 0], 20: [0, 0, 0]}
    for i, (lab, dd) in enumerate(days):
        r, c = divmod(i, cols)
        cx0 = x0 + 10 + c * cw
        cy0 = y0 + 10 + r * rhh
        today = dd == 14
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'] if today else None, outline=C['acc'] if today else '#EADFDF', w=1.4 if today else 1)
        # A27 습관 점 (물·운동·독서)
        for j, on in enumerate(hab[dd]):
            hx = cx0 + 14 + j * 16
            cv.circle(hx, cy0 + rhh - 16, 5, [C['blue'], C['green'], C['acc']][j] if on else None, outline=[C['blue'], C['green'], C['acc']][j], w=1.2)
        cv.t(cx0 + 64, cy0 + rhh - 16, '물·운동·독서' if (today and land) or (today and not land) else '', 9, '400', C['mute'], 'lm')
        cv.t(cx0 + 12, cy0 + 20, lab, 10, '700', C['acc'], 'lm')
        cv.t(cx0 + 12, cy0 + 50, str(dd), 32, 'serif', C['acc'] if today else C['sun'] if dd == 20 else C['ink'], 'lm')
        cv.t(cx0 + 12, cy0 + 78, '12월 · 오늘' if today else '12월', 11, '500' if today else '400', C['acc'] if today else C['mute'], 'lm')
        if dd in REC:
            cv.face(cx0 + cw - 20, cy0 + 22, 8, MOOD.get(dd, 1), '#B36A82')
        cv.line([(cx0, cy0 + 96), (cx0 + cw, cy0 + 96)], C['acc'] if today else C['line'], 2 if today else 1)
        ly = cy0 + 96
        k = 0
        while ly + 28 < cy0 + rhh - 30:
            ly += 28
            cv.line([(cx0 + 1, ly), (cx0 + cw - 1, ly)], '#F0E9E9', 1)
            if dd in notes and k < len(notes[dd]):
                cv.hand(cx0 + 10, ly - 26, notes[dd][k], 20, C['ink'] if k == 0 else C['acc2'])
            k += 1
    if not land:
        cx0 = x0 + 10 + 3 * cw
        cy0 = y0 + 10 + rhh
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rhh, fill=C['accLL'], outline='#EADFDF')
        cv.t(cx0 + 14, cy0 + 22, '이번 주 메모', 13, '700', C['acc2'], 'lm')
        cv.hand(cx0 + 14, cy0 + 44, '물 많이 마시기', 21)


@screen('달력_로드맵')
def s_roadmap(cv):
    W, H = cv.W, cv.H
    cal_header(cv, '로드맵', '2026', 'Roadmap', '한 해의 목표와 프로젝트')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.pill(x0 + 12, y0 + 14, '+ 로드맵 항목', 14, '500', C['nav'], C['ink'], h=38, r=10)
    cv.t(x0 + 160, y0 + 33, '막대를 누르면 고칠 수 있어요 · 같은 날이면 마일스톤 ◆', 12, '400', C['mute'], 'lm')
    gx0 = x0 + (170 if W > 1000 else 130)
    mw = (x1 - 16 - gx0) / 12
    hy = y0 + 70
    for m in range(12):
        cv.t(gx0 + m * mw + mw / 2, hy, f'{m+1}월', 11, '500', C['acc'] if m == 11 else C['mute'], 'mm')
        cv.line([(gx0 + m * mw, hy + 14), (gx0 + m * mw, y1 - 20)], '#F2ECEC', 1)
    tx = gx0 + 11 * mw + mw * 13 / 31
    cv.line([(tx, hy + 14), (tx, y1 - 20)], C['acc'], 1.5)
    cv.badge(tx - 20, hy + 16, '오늘', C['acc'], '#FFFFFF', 10)
    items = [('블로그 주 2회', 0, 11.9, C['acc'], 0.75), ('영어 회화', 2, 7.5, C['blue'], 1.0), ('이사 준비', 8, 10.2, C['green'], 0.5),
             ('건강검진', 4.4, 4.4, '#C46A2B', 1), ('여행 계획', 9.5, 11.5, '#8C6A4F', 0.25)]
    for i, (nm, a, b, col, pr) in enumerate(items):
        yy = hy + 46 + i * 54
        cv.t(x0 + 18, yy + 12, nm, 14, '500', C['ink'], 'lm')
        if a == b:
            cx = gx0 + a * mw
            cv.d.polygon(cv.p(cx, yy, cx + 11, yy + 12, cx, yy + 24, cx - 11, yy + 12), fill=col)
            continue
        xa, xb = gx0 + a * mw, gx0 + b * mw
        cv.rect(xa, yy, xb, yy + 24, fill='#FFFFFF', r=12, outline=col, w=1.5)
        cv.rect(xa, yy, xa + (xb - xa) * pr, yy + 24, fill=col, r=12)
        cv.t(xb + 8, yy + 12, f'{int(pr*100)}%', 11, '700', col, 'lm')
    # 고치기 창(1차 개선: 색 견본, 25% 단계, 삭제는 떨어뜨림)
    sx0 = x1 - (430 if W > 1000 else 410)
    sy0 = y1 - 290
    cv.card(sx0, sy0, x1 - 14, y1 - 14, r=18, fill=C['dlg'])
    cv.t(sx0 + 20, sy0 + 28, '항목 고치기 · 블로그 주 2회', 15, '700')
    cv.t(sx0 + 20, sy0 + 62, '색', 12, '500', C['mute'], 'lm')
    for k, col in enumerate([C['acc'], C['blue'], C['green'], '#C46A2B', '#8C6A4F', '#6B5A9E']):
        cv.circle(sx0 + 60 + k * 34, sy0 + 62, 12, col)
        if k == 0:
            cv.circle(sx0 + 60, sy0 + 62, 16, outline=C['ink'], w=1.5)
    cv.t(sx0 + 20, sy0 + 102, '진행률', 12, '500', C['mute'], 'lm')
    cv.seg(sx0 + 76, sy0 + 87, ['0', '25%', '50%', '75%', '100%'], 3, h=30, size=12)
    cv.t(sx0 + 20, sy0 + 142, '기간', 12, '500', C['mute'], 'lm')
    cv.pill(sx0 + 76, sy0 + 128, '1월 1일', 13, '500', '#FFFFFF', h=30, r=8, outline='#E3DADA')
    cv.t(sx0 + 172, sy0 + 142, '→', 13, '400', C['mute'], 'mm')
    cv.pill(sx0 + 188, sy0 + 128, '12월 28일', 13, '500', '#FFFFFF', h=30, r=8, outline='#E3DADA')
    cv.pill(sx0 + 20, y1 - 66, '항목 지우기', 13, '500', '#FFFFFF', C['sun'], h=36, outline='#F0C9C6')
    cv.pill(x1 - 160, y1 - 66, '취소', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    cv.pill(x1 - 94, y1 - 66, '저장', 13, '700', C['ink'], '#FFFFFF', h=36)


@screen('달력_연간')
def s_year(cv):
    W, H = cv.W, cv.H
    cal_header(cv, '연간', '2026', 'Calendar', '2026 · 대한민국 공휴일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.t(x0 + 12, y0 + 22, '빨간 날 = 공휴일 · 점 = 기록 있는 날 · 진한 칸 = 기록 많은 날', 12, '400', C['mute'], 'lm')
    import datetime
    hol = {(1, 1), (2, 16), (2, 17), (2, 18), (3, 1), (3, 2), (5, 5), (5, 24), (5, 25), (6, 3), (6, 6), (8, 15), (8, 17), (9, 24), (9, 25), (9, 26), (10, 3), (10, 5), (10, 9), (12, 25)}
    cols = 4 if W > 1000 else 3
    rows = 12 // cols
    mw = (x1 - x0 - 20) / cols
    mh = (y1 - y0 - 110) / rows
    for m in range(1, 13):
        r, c = divmod(m - 1, cols)
        mx, my = x0 + 10 + c * mw, y0 + 42 + r * mh
        e = cv.t(mx + 8, my + 10, str(m), 16, '700', C['acc'], 'lm')
        e = cv.t(e + 2, my + 11, '월', 11, '700', C['acc'], 'lm')
        cv.t(e + 6, my + 12, datetime.date(2026, m, 1).strftime('%B'), 10, '400', C['mute'], 'lm')
        cw = (mw - 16) / 7
        ch = min(24, (mh - 44) / 6.4)
        for k, dn in enumerate(DOW):
            cv.t(mx + 8 + k * cw + cw / 2, my + 30, dn, 9, '500', C['sun'] if k == 0 else C['sat'] if k == 6 else C['mute'], 'mm')
        first = (datetime.date(2026, m, 1).weekday() + 1) % 7
        nd = (datetime.date(2026 + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
        for dd in range(1, nd + 1):
            i = first + dd - 1
            rr, cc = divmod(i, 7)
            cx, cy = mx + 8 + cc * cw + cw / 2, my + 46 + rr * ch
            h_ = (m, dd) in hol
            if h_:
                cv.circle(cx, cy, ch / 2 - 1, '#F7E1E1')
            if m == 12 and dd == 14:
                cv.circle(cx, cy, ch / 2 - 1, outline=C['acc'], w=1.5)
            if m == 12 and dd in REC and dd < 14 and REC[dd] >= 2:
                cv.circle(cx, cy + ch / 2 - 3, 1.6, C['acc'])
            col = C['sun'] if cc == 0 or h_ else C['sat'] if cc == 6 else C['ink']
            cv.t(cx, cy, str(dd), 11, '700' if h_ else '400', col, 'mm')
    by = y1 - 54
    cv.line([(x0 + 10, by), (x1 - 10, by)], C['line'], 1)
    hl = ['12.25 금 · 성탄절', '1.1 목 · 신정 (2027)', '2.6~2.9 · 설날 (2027)']
    xx = x0 + 14
    for s in hl:
        xx = cv.t(xx, by + 26, s, 12, '500', C['ink'], 'lm') + 26
    cv.t(x1 - 16, by + 26, '공휴일 모두 보기 ›', 12, '700', C['acc'], 'rm')


@screen('달력_회고')
def s_review(cv):
    # A10: 이날의 지난 기록 · 오늘의 한 줄 · 이달 돌아보기 (빈 날을 탓하지 않음)
    W, H = cv.W, cv.H
    cal_header(cv, '회고', '51', 'Weekly Review', '2026 · 12월 14일 – 20일')
    x0, y0, x1, y1 = 16, 76, W - 16, H - 16
    cv.card(x0, y0, x1, y1)
    cv.seg(x0 + 12, y0 + 12, ['주간', '월간'], 1, h=32, size=13)
    land = W > 1000
    if land:
        A = (x0 + 16, y0 + 60, x0 + 16 + (x1 - x0 - 48) * 0.42, y1 - 16)
        B = (A[2] + 16, y0 + 60, x1 - 16, y0 + 60 + 230)
        Cc = (A[2] + 16, B[3] + 16, x1 - 16, y1 - 16)
    else:
        A = (x0 + 16, y0 + 60, x1 - 16, y0 + 60 + 330)
        B = (x0 + 16, A[3] + 16, x1 - 16, A[3] + 16 + 230)
        Cc = (x0 + 16, B[3] + 16, x1 - 16, y1 - 16)
    # 이날의 지난 기록
    by = box(cv, *A, '이날의 지난 기록', '12월 14일')
    for i, (yr, txt, mood) in enumerate([('1년 전 · 2025', '첫 눈! 퇴근길에 붕어빵', 0), ('2년 전 · 2024', '이사 박스 20개 정리 끝', 1)]):
        yy = by + 16 + i * 140
        cv.rect(A[0] + 14, yy, A[2] - 14, yy + 124, fill='#FFFDFB', r=12, outline='#EFE6E4')
        cv.t(A[0] + 28, yy + 20, yr, 12, '700', C['acc'], 'lm')
        cv.face(A[2] - 36, yy + 20, 9, mood, '#B36A82')
        cv.hand(A[0] + 28, yy + 36, txt, 24)
        for k in range(3):
            cv.line([(A[0] + 28, yy + 84 + k * 12), (A[0] + 28 + (A[2] - A[0] - 80) * [0.9, 0.7, 0.4][k], yy + 84 + k * 12)], '#E5DCDC', 3)
    # 오늘의 한 줄
    by = box(cv, *B, '오늘의 한 줄', '질문 바꾸기 ›')
    cv.t(B[0] + 20, by + 30, '이번 주에 나를 웃게 한 일은?', 16, '500', C['ink'], 'lm')
    cv.rect(B[0] + 18, by + 56, B[2] - 18, by + 150, fill='#FFFFFF', r=12, outline='#EADFDF')
    cv.hand(B[0] + 32, by + 66, '동생이 보낸 고양이 사진', 26, C['blue'])
    cv.t(B[2] - 28, by + 136, '펜으로 써요', 11, '400', C['faint'], 'rm')
    # 이달 돌아보기
    by = box(cv, *Cc, '이달 돌아보기 · 12월', '쓴 날만 칠해요')
    cw = min(30, (Cc[2] - Cc[0] - 40) / 7)
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        r, c = divmod(i, 7)
        if mm != 12:
            continue
        cx, cy = Cc[0] + 26 + c * cw + cw / 2, by + 24 + r * (cw - 2)
        if dd in REC and dd <= 14 and REC[dd]:
            cv.circle(cx, cy, cw / 2 - 2, ['#FFFFFF', '#F9E2E8', '#F1C5D2', '#E39AB0'][REC[dd]])
        cv.t(cx, cy, str(dd), 10, '500', C['ink'] if dd <= 14 else C['faint'], 'mm')
    sx = Cc[0] + 40 + 7 * cw
    stats = [('쓴 날', '12일'), ('끝낸 할 일', '31개'), ('자주 고른 기분', '보통')]
    for i, (a, b) in enumerate(stats):
        cv.t(sx, by + 22 + i * 40, a, 12, '400', C['mute'], 'lm')
        cv.t(sx, by + 40 + i * 40, b, 17, '700', C['ink'], 'lm')
    cv.t(Cc[0] + 26, Cc[3] - 22, '쉬어 간 날도 기록이에요. 다음 주도 쓰고 싶은 날만 써요.', 12, '400', C['mute'], 'lm')


# ---------------- 플래너 쪽 ----------------
def planner_page(cv, active):
    W, H = cv.W, cv.H
    planner_bar(cv, active)
    toolbar(cv, 62)
    land = W > 1000
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    return px0, 126, px1


@screen('플래너_데일리')
def s_daily(cv, carry=False):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '데일리')
    if land:
        daily_paper(cv, px0, py0, px1, H + 600, carry=carry)
        side_arrows(cv, py0, H, px0, px1)
    else:
        daily_paper(cv, px0, py0, px1, H + 600, carry=carry)
        # 세로: 아래쪽 쪽 넘김 막대
        cv.rect(W / 2 - 150, H - 58, W / 2 + 150, H - 16, fill='#FFFFFF', r=21)
        cv.chev(W / 2 - 126, H - 37, 'l', 6, C['acc'], 2)
        cv.chev(W / 2 + 126, H - 37, 'r', 6, C['acc'], 2)
        cv.t(W / 2, H - 37, '13일   ·   12월 14일   ·   15일', 13, '500', C['ink'], 'mm')
    if carry:
        bw = min(520, px1 - px0 - 80)
        bx0, by0 = (W - bw) / 2, H - (130 if not land else 70)
        cv.card(bx0, by0, bx0 + bw, by0 + 46, r=23, fill=C['ink'])
        cv.t(bx0 + 20, by0 + 23, '어제 못 한 일 1개를 오늘로 가져왔어요', 13, '500', '#FFFFFF', 'lm')
        cv.pill(bx0 + bw - 120, by0 + 8, '어제로 돌리기', 12, '700', '#FFFFFF', C['ink'], h=30)


@screen('플래너_월간계획')
def s_mplan(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '월간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 56, '12', 64, 'serif', C['acc'], 'lm')
    cv.t(L + 86, py0 + 40, 'December 2026', 26, 'serifi', C['ink'], 'lm')
    cv.t(L + 88, py0 + 72, '월간 계획', 14, '500', C['mute'], 'lm')
    xx = R
    for w in ['W53', 'W52', 'W51', 'W50', 'W49']:
        xx = xx - cv.tw(w, 11, '700') - 18
        cv.pill(xx, py0 + 40, w, 11, '700', C['accL'] if w == 'W51' else '#F6F1F0', C['acc2'], h=24, padx=9)
        xx -= 6
    gy = py0 + 108
    cw = (R - L) / 7
    cv.rect(L, gy, R, gy + 28, fill=C['accLL'])
    for i, dn in enumerate(DOW):
        cv.t(L + i * cw + cw / 2, gy + 14, dn, 12, '700', C['sun'] if i == 0 else C['sat'] if i == 6 else C['acc2'], 'mm')
    rh = (H - 40 - gy - 28) / 6
    plans = {1: '월세', 4: '보고서 1차', 15: '치과 3시', 18: '친구 생일', 22: '연차', 25: '파티', 31: '한 해 정리'}
    for i, (dd, mm) in enumerate(dec_cells()):
        r, c = divmod(i, 7)
        cx0, cy0 = L + c * cw, gy + 28 + r * rh
        cv.rect(cx0, cy0, cx0 + cw, cy0 + rh, outline='#EDE5E5')
        col = C['sun'] if c == 0 or (dd == 25 and mm == 12) else C['sat'] if c == 6 else C['ink']
        if mm != 12:
            col = '#C9BFC0'
        if dd == 14 and mm == 12:
            cv.circle(cx0 + 16, cy0 + 16, 11, C['acc'])
            cv.t(cx0 + 16, cy0 + 16, '14', 11, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx0 + 8, cy0 + 16, str(dd), 12, '500', col, 'lm')
        if mm == 12 and dd in plans:
            cv.hand(cx0 + 8, cy0 + 26, plans[dd], 19 if land else 17, C['acc2'] if dd in (15, 18, 25) else C['ink'])


@screen('플래너_주간플래너')
def s_wplan(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '주간')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 34, px1 - 34
    cv.t(L, py0 + 46, 'WEEK', 14, '700', C['mute'], 'lm', sp=2)
    cv.t(L + 70, py0 + 50, '51', 44, 'serif', C['acc'], 'lm')
    cv.t(L, py0 + 86, 'December 14 — December 20, 2026', 14, 'serifi', C['ink'], 'lm')
    mini_month(cv, R - 7 * 24, py0 + 30, 24, 10)
    cv.rect(R - 7 * 24, py0 + 30 + 21 * 2 + 10, R, py0 + 30 + 21 * 3 + 10, outline=C['acc'], r=10)
    top = py0 + 130
    lw = (R - L) * (0.34 if land else 0.4)
    by = box(cv, L, top, L + lw, top + 230, '이번 주 목표')
    goals = [('블로그 글 2개', True), ('치과 다녀오기', False), ('운동 3번', False), ('', False), ('', False)]
    for i, (g, dn) in enumerate(goals):
        y = by + 22 + i * 36
        todo_row(cv, L, y, L + lw, g, 2 if dn else 0) if g else cv.rect(L + 18, y - 9, L + 36, y + 9, outline='#B9AEAE', w=1.4, r=4)
    hy = top + 246
    by = box(cv, L, hy, L + lw, hy + 190, '습관 · 이번 주')
    for i, hb in enumerate(['물 8잔', '운동', '독서']):
        y = by + 26 + i * 46
        cv.t(L + 16, y, hb, 13, '500', C['ink'], 'lm')
        step = (lw - 96) / 7
        for k in range(7):
            cx = L + 84 + k * step + step / 2
            stt = [[2, 2, 1, 2, 0, 0, 0], [2, 0, 3, 2, 0, 0, 0], [2, 2, 2, 2, 0, 0, 0]][i][k] if k < 1 else [2, 0, 3, 0, 0, 0, 0][k] if i == 1 else 2 if k == 0 else 0
            if k == 0:
                cv.circle(cx, y, 9, C['acc'])
            elif stt == 3:
                cv.circle(cx, y, 9, outline='#B9AEAE', w=1)
            else:
                cv.circle(cx, y, 9, outline='#D9CCCC', w=1.2)
            cv.t(cx, y + 18, '월화수목금토일'[k], 9, '400', C['faint'], 'mm')
    rx0 = L + lw + 18
    dh = (H - 40 - top) / (4 if land else 7)
    if land:
        cw = (R - rx0) / 2
        cells = [(rx0 + (i % 2) * cw, top + (i // 2) * dh) for i in range(8)]
    else:
        cw = R - rx0
        cells = [(rx0, top + i * dh) for i in range(7)]
    names = ['14 월요일', '15 화요일', '16 수요일', '17 목요일', '18 금요일', '19 토요일', '20 일요일', '메모']
    plans = {0: '블로그 마감', 1: '치과 3시', 3: '보고서 회의', 4: '친구 생일'}
    for i, (cx0, cy0) in enumerate(cells[:len(names) if land else 7]):
        cv.rect(cx0 + 4, cy0, cx0 + cw - 4, cy0 + dh - 8, outline='#EADFDF', r=10)
        cv.t(cx0 + 16, cy0 + 16, names[i], 13, '700', C['acc'] if i == 0 else C['sun'] if i == 6 else C['acc2'], 'lm')
        for k in range(1, int((dh - 30) // 26) + 1):
            cv.line([(cx0 + 14, cy0 + 22 + k * 26), (cx0 + cw - 14, cy0 + 22 + k * 26)], '#F0E9E9', 1)
        if i in plans:
            cv.hand(cx0 + 16, cy0 + 24, plans[i], 21)


HABITS = [('물 8잔', 11, 0.73), ('운동 30분', 4, 0.55), ('독서 20쪽', 7, 0.64), ('일기', 14, 0.93), ('영어 단어', 2, 0.36)]


def habit_state(h, d):
    if d > 14:
        return -1
    pat = [[2, 2, 2, 1, 2, 2, 2, 2, 0, 2, 2, 2, 2, 2], [2, 0, 2, 1, 0, 2, 1, 0, 2, 2, 1, 2, 2, 2], [2, 2, 0, 2, 1, 2, 0, 2, 2, 2, 1, 2, 2, 2],
           [2] * 14, [0, 2, 0, 1, 2, 0, 0, 2, 0, 1, 2, 0, 2, 2]][h]
    return pat[d - 1]


@screen('플래너_습관트래커')
def s_habit(cv):
    # A9 원형 진행·연속 일수, A18 완료·쉬는 날·안 함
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
        lx -= cv.tw(lab, 12) + 6
        cv.t(lx, py0 + 74, lab, 12, '400', C['mute'], 'lm')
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
    days = 31 if land else 16
    nameW = 180 if land else 170
    dw = (R - L - nameW) / days
    rad = min(dw / 2 - 2, 10)
    for d in range(1, days + 1):
        cx = L + nameW + (d - 1) * dw + dw / 2
        wd = (d + 1) % 7
        if wd in (0, 6):
            cv.rect(cx - dw / 2, top - 4, cx + dw / 2, top + 30 + len(HABITS) * 64, fill='#FBF1F3')
        cv.t(cx, top + 10, str(d), 10, '700' if d == 14 else '400', C['acc'] if d == 14 else C['mute'], 'mm')
        cv.t(cx, top + 24, DOW[wd], 8, '400', C['faint'], 'mm')
    for h, (nm, streak, pr) in enumerate(HABITS):
        y = top + 64 + h * 64
        # 원형 진행
        cv.circle(L + 22, y, 19, outline='#F0E3E6', w=4)
        cv.d.arc(cv.p(L + 3, y - 19, L + 41, y + 19), -90, -90 + 360 * pr, fill=C['acc'], width=4 * S)
        cv.t(L + 22, y, f'{int(pr*100)}', 11, '700', C['acc2'], 'mm')
        cv.t(L + 52, y - 9, nm, 14, '500', C['ink'], 'lm')
        cv.t(L + 52, y + 11, f'연속 {streak}일', 11, '700' if streak >= 7 else '400', C['acc'] if streak >= 7 else C['mute'], 'lm')
        for d in range(1, days + 1):
            cx = L + nameW + (d - 1) * dw + dw / 2
            s = habit_state(h, d)
            if s == 2:
                cv.circle(cx, y, rad, C['acc'] if d != 14 else C['acc2'])
                if d == 14 and h == 3:
                    cv.circle(cx, y, rad + 6, outline=C['accL'], w=2)
            elif s == 1:
                cv.circle(cx, y, rad, outline=C['acc'], w=1.2)
                cv.line([(cx - rad / 2, y), (cx + rad / 2, y)], C['acc'], 1.2)
            elif s == 0:
                cv.circle(cx, y, rad, outline='#D6C9C9', w=1.2)
            else:
                cv.circle(cx, y, rad, outline='#EFE7E7', w=1)
        cv.line([(L, y + 32), (R, y + 32)], '#F3EDED', 1)
    ny = top + 64 + len(HABITS) * 64
    cv.pill(L, ny, '+ 습관 추가', 13, '500', C['nav'], h=34, r=10)
    cv.t(L + 120, ny + 17, '꾹 누르면 쉬는 날. 쉬는 날은 연속 기록이 끊기지 않아요', 12, '400', C['mute'], 'lm')
    if not land:
        cv.t(R, top - 20, '1 ~ 16일 · 옆으로 밀면 17 ~ 31일 ›', 11, '500', C['acc'], 'rm')


@screen('플래너_할일')
def s_todo(cv):
    # A12 할 일 3단계 · 내일로 · 넘어온 일
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '할 일')
    cv.card(px0, py0, px1, H + 20, r=0)
    L, R = px0 + 30, px1 - 30
    cv.t(L, py0 + 40, 'TO DO LIST', 13, '700', C['mute'], 'lm', sp=2)
    cv.t(L, py0 + 74, '할 일 목록', 26, '700', C['ink'], 'lm')
    ex = cv.t(L + 140, py0 + 76, '2026. 12. 14', 16, 'serifi', C['mute'], 'lm')
    cv.t(ex + 6, py0 + 76, '(월)', 14, '400', C['mute'], 'lm')
    cv.seg(R - 250, py0 + 56, ['전체', '진행 중', '넘어온 일'], 0, h=32, size=12)
    hy = py0 + 110
    cv.rect(L, hy, R, hy + 34, fill=C['accLL'], r=8)
    cols = [('상태', L + 14), ('할 일', L + 90), ('중요도', R - (300 if land else 250)), ('기한', R - (190 if land else 160)), ('', R - 96)]
    for nm, x in cols:
        cv.t(x, hy + 17, nm, 12, '700', C['acc2'], 'lm')
    rows = [('블로그 글 마무리', 2, 3, '오늘', None), ('치과 예약 전화', 1, 2, '오늘', None), ('택배 반품 접수', 0, 2, '12/15', '어제에서'),
            ('운동 30분', 0, 1, '오늘', None), ('장보기 목록 정리', 0, 1, '12/16', None), ('보고서 표 고치기', 3, 3, '12/15', None),
            ('연말 카드 쓰기', 0, 2, '12/20', '지난주에서'), ('책 반납', 2, 1, '12/13', None)]
    for i, (tx, st, imp, due, tag) in enumerate(rows):
        y = hy + 60 + i * 52
        todo_row(cv, L - 4, y, R - 110, tx, st, tag)
        cv.t(L + 34, y + 20, ['할 일', '진행 중', '완료', '내일로'][st], 9, '500', C['faint'], 'lm') if False else None
        for k in range(3):
            cx = cols[2][1] + 8 + k * 18
            cv.circle(cx, y, 6, C['acc'] if k < imp else None, outline=C['acc'] if k >= imp else None, w=1.1)
        cv.t(cols[3][1], y, due, 13, '500', C['acc'] if due == '오늘' else C['ink'], 'lm')
        if st in (0, 1):
            cv.pill(R - 96, y - 14, '내일로', 11, '500', '#F6F1F0', C['mute'], h=28, padx=10)
    fy = hy + 60 + len(rows) * 52 - 6
    cv.rect(L, fy, R, fy + 44, fill='#FFFDFB', r=10, outline='#EFE6E4')
    cv.t(L + 16, fy + 22, '못 끝낸 일은 다음 날 아침 자동으로 넘어가요 · 설정 › 쓰기에서 끄기', 12, '400', C['mute'], 'lm')


# ---------------- 공통: 어둡게 덮기 ----------------
from PIL import Image as _Im, ImageDraw as _Dr


def dim(cv, a=0.32, col='#2A2224'):
    ov = _Im.new('RGB', cv.im.size, col)
    cv.im = _Im.blend(cv.im, ov, a)
    cv.d = _Dr.Draw(cv.im)


def field(cv, x0, y, x1, label, value, sub=None):
    cv.t(x0, y, label, 14, '500', C['ink'], 'lm')
    if sub:
        cv.t(x0, y + 20, sub, 11, '400', C['mute'], 'lm')
    if value is True or value is False:
        cv.toggle(x1 - 44, y - 13, value)
    elif isinstance(value, list):
        wd = sum(cv.tw(s, 12, '500') + 24 for s in value[0]) + 8
        cv.seg(x1 - wd, y - 15, value[0], value[1], h=30, size=12)
    elif value:
        cv.t(x1, y, value, 13, '500', C['mute'], 'rm')


SET_TABS = ['디자인', '쓰기', '구글 계정', '반복 할 일', '저장·백업', '휴지통', '도움말·진단']


def settings_shell(cv, tab):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    dim(cv)
    dw, dh = (860, 680) if land else (760, 860)
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    x1, y1 = x0 + dw, y0 + dh
    cv.card(x0, y0, x1, y1, r=24, fill=C['dlg'])
    cv.t(x0 + 28, y0 + 34, '설정', 22, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 36, y0 + 36, 'x', r=18, fill='#FFFFFF')
    # A13: 백업 상태 첫 줄 (모든 탭 위)
    cv.rect(x0 + 24, y0 + 64, x1 - 24, y0 + 104, fill='#FFF6E5', r=12, outline='#F1DDB0')
    cv.circle(x0 + 44, y0 + 84, 5, '#D99A2B')
    cv.t(x0 + 58, y0 + 84, '이 기기에만 저장 · 마지막 백업 3일 전 · 구글 연결 안 됨', 13, '500', '#7A5410', 'lm')
    cv.pill(x1 - 150, y0 + 70, '지금 백업', 12, '700', C['ink'], '#FFFFFF', h=28)
    ty = y0 + 124
    tw_ = 170 if land else 150
    for i, tb in enumerate(SET_TABS):
        yy = ty + i * 46
        if tb == tab:
            cv.rect(x0 + 16, yy, x0 + 16 + tw_, yy + 38, fill='#FFFFFF', r=12)
            cv.rect(x0 + 16, yy + 9, x0 + 19, yy + 29, fill=C['acc'], r=1.5)
        cv.t(x0 + 34, yy + 19, tb, 14, '700' if tb == tab else '500', C['ink'] if tb == tab else C['mute'], 'lm')
        if tb == '휴지통':
            cv.badge(x0 + 16 + tw_ - 36, yy + 9, '3', C['accL'], C['acc2'], 10)
    cx0 = x0 + 32 + tw_
    cv.line([(cx0 - 12, ty), (cx0 - 12, y1 - 24)], C['line'], 1)
    return cx0 + 8, ty, x1 - 28, y1 - 24


def group(cv, x0, y, x1, title, n):
    cv.t(x0, y + 8, title, 12, '700', C['acc'], 'lm')
    cv.card(x0, y + 22, x1, y + 22 + n * 56, r=14, shadow=False, outline='#EFE6E4')
    for k in range(1, n):
        cv.line([(x0 + 16, y + 22 + k * 56), (x1 - 16, y + 22 + k * 56)], '#F1EAEA', 1)
    return [y + 22 + k * 56 + 28 for k in range(n)]


@screen('설정_디자인')
def st_design(cv):
    x0, y0, x1, y1 = settings_shell(cv, '디자인')
    rows = group(cv, x0, y0, x1, '모양', 4)
    cv.t(x0 + 16, rows[0], '주제 색', 14, '500', C['ink'], 'lm')
    for k, col in enumerate([C['acc'], '#3E63C9', '#3D8B5A', '#8C6A4F', '#6B5A9E']):
        cx = x1 - 30 - (4 - k) * 34
        cv.circle(cx, rows[0], 12, col)
        if k == 0:
            cv.circle(cx, rows[0], 16, outline=C['ink'], w=1.5)
    field(cv, x0 + 16, rows[1], x1 - 16, '바탕', [['점', '줄', '민무늬'], 0])
    field(cv, x0 + 16, rows[2], x1 - 16, '밝기', [['밝게', '어둡게', '기기 따라'], 2])
    field(cv, x0 + 16, rows[3], x1 - 16, '글자 크기', [['작게', '보통', '크게'], 1])
    rows = group(cv, x0, rows[3] + 44, x1, '달력', 3)
    field(cv, x0 + 16, rows[0], x1 - 16, '주 시작', [['일', '월'], 0])
    field(cv, x0 + 16, rows[1], x1 - 16, '월 칸에 보이기', [['기록량', '기분', '없음'], 0], None)
    field(cv, x0 + 16, rows[2], x1 - 16, '공휴일 보이기', True)
    py = rows[2] + 48
    cv.t(x0, py, '미리 보기', 12, '700', C['acc'], 'lm')
    cv.card(x0, py + 14, x1, py + 104, r=14, shadow=False, outline='#EFE6E4')
    for k, (dd, rc) in enumerate([(12, 0), (13, 1), (14, 2), (15, 0), (16, 0)]):
        cx = x0 + 20 + k * ((x1 - x0 - 40) / 5)
        cv.rect(cx, py + 28, cx + (x1 - x0 - 60) / 5, py + 90, fill=['#FFFFFF', '#FDF4F6', '#F9E6EB'][rc], r=8, outline='#EFE6E4')
        if dd == 14:
            cv.circle(cx + 18, py + 44, 11, C['acc'])
            cv.t(cx + 18, py + 44, '14', 11, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx + 10, py + 44, str(dd), 15, '500', C['ink'], 'lm')


def write_shell(cv, sub):
    x0, y0, x1, y1 = settings_shell(cv, '쓰기')
    cv.seg(x0, y0, ['펜·손바닥', '쓰기 도우미'], sub, h=32, size=13)
    return x0, y0 + 44, x1, y1


def three(cv, x0, y, x1, label, items, sel, sub=None):
    field(cv, x0, y - (8 if sub else 0), x1, label, [items, sel], sub)


@screen('설정_쓰기')
def st_write(cv):
    # A24 펜 반응·손바닥 무시 (Pen6과 같은 항목) + 시험 종이
    land = cv.W > 1000
    x0, y0, x1, y1 = write_shell(cv, 0)
    lx1 = x0 + (x1 - x0) * (0.6 if land else 1)
    rows = group(cv, x0, y0, lx1, '펜', 1)
    three(cv, x0 + 16, rows[0], lx1 - 16, '필압 반응', ['약하게', '보통', '강하게'], 1)
    rows = group(cv, x0, rows[0] + 40, lx1, '손바닥', 3)
    field(cv, x0 + 16, rows[0] - 8, lx1 - 16, '펜슬로만 쓰기', True, '손가락은 넘기기·고르기만')
    three(cv, x0 + 16, rows[1], lx1 - 16, '손 놓는 쪽', ['오른손', '왼손'], 0)
    three(cv, x0 + 16, rows[2], lx1 - 16, '무시 강도', ['약하게', '보통', '강하게'], 1)
    if land:
        tx0, ty0, tx1, ty1 = lx1 + 16, y0 + 22, x1, y1 - 10
    else:
        tx0, ty0, tx1, ty1 = x0, rows[2] + 52, x1, min(y1 - 10, rows[2] + 330)
    cv.t(tx0, ty0 - 14, '시험 종이', 12, '700', C['acc'], 'lm')
    cv.rect(tx0, ty0, tx1, ty1, fill='#FFFFFF', r=12, outline='#EFE6E4')
    for yy in range(int(ty0 + 40), int(ty1 - 10), 34):
        cv.line([(tx0 + 12, yy), (tx1 - 12, yy)], '#F1ECEC', 1)
    cv.hand(tx0 + 18, ty0 + 12, '가나다 abc', 30)
    cv.hand(tx0 + 18, ty0 + 46, '손 올리고 써 보기', 28, C['blue'])
    cv.d.ellipse(cv.p(tx1 - 110, ty1 - 90, tx1 - 30, ty1 - 30), fill='#F6E9EC')
    cv.t(tx1 - 70, ty1 - 60, '손바닥', 11, '500', C['acc2'], 'mm')
    cv.t(tx0 + 14, ty1 - 18, '손바닥이 닿은 자리에 점이 안 생기면 성공', 11, '400', C['mute'], 'lm')


@screen('설정_쓰기도우미')
def st_write2(cv):
    # 3차: 지우개 내 글씨만(A15) · 자동 넘김(A12) · 3줄 질문(A19) · 쉬는 날(A18) · 원 다듬기
    x0, y0, x1, y1 = write_shell(cv, 1)
    rows = group(cv, x0, y0, x1, '쓰기 도우미', 5)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '지우개는 내 글씨만', True, '칸·줄·도장은 남겨요')
    field(cv, x0 + 16, rows[1] - 8, x1 - 16, '못 끝낸 일 자동 넘기기', True, '아침에 한 번, "어제에서" 표시')
    field(cv, x0 + 16, rows[2] - 8, x1 - 16, '아침·저녁 3줄 질문', True, '데일리에 흐리게 보여요')
    field(cv, x0 + 16, rows[3] - 8, x1 - 16, '습관 쉬는 날', True, '꾹 누르면 쉬는 날, 연속은 이어져요')
    field(cv, x0 + 16, rows[4] - 8, x1 - 16, '원 다듬기', False, '동그라미를 그리고 멈추면 반듯하게')
    rows2 = group(cv, x0, rows[4] + 40, x1, '형광펜', 1)
    field(cv, x0 + 16, rows2[0], x1 - 16, '형광펜 직선 맞춤', True)


@screen('설정_구글계정')
def st_google(cv):
    x0, y0, x1, y1 = settings_shell(cv, '구글 계정')
    rows = group(cv, x0, y0, x1, '연결', 1)
    cv.circle(x0 + 34, rows[0], 14, '#EEE6E6')
    cv.t(x0 + 58, rows[0] - 8, '연결 안 됨', 14, '500', C['ink'], 'lm')
    cv.t(x0 + 58, rows[0] + 11, '연결하면 구글 캘린더 일정을 달력에 보여 줘요', 11, '400', C['mute'], 'lm')
    cv.pill(x1 - 108, rows[0] - 16, '연결하기', 13, '700', C['ink'], '#FFFFFF', h=32)
    rows = group(cv, x0, rows[0] + 44, x1, '가져오기', 3)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '일정을 달력에 보이기', True, '연결한 뒤에 켜져요')
    field(cv, x0 + 16, rows[1] - 8, x1 - 16, '새 일정 자동 등록', False, '처음엔 꺼 둬요. 켜면 펜으로 쓴 일정이 구글에도 들어가요')
    field(cv, x0 + 16, rows[2], x1 - 16, '보일 캘린더', '연결 후 고르기')
    cv.t(x0, rows[2] + 50, '연결은 언제든 끊을 수 있고, 끊어도 이 기기 기록은 그대로예요.', 12, '400', C['mute'], 'lm')


@screen('설정_반복할일')
def st_repeat(cv):
    x0, y0, x1, y1 = settings_shell(cv, '반복 할 일')
    rows = group(cv, x0, y0, x1, '만들 때', 2)
    field(cv, x0 + 16, rows[0], x1 - 16, '오늘 할 일에 넣는 때', [['아침', '전날 밤'], 0])
    field(cv, x0 + 16, rows[1], x1 - 16, '넘긴 일 알림', [['띠로', '안 보기'], 0])
    cv.t(x0, rows[1] + 50, '반복 할 일', 12, '700', C['acc'], 'lm')
    items = [('물 8잔', '매일'), ('운동 30분', '월·수·금'), ('블로그 글', '화·토'), ('월세', '매달 1일')]
    ly = rows[1] + 64
    cv.card(x0, ly, x1, ly + len(items) * 56, r=14, shadow=False, outline='#EFE6E4')
    for k, (nm, when) in enumerate(items):
        yy = ly + 28 + k * 56
        if k:
            cv.line([(x0 + 16, yy - 28), (x1 - 16, yy - 28)], '#F1EAEA', 1)
        cv.rect(x0 + 16, yy - 9, x0 + 34, yy + 9, outline='#B9AEAE', w=1.4, r=4)
        cv.t(x0 + 46, yy, nm, 14, '500', C['ink'], 'lm')
        cv.pill(x1 - 30 - cv.tw(when, 12, '500') - 28, yy - 14, when, 12, '500', C['accLL'], C['acc2'], h=28)
        cv.t(x1 - 22, yy, '⋯', 14, '700', C['faint'], 'mm')
    cv.pill(x0, ly + len(items) * 56 + 14, '+ 반복 할 일 추가', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')


@screen('설정_저장백업')
def st_backup(cv):
    # A13: 백업 상태를 먼저 보이기
    x0, y0, x1, y1 = settings_shell(cv, '저장·백업')
    cv.card(x0, y0 + 8, x1, y0 + 150, r=16, shadow=False, outline='#F1DDB0', fill='#FFFBF2')
    cv.t(x0 + 20, y0 + 38, '마지막 백업 · 12월 11일 밤 10:12', 16, '700', C['ink'], 'lm')
    cv.t(x0 + 20, y0 + 64, '그 뒤에 쓴 페이지 9장은 이 기기에만 있어요', 13, '400', '#7A5410', 'lm')
    cv.rect(x0 + 20, y0 + 84, x1 - 20, y0 + 92, fill='#F3E6C9', r=4)
    cv.rect(x0 + 20, y0 + 84, x0 + 20 + (x1 - x0 - 40) * 0.25, y0 + 92, fill='#D99A2B', r=4)
    cv.pill(x0 + 20, y0 + 104, '지금 파일로 백업', 13, '700', C['ink'], '#FFFFFF', h=34)
    cv.pill(x0 + 180, y0 + 104, '백업에서 되살리기', 13, '500', '#FFFFFF', h=34, outline='#E3DADA')
    rows = group(cv, x0, y0 + 168, x1, '자동', 2)
    field(cv, x0 + 16, rows[0] - 8, x1 - 16, '백업 알림', [['3일', '7일', '끄기'], 0], '이 기간이 지나면 첫 줄에 알려요')
    field(cv, x0 + 16, rows[1], x1 - 16, '저장 공간', '페이지 412장 · 38MB')
    cv.t(x0, rows[1] + 50, '최근 백업', 12, '700', C['acc'], 'lm')
    for k, (d, n) in enumerate([('12월 11일', '403장'), ('12월 4일', '377장'), ('11월 27일', '350장')]):
        yy = rows[1] + 78 + k * 36
        cv.t(x0 + 4, yy, d, 13, '500', C['ink'], 'lm')
        cv.t(x0 + 140, yy, n, 13, '400', C['mute'], 'lm')
        cv.t(x1 - 4, yy, '되살리기 ›', 12, '700', C['acc'], 'rm')


@screen('설정_휴지통')
def st_trash(cv):
    # A14
    x0, y0, x1, y1 = settings_shell(cv, '휴지통')
    cv.t(x0, y0 + 14, '지운 페이지·도장은 30일 동안 여기 있어요', 13, '400', C['mute'], 'lm')
    items = [('12월 9일 데일리', '어제 지움 · 29일 남음', 'p'), ('도장 · 하트 스티커', '3일 전 · 27일 남음', 's'), ('11월 주간 메모', '12일 전 · 18일 남음', 'p')]
    for k, (nm, sub, kd) in enumerate(items):
        yy = y0 + 36 + k * 92
        cv.card(x0, yy, x1, yy + 80, r=14, shadow=False, outline='#EFE6E4')
        cv.rect(x0 + 14, yy + 12, x0 + 54, yy + 68, fill='#FFFFFF', r=6, outline='#E3DADA')
        if kd == 'p':
            for j in range(4):
                cv.line([(x0 + 20, yy + 24 + j * 10), (x0 + 48, yy + 24 + j * 10)], '#E5DCDC', 2)
        else:
            cv.t(x0 + 34, yy + 40, '♥', 18, '400', C['acc'], 'mm')
        cv.t(x0 + 70, yy + 30, nm, 15, '500', C['ink'], 'lm')
        cv.t(x0 + 70, yy + 52, sub, 12, '400', C['mute'], 'lm')
        cv.pill(x1 - 200, yy + 24, '되살리기', 12, '700', C['ink'], '#FFFFFF', h=32)
        cv.pill(x1 - 106, yy + 24, '영영 지우기', 12, '500', '#FFFFFF', C['sun'], h=32, outline='#F0C9C6')
    cv.pill(x0, y0 + 36 + 3 * 92 + 8, '휴지통 비우기', 13, '500', '#FFFFFF', C['sun'], h=36, outline='#F0C9C6')


@screen('설정_도움말진단')
def st_help(cv):
    x0, y0, x1, y1 = settings_shell(cv, '도움말·진단')
    rows = group(cv, x0, y0, x1, '앱 정보', 3)
    field(cv, x0 + 16, rows[0], x1 - 16, '버전', '1.34.0')
    field(cv, x0 + 16, rows[1], x1 - 16, '저장 방식', '이 기기 (브라우저)')
    field(cv, x0 + 16, rows[2], x1 - 16, '홈 화면에 추가', '추가됨 ✓')
    rows = group(cv, x0, rows[2] + 44, x1, '자주 묻는 것', 4)
    for r_, q in zip(rows, ['펜이 끊겨요', '손바닥이 찍혀요', '기록을 다른 기기로 옮기고 싶어요', '지운 페이지를 찾고 싶어요']):
        cv.t(x0 + 16, r_, q, 14, '500', C['ink'], 'lm')
        cv.chev(x1 - 28, r_, 'r', 5, C['faint'], 1.6)
    cv.pill(x0, rows[3] + 44, '진단 정보 복사', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    cv.t(x0 + 150, rows[3] + 62, '문제를 알릴 때 붙여 넣어요', 12, '400', C['mute'], 'lm')


# ---------------- 시안에서 추가된 화면·상태 ----------------
def paste_img(cv, im, x, y, w, h, r=10):
    im = im.resize((int(w * S), int(h * S)), _Im.LANCZOS)
    mask = _Im.new('L', im.size, 0)
    _Dr.Draw(mask).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), r * S, fill=255)
    cv.im.paste(im, (int(x * S), int(y * S)), mask)
    cv.d = _Dr.Draw(cv.im)


def snap(fn, W=1194, H=834, crop=None):
    c = Cv(W, H)
    fn(c)
    im = c.im
    if crop:
        im = im.crop(tuple(int(v * S) for v in crop))
    return im


@screen('상태_집중모드')
def st_focus(cv):
    # A8: 메뉴·도구·패널을 접고 종이만. 오른쪽 위에 펜 3개와 '집중 끝내기'
    W, H = cv.W, cv.H
    land = W > 1000
    cv.rect(0, 0, W, H, fill='#EFE3E0')
    px0, px1 = (110, W - 110) if land else (24, W - 24)
    daily_paper(cv, px0, 76, px1, H + 600)
    bx1 = W - 16
    bx0 = bx1 - 300
    cv.card(bx0, 14, bx1, 62, r=24, fill=C['cream'])
    for i, (kd, col) in enumerate([('ball', C['ink']), ('hl', C['yellow']), ('fountain', C['blue'])]):
        cx = bx0 + 28 + i * 42
        if i == 0:
            cv.circle(cx, 38, 17, C['accL'])
        cv.pen(cx, 38, kd, col, 0.85)
    cv.iconbtn(bx0 + 150, 38, 'eraser', r=0, fill=None)
    cv.pill(bx1 - 112, 22, '집중 끝내기', 12, '700', C['ink'], '#FFFFFF', h=32)
    cv.t(20, 38, '집중 중 · 24분', 12, '500', C['acc2'], 'lm')


@screen('상태_올가미메뉴')
def st_lasso(cv):
    # A5 올가미 색·굵기 바꾸기, A16 올가미→할 일/일정
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar(cv, '데일리')
    toolbar(cv, 62)
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    bx = daily_paper(cv, px0, 126, px1, H + 600, lasso=True)
    x0, y0, x1, y1 = bx
    mx, my = x0, y1 + 10
    mw = 420
    cv.card(mx, my, mx + mw, my + 148, r=18, fill='#FFFFFF')
    cv.t(mx + 16, my + 22, '고른 글씨 2줄', 12, '700', C['mute'], 'lm')
    cv.t(mx + 16, my + 52, '색', 12, '500', C['mute'], 'lm')
    for k, col in enumerate([C['ink'], C['acc'], C['blue'], C['green'], '#C46A2B']):
        cx = mx + 50 + k * 30
        cv.circle(cx, my + 52, 10, col)
        if k == 0:
            cv.circle(cx, my + 52, 14, outline=C['acc'], w=1.5)
    cv.t(mx + 216, my + 52, '굵기', 12, '500', C['mute'], 'lm')
    for k, th in enumerate([2, 3, 5]):
        cx = mx + 262 + k * 36
        cv.rect(cx - 14, my + 38, cx + 14, my + 66, fill=C['accL'] if k == 1 else None, r=8)
        cv.line([(cx - 8, my + 52), (cx + 8, my + 52)], C['ink'], th)
    cv.line([(mx + 14, my + 78), (mx + mw - 14, my + 78)], '#F1EAEA', 1)
    xx = mx + 14
    for lab, prim in [('할 일로', True), ('일정으로', True), ('복사', False), ('옮기기', False), ('지우기', False)]:
        xx = cv.pill(xx, my + 92, lab, 13, '700' if prim else '500', C['ink'] if prim else '#F6F1F0',
                     '#FFFFFF' if prim else (C['sun'] if lab == '지우기' else C['ink']), h=38, padx=13) + 8
    # 변환 미리보기
    nx = mx + mw + 16 if land else mx
    ny = my if land else my + 164
    cv.card(nx, ny, nx + 280, ny + 120, r=16, fill=C['accLL'])
    cv.t(nx + 16, ny + 22, '할 일로 바꾸면', 12, '700', C['acc2'], 'lm')
    todo_row(cv, nx - 4, ny + 56, nx + 270, '블로그 글 올리기', 0)
    todo_row(cv, nx - 4, ny + 92, nx + 270, '치과 예약', 0)


@screen('상태_펜묶음고치기')
def st_penset(cv):
    # A4: 즐겨찾기 3묶음 + 묶음 고치기
    W, H = cv.W, cv.H
    s_daily(cv)
    x0, y0 = 200, 120
    pw = 520 if W > 1000 else 500
    cv.d.polygon(cv.p(352, y0, 364, y0 - 10, 376, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + pw, y0 + 430, r=20)
    cv.t(x0 + 20, y0 + 30, '펜 묶음', 16, '700', C['ink'], 'lm')
    cv.seg(x0 + pw - 220, y0 + 15, ['글쓰기', '꾸미기', '공부'], 0, h=30, size=12)
    pens = [('볼펜', 'ball', C['ink'], 3, '검정'), ('형광펜', 'hl', C['yellow'], 8, '노랑 · 직선으로'), ('만년필', 'fountain', C['blue'], 4, '파랑')]
    for k, (nm, kd, col, th, sub) in enumerate(pens):
        yy = y0 + 62 + k * 84
        cv.rect(x0 + 16, yy, x0 + pw - 16, yy + 72, fill=C['accLL'] if k == 0 else '#FFFFFF', r=14, outline='#EFE6E4')
        cv.circle(x0 + 50, yy + 36, 22, '#FFFFFF', outline='#EFE6E4')
        cv.pen(x0 + 50, yy + 36, kd, col, 1.1)
        cv.t(x0 + 84, yy + 26, nm, 15, '700', C['ink'], 'lm')
        cv.t(x0 + 84, yy + 48, f'굵기 {th} · {sub}', 12, '400', C['mute'], 'lm')
        sx = x0 + pw - 210
        for j, cc in enumerate([C['ink'], C['acc'], C['blue'], C['yellow']]):
            cv.circle(sx + j * 28, yy + 36, 9, cc)
            if cc == col:
                cv.circle(sx + j * 28, yy + 36, 13, outline=C['ink'], w=1.3)
        cv.t(x0 + pw - 54, yy + 36, '꾹 눌러\n바꾸기' if False else '⋯', 16, '700', C['faint'], 'mm')
    cv.t(x0 + 20, y0 + 330, '묶음 바꾸기', 12, '700', C['acc'], 'lm')
    for k, (nm, cols) in enumerate([('글쓰기', [C['ink'], C['yellow'], C['blue']]), ('꾸미기', [C['acc'], '#F2A7BE', C['green']]), ('공부', [C['ink'], C['sun'], C['hl']])]):
        bx = x0 + 20 + k * ((pw - 40) / 3)
        cv.rect(bx, y0 + 346, bx + (pw - 40) / 3 - 10, y0 + 410, fill=C['accLL'] if k == 0 else '#FFFFFF', r=12, outline=C['acc'] if k == 0 else '#EFE6E4')
        cv.t(bx + 14, y0 + 366, nm, 13, '700' if k == 0 else '500', C['ink'], 'lm')
        for j, cc in enumerate(cols):
            cv.circle(bx + 20 + j * 20, y0 + 390, 7, cc)


@screen('상태_날짜이동')
def st_datejump(cv):
    # A6: ‹ › 옆 넘기기 + 제목 눌러 미니 달력
    s_daily(cv)
    x0, y0 = 40, 60
    cv.d.polygon(cv.p(120, y0, 132, y0 - 10, 144, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + 330, y0 + 330, r=20)
    cv.chev(x0 + 26, y0 + 30, 'l', 6, C['ink'], 1.8)
    cv.t(x0 + 165, y0 + 30, '2026년 12월', 15, '700', C['ink'], 'mm')
    cv.chev(x0 + 304, y0 + 30, 'r', 6, C['ink'], 1.8)
    cw = 42
    for i, dn in enumerate(DOW):
        cv.t(x0 + 18 + i * cw + cw / 2, y0 + 64, dn, 11, '500', C['sun'] if i == 0 else C['sat'] if i == 6 else C['mute'], 'mm')
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        r, c = divmod(i, 7)
        cx, cy = x0 + 18 + c * cw + cw / 2, y0 + 92 + r * 36
        if mm == 12 and dd == 14:
            cv.circle(cx, cy, 15, C['acc'])
        if mm == 12 and dd in REC and dd < 14 and REC[dd] >= 1:
            cv.circle(cx, cy + 12, 1.8, C['acc'])
        col = '#FFFFFF' if (mm == 12 and dd == 14) else ('#C9BFC0' if mm != 12 else C['sun'] if c == 0 else C['sat'] if c == 6 else C['ink'])
        cv.t(cx, cy, str(dd), 13, '700' if dd == 14 and mm == 12 else '400', col, 'mm')
    cv.pill(x0 + 18, y0 + 284, '오늘로', 12, '700', C['ink'], '#FFFFFF', h=30)
    cv.t(x0 + 110, y0 + 299, '점 = 쓴 날', 11, '400', C['mute'], 'lm')


@screen('상태_못한일넘기기')
def st_carry(cv):
    s_daily(cv, carry=True)


@screen('상태_손글씨찾기')
def st_hsearch(cv):
    # A22: 손글씨로 찾기
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    dim(cv, 0.28)
    dw = 760 if land else 760
    x0 = (W - dw) / 2
    y0 = 70
    y1 = H - 40 if land else 900
    cv.card(x0, y0, x0 + dw, y1, r=24, fill=C['dlg'])
    cv.rect(x0 + 20, y0 + 20, x0 + dw - 20, y0 + 96, fill='#FFFFFF', r=16, outline=C['acc'], w=1.5)
    cv.iconbtn(x0 + 46, y0 + 58, 'search', r=0, fill=None, fg=C['acc'])
    cv.hand(x0 + 70, y0 + 34, '치과', 40, C['ink'])
    cv.t(x0 + 160, y0 + 58, '→ "치과"로 읽었어요', 12, '500', C['mute'], 'lm')
    cv.seg(x0 + dw - 230, y0 + 43, ['손글씨', '글자'], 0, h=30, size=12)
    cv.t(x0 + 24, y0 + 124, '4곳에서 찾았어요', 14, '700', C['ink'], 'lm')
    cv.seg(x0 + dw - 260, y0 + 109, ['전체', '데일리', '일정', '할 일'], 0, h=30, size=12)
    res = [('12월 14일 데일리 · 할 일', '치과 예약 전화', '오늘'), ('12월 15일 · 월간 계획', '치과 3시', '내일'),
           ('12월 14일 · 우선순위', '치과 예약', '오늘'), ('11월 28일 데일리 · 메모', '치과 다음 달 다시', '16일 전')]
    for k, (where, txt, when) in enumerate(res):
        yy = y0 + 150 + k * 112
        if yy + 100 > y1:
            break
        cv.card(x0 + 20, yy, x0 + dw - 20, yy + 100, r=14, shadow=False, outline='#EFE6E4')
        cv.rect(x0 + 34, yy + 12, x0 + 154, yy + 88, fill='#FFFDFB', r=8, outline='#EFE6E4')
        for j in range(3):
            cv.line([(x0 + 42, yy + 30 + j * 18), (x0 + 146, yy + 30 + j * 18)], '#EEE6E6', 2)
        cv.rect(x0 + 44, yy + 34 + 18 * (k % 3) - 10, x0 + 110, yy + 34 + 18 * (k % 3) + 6, fill=C['hl'], r=3)
        cv.t(x0 + 172, yy + 26, where, 12, '500', C['mute'], 'lm')
        e = cv.hand(x0 + 172, yy + 40, txt, 28, C['ink'])
        cv.rect(x0 + 170, yy + 78, x0 + 170 + cv.tw('치과', 28, 'pen'), yy + 82, fill=C['hl'])
        cv.t(x0 + dw - 40, yy + 26, when, 12, '500', C['acc'], 'rm')
        cv.t(x0 + dw - 40, yy + 74, '열기 ›', 12, '700', C['acc'], 'rm')


@screen('상태_빠른메모함')
def st_inbox(cv):
    # A22: 아무 화면에서나 메모를 던져 두고 나중에 날짜로 옮기기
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
    cv.badge(x0 + 128, y0 + 26, '4', C['accL'], C['acc2'], 11)
    cv.iconbtn(x1 - 32, y0 + 36, 'x', r=16, fill='#FFFFFF')
    cv.rect(x0 + 16, y0 + 62, x1 - 16, y0 + 150, fill='#FFFFFF', r=14, outline=C['acc'], w=1.4)
    cv.t(x0 + 30, y0 + 80, '여기에 펜으로 바로 쓰기', 12, '400', C['faint'], 'lm')
    cv.hand(x0 + 30, y0 + 96, '우유, 계란, 빵', 28, C['ink'])
    memos = [('엄마 생일 선물 알아보기', '2시간 전'), ('책 「작은 습관」 메모', '어제'), ('블로그 주제: 아이패드 플래너', '어제'), ('세탁소 맡긴 코트', '3일 전')]
    for k, (txt, when) in enumerate(memos):
        yy = y0 + 166 + k * 86
        if yy + 76 > y1 - 10:
            break
        cv.rect(x0 + 16, yy, x1 - 16, yy + 76, fill='#FFFFFF', r=14, outline='#EFE6E4')
        cv.hand(x0 + 28, yy + 8, txt, 24, C['ink'])
        cv.t(x0 + 30, yy + 58, when, 11, '400', C['mute'], 'lm')
        xx = x1 - 30
        for lab in ['내일 할 일로', '오늘에 붙이기']:
            wdt = cv.tw(lab, 11, '700') + 20
            xx -= wdt
            cv.pill(xx, yy + 46, lab, 11, '700', C['accLL'], C['acc2'], h=24, padx=10)
            xx -= 6


@screen('상태_페이지한눈에')
def st_pages(cv):
    # A23: 쓴 페이지를 작은 그림으로 한눈에
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar(cv, '데일리')
    x0, y0, x1 = 16, 72, W - 16
    cv.card(x0, y0, x1, H - 16, r=20)
    cv.t(x0 + 20, y0 + 30, '페이지 한눈에 · 12월', 17, '700', C['ink'], 'lm')
    cv.pill(x1 - 330, y0 + 15, '쓴 날만 보기', 12, '500', '#FFFFFF', h=30, outline='#E3DADA')
    cv.pill(x1 - 210, y0 + 15, '오늘로', 12, '700', C['ink'], '#FFFFFF', h=30)
    cv.t(x1 - 20, y0 + 30, '두 손가락 오므리기', 11, '400', C['mute'], 'rm')
    th = snap(lambda c: daily_paper(c, 0, 0, 1194, 1600), 1194, 1500)
    cols = 5 if land else 4
    gap = 16
    tw_ = (x1 - x0 - 40 - gap * (cols - 1)) / cols
    thh = tw_ * 1.25
    n = 0
    for dd in range(14, 0, -1):
        r, c = divmod(n, cols)
        tx, ty = x0 + 20 + c * (tw_ + gap), y0 + 64 + r * (thh + 40)
        if ty + thh > H - 30:
            break
        if REC.get(dd, 0) == 0:
            cv.rect(tx, ty, tx + tw_, ty + thh, fill='#FBF7F6', r=10, outline='#EFE6E4')
            cv.t(tx + tw_ / 2, ty + thh / 2, '안 쓴 날', 12, '400', C['faint'], 'mm')
        else:
            crop = th.crop((0, 0, th.size[0], int(th.size[0] * 1.25)))
            paste_img(cv, crop, tx, ty, tw_, thh)
            cv.rect(tx, ty, tx + tw_, ty + thh, outline=C['acc'] if dd == 14 else '#EFE6E4', w=2 if dd == 14 else 1, r=10)
        cv.t(tx + 4, ty + thh + 16, f'12월 {dd}일', 12, '700' if dd == 14 else '500', C['acc'] if dd == 14 else C['ink'], 'lm')
        if dd in MOOD and REC.get(dd, 0):
            cv.face(tx + tw_ - 12, ty + thh + 16, 7, MOOD[dd], '#B36A82')
        n += 1


@screen('상태_펼침면')
def st_spread(cv):
    # A11: 가로에서 왼쪽 월간 + 오른쪽 데일리. 왼쪽 날짜를 누르면 오른쪽이 바뀜. 세로는 한 쪽씩
    W, H = cv.W, cv.H
    land = W > 1000
    planner_bar(cv, '데일리')
    toolbar(cv, 62)
    if land:
        mid = W / 2
        cv.card(16, 126, W - 16, H + 20, r=0)
        L, R = 40, mid - 24
        cv.t(L, 160, '12', 38, 'serif', C['acc'], 'lm')
        cv.t(L + 52, 160, 'December', 20, 'serifi', C['ink'], 'lm')
        cw = (R - L) / 7
        for i, dn in enumerate(DOW):
            cv.t(L + i * cw + cw / 2, 198, dn, 11, '700', C['sun'] if i == 0 else C['sat'] if i == 6 else C['acc2'], 'mm')
        rh = (H - 30 - 212) / 6
        plans = {1: '월세', 4: '보고서', 15: '치과 3시', 18: '친구 생일', 25: '파티'}
        for i, (dd, mm) in enumerate(dec_cells()):
            r, c = divmod(i, 7)
            cx0, cy0 = L + c * cw, 212 + r * rh
            sel = dd == 14 and mm == 12
            cv.rect(cx0, cy0, cx0 + cw, cy0 + rh, fill=C['accLL'] if sel else None, outline='#EDE5E5')
            col = '#C9BFC0' if mm != 12 else C['sun'] if c == 0 else C['sat'] if c == 6 else C['ink']
            if sel:
                cv.circle(cx0 + 15, cy0 + 15, 11, C['acc'])
                cv.t(cx0 + 15, cy0 + 15, '14', 11, '700', '#FFFFFF', 'mm')
                cv.rect(cx0, cy0, cx0 + cw, cy0 + rh, outline=C['acc'], w=2)
            else:
                cv.t(cx0 + 7, cy0 + 15, str(dd), 11, '500', col, 'lm')
            if mm == 12 and dd in plans:
                cv.hand(cx0 + 6, cy0 + 24, plans[dd], 17, C['acc2'])
        cv.rect(mid - 12, 126, mid + 12, H, fill='#F1E7E5')
        cv.line([(mid, 126), (mid, H)], '#E2D3D1', 1)
        im = snap(lambda c: daily_paper(c, 0, 0, 1000, 1600), 1000, 1500)
        rw = W - 16 - (mid + 12)
        paste_img(cv, im.crop((0, 0, im.size[0], int(im.size[0] * (H - 126) / rw))), mid + 12, 126, rw, H - 126, r=0)
        cv.card(mid - 190, H - 60, mid + 190, H - 20, r=20, fill=C['ink'])
        cv.t(mid, H - 40, '왼쪽 날짜를 누르면 오른쪽 데일리가 바뀌어요', 12, '500', '#FFFFFF', 'mm')
    else:
        daily_paper(cv, 16, 126, W - 16, H + 600)
        cv.card(W / 2 - 230, H - 112, W / 2 + 230, H - 30, r=20, fill=C['ink'])
        cv.t(W / 2 - 200, H - 84, '펼침면은 가로로 들면 보여요', 14, '700', '#FFFFFF', 'lm')
        cv.t(W / 2 - 200, H - 58, '세로에서는 월간 ↔ 데일리를 옆으로 밀어 넘겨요', 12, '400', '#E8DCDC', 'lm')
        for k in range(2):
            cv.circle(W / 2 + 180 + k * 14, H - 71, 4, '#FFFFFF' if k == 1 else '#8A7C7E')


@screen('팝업_일정메모패널')
def st_panel(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    if land:
        dim(cv, 0.12)
        x0, y0, x1, y1 = W - 380, 76, W - 16, H - 16
    else:
        dim(cv, 0.22)
        x0, y0, x1, y1 = 16, H - 600, W - 16, H - 16
    cv.card(x0, y0, x1, y1, r=22, fill=C['dlg'])
    if not land:
        cv.rect((x0 + x1) / 2 - 24, y0 + 10, (x0 + x1) / 2 + 24, y0 + 15, fill='#D9CACA', r=3)
    cv.t(x0 + 20, y0 + 38, '12월 15일 화요일', 17, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 32, y0 + 38, 'x', r=16, fill='#FFFFFF')
    cv.seg(x0 + 20, y0 + 62, ['일정', '메모', '할 일'], 0, h=30, size=12)
    evs = [('오후 3:00', '치과', C['p4']), ('오후 7:30', '동생이랑 저녁', C['p1'])]
    for k, (tm, nm, col) in enumerate(evs):
        yy = y0 + 110 + k * 66
        cv.rect(x0 + 16, yy, x1 - 16, yy + 56, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.rect(x0 + 16, yy, x0 + 22, yy + 56, fill=col, r=3)
        cv.t(x0 + 36, yy + 18, tm, 11, '500', C['mute'], 'lm')
        cv.hand(x0 + 36, yy + 24, nm, 24)
    ny = y0 + 110 + len(evs) * 66 + 10
    cv.t(x0 + 20, ny + 10, '새 일정', 12, '700', C['acc'], 'lm')
    cv.rect(x0 + 16, ny + 24, x1 - 16, ny + 104, fill='#FFFFFF', r=12, outline=C['acc'], w=1.3)
    cv.t(x0 + 30, ny + 42, '펜으로 쓰기', 11, '400', C['faint'], 'lm')
    cv.pill(x0 + 16, ny + 116, '시간 정하기', 12, '500', '#FFFFFF', h=32, outline='#E3DADA')
    cv.pill(x0 + 130, ny + 116, '하루 종일', 12, '500', '#FFFFFF', h=32, outline='#E3DADA')
    cv.pill(x1 - 80, ny + 116, '저장', 12, '700', C['ink'], '#FFFFFF', h=32)


def popover(cv, x0, y0, w, h, title, ax=None):
    if ax:
        cv.d.polygon(cv.p(ax - 12, y0, ax, y0 - 10, ax + 12, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + w, y0 + h, r=20)
    cv.t(x0 + 20, y0 + 28, title, 15, '700', C['ink'], 'lm')
    cv.iconbtn(x0 + w - 28, y0 + 28, 'x', r=14, fill=C['nav'])
    return x0 + 20, y0 + 52, x0 + w - 20, y0 + h - 16


@screen('팝업_색고르기')
def pp_color(cv):
    s_daily(cv)
    x0, y0, x1, y1 = popover(cv, 250, 120, 380, 360, '볼펜 색', ax=268)
    pal = ['#2A2224', '#5B5052', '#A8475F', '#D9403A', '#E9873A', '#F2C94C', '#3D8B5A', '#2E9C9A', '#3E63C9', '#6B5A9E', '#B36A82', '#8C6A4F']
    for k, col in enumerate(pal):
        r, c = divmod(k, 6)
        cx, cy = x0 + 22 + c * 56, y0 + 26 + r * 52
        cv.circle(cx, cy, 19, col)
        if k == 0:
            cv.circle(cx, cy, 24, outline=C['acc'], w=2)
    cv.t(x0, y0 + 132, '최근', 12, '700', C['acc'], 'lm')
    for k, col in enumerate(['#A8475F', '#3E63C9', '#F2C94C', '#3D8B5A']):
        cv.circle(x0 + 60 + k * 36, y0 + 132, 12, col)
    cv.t(x0, y0 + 180, '굵기', 12, '700', C['acc'], 'lm')
    for k, th in enumerate([1, 2, 3, 5, 8]):
        cx = x0 + 70 + k * 52
        cv.rect(cx - 20, y0 + 162, cx + 20, y0 + 198, fill=C['accL'] if th == 3 else '#F6F1F0', r=10)
        cv.circle(cx, y0 + 180, th / 1.4 + 1, C['ink'])
    cv.t(x0, y0 + 236, '이 색을 묶음에 넣기', 13, '500', C['ink'], 'lm')
    cv.toggle(x1 - 44, y0 + 223, False)


@screen('팝업_도장')
def pp_stamp(cv):
    W = cv.W
    s_daily(cv)
    x0, y0, x1, y1 = popover(cv, W - 470, 120, 440, 420, '도장', ax=W - 140)
    cv.seg(x0, y0, ['자주 씀', '기분', '날씨', '표시', '내 도장'], 0, h=30, size=12)
    stamps = ['♥', '★', '✓', '!', '☀', '☁', '☂', '♪', '✿', '◆', '○', '△']
    cols = 4
    cw = (x1 - x0) / cols
    for k, st in enumerate(stamps):
        r, c = divmod(k, cols)
        cx, cy = x0 + c * cw + cw / 2, y0 + 80 + r * 80
        cv.rect(cx - 32, cy - 32, cx + 32, cy + 32, fill=C['accLL'] if k == 0 else '#FFFDFB', r=14, outline=C['acc'] if k == 0 else '#EFE6E4')
        cv.t(cx, cy, st, 26, '400', [C['acc'], '#E9A93A', C['green'], C['sun']][k % 4], 'mm')
    cv.t(x0, y1 - 10, '꾹 누르면 크기·색 바꾸기 · 지우개로 안 지워져요', 11, '400', C['mute'], 'lm')


@screen('팝업_종이양식')
def pp_paper(cv):
    # 3차 양식(오전·오후·저녁, 내일 할 일, 아침·저녁 3줄) + 펼침면 선택
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    dim(cv, 0.28)
    dw = 820 if land else 760
    cols = 4
    gap = 16
    cw = (dw - 48 - gap * (cols - 1)) / cols
    chh = cw * 1.25
    dh = 70 + chh + 64 + 76
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    cv.card(x0, y0, x0 + dw, y0 + dh, r=24, fill=C['dlg'])
    cv.t(x0 + 24, y0 + 34, '데일리 종이 양식', 18, '700', C['ink'], 'lm')
    cv.iconbtn(x0 + dw - 34, y0 + 34, 'x', r=16, fill='#FFFFFF')
    th = snap(lambda c: daily_paper(c, 0, 0, 1194, 1600), 1194, 1500)
    opts = [('하루 흐름 (기본)', '오전·오후·저녁 + 내일 할 일 + 3줄', True), ('줄 노트', '줄만 있는 빈 종이', False), ('모눈', '5mm 모눈', False), ('펼침면', '가로에서 왼쪽 월간 + 오른쪽 데일리', False)]
    for k, (nm, sub, sel) in enumerate(opts):
        r, c = divmod(k, cols)
        cx, cy = x0 + 24 + c * (cw + gap), y0 + 70 + r * (chh + 70)
        cv.rect(cx, cy, cx + cw, cy + chh, fill='#FFFFFF', r=12, outline=C['acc'] if sel else '#EFE6E4', w=2 if sel else 1)
        if k == 0:
            paste_img(cv, th.crop((0, 0, th.size[0], int(th.size[0] * 1.25))), cx + 6, cy + 6, cw - 12, chh - 12, r=8)
        elif k == 1:
            for yy in range(int(cy + 24), int(cy + chh - 10), 14):
                cv.line([(cx + 12, yy), (cx + cw - 12, yy)], '#ECE4E4', 1)
        elif k == 2:
            for yy in range(int(cy + 12), int(cy + chh - 8), 10):
                cv.line([(cx + 10, yy), (cx + cw - 10, yy)], '#F0EAEA', 1)
            for xx in range(int(cx + 10), int(cx + cw - 8), 10):
                cv.line([(xx, cy + 12), (xx, cy + chh - 10)], '#F0EAEA', 1)
        else:
            cv.rect(cx + 10, cy + 12, cx + cw / 2 - 3, cy + chh - 12, fill='#FBF5F6', r=4)
            cv.rect(cx + cw / 2 + 3, cy + 12, cx + cw - 10, cy + chh - 12, fill='#F7F7F7', r=4)
            cv.badge(cx + 10, cy - 10, '가로 전용', C['ink'], '#FFFFFF', 10)
        if sel:
            cv.circle(cx + cw - 16, cy + 16, 11, C['acc'])
            cv.t(cx + cw - 16, cy + 16, '✓', 12, '700', '#FFFFFF', 'mm')
        cv.t(cx + 2, cy + chh + 18, nm, 14, '700' if sel else '500', C['ink'], 'lm')
        cv.t(cx + 2, cy + chh + 40, sub, 11, '400', C['mute'], 'lm')
    by = y0 + dh - 56
    cv.t(x0 + 24, by + 18, '이 날만 바꾸기', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + 134, by + 5, False)
    cv.pill(x0 + dw - 170, by, '취소', 13, '500', '#FFFFFF', h=36, outline='#E3DADA')
    cv.pill(x0 + dw - 100, by, '바꾸기', 13, '700', C['ink'], '#FFFFFF', h=36)



# ---------------- 8차 자체 제안 ----------------
@screen('상태_되돌리기기록')
def st_undo(cv):
    # A28: 두 손가락 톡 되돌리기 + 되돌리기 기록 목록
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    pw = 360
    ax = 558
    x0 = ax - 80
    x1 = x0 + pw
    y0 = 128
    cv.d.polygon(cv.p(ax - 12, y0, ax, y0 - 10, ax + 12, y0), fill='#FFFFFF')
    cv.card(x0, y0, x1, y0 + 404, r=20)
    cv.t(x0 + 20, y0 + 30, '되돌리기 기록', 16, '700', C['ink'], 'lm')
    cv.iconbtn(x1 - 70, y0 + 30, 'undo', r=15, fill=C['accL'], fg=C['acc'])
    cv.iconbtn(x1 - 34, y0 + 30, 'redo', r=15, fill='#F6F1F0')
    rows = [('방금', '형광펜 1줄', '되돌림', 0), ('1분 전', '할 일 「치과 예약」 완료', '', 1),
            ('3분 전', '글씨 3줄 · 오후 칸', '', 0), ('5분 전', '도장 ★ 붙이기', '', 0), ('8분 전', '물 3컵 표시', '', 0)]
    for k, (when, what, tag, cur) in enumerate(rows):
        yy = y0 + 58 + k * 52
        if cur:
            cv.rect(x0 + 12, yy, x1 - 12, yy + 46, fill=C['accLL'], r=12, outline=C['acc'], w=1.2)
        cv.circle(x0 + 30, yy + 23, 5, C['acc'] if cur else ('#FFFFFF' if tag else C['faint']), outline=C['faint'] if tag else None)
        cv.t(x0 + 46, yy + 16, what, 13, '700' if cur else '500', C['faint'] if tag else C['ink'], 'lm')
        cv.t(x0 + 46, yy + 34, when + (' · 지금 여기' if cur else ''), 11, '400', C['acc'] if cur else C['mute'], 'lm')
        if tag:
            cv.badge(x1 - 86, yy + 13, tag, '#FFFFFF', C['mute'], 10)
    cv.line([(x0 + 16, y0 + 330), (x1 - 16, y0 + 330)], '#F1EAEA', 1)
    cv.t(x0 + 20, y0 + 352, '줄을 누르면 그때로 돌아가요', 12, '500', C['ink'], 'lm')
    cv.t(x0 + 20, y0 + 376, '두 손가락 톡 = 되돌리기 · 세 손가락 톡 = 다시 하기', 11, '400', C['mute'], 'lm')
    # 아래 알림
    bw = 470
    bx0, by0 = (W - bw) / 2, H - (130 if not land else 70)
    cv.card(bx0, by0, bx0 + bw, by0 + 46, r=23, fill=C['ink'])
    cv.t(bx0 + 20, by0 + 23, '형광펜 1줄을 되돌렸어요', 13, '500', '#FFFFFF', 'lm')
    cv.pill(bx0 + bw - 102, by0 + 8, '다시 하기', 12, '700', '#FFFFFF', C['ink'], h=30)


@screen('팝업_디데이')
def pp_dday(cv):
    # A29: 다가오는 날(D-day) 목록 + 달력 칸에 D- 표시
    W, H = cv.W, cv.H
    land = W > 1000
    s_month(cv)
    # 달력 칸 D- 표시 (18일·25일)
    cw = (W - 32) / 7
    rh = (H - 16 - 122 - 36) / 6
    for dd, col in [(18, 5), (25, 5)]:
        r = 2 if dd == 18 else 3
        cx0 = 16 + col * cw
        cy0 = 122 + 36 + r * rh
        cv.badge(cx0 + cw - 50, cy0 + rh - 28, 'D-4' if dd == 18 else 'D-11', C['acc'], '#FFFFFF', 10)
    dim(cv, 0.18)
    x0, y0 = 16, 66
    pw = 380
    cv.d.polygon(cv.p(36, y0, 48, y0 - 10, 60, y0), fill='#FFFFFF')
    cv.card(x0, y0, x0 + pw, y0 + 470, r=20)
    cv.t(x0 + 20, y0 + 30, '다가오는 날', 16, '700', C['ink'], 'lm')
    cv.pill(x0 + pw - 110, y0 + 15, '+ 날 더하기', 12, '700', C['ink'], '#FFFFFF', h=30)
    items = [('D-4', '친구 생일', '12월 18일 금요일', C['acc']), ('D-11', '성탄절', '12월 25일 금요일', C['sun']),
             ('D-18', '새해 첫날', '1월 1일 금요일', C['ink']), ('D-47', '엄마 생일', '1월 30일 토요일', C['ink'])]
    for k, (dl, nm, dt, col) in enumerate(items):
        yy = y0 + 58 + k * 74
        cv.rect(x0 + 14, yy, x0 + pw - 14, yy + 64, fill=C['accLL'] if k == 0 else '#FFFFFF', r=14, outline='#EFE6E4')
        cv.t(x0 + 30, yy + 32, dl, 22, 'serif', col, 'lm')
        cv.hand(x0 + 104, yy + 4, nm, 25, C['ink'])
        cv.t(x0 + 106, yy + 50, dt, 11, '400', C['mute'], 'lm')
        if k < 2:
            cv.t(x0 + pw - 30, yy + 32, '반복 · 매년', 11, '500', C['acc'], 'rm')
    yb = y0 + 366
    cv.line([(x0 + 16, yb), (x0 + pw - 16, yb)], '#F1EAEA', 1)
    cv.t(x0 + 20, yb + 30, '달력 칸에 D- 표시', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + pw - 70, yb + 17, True)
    cv.t(x0 + 20, yb + 72, '데일리 맨 위에 가장 가까운 날', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + pw - 70, yb + 59, True)


def photo(cv, x0, y0, x1, y1):
    # 사진 자리: 하늘·언덕·해 (시안용 그림)
    cv.rect(x0, y0, x1, y1, fill='#BFD9EE')
    cv.rect(x0, y0 + (y1 - y0) * 0.55, x1, y1, fill='#F6E3C9')
    cv.circle(x0 + (x1 - x0) * 0.72, y0 + (y1 - y0) * 0.3, (y1 - y0) * 0.12, '#F7C76A')
    cv.d.polygon(cv.p(x0, y1, x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.45, x0 + (x1 - x0) * 0.7, y1), fill='#9CC3A3')
    cv.d.polygon(cv.p(x0 + (x1 - x0) * 0.4, y1, x0 + (x1 - x0) * 0.75, y0 + (y1 - y0) * 0.55, x1, y1), fill='#7FAE8C')


@screen('상태_사진붙이기')
def st_photo(cv):
    # A30: 사진을 종이에 붙이기 (폴라로이드 틀·테이프) + 고른 사진 메뉴
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    if land:
        fx0, fy0 = 820, 470
    else:
        fx0, fy0 = W - 330, 560
    fw, fh = 250, 290
    cv.rect(fx0 + 4, fy0 + 6, fx0 + fw + 4, fy0 + fh + 6, fill='#E3D6D3', r=4)
    cv.rect(fx0, fy0, fx0 + fw, fy0 + fh, fill='#FFFFFF', r=4, outline='#EADFDC')
    photo(cv, fx0 + 14, fy0 + 14, fx0 + fw - 14, fy0 + fh - 66)
    cv.hand(fx0 + 20, fy0 + fh - 56, '친구 생일 케이크', 24, C['ink'])
    cv.rect(fx0 + fw / 2 - 46, fy0 - 12, fx0 + fw / 2 + 46, fy0 + 14, fill='#F2B8C8')
    for k in range(6):
        cv.line([(fx0 + fw / 2 - 40 + k * 16, fy0 - 12), (fx0 + fw / 2 - 48 + k * 16, fy0 + 14)], '#F7CFDA', 3)
    # 고른 상태
    cv.dash(fx0 - 8, fy0 - 20, fx0 + fw + 8, fy0 - 20, C['acc'], 1.4)
    cv.dash(fx0 - 8, fy0 + fh + 8, fx0 + fw + 8, fy0 + fh + 8, C['acc'], 1.4)
    for xx in (fx0 - 8, fx0 + fw + 8):
        for yy0 in range(int(fy0 - 20), int(fy0 + fh + 8), 8):
            cv.line([(xx, yy0), (xx, min(yy0 + 4, fy0 + fh + 8))], C['acc'], 1.4)
    for cx, cy in [(fx0 - 8, fy0 - 20), (fx0 + fw + 8, fy0 - 20), (fx0 - 8, fy0 + fh + 8), (fx0 + fw + 8, fy0 + fh + 8)]:
        cv.circle(cx, cy, 7, '#FFFFFF', outline=C['acc'], w=1.6)
    cv.line([(fx0 + fw / 2, fy0 - 20), (fx0 + fw / 2, fy0 - 44)], C['acc'], 1.4)
    cv.iconbtn(fx0 + fw / 2, fy0 - 52, 'redo', r=11, fill=C['acc'], fg='#FFFFFF')
    # 메뉴
    labels = [('틀', True), ('자르기', False), ('테이프', False), ('맨 앞', False), ('지우기', False)]
    mw = sum(cv.tw(l, 13, '700') + 30 for l, _ in labels) + 16
    mx = min(fx0 + fw - mw, W - 16 - mw)
    my = fy0 - 120
    cv.card(mx, my, mx + mw, my + 50, r=25, fill='#FFFFFF')
    xx = mx + 8
    for lab, sel in labels:
        xx = cv.pill(xx, my + 8, lab, 13, '700', C['ink'] if sel else '#FFFFFF', '#FFFFFF' if sel else (C['sun'] if lab == '지우기' else C['ink']), h=34, padx=14) + 2
    # 틀 고르기
    ty = my - 96
    tw_ = 300
    tx = min(mx, W - 16 - tw_)
    cv.card(tx, ty, tx + tw_, ty + 84, r=16, fill=C['dlg'])
    cv.t(tx + 16, ty + 18, '틀 고르기', 12, '700', C['mute'], 'lm')
    for k, nm in enumerate(['폴라로이드', '둥근 모서리', '틀 없이']):
        bx = tx + 14 + k * 94
        cv.rect(bx, ty + 32, bx + 84, ty + 74, fill=C['accLL'] if k == 0 else '#FFFFFF', r=10, outline=C['acc'] if k == 0 else '#EFE6E4')
        cv.t(bx + 42, ty + 53, nm, 11, '700' if k == 0 else '500', C['ink'], 'mm')


# ---------------- 10회차 ----------------
@screen('상태_할일글상자')
def st_todobox(cv):
    # A33: 할 일 화면에서도 손가락 탭 = 새 할 일 글상자 (A27을 넓힘)
    W, H = cv.W, cv.H
    land = W > 1000
    s_todo(cv)
    px0, py0, px1 = 70 if land else 16, 126, W - 70 if land else W - 16
    L, R = px0 + 30, px1 - 30
    hy = py0 + 110
    y = hy + 60 + 8 * 52 + 4
    cv.rect(L - 4, y - 26, R + 4, y + 70, fill='#FFFFFF')
    cv.rect(L + 6, y - 11, L + 28, y + 11, outline='#B9AEAE', r=4, w=1.4)
    bx0, bx1 = L + 40, L + 370
    cv.rect(bx0, y - 20, bx1, y + 20, fill='#FFFFFF', outline=C['acc'], r=6, w=1.6)
    for cx, cy in [(bx0, y - 20), (bx1, y - 20), (bx0, y + 20), (bx1, y + 20)]:
        cv.circle(cx, cy, 4, '#FFFFFF', outline=C['acc'], w=1.4)
    e = cv.t(bx0 + 12, y, '세탁소 코트 찾기', 16, '400', C['ink'], 'lm')
    cv.line([(e + 3, y - 11), (e + 3, y + 11)], C['acc'], 2)
    tbw = 300
    tx0 = bx1 + 14
    ty0 = y - 22
    cv.card(tx0, ty0, tx0 + tbw, ty0 + 44, r=12, fill=C['ink'])
    cv.t(tx0 + 18, ty0 + 22, '글꼴 기본', 13, '500', '#FFFFFF', 'lm')
    cv.t(tx0 + 112, ty0 + 22, '16pt', 13, '500', '#FFFFFF', 'lm')
    cv.circle(tx0 + 178, ty0 + 22, 9, C['acc'], outline='#FFFFFF', w=1.5)
    cv.pill(tx0 + tbw - 68, ty0 + 8, '완료', 13, '700', C['acc'], '#FFFFFF', h=28, padx=12)
    hw = 470
    hx = L + 40
    hy2 = y + 36
    cv.rect(hx, hy2, hx + hw, hy2 + 36, fill='#FFFFFF', r=18, outline=C['acc'], w=1.2)
    cv.circle(hx + 20, hy2 + 18, 5, C['acc'])
    cv.t(hx + 34, hy2 + 18, '손가락: 빈 줄 탭 = 새 할 일 · 끌기 = 순서 바꾸기 · 펜 = 손글씨', 12, '500', C['acc2'], 'lm')
    if not land:
        yy = hy2 + 70
        cv.line([(L, yy), (R, yy)], '#ECE6E6', 1)
        cv.t(L + 6, yy + 30, '완료한 일 3개', 15, '700', C['mute'], 'lm')
        cv.chev(L + 124, yy + 28, 'd', 5, C['mute'], 1.6)
        cv.t(R - 6, yy + 30, '펼치기', 13, '500', C['acc'], 'rm')
        yy += 66
        bh = H - 40 - yy
        by = box(cv, L, yy, R, yy + bh, '이번 주 기한', '마감 가까운 순')
        rows = [('12/15', '택배 반품 접수', '내일'), ('12/16', '장보기 목록 정리', '모레'), ('12/18', '친구 생일 선물', '목'), ('12/20', '연말 카드 쓰기', '토')]
        for k, (d, tx, dd) in enumerate(rows):
            cy = by + 30 + k * 44
            if cy > yy + bh - 20:
                break
            cv.t(L + 18, cy, d, 14, '700', C['acc2'], 'lm')
            cv.hand(L + 82, cy - 15, tx, 22)
            cv.badge(R - 70, cy - 10, dd, C['accL'], C['acc2'], 11)
            cv.line([(L + 16, cy + 20), (R - 16, cy + 20)], '#ECE6E6', 1)


@screen('상태_습관돌아보기')
def st_habitstat(cv):
    # A34: 습관 한 달 돌아보기 (완료율·가장 긴 연속·요일별)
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
    cv.t(x0 + 22, y0 + 38, '12월 돌아보기', 18, '700', C['ink'], 'lm')
    cv.t(x0 + 22, y0 + 62, '14일까지 · 쓴 날만 세요', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x1 - 34, y0 + 38, 'x', r=16, fill='#FFFFFF')
    yy = y0 + 92
    cv.rect(x0 + 16, yy, x1 - 16, yy + 76, fill='#FFFFFF', r=14, outline='#EFE6E4')
    half = (x1 - x0 - 32) / 2
    cv.t(x0 + 32, yy + 26, '가장 긴 연속', 12, '500', C['mute'], 'lm')
    cv.t(x0 + 32, yy + 54, '14일 · 일기', 18, '700', C['acc'], 'lm')
    cv.t(x0 + 16 + half + 16, yy + 26, '잘 된 요일', 12, '500', C['mute'], 'lm')
    cv.t(x0 + 16 + half + 16, yy + 54, '화요일', 18, '700', C['acc'], 'lm')
    yy += 96
    cv.t(x0 + 22, yy + 10, '습관별 완료', 13, '700', C['ink'], 'lm')
    yy += 28
    bw = x1 - x0 - 44 - 110
    for k, (nm, streak, pr) in enumerate(HABITS):
        cv.t(x0 + 22, yy + 12, nm, 13, '500', C['ink'], 'lm')
        cv.rect(x0 + 122, yy + 5, x0 + 122 + bw, yy + 19, fill='#F1E6E8', r=7)
        cv.rect(x0 + 122, yy + 5, x0 + 122 + bw * pr, yy + 19, fill=C['acc'], r=7)
        cv.t(x1 - 22, yy + 12, f'{int(pr * 100)}%', 12, '700', C['acc2'], 'rm')
        yy += 34
    yy += 14
    cv.t(x0 + 22, yy + 10, '요일별 완료', 13, '700', C['ink'], 'lm')
    yy += 30
    vals = [0.45, 0.62, 0.81, 0.58, 0.66, 0.5, 0.38]
    names = ['월', '화', '수', '목', '금', '토', '일']
    vals = [0.62, 0.81, 0.58, 0.66, 0.55, 0.5, 0.38]
    cw = (x1 - x0 - 44) / 7
    bh = 110
    for k, v in enumerate(vals):
        cx = x0 + 22 + k * cw + cw / 2
        top = yy + bh * (1 - v)
        cv.rect(cx - 12, top, cx + 12, yy + bh, fill=C['acc'] if k == 1 else C['accL'], r=6)
        cv.t(cx, yy + bh + 14, names[k], 11, '700' if k == 1 else '400', C['acc'] if k == 1 else C['mute'], 'mm')
    yy += bh + 40
    if yy + 40 < y1:
        cv.t(x0 + 22, yy, '쉬는 날은 빼고 셌어요. 빈 날은 표시만 하고 탓하지 않아요', 11, '400', C['mute'], 'lm')


@screen('상태_하루마무리')
def st_dayclose(cv):
    # A35: 저녁에 하루 닫기 (못 한 일 정리·기분·한 줄)
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    dim(cv, 0.3)
    dw = 640
    x0 = (W - dw) / 2
    y0 = 110 if land else 220
    dh = 600
    cv.card(x0, y0, x0 + dw, y0 + dh, r=24, fill=C['dlg'])
    cv.t(x0 + 26, y0 + 40, '오늘 마무리', 20, '700', C['ink'], 'lm')
    cv.t(x0 + 26, y0 + 66, '12월 14일 월요일 · 저녁 9시 알림', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x0 + dw - 36, y0 + 40, 'x', r=16, fill='#FFFFFF')
    yy = y0 + 96
    cv.t(x0 + 26, yy, '못 끝낸 할 일 3개', 13, '700', C['acc2'], 'lm')
    yy += 26
    for k, (tx, sel) in enumerate([('운동 30분', 0), ('장보기 목록 정리', 0), ('택배 반품 접수', 2)]):
        cv.rect(x0 + 20, yy, x0 + dw - 20, yy + 54, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.hand(x0 + 36, yy + 6, tx, 24, C['ink'])
        cv.seg(x0 + dw - 236, yy + 11, ['내일로', '그대로', '지우기'], sel, h=32, size=12)
        yy += 62
    yy += 22
    cv.t(x0 + 26, yy, '오늘 기분', 13, '700', C['acc2'], 'lm')
    for k in range(5):
        cx = x0 + 130 + k * 52
        if k == 1:
            cv.circle(cx, yy, 20, C['accL'])
        cv.face(cx, yy, 14, [0, 1, 2, 3, 3][k], '#B36A82')
    yy += 40
    cv.t(x0 + 26, yy, '한 줄 남기기', 13, '700', C['acc2'], 'lm')
    cv.rect(x0 + 20, yy + 16, x0 + dw - 20, yy + 80, fill='#FFFFFF', r=12, outline=C['acc'], w=1.2)
    cv.hand(x0 + 36, yy + 26, '블로그 올려서 뿌듯한 날', 28, C['blue'])
    yy += 104
    cv.t(x0 + 26, yy + 18, '내일 데일리에 넘긴 일 미리 넣기', 13, '500', C['ink'], 'lm')
    cv.toggle(x0 + dw - 76, yy + 5, True)
    by = y0 + dh - 60
    cv.pill(x0 + dw - 230, by, '나중에', 14, '500', '#FFFFFF', h=40, outline='#E3DADA')
    cv.pill(x0 + dw - 136, by, '하루 닫기', 14, '700', C['ink'], '#FFFFFF', h=40)


# ---------------- 10회차: 분할 화면·돌아와도 그대로 ----------------
def today_nav(c, x, y, short=False):
    # 학습 교훈: 날짜 이동은 '‹ 오늘 ›' 한 묶음
    lab = '오늘' if short else '오늘 · 12월 14일 월'
    wd = c.tw(lab, 15, '700') + 88
    c.rect(x, y, x + wd, y + 36, fill='#FFFFFF', r=18, outline='#EADFDC')
    c.chev(x + 22, y + 18, 'l', 6, C['acc'], 2)
    c.chev(x + wd - 22, y + 18, 'r', 6, C['acc'], 2)
    c.t(x + wd / 2, y + 18, lab, 15, '700', C['ink'], 'mm')
    return x + wd



def mini_timeline(c, x0, y, x1, h0, h1, hh=38):
    by = box(c, x0, y, x1, y + (h1 - h0) * hh + 44, '타임 트래커')
    gx = x0 + 44
    for hr in range(h0, h1):
        yh = by + (hr - h0) * hh
        c.t(x0 + 24, yh + 16, str(hr if hr <= 12 else hr - 12), 13, '500', C['mute'], 'mm')
        c.line([(x0 + 10, yh + hh), (x1, yh + hh)], '#ECE6E6', 1)
    c.line([(gx, by), (gx, by + (h1 - h0) * hh)], '#E6DEDE', 1)
    for a, b, col, lab in [(7, 8, C['p3'], '아침 운동'), (9.5, 11, C['p2'], '블로그 초안'), (13, 14, C['p1'], '점심 산책'), (15, 16.5, C['p4'], '치과')]:
        if a >= h0 and b <= h1:
            ya, yb = by + (a - h0) * hh + 3, by + (b - h0) * hh - 3
            c.rect(gx + 6, ya, x1 - 10, yb, fill=col, r=8)
            c.hand(gx + 14, ya + 2, lab if (yb - ya) > 26 or x1 - gx > 200 else lab.split(' ')[0], 21, '#3A3234')
    if h0 <= 14 < h1:
        ny = by + (14 + 20 / 60 - h0) * hh
        c.line([(gx - 4, ny), (x1, ny)], C['acc'], 1.8)
        c.circle(gx - 4, ny, 4, C['acc'])
        c.badge(x1 - 78, ny + 4, '지금 2:20', C['acc'], '#FFFFFF', 10)
    return by + (h1 - h0) * hh + 8


def narrow_daily(c, x0, y0, x1, H, two=False):
    # A36: 좁은 창 데일리. 달력 미니·긴 설명을 빼고 위에서 아래로 쌓음 (두 칸이면 오른쪽에 타임 트래커)
    c.card(x0, y0, x1, H + 40, r=0)
    L, R = x0 + 18, x1 - 18
    yy = y0 + 22
    c.t(L - 2, yy + 34, '14', 64, 'serif', C['acc'], 'lm')
    c.t(L + 84, yy + 18, 'December', 26, 'serifi', C['ink'], 'lm')
    c.t(L + 86, yy + 50, '월요일 · WEEK 51', 13, '500', C['mute'], 'lm')
    yy += 84
    x = L
    for lab, val in [('날씨', '맑음'), ('기분', '좋음'), ('물', '3/8')]:
        wd = c.tw(lab + ' ' + val, 13, '500') + 26
        c.rect(x, yy, x + wd, yy + 32, fill='#FFFFFF', r=16, outline='#ECE3E3')
        c.t(x + 13, yy + 16, lab, 13, '700', C['acc2'], 'lm')
        c.t(x + wd - 13, yy + 16, val, 13, '500', C['ink'], 'rm')
        x += wd + 8
    yy += 48
    cR = (L + (R - L) * 0.56) if two else R
    by = box(c, L, yy, cR, yy + 124, '오늘의 우선순위')
    for i, p in enumerate(['블로그 글 올리기', '치과 예약']):
        cy = by + 24 + i * 38
        c.circle(L + 24, cy, 11, outline=C['acc'], w=1.4)
        c.t(L + 24, cy, str(i + 1), 12, '500', C['acc'], 'mm')
        c.hand(L + 44, cy - 15, p, 22)
        c.line([(L + 42, cy + 13), (cR - 16, cy + 13)], '#ECE6E6', 1)
    yy2 = yy + 138
    tdh = 36 * len(TODOS) + 50
    by = box(c, L, yy2, cR, yy2 + tdh, '할 일')
    for i, (tx, st, tg) in enumerate(TODOS):
        todo_row(c, L, by + 24 + i * 36, cR, tx, st, tg)
    if two:
        y3 = yy2 + tdh + 14
        by = box(c, L, y3, cR, y3 + 96, '내일 할 일')
        todo_row(c, L, by + 24, cR, '보고서 표 고치기', 0, None)
        y4 = y3 + 110
        if H - y4 > 170:
            by = box(c, L, y4, cR, H - 40, '저녁 3줄')
            for i, q in enumerate(['오늘 고마운 사람은?', '내일의 나에게 한마디', '잘한 일 하나']):
                cy = by + 26 + i * 40
                if cy > H - 60:
                    break
                c.t(L + 16, cy, q, 13, '400', '#B8AAAD', 'lm')
                c.line([(L + 14, cy + 14), (cR - 14, cy + 14)], '#ECE6E6', 1)
        hh = (H - 40 - 44 - yy) / 14
        mini_timeline(c, cR + 14, yy, R, 7, 21, hh)
    else:
        y3 = yy2 + tdh + 14
        n = min(11, int((H - y3 - 60) / 38))
        mini_timeline(c, L, y3, R, 12, 12 + n)


def compact_app(w, H, narrow=False):
    # A36: 좁은 창용 배치. 플래너 탭은 한 칸 메뉴로, 도구는 한 줄(반쪽) 또는 아래 떠 있는 막대(좁은 창)
    c = Cv(w, H)
    c.iconbtn(30, 34, 'back', r=20)
    x = today_nav(c, 58, 18, short=True)
    pw = c.tw('데일리', 13, '700') + 46
    c.rect(x + 8, 18, x + 8 + pw, 54, fill=C['accL'], r=18)
    c.t(x + 24, 36, '데일리', 13, '700', C['acc2'], 'lm')
    c.chev(x + pw - 8, 34, 'd', 4, C['acc2'], 1.6)
    c.iconbtn(w - 30, 34, 'more', r=20)
    if not narrow:
        c.iconbtn(w - 76, 34, 'panel', r=20)
    if not narrow:
        y = 62
        c.rect(12, y, w - 12, y + 52, fill=C['cream'], r=26)
        c.circle(42, y + 26, 21, C['accL'])
        c.pen(42, y + 26, 'ball', C['ink'], 1.0)
        c.circle(56, y + 39, 5, C['ink'], outline='#FFFFFF', w=1.5)
        for i, (kd, col) in enumerate([('hl', C['yellow']), ('fountain', C['blue'])]):
            c.pen(90 + i * 40, y + 26, kd, col, 0.9)
        xx = 168
        c.line([(xx, y + 14), (xx, y + 38)], '#E5D9D2', 1)
        for k, kind in enumerate(['eraser', 'lasso', 'undo']):
            c.iconbtn(xx + 26 + k * 42, y + 26, kind, r=0, fill=None)
        c.pill(w - 112, y + 10, '펜 서랍', 13, '700', '#FFFFFF', C['ink'], h=32)
        top = 126
    else:
        top = 66
    narrow_daily(c, 10, top, w - 10, H - (100 if narrow else 0), two=(not narrow and w >= 500))
    if narrow:
        bw = w - 40
        bx0, by0 = 20, H - 86
        c.card(bx0, by0, bx0 + bw, by0 + 58, r=29, fill=C['ink'])
        c.circle(bx0 + 30, by0 + 29, 21, '#4A3F42')
        c.pen(bx0 + 30, by0 + 29, 'ball', '#FFFFFF', 0.95)
        c.circle(bx0 + 44, by0 + 42, 5, '#FFFFFF')
        c.pen(bx0 + 74, by0 + 29, 'hl', C['yellow'], 0.85)
        c.iconbtn(bx0 + 112, by0 + 29, 'eraser', r=0, fill=None, fg='#FFFFFF')
        c.iconbtn(bx0 + 150, by0 + 29, 'undo', r=0, fill=None, fg='#FFFFFF')
        c.pill(bx0 + bw - 80, by0 + 13, '더 보기', 13, '700', '#FFFFFF', C['ink'], h=32)
    return c.im


def other_app(cv, x0, x1, H):
    # 옆에 띄운 다른 앱 자리 (내용은 일부러 빈 회색 블록)
    cv.rect(x0, 0, x1, H, fill='#ECE9E6')
    cv.rect((x0 + x1) / 2 - 18, 10, (x0 + x1) / 2 + 18, 16, fill='#B8B2AF', r=3)
    yy = 60
    for k, (wd, hh) in enumerate([(0.55, 22), (0.9, 120), (0.8, 14), (0.7, 14), (0.9, 120), (0.6, 14)]):
        cv.rect(x0 + 28, yy, x0 + 28 + (x1 - x0 - 56) * wd, yy + hh, fill='#DEDAD6', r=8)
        yy += hh + 22
    cv.t((x0 + x1) / 2, yy + 20, '옆에 띄운 다른 앱', 14, '700', '#8C8582', 'mm')


def divider(cv, x, H):
    cv.rect(x - 5, 0, x + 5, H, fill='#1F1B1C')
    cv.rect(x - 2, H / 2 - 22, x + 2, H / 2 + 22, fill='#FFFFFF', r=2)


def note_card(cv, x0, y0, x1, lines, title):
    h = 40 + 26 * len(lines)
    cv.card(x0, y0, x1, y0 + h, r=16, fill='#FFFFFF')
    cv.t(x0 + 18, y0 + 24, title, 14, '700', C['acc2'], 'lm')
    for i, l in enumerate(lines):
        cv.circle(x0 + 22, y0 + 52 + i * 26, 3, C['acc'])
        cv.t(x0 + 34, y0 + 52 + i * 26, l, 13, '500', C['ink'], 'lm')


@screen('상태_분할화면반쪽')
def st_split_half(cv):
    W, H = cv.W, cv.H
    aw = W // 2 - 5
    im = compact_app(aw, H)
    cv.im.paste(im, (0, 0))
    cv.d = _Dr.Draw(cv.im)
    divider(cv, aw + 5, H)
    other_app(cv, aw + 10, W, H)
    note_card(cv, aw + 34, H - 190, W - 24, ['플래너 탭 5개 → 한 칸 메뉴', '도구는 한 줄, 지금 펜 크게', '종이는 창 너비에 맞춰 줄임'], '반쪽 창일 때')


@screen('상태_분할화면좁은창')
def st_split_narrow(cv):
    W, H = cv.W, cv.H
    aw = 375 if W > 1000 else 320
    other_app(cv, 0, W - aw - 10, H)
    divider(cv, W - aw - 5, H)
    im = compact_app(aw, H, narrow=True)
    cv.im.paste(im, (int((W - aw) * S), 0))
    cv.d = _Dr.Draw(cv.im)
    note_card(cv, 24, H - 190, W - aw - 34, ['종이만 남기고 도구는 아래 막대로', '더 보기에 지우개 설정·올가미·도장', '창을 넓히면 원래 배치로 돌아가요'], '좁은 창일 때')


@screen('상태_돌아왔을때')
def st_resume(cv):
    # A37: 다른 앱에 다녀와도 보던 쪽·도구·날짜 그대로
    W, H = cv.W, cv.H
    land = W > 1000
    px0, py0, px1 = planner_page(cv, '데일리')
    daily_paper(cv, px0, py0, px1, H + 600)
    if land:
        side_arrows(cv, py0, H, px0, px1)
    bw = 560 if land else W - 60
    bx0 = (W - bw) / 2
    by0 = H - (120 if land else 170)
    cv.card(bx0, by0, bx0 + bw, by0 + 92, r=22, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 28, '보던 그대로 열었어요', 15, '700', '#FFFFFF', 'lm')
    cv.t(bx0 + bw - 22, by0 + 28, '방금 전', 12, '500', '#CFC4C6', 'rm')
    x = bx0 + 22
    for chip in ['12월 14일 데일리', '오후 칸', '볼펜 · 검정 · 3']:
        wd = cv.tw(chip, 13, '700') + 28
        cv.rect(x, by0 + 50, x + wd, by0 + 80, fill='#4A3F42', r=15)
        cv.t(x + wd / 2, by0 + 65, chip, 13, '700', '#FFFFFF', 'mm')
        x += wd + 8



@screen('상태_쓰기도구최소')
def st_minimal(cv):
    # 학습 교훈: 쓰는 동안은 도구 최소. 펜을 대면 탭·패널이 접히고 작은 도구 묶음만 남음
    W, H = cv.W, cv.H
    land = W > 1000
    cv.iconbtn(38, 34, 'back', r=22)
    nw = cv.tw('오늘 · 12월 14일 월', 15, '700') + 88
    today_nav(cv, (W - nw) / 2, 16)
    cv.iconbtn(W - 36, 34, 'more', r=21)
    y = 66
    cv.rect(16, y, 296, y + 52, fill=C['cream'], r=26)
    cv.circle(46, y + 26, 21, C['accL'])
    cv.pen(46, y + 26, 'ball', C['ink'], 1.0)
    cv.circle(60, y + 39, 5, C['ink'], outline='#FFFFFF', w=1.5)
    cv.pen(94, y + 26, 'hl', C['yellow'], 0.9)
    cv.line([(122, y + 14), (122, y + 38)], '#E5D9D2', 1)
    cv.iconbtn(148, y + 26, 'eraser', r=0, fill=None)
    cv.iconbtn(190, y + 26, 'undo', r=0, fill=None)
    cv.iconbtn(232, y + 26, 'redo', r=0, fill=None)
    cv.iconbtn(272, y + 26, 'more', r=0, fill=None)
    cv.t(312, y + 26, '펜을 떼고 2초 뒤 도구가 다시 펼쳐져요', 13, '500', C['mute'], 'lm')
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    daily_paper(cv, px0, 130, px1, H + 600)
    if land:
        side_arrows(cv, 130, H, px0, px1)

# ---------------- 10회차 추가: 디자인학습 12차(날짜 이동)·14차(백업 상태) ----------------
DOTC = {'저장됨': C['green'], '저장 중': C['blue'], '오프라인': '#9A9496', '실패': '#C0392B'}


def topbar2(cv, dot='저장됨', title_on=False, dot_on=False):
    # ‹ · 오늘 · › 를 44pt 버튼으로 따로, 날짜 제목은 누르면 달력, 오른쪽에 백업 상태 점
    W = cv.W
    cv.iconbtn(34, 36, 'back', r=22)
    x = 70
    cv.rect(x, 14, x + 44, 58, fill='#FFFFFF', r=14, outline='#E5DAD7')
    cv.chev(x + 22, 36, 'l', 6, C['acc'], 2)
    x += 52
    cv.rect(x, 14, x + 66, 58, fill=C['acc'], r=14)
    cv.t(x + 33, 36, '오늘', 15, '700', '#FFFFFF', 'mm')
    x += 74
    cv.rect(x, 14, x + 44, 58, fill='#FFFFFF', r=14, outline='#E5DAD7')
    cv.chev(x + 22, 36, 'r', 6, C['acc'], 2)
    x += 60
    lab = '2026년 12월 14일 (월)'
    tw = cv.tw(lab, 16, '700') + 48
    cv.rect(x, 14, x + tw, 58, fill=C['accLL'] if title_on else '#FFFFFF', r=14, outline=C['acc'] if title_on else '#E5DAD7', w=1.6 if title_on else 1)
    cv.t(x + 16, 36, lab, 16, '700', C['ink'], 'lm')
    cv.chev(x + tw - 18, 34, 'u' if title_on else 'd', 5, C['acc'], 1.8)
    tx = x
    rx = W - 34
    cv.iconbtn(rx, 36, 'gear', r=21)
    cv.iconbtn(rx - 50, 36, 'panel', r=21)
    dw = cv.tw(dot, 13, '700') + 42
    d0 = rx - 84 - dw
    cv.rect(d0, 18, d0 + dw, 54, fill=C['accLL'] if dot_on else '#FFFFFF', r=18, outline=C['acc'] if dot_on else '#E5DAD7')
    cv.circle(d0 + 18, 36, 6, DOTC[dot])
    cv.t(d0 + 30, 36, dot, 13, '700', DOTC[dot] if dot != '저장됨' else C['ink'], 'lm')
    return tx, tw, d0, dw


def page2(cv, y0=128):
    W, H = cv.W, cv.H
    land = W > 1000
    toolbar(cv, 70) if False else None
    px0, px1 = (70, W - 70) if land else (16, W - 16)
    daily_paper(cv, px0, y0, px1, H + 600)
    if land:
        side_arrows(cv, y0, H, px0, px1)


@screen('팝업_날짜제목달력')
def pp_datecal(cv):
    # A40: 날짜 제목을 누르면 그 자리에 달력. 해·달 바로 고르기, 쓴 날 점, 오늘 채움
    W, H = cv.W, cv.H
    page2(cv, 76)
    cv.rect(0, 0, W, 72, fill=C['bg'])
    tx, tw, _, _ = topbar2(cv, title_on=True)
    dim(cv, 0.14)
    cv.d = _Dr.Draw(cv.im)
    tx, tw, _, _ = topbar2(cv, title_on=True)
    pw, ph = 420, 440
    x0 = min(tx, W - pw - 16)
    y0 = 70
    cv.card(x0, y0, x0 + pw, y0 + ph, r=20, fill='#FFFFFF')
    cv.d.polygon(cv.p(tx + 40, y0 - 9, tx + 30, y0 + 1, tx + 50, y0 + 1), fill='#FFFFFF')
    xx = x0 + 20
    for lab in ['2026년', '12월']:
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
    written = {1, 2, 3, 4, 7, 8, 9, 10, 11, 13, 14}
    for d in range(1, 32):
        k = d + 1  # 12월 1일 화요일
        r_, c_ = divmod(k, 7)
        cx = gx0 + cw * c_ + cw / 2
        cy = gy + 38 + r_ * 50
        if d == 14:
            cv.circle(cx, cy, 19, C['acc'])
            cv.t(cx, cy, '14', 15, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx, cy, str(d), 15, '500', C['acc'] if c_ == 0 else C['ink'], 'mm')
        if d in written:
            cv.circle(cx, cy + 17, 2.6, C['acc'] if d != 14 else C['acc2'])
    fy = y0 + ph - 46
    cv.line([(x0 + 20, fy - 12), (x0 + pw - 20, fy - 12)], '#EFE6E4', 1)
    cv.circle(x0 + 30, fy + 10, 3, C['acc'])
    cv.t(x0 + 40, fy + 10, '쓴 날', 13, '500', C['mute'], 'lm')
    cv.circle(x0 + 96, fy + 10, 8, C['acc'])
    cv.t(x0 + 110, fy + 10, '오늘', 13, '500', C['mute'], 'lm')
    cv.pill(x0 + pw - 150, fy - 6, '마지막 쓴 날', 13, '700', C['accL'], C['acc2'], h=32)


@screen('상태_백업상태점')
def st_backupdot(cv):
    # A41: 위쪽 상태 점(저장됨·저장 중·오프라인·실패). 누르면 마지막 백업·지금 백업·기록·휴지통이 한곳에
    W, H = cv.W, cv.H
    page2(cv, 76)
    cv.rect(0, 0, W, 72, fill=C['bg'])
    _, _, d0, dw = topbar2(cv, dot='저장됨', dot_on=True)
    pw, ph = 400, 520
    x0 = W - 16 - pw
    y0 = 70
    cv.card(x0, y0, x0 + pw, y0 + ph, r=20, fill='#FFFFFF')
    ax = d0 + dw / 2
    cv.d.polygon(cv.p(ax, y0 - 9, ax - 10, y0 + 1, ax + 10, y0 + 1), fill='#FFFFFF')
    cv.t(x0 + 22, y0 + 32, '백업 상태', 17, '700', C['ink'], 'lm')
    cv.circle(x0 + 30, y0 + 66, 6, C['green'])
    cv.t(x0 + 44, y0 + 66, '마지막 백업 오늘 오후 2:17 · 3분 전', 14, '500', C['ink'], 'lm')
    cv.t(x0 + 44, y0 + 90, '구글 드라이브 · 공책 3권', 12, '500', C['mute'], 'lm')
    cv.rect(x0 + 22, y0 + 112, x0 + pw - 22, y0 + 156, fill=C['ink'], r=14)
    cv.t(x0 + pw / 2, y0 + 134, '지금 백업', 15, '700', '#FFFFFF', 'mm')
    yy = y0 + 186
    cv.t(x0 + 22, yy, '최근 기록', 14, '700', C['acc2'], 'lm')
    cv.t(x0 + pw - 22, yy, '문제만 보기', 13, '500', C['acc'], 'rm')
    rows = [('2:17', '공책 3권 백업됨', C['green'], C['ink']), ('1:05', '공책 1권 백업됨', C['green'], C['ink']),
            ('11:42', '다시 시도해서 백업됨', C['green'], C['ink']), ('11:40', '연결이 끊겨 다시 시도했어요', '#C0392B', '#A8323A')]
    for i, (t, txt, dc, fc) in enumerate(rows):
        cy = yy + 34 + i * 36
        cv.circle(x0 + 28, cy, 4, dc)
        cv.t(x0 + 42, cy, t, 13, '700', C['mute'], 'lm')
        cv.t(x0 + 96, cy, txt, 14, '500', fc, 'lm')
    yy += 34 + 4 * 36
    cv.line([(x0 + 20, yy), (x0 + pw - 20, yy)], '#EFE6E4', 1)
    for i, lab in enumerate(['지운 페이지 (휴지통)', '이전 버전']):
        cy = yy + 28 + i * 40
        cv.t(x0 + 22, cy, lab, 14, '500', C['ink'], 'lm')
        cv.chev(x0 + pw - 30, cy, 'r', 5, C['mute'], 1.6)
    ly = y0 + ph - 40
    cv.rect(x0 + 12, ly - 14, x0 + pw - 12, ly + 24, fill=C['accLL'], r=12)
    x = x0 + 24
    for k, v in DOTC.items():
        cv.circle(x, ly + 5, 5, v)
        x = cv.t(x + 10, ly + 5, k, 12, '500', C['ink'], 'lm') + 16


@screen('상태_오프라인띠')
def st_offline(cv):
    # A41: 연결이 끊기면 빨강이 아닌 회색 띠. 기기에는 저장돼 있다고 먼저 말함. 하루 넘게 실패할 때만 빨강 띠
    W, H = cv.W, cv.H
    land = W > 1000
    page2(cv, 128)
    cv.rect(0, 0, W, 72, fill=C['bg'])
    topbar2(cv, dot='오프라인')
    cv.rect(16, 76, W - 16, 120, fill='#ECE8E7', r=14)
    cv.circle(38, 98, 6, '#9A9496')
    cv.t(54, 98, '오프라인이에요. 이 기기에는 저장돼 있고, 연결되면 백업해요.' if land else '오프라인 · 이 기기에 저장돼 있어요', 14, '500', C['ink'], 'lm')
    cv.t(W - 34, 98, '닫기', 13, '700', C['mute'], 'rm')




@screen('상태_백업실패띠')
def st_backupfail(cv):
    # A41: 마지막 성공 백업 뒤 24시간 넘게 실패할 때만 빨강 띠. 이유 한 줄 + 바로 할 일
    W, H = cv.W, cv.H
    land = W > 1000
    page2(cv, 76)
    cv.rect(0, 0, W, 72, fill=C['bg'])
    topbar2(cv, dot='실패')
    bw = 640 if land else W - 48
    bx0 = (W - bw) / 2
    by0 = H - (110 if land else 150)
    cv.card(bx0, by0, bx0 + bw, by0 + 70, r=18, fill='#FCEDEC', outline='#E7B5B0')
    cv.circle(bx0 + 26, by0 + 24, 7, '#C0392B')
    cv.t(bx0 + 42, by0 + 24, '하루 넘게 백업하지 못했어요', 15, '700', '#A8323A', 'lm')
    cv.t(bx0 + 42, by0 + 50, '마지막 백업 어제 오후 1:10 · 드라이브 공간이 부족해요', 12, '500', '#A8323A', 'lm')
    cv.pill(bx0 + bw - 216, by0 + 19, '다시 시도', 13, '700', '#C0392B', '#FFFFFF', h=32)
    cv.pill(bx0 + bw - 112, by0 + 19, '공간 확인', 13, '700', '#FFFFFF', '#A8323A', h=32, outline='#E7B5B0')


@screen('상태_휴지통되살림')
def st_trash2(cv):
    # A42: 휴지통 30일 뒤 자동 비움, 항목마다 'N일 후 삭제', 되살리면 원래 자리로
    W, H = cv.W, cv.H
    x0, y0, x1, y1 = settings_shell(cv, '휴지통')
    cv.t(x0, y0 + 14, '지운 페이지·도장은 30일 뒤 저절로 지워져요', 14, '500', C['ink'], 'lm')
    items = [('11월 21일 데일리', '27일 전에 지움', 3, 'p'), ('11월 주간 메모', '12일 전에 지움', 18, 'p'), ('도장 · 하트 스티커', '3일 전에 지움', 27, 's')]
    for k, (nm, sub, left, kd) in enumerate(items):
        yy = y0 + 40 + k * 92
        cv.card(x0, yy, x1, yy + 80, r=14, shadow=False, outline='#EFE6E4')
        cv.rect(x0 + 14, yy + 12, x0 + 54, yy + 68, fill='#FFFFFF', r=6, outline='#E3DADA')
        if kd == 'p':
            for j in range(4):
                cv.line([(x0 + 20, yy + 24 + j * 10), (x0 + 48, yy + 24 + j * 10)], '#E5DCDC', 2)
        else:
            cv.t(x0 + 34, yy + 40, '♥', 18, '400', C['acc'], 'mm')
        cv.t(x0 + 70, yy + 30, nm, 15, '700', C['ink'], 'lm')
        ex = cv.t(x0 + 70, yy + 54, sub + ' · ', 13, '500', C['mute'], 'lm')
        cv.t(ex, yy + 54, f'{left}일 후 삭제', 13, '700', '#C0392B' if left <= 3 else C['acc2'], 'lm')
        cv.pill(x1 - 104, yy + 24, '되살리기', 13, '700', C['ink'], '#FFFFFF', h=32)
    yy = y0 + 40 + 3 * 92 + 10
    cv.t(x0, yy + 14, '되살리면 지우기 전 자리(같은 날짜·같은 쪽)로 돌아가요', 13, '500', C['mute'], 'lm')
    yy += 44
    cv.card(x0, yy, x1, yy + 128, r=14, shadow=False, outline='#EFE6E4')
    cv.t(x0 + 18, yy + 30, '30일 지나면 저절로 비우기', 15, '500', C['ink'], 'lm')
    cv.toggle(x1 - 70, yy + 17, True)
    cv.line([(x0 + 16, yy + 62), (x1 - 16, yy + 62)], '#EFE6E4', 1)
    cv.t(x0 + 18, yy + 94, '지우기 3일 전에 목록 맨 위로 올려 알려 줘요', 13, '500', C['mute'], 'lm')
    if W < 1000:
        cv.pill(x0, yy + 148, '휴지통 비우기', 13, '500', '#FFFFFF', C['sun'], h=36, outline='#F0C9C6')
    bw = min(560, W - 48)
    bx0 = (W - bw) / 2
    by0 = H - (68 if W > 1000 else 150)
    cv.card(bx0, by0, bx0 + bw, by0 + 60, r=20, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 30, '12월 9일 데일리를 원래 자리로 되살렸어요', 14, '700', '#FFFFFF', 'lm')
    cv.pill(bx0 + bw - 96, by0 + 14, '가 보기', 13, '700', '#FFFFFF', C['ink'], h=32)


# ---------------- 11회차: 지금 시각 선·놓친 일 옮기기·할 일 상태 ----------------
def tl_geom(W, H):
    # daily_paper와 같은 계산: 타임 트래커·할 일 자리
    land = W > 1000
    x0, x1 = (70, W - 70) if land else (16, W - 16)
    pw = x1 - x0
    pad = 40 * min(1, pw / 1000 + 0.05)
    L, R = x0 + pad, x1 - pad
    yy = 126 + 46 + 132 + 18 + 62
    colL1 = L + (R - L) * 0.47
    colR0 = colL1 + 18
    g = dict(L=L, R=R, colL1=colL1, colR0=colR0, ry=yy, by=yy + 36, gx=colR0 + 54, hh=40,
             tdy=yy + 166 + 36)
    g['y'] = lambda h, m=0: g['by'] + (h - 6 + m / 60) * 40
    return g


def tick(cv, cx, cy, done=True):
    if done:
        cv.circle(cx, cy, 10, C['acc'])
        cv.line([(cx - 4.5, cy), (cx - 1, cy + 3.5), (cx + 5, cy - 3.5)], '#FFFFFF', 2)
    else:
        cv.circle(cx, cy, 10, '#FFFFFF', outline=C['acc'], w=1.4)


def missed_block(cv, g, h0, m0, h1, m1, lab, moved=None):
    x0, x1 = g['gx'] + 6, g['R'] - 10
    ya, yb = g['y'](h0, m0) + 3, g['y'](h1, m1) - 3
    cv.rect(x0, ya, x1, yb, fill='#FFFFFF')
    cv.rect(x0, ya, x1, yb, fill='#F6F1F0', r=8)
    for a, b, c2, d2 in [(x0, ya, x1, ya), (x1, ya, x1, yb), (x1, yb, x0, yb), (x0, yb, x0, ya)]:
        cv.dash(a, b, c2, d2, C['acc'], 1.4, 5, 4)
    ex = cv.hand(x0 + 10, ya + 2, lab, 21, C['faint'] if moved else '#8E8486')
    if moved:
        cv.badge(ex + 8, ya + 8, moved, '#FFFFFF', C['acc2'], 10)
    else:
        cv.badge(ex + 8, ya + 8, '놓침', C['acc'], '#FFFFFF', 10)
        tick(cv, x1 - 20, ya + 18, False)


def tl_header(cv, g, right_pill):
    x0, x1, y0 = g['colR0'], g['R'], g['ry']
    cv.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 34, fill=C['accLL'], r=13)
    cv.rect(x0 + 1, y0 + 20, x1 - 1, y0 + 34, fill=C['accLL'])
    cv.t(x0 + 16, y0 + 18, '하루 흐름 · 타임 트래커', 14, '700', C['acc2'], 'lm')
    if right_pill:
        wd = cv.tw(right_pill, 12, '700') + 40
        px = x1 - 10 - wd
        cv.rect(px, y0 + 5, x1 - 10, y0 + 31, fill=C['acc'], r=13)
        cv.t(px + 12, y0 + 18, right_pill, 12, '700', '#FFFFFF', 'lm')
        cv.chev(x1 - 24, y0 + 18, 'r', 4, '#FFFFFF', 1.8)


@screen('상태_놓친일정')
def st_missed(cv, toast=True):
    # A43: 지금 시각이 지난 일정에 '했음/놓침' 표시, 놓친 일 옮기기 버튼
    W, H = cv.W, cv.H
    s_daily(cv)
    g = tl_geom(W, H)
    tl_header(cv, g, '놓친 일 1개 옮기기')
    tick(cv, g['R'] - 30, g['y'](7, 0) + 21, True)
    tick(cv, g['R'] - 30, g['y'](13, 0) + 21, True)
    missed_block(cv, g, 9, 30, 11, 0, '블로그 초안')
    # 지금 선 위 설명
    ny = g['y'](14, 20)
    land = W > 1000
    nx0 = g['gx'] + 10
    cv.rect(nx0, ny + 4, nx0 + 214, ny + 24, fill='#FFFFFF', r=10, outline='#EADFDF')
    cv.t(nx0 + 10, ny + 14, '지난 일정은 동그라미로 했음 표시', 10, '500', C['mute'], 'lm')
    if not land and toast:
        # 세로: 아래 안내 띠
        by0 = H - 120
        cv.card(40, by0, W - 40, by0 + 52, r=26, fill=C['ink'])
        cv.t(64, by0 + 26, '오전 9:30 블로그 초안을 놓쳤어요', 14, '700', '#FFFFFF', 'lm')
        cv.pill(W - 40 - 118, by0 + 10, '옮기기', 13, '700', '#FFFFFF', C['ink'], h=32)


@screen('팝업_놓친일옮기기')
def pp_move_missed(cv):
    # A44: 놓친 일을 어디로 옮길지 고르기 (오늘 빈 시간 추천)
    W, H = cv.W, cv.H
    land = W > 1000
    st_missed(cv, toast=False)
    dim(cv, 0.28)
    g = tl_geom(W, H)
    pw, ph = (470, 680) if land else (500, 680)
    x0 = g['R'] - pw if land else (W - pw) / 2
    y0 = g['ry'] + 44 if land else g['ry'] + 44
    if land:
        y0 = 132
    ax = g['R'] - 80 if land else None
    if land:
        x0 = g['R'] - pw
    cv.card(x0, y0, x0 + pw, y0 + ph, r=22, fill=C['dlg'])
    cv.t(x0 + 24, y0 + 36, '놓친 일 옮기기', 19, '700', C['ink'], 'lm')
    cv.t(x0 + 24, y0 + 60, '지금(오후 2:20)보다 먼저 끝나야 했던 일정', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x0 + pw - 34, y0 + 36, 'x', r=15, fill='#FFFFFF')
    yy = y0 + 84
    cv.rect(x0 + 20, yy, x0 + pw - 20, yy + 58, fill='#FFFFFF', r=14, outline='#EFE6E4')
    cv.rect(x0 + 32, yy + 12, x0 + 38, yy + 46, fill=C['p2'], r=3)
    cv.hand(x0 + 48, yy + 4, '블로그 초안', 22, C['ink'])
    cv.t(x0 + 50, yy + 44, '오전 9:30 – 11:00 · 1시간 30분', 11, '400', C['mute'], 'lm')
    cv.t(x0 + pw - 36, yy + 29, '사실 했어요', 12, '500', C['acc'], 'rm')
    yy += 78
    cv.t(x0 + 24, yy, '어디로 옮길까요', 13, '700', C['acc2'], 'lm')
    yy += 18
    opts = [('오늘 빈 시간', '오후 4:30 – 6:00', True, '추천'), ('내일 같은 시간', '12월 15일 화 오전 9:30', False, None),
            ('할 일로 보내기', '시간 없이 오늘 할 일 맨 위로', False, None), ('날짜 고르기', '달력에서 날짜·시간', False, None)]
    for lab, sub, sel, tag in opts:
        cv.rect(x0 + 20, yy, x0 + pw - 20, yy + 56, fill='#FFFFFF', r=14, outline=C['acc'] if sel else '#EFE6E4', w=1.6 if sel else 1)
        cx = x0 + 44
        if sel:
            cv.circle(cx, yy + 28, 10, C['acc'])
            cv.circle(cx, yy + 28, 4, '#FFFFFF')
        else:
            cv.circle(cx, yy + 28, 10, outline='#B9AEAE', w=1.4)
        ex = cv.t(cx + 22, yy + 19, lab, 15, '700' if sel else '500', C['ink'], 'lm')
        if tag:
            cv.badge(cx + 22 + cv.tw(lab, 15, '700') + 8, yy + 9, tag, C['accL'], C['acc2'], 10)
        cv.t(cx + 22, yy + 40, sub, 12, '400', C['mute'], 'lm')
        if lab == '날짜 고르기':
            cv.chev(x0 + pw - 42, yy + 28, 'r', 5, C['mute'], 1.8)
        yy += 64
    # 미리보기: 오후 2시~7시
    yy += 6
    cv.t(x0 + 24, yy + 6, '들어갈 자리', 12, '700', C['acc2'], 'lm')
    yy += 34
    hh = 28
    tx0, tx1 = x0 + 64, x0 + pw - 24
    for k, hr in enumerate(range(14, 19)):
        y = yy + k * hh
        cv.t(x0 + 44, y, str(hr - 12), 11, '500', C['mute'], 'mm')
        cv.line([(tx0, y), (tx1, y)], '#ECE6E6', 1)
    cv.line([(tx0, yy), (tx0, yy + 5 * hh)], '#E6DEDE', 1)
    def yt(h, m=0):
        return yy + (h - 14 + m / 60) * hh
    cv.rect(tx0 + 4, yt(15) + 2, tx1 - 4, yt(16, 30) - 2, fill=C['p4'], r=6)
    cv.t(tx0 + 14, (yt(15) + yt(16, 30)) / 2, '치과', 12, '500', '#5A4E50', 'lm')
    ga, gb = yt(16, 30) + 2, yt(18) - 2
    cv.rect(tx0 + 4, ga, tx1 - 4, gb, fill='#FBEFF2', r=6)
    for a, b, c2, d2 in [(tx0 + 4, ga, tx1 - 4, ga), (tx1 - 4, ga, tx1 - 4, gb), (tx1 - 4, gb, tx0 + 4, gb), (tx0 + 4, gb, tx0 + 4, ga)]:
        cv.dash(a, b, c2, d2, C['acc'], 1.4, 5, 4)
    cv.t(tx0 + 14, (ga + gb) / 2, '블로그 초안 · 여기로', 12, '700', C['acc'], 'lm')
    ny = yt(14, 20)
    cv.line([(tx0 - 4, ny), (tx1, ny)], C['acc'], 1.4)
    cv.circle(tx0 - 4, ny, 3, C['acc'])
    by = y0 + ph - 58
    cv.pill(x0 + pw - 214, by, '나중에', 14, '500', '#FFFFFF', h=40, outline='#E3DADA')
    cv.pill(x0 + pw - 118, by, '옮기기', 14, '700', C['ink'], '#FFFFFF', h=40, padx=22)


@screen('상태_놓친일옮김')
def st_moved(cv):
    # A44 결과: 원래 자리엔 흐린 자국, 새 자리에 블록, 되돌리기
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    g = tl_geom(W, H)
    tl_header(cv, g, None)
    cv.t(g['R'] - 14, g['ry'] + 18, '놓친 일 없음', 11, '500', C['green'], 'rm')
    tick(cv, g['R'] - 30, g['y'](7, 0) + 21, True)
    tick(cv, g['R'] - 30, g['y'](13, 0) + 21, True)
    missed_block(cv, g, 9, 30, 11, 0, '블로그 초안', moved='오후 4:30으로 옮김')
    if not land:
        ya, yb = g['y'](16, 30) + 3, g['y'](18, 0) - 3
        cv.rect(g['gx'] + 6, ya, g['R'] - 10, yb, fill=C['p2'], r=8)
        ex = cv.hand(g['gx'] + 16, ya + 2, '블로그 초안', 21, '#3A3234')
        cv.badge(ex + 8, ya + 8, '옮겨 옴', '#FFFFFF', C['acc2'], 10)
    bw = min(560, W - 48)
    bx0 = (W - bw) / 2
    by0 = H - (70 if land else 76)
    cv.card(bx0, by0, bx0 + bw, by0 + 52, r=26, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 26, '블로그 초안을 오후 4:30 – 6:00으로 옮겼어요', 14, '700', '#FFFFFF', 'lm')
    cv.pill(bx0 + bw - 104, by0 + 10, '되돌리기', 13, '700', '#FFFFFF', C['ink'], h=32)


@screen('팝업_할일상태')
def pp_todo_state(cv):
    # A45: 네모를 꾹 누르면 상태 고르기 (할 일·진행 중·완료·내일로·날짜 고르기)
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    g = tl_geom(W, H)
    ry = g['tdy'] + 24 + 2 * 36  # '운동 30분' 줄
    bx = g['L'] + 18
    cv.rect(bx - 6, ry - 15, bx + 24, ry + 15, outline=C['acc'], w=2, r=7)
    pw, ph = 300, 352
    x0 = bx - 10
    if land:
        y0 = ry - 26 - ph
        cv.card(x0, y0, x0 + pw, y0 + ph, r=18)
        cv.d.polygon(cv.p(bx + 9 - 12, y0 + ph, bx + 9, y0 + ph + 11, bx + 9 + 12, y0 + ph), fill='#FFFFFF')
    else:
        y0 = ry + 26
        cv.d.polygon(cv.p(bx + 9 - 12, y0, bx + 9, y0 - 11, bx + 9 + 12, y0), fill='#FFFFFF')
        cv.card(x0, y0, x0 + pw, y0 + ph, r=18)
    cv.t(x0 + 20, y0 + 26, '운동 30분', 14, '700', C['ink'], 'lm')
    cv.t(x0 + pw - 18, y0 + 26, '상태 바꾸기', 11, '400', C['mute'], 'rm')
    cv.line([(x0 + 14, y0 + 46), (x0 + pw - 14, y0 + 46)], '#EFE6E4', 1)
    rows = [('할 일', 0, '지금 상태'), ('진행 중', 1, '반만 칠한 네모'), ('완료', 2, '한 번 누르면 바로'),
            ('내일로', 3, '내일 할 일로 옮김'), ('날짜 고르기', 4, '달력에서')]
    yy = y0 + 56
    for lab, st, sub in rows:
        sel = st == 0
        if sel:
            cv.rect(x0 + 8, yy, x0 + pw - 8, yy + 46, fill=C['accLL'], r=12)
        sx = x0 + 22
        if st < 4:
            todo_icon(cv, sx, yy + 23, st)
        else:
            cv.rect(sx, yy + 14, sx + 18, yy + 32, outline='#B9AEAE', w=1.4, r=4)
            cv.line([(sx, yy + 19), (sx + 18, yy + 19)], '#B9AEAE', 1.4)
        cv.t(sx + 32, yy + 16, lab, 14, '700' if sel else '500', C['ink'], 'lm')
        cv.t(sx + 32, yy + 34, sub, 11, '400', C['mute'], 'lm')
        if sel:
            cv.line([(x0 + pw - 34, yy + 23), (x0 + pw - 29, yy + 28), (x0 + pw - 20, yy + 18)], C['acc'], 2)
        yy += 52
    cv.t(x0 + 20, y0 + ph - 20, '네모: 한 번 누르면 완료 · 꾹 누르면 이 메뉴', 11, '500', C['acc'], 'lm')


def todo_icon(cv, bx, y, st):
    if st == 0:
        cv.rect(bx, y - 9, bx + 18, y + 9, outline='#B9AEAE', w=1.4, r=4)
    elif st == 1:
        cv.rect(bx, y - 9, bx + 18, y + 9, outline=C['acc'], w=1.6, r=4)
        cv.d.pieslice(cv.p(bx + 3, y - 6, bx + 15, y + 6), 90, 270, fill=C['acc'])
    elif st == 2:
        cv.rect(bx, y - 9, bx + 18, y + 9, fill=C['acc'], r=4)
        cv.line([(bx + 4, y), (bx + 8, y + 4), (bx + 14, y - 4)], '#FFFFFF', 2)
    else:
        cv.rect(bx, y - 9, bx + 18, y + 9, outline='#B9AEAE', w=1.4, r=4)
        cv.line([(bx + 4, y), (bx + 14, y)], C['faint'], 1.4)


# ---------------- 12회차: 가져오기 겹침·휴지통 여러 개·쪽 목록 줄 ----------------
ORG = '#D9822B'
_THUMB = {}


def thumb():
    if 'd' not in _THUMB:
        th = snap(lambda c: daily_paper(c, 0, 0, 1194, 1600), 1194, 1500)
        _THUMB['d'] = th.crop((0, 0, th.size[0], int(th.size[0] * 1.25)))
    return _THUMB['d']


def check_circle(cv, cx, cy, on, r=11):
    if on:
        cv.circle(cx, cy, r, C['acc'])
        cv.line([(cx - 5, cy), (cx - 1.5, cy + 3.5), (cx + 5, cy - 4)], '#FFFFFF', 2)
    else:
        cv.circle(cx, cy, r, '#FFFFFF', outline='#B9AEAE', w=1.4)


@screen('팝업_가져오기겹침')
def pp_import_conflict(cv):
    # A46: 백업 가져오기에서 같은 날짜가 겹치면 [둘 다 유지][바꾸기][건너뛰기], 기본 선택 없음
    W, H = cv.W, cv.H
    land = W > 1000
    st_backup(cv)
    dim(cv, 0.3)
    dw, dh = (700, 588) if land else (700, 588)
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    x1 = x0 + dw
    cv.card(x0, y0, x1, y0 + dh, r=24, fill=C['dlg'])
    cv.t(x0 + 28, y0 + 38, '같은 날짜가 이미 있어요', 20, '700', C['ink'], 'lm')
    cv.t(x0 + 28, y0 + 64, '백업 파일 가져오기 · 겹침 4개 중 1번째', 12, '400', C['mute'], 'lm')
    cv.iconbtn(x1 - 36, y0 + 38, 'x', r=16, fill='#FFFFFF')
    cv.t(x0 + 28, y0 + 100, '12월 9일 데일리', 16, '700', C['acc2'], 'lm')
    cw = (dw - 56 - 16) / 2
    ty = y0 + 120
    tb = thumb()
    cols = [('이 기기', '고친 날 12월 13일 밤 9:40', '필기 214획 · 메모 2개', True),
            ('백업 파일 (12월 11일)', '고친 날 12월 9일 밤 10:05', '필기 168획 · 메모 1개', False)]
    for k, (nm, d1, d2, newer) in enumerate(cols):
        cx0 = x0 + 28 + k * (cw + 16)
        cv.card(cx0, ty, cx0 + cw, ty + 250, r=16, shadow=False, outline=C['acc'] if newer else '#EFE6E4')
        cv.t(cx0 + 16, ty + 24, nm, 14, '700', C['ink'], 'lm')
        if newer:
            cv.badge(cx0 + cw - 70, ty + 14, '더 최신', C['accL'], C['acc2'], 10)
        tw2 = cw - 32
        paste_img(cv, tb.crop((0, 0, tb.size[0], int(tb.size[0] * 0.42))), cx0 + 16, ty + 42, tw2, tw2 * 0.42, 8)
        cv.rect(cx0 + 16, ty + 42, cx0 + 16 + tw2, ty + 42 + tw2 * 0.42, outline='#EFE6E4', r=8)
        yb = ty + 54 + tw2 * 0.42
        cv.t(cx0 + 16, yb + 14, d1, 13, '700' if newer else '400', C['ink'], 'lm')
        cv.t(cx0 + 16, yb + 38, d2, 12, '400', C['mute'], 'lm')
    yy = ty + 266
    cv.rect(x0 + 28, yy, x1 - 28, yy + 40, fill='#FFF3E6', r=12, outline='#F2D2AE')
    cv.circle(x0 + 48, yy + 20, 5, ORG)
    cv.t(x0 + 62, yy + 20, '이 기기 것이 더 최신이에요. 바꾸면 12월 10일 뒤에 쓴 획이 빠져요', 13, '500', '#8A4B12', 'lm')
    yy += 58
    bw = (dw - 56 - 24) / 3
    opts = [('둘 다 유지', '백업 것은 12월 9일 2쪽으로'), ('바꾸기', '이 기기 것을 백업 것으로'), ('건너뛰기', '이 기기 것 그대로')]
    for k, (lab, sub) in enumerate(opts):
        bx = x0 + 28 + k * (bw + 12)
        cv.rect(bx, yy, bx + bw, yy + 74, fill='#FFFFFF', r=14, outline='#D9CDCD', w=1.2)
        cv.t(bx + bw / 2, yy + 26, lab, 15, '700', C['ink'], 'mm')
        cv.t(bx + bw / 2, yy + 52, sub, 11, '400', C['mute'], 'mm')
    yy += 96
    cv.rect(x0 + 28, yy, x0 + 46, yy + 18, outline='#B9AEAE', w=1.4, r=4)
    cv.t(x0 + 56, yy + 9, '남은 겹침 3개에도 같은 선택 쓰기', 13, '500', C['ink'], 'lm')
    cv.t(x1 - 28, yy + 9, '고르지 않고 닫으면 건너뛰어요', 12, '400', C['mute'], 'rm')


def trash_rows(cv, x0, y0, x1, items, select, rh=72):
    for k, (nm, sub, left, kd, sel) in enumerate(items):
        yy = y0 + k * (rh + 10)
        cv.card(x0, yy, x1, yy + rh, r=14, shadow=False, outline=C['acc'] if sel else '#EFE6E4', fill=C['accLL'] if sel else '#FFFFFF')
        lx = x0
        if select:
            check_circle(cv, x0 + 26, yy + rh / 2, sel)
            lx = x0 + 40
        cv.rect(lx + 14, yy + 10, lx + 50, yy + rh - 10, fill='#FFFFFF', r=6, outline='#E3DADA')
        if kd == 'p':
            for j in range(4):
                cv.line([(lx + 20, yy + 20 + j * 10), (lx + 44, yy + 20 + j * 10)], '#E5DCDC', 2)
        else:
            cv.t(lx + 32, yy + rh / 2, '♥', 16, '400', C['acc'], 'mm')
        cv.t(lx + 64, yy + 26, nm, 15, '700', C['ink'], 'lm')
        ex = cv.t(lx + 64, yy + 50, sub + ' · ', 12, '500', C['mute'], 'lm')
        cv.t(ex, yy + 50, f'{left}일 후 삭제', 12, '700', ORG if left <= 7 else C['acc2'], 'lm')
        if not select:
            cv.pill(x1 - 104, yy + rh / 2 - 16, '되살리기', 13, '700', C['ink'], '#FFFFFF', h=32)


TRASH5 = [('11월 17일 데일리', '26일 전에 지움', 4, 'p', True), ('11월 21일 데일리', '23일 전에 지움', 7, 'p', True),
          ('12월 2일 데일리 2쪽', '8일 전에 지움', 22, 'p', True), ('11월 주간 메모', '12일 전에 지움', 18, 'p', False),
          ('도장 · 하트 스티커', '3일 전에 지움', 27, 's', False)]


@screen('상태_휴지통여러개')
def st_trash_multi(cv):
    # A47: 여러 개 골라 한 번에 되살리기, 7일 이하 주황, 영원히 지우기는 따로
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = settings_shell(cv, '휴지통')
    cv.t(x0, y0 + 14, '3개 선택됨', 16, '700', C['ink'], 'lm')
    cv.t(x1 - 70, y0 + 14, '모두 선택', 13, '500', C['acc'], 'rm')
    cv.t(x1, y0 + 14, '취소', 13, '500', C['mute'], 'rm')
    n = 5 if not land else 5
    rh = 60 if land else 72
    trash_rows(cv, x0, y0 + 38, x1, TRASH5[:n], True, rh)
    yy = y0 + 38 + n * (rh + 10) + 4
    cv.circle(x0 + 6, yy + 10, 5, ORG)
    cv.t(x0 + 18, yy + 10, '7일 안에 지워질 항목은 주황색이에요', 12, '500', C['mute'], 'lm')
    if not land:
        yy += 36
        cv.t(x0, yy + 10, '되살리면 지우기 전 자리(같은 날짜·같은 쪽)로 돌아가요', 13, '500', C['mute'], 'lm')
    by = y1 - 50
    cv.pill(x0, by, '되살리기 3개', 14, '700', C['ink'], '#FFFFFF', h=42, padx=22)
    wd = cv.tw('영원히 지우기', 14, '700') + 36
    cv.pill(x1 - wd, by, '영원히 지우기', 14, '700', '#FFFFFF', '#C0392B', h=42, padx=18, outline='#E7B4AE')


@screen('팝업_영구삭제확인')
def pp_perm_delete(cv):
    # A47: 영원히 지우기만 빨강, 한 번 더 묻기
    W, H = cv.W, cv.H
    st_trash_multi(cv)
    dim(cv, 0.3)
    dw, dh = 460, 300
    x0, y0 = (W - dw) / 2, (H - dh) / 2
    x1 = x0 + dw
    cv.card(x0, y0, x1, y0 + dh, r=22)
    cv.circle(x0 + 44, y0 + 46, 18, '#FBE3E0')
    cv.t(x0 + 44, y0 + 46, '!', 20, '700', '#C0392B', 'mm')
    cv.t(x0 + 74, y0 + 38, '3개를 영원히 지울까요?', 18, '700', '#C0392B', 'lm')
    cv.t(x0 + 74, y0 + 62, '지우면 이 기기에서 되살릴 수 없어요', 12, '400', C['mute'], 'lm')
    for k, nm in enumerate(['11월 17일 데일리', '11월 21일 데일리', '12월 2일 데일리 2쪽']):
        yy = y0 + 98 + k * 34
        cv.circle(x0 + 34, yy, 3, C['faint'])
        cv.t(x0 + 46, yy, nm, 14, '500', C['ink'], 'lm')
    cv.t(x0 + 28, y0 + 214, '12월 11일 백업 파일에는 2개가 남아 있어요', 12, '500', C['mute'], 'lm')
    by = y0 + dh - 62
    cv.pill(x1 - 274, by, '취소', 14, '500', '#FFFFFF', h=42, padx=26, outline='#E3DADA')
    cv.pill(x1 - 182, by, '영원히 지우기', 14, '700', '#C0392B', '#FFFFFF', h=42, padx=18)


PAGES_L = [('12월 13일 일', '', 'ok'), ('12월 14일 월', '1/2쪽', 'warn'), ('12월 14일 월', '2/2쪽', 'warn')]
PAGES_P = [('12월 11일 금', '', 'ok'), ('12월 12일 토', '', 'gone'), ('12월 13일 일', '', 'ok'),
           ('12월 14일 월', '1/2쪽', 'warn'), ('12월 14일 월', '2/2쪽', 'warn')]


def page_strip(cv, x0, y0, x1, y1, items, cur=1, select=None, tw2=150, lift=None):
    # 왼쪽 쪽 목록 줄: 크기 3단계, 썸네일 아래 큰 날짜, 백업 표시
    cv.rect(x0, y0, x1, y1, fill='#FBF6F5')
    cv.line([(x1, y0), (x1, y1)], '#EADFDF', 1)
    if select is None:
        cv.t(x0 + 16, y0 + 22, '쪽 목록', 14, '700', C['ink'], 'lm')
        cv.iconbtn(x1 - 24, y0 + 22, 'back', r=14, fill='#FFFFFF')
        cv.seg(x0 + 14, y0 + 44, ['작게', '보통', '크게'], 1, h=28, size=11)
    else:
        cv.t(x0 + 16, y0 + 22, f'{len(select)}쪽 선택', 14, '700', C['acc'], 'lm')
        cv.t(x1 - 16, y0 + 22, '취소', 13, '500', C['mute'], 'rm')
        cv.t(x0 + 16, y0 + 50, '꾹 눌러 끌어 옮기기', 11, '400', C['mute'], 'lm')
        cv.t(x0 + 16, y0 + 68, '목록 끝에 대면 천천히 넘어가요', 11, '400', C['mute'], 'lm')
    tb = thumb()
    th2 = tw2 * 1.25
    yy = y0 + 86
    tx = x0 + (x1 - x0 - tw2) / 2
    for k, (dt, pg, bk) in enumerate(items):
        if yy > y1:
            break
        if lift is not None and k == lift:
            cv.rect(tx, yy, tx + tw2, yy + th2, fill='#F4EEED', r=8)
            for a, b, c2, d2 in [(tx, yy, tx + tw2, yy), (tx + tw2, yy, tx + tw2, yy + th2), (tx + tw2, yy + th2, tx, yy + th2), (tx, yy + th2, tx, yy)]:
                cv.dash(a, b, c2, d2, C['acc'], 1.4, 5, 4)
            cv.t(tx + tw2 / 2, yy + th2 / 2, '옮기는 중', 12, '500', C['faint'], 'mm')
        else:
            if bk == 'gone':
                cv.rect(tx, yy, tx + tw2, yy + th2, fill='#EFEAEA', r=8, outline='#DDD4D4')
                cv.t(tx + tw2 / 2, yy + th2 / 2 - 10, '이 기기에 없음', 12, '700', '#8E8486', 'mm')
                cv.t(tx + tw2 / 2, yy + th2 / 2 + 12, '백업에서 받기', 11, '500', C['acc'], 'mm')
            else:
                paste_img(cv, tb, tx, yy, tw2, th2, 8)
                on = k == cur
                cv.rect(tx, yy, tx + tw2, yy + th2, outline=C['acc'] if on else '#E5DCDC', w=2.4 if on else 1, r=8)
            if bk == 'warn':
                cv.circle(tx + tw2 - 12, yy + 12, 10, ORG)
                cv.t(tx + tw2 - 12, yy + 12, '!', 12, '700', '#FFFFFF', 'mm')
            if select is not None:
                check_circle(cv, tx + 14, yy + 14, k in select)
        ex = cv.t(tx, yy + th2 + 18, dt, 15, '700', C['acc'] if k == cur else C['ink'], 'lm')
        if pg:
            cv.t(tx + tw2, yy + th2 + 18, pg, 11, '500', C['mute'], 'rm')
        yy += th2 + 40


@screen('상태_쪽목록줄')
def st_page_strip(cv):
    # A48: 넓은 화면 왼쪽 접는 쪽 목록 줄, 크기 3단계, 날짜 크게, 백업 안 된 쪽은 주황 느낌표
    W, H = cv.W, cv.H
    land = W > 1000
    if land:
        planner_bar(cv, '데일리')
        toolbar(cv, 62)
        sx1 = 206
        cv.card(sx1 + 14, 126, W - 16, H + 40, r=0)
        daily_paper(cv, sx1 + 14, 126, W - 16, H + 600)
        page_strip(cv, 0, 118, sx1, H, PAGES_L, cur=1)
    else:
        s_daily(cv)
        dim(cv, 0.22)
        sx1 = 220
        cv.card(0, 118, sx1, H, r=0, fill='#FBF6F5')
        page_strip(cv, 0, 118, sx1, H, PAGES_P, cur=3, tw2=140)
    # 아래 안내
    lx = 16
    ly = H - 30
    cv.rect(lx - 4, ly - 16, sx1 - 12, ly + 16, fill='#FFFFFF', r=16, outline='#EADFDF')
    cv.circle(lx + 12, ly, 7, ORG)
    cv.t(lx + 12, ly, '!', 9, '700', '#FFFFFF', 'mm')
    cv.t(lx + 26, ly, '아직 백업 안 된 쪽', 11, '500', C['ink'], 'lm')


@screen('상태_쪽선택옮기기')
def st_page_move(cv):
    # A49: [쪽 선택] 뒤 앞으로·뒤로·다른 날짜로, 끌 때 들어갈 자리 줄, 가장자리 천천히 넘김
    W, H = cv.W, cv.H
    land = W > 1000
    items = PAGES_L if land else PAGES_P
    cur = 1 if land else 3
    sel = {2} if land else {2, 4}
    lift = 2 if land else 4
    if land:
        planner_bar(cv, '데일리')
        toolbar(cv, 62)
        sx1 = 206
        cv.card(sx1 + 14, 126, W - 16, H + 40, r=0)
        daily_paper(cv, sx1 + 14, 126, W - 16, H + 600)
        page_strip(cv, 0, 118, sx1, H, items, cur=cur, select=sel, lift=lift)
        tw2, th2 = 150, 187.5
        tx = (sx1 - tw2) / 2
        ins_y = 118 + 86 + (th2 + 40) * 1 - 7
    else:
        s_daily(cv)
        dim(cv, 0.22)
        sx1 = 220
        cv.card(0, 118, sx1, H, r=0, fill='#FBF6F5')
        page_strip(cv, 0, 118, sx1, H, items, cur=cur, select=sel, tw2=140, lift=lift)
        tw2, th2 = 140, 175
        tx = (sx1 - tw2) / 2
        ins_y = 118 + 86 + (th2 + 40) * 1 - 7
    # 들어갈 자리 줄
    cv.line([(tx - 8, ins_y), (tx + tw2 + 8, ins_y)], C['acc'], 3)
    cv.circle(tx - 8, ins_y, 5, C['acc'])
    # 끌고 있는 쪽
    gx, gy = sx1 + 60, ins_y - 40
    paste_img(cv, thumb(), gx, gy, tw2 * 0.9, th2 * 0.9, 8)
    cv.rect(gx, gy, gx + tw2 * 0.9, gy + th2 * 0.9, outline=C['acc'], w=2.4, r=8)
    cv.badge(gx + tw2 * 0.9 - 32, gy - 10, str(len(sel)), C['acc'], '#FFFFFF', 11)
    cv.dash(sx1 - 14, ins_y, gx - 6, gy + 30, C['acc'], 1.2, 4, 4)
    cv.badge(gx + 8, gy + th2 * 0.9 + 8, '줄 자리에 놓기', C['acc'], '#FFFFFF', 10)
    # 아래 행동 막대
    bw = min(640, W - sx1 - 60)
    bx0 = sx1 + (W - sx1 - bw) / 2
    by0 = H - (74 if land else 90)
    cv.card(bx0, by0, bx0 + bw, by0 + 56, r=28, fill=C['ink'])
    cv.t(bx0 + 22, by0 + 28, f'{len(sel)}쪽', 14, '700', '#FFFFFF', 'lm')
    xx = bx0 + 70
    for lab in ['앞으로 옮기기', '뒤로 옮기기', '다른 날짜로']:
        xx = cv.pill(xx, by0 + 11, lab, 13, '700', '#3B3235', '#FFFFFF', h=34) + 8



# ---------------- 13회차: 끌어 붙이기·선택 상자·획 사라짐 도움말·펜 점검 ----------------
def tint(cv, x0, y0, x1, y1, col, a):
    box_ = (int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S))
    reg = cv.im.crop(box_)
    cv.im.paste(_Im.blend(reg, _Im.new('RGB', reg.size, col), a), box_)
    cv.d = _Dr.Draw(cv.im)


def dash_box(cv, x0, y0, x1, y1, col, w=2, on=8, off=6):
    cv.dash(x0, y0, x1, y0, col, w, on, off)
    cv.dash(x0, y1, x1, y1, col, w, on, off)
    for xx in (x0, x1):
        yy = y0
        while yy < y1:
            cv.line([(xx, yy), (xx, min(yy + on, y1))], col, w)
            yy += on + off


def photo_tile(cv, x0, y0, x1, y1, k):
    photo(cv, x0, y0, x1, y1)
    cols = ['#FFFFFF', '#F2B8C8', '#B8D4F2', '#F7DFA0', '#C9E4C9', '#D9C7F0']
    if k % 6:
        tint(cv, x0, y0, x1, y1, cols[k % 6], 0.35)


def photo_app(cv, x0, x1, H, drag=None):
    cv.rect(x0, 0, x1, H, fill='#ECE9E6')
    cv.rect((x0 + x1) / 2 - 18, 10, (x0 + x1) / 2 + 18, 16, fill='#B8B2AF', r=3)
    cv.t(x0 + 24, 50, '사진', 22, '700', '#5E5856', 'lm')
    cv.t(x0 + 24, 80, '옆에 띄운 다른 앱 · 최근 항목', 12, '500', '#8C8582', 'lm')
    g = 6
    tw_ = (x1 - x0 - 48 - 2 * g) / 3
    for k in range(15):
        r_, c_ = divmod(k, 3)
        tx = x0 + 24 + c_ * (tw_ + g)
        ty = 104 + r_ * (tw_ + g)
        if ty + tw_ > H - 10:
            break
        photo_tile(cv, tx, ty, tx + tw_, ty + tw_, k)
        if k == drag:
            tint(cv, tx, ty, tx + tw_, ty + tw_, '#FFFFFF', 0.6)
            dash_box(cv, tx + 2, ty + 2, tx + tw_ - 2, ty + tw_ - 2, '#8C8582', 1.5, 5, 4)
    return tw_


FILES = [('여행 일정.pages', 'Pages 문서 · 어제', '#E9A23B'), ('가계부 12월.numbers', 'Numbers · 3일 전', '#5BAA6A'),
         ('영수증.pdf', 'PDF · 지난주', '#D2554A'), ('카페 사진.jpg', '사진 · 지난주', '#6C9BD2'), ('회의 메모.txt', '글 · 11월', '#8C8582')]


def doc_icon(cv, x, y, col, w=30, h=38):
    cv.rect(x, y, x + w, y + h, fill='#FFFFFF', r=5, outline='#D5CFCC')
    cv.rect(x, y + h - 12, x + w, y + h, fill=col, r=3)
    for j in range(3):
        cv.line([(x + 6, y + 8 + j * 7), (x + w - 6, y + 8 + j * 7)], '#DDD7D4', 2)


def files_app(cv, x0, x1, H, drag=0):
    cv.rect(x0, 0, x1, H, fill='#ECE9E6')
    cv.rect((x0 + x1) / 2 - 18, 10, (x0 + x1) / 2 + 18, 16, fill='#B8B2AF', r=3)
    cv.t(x0 + 24, 50, '파일', 22, '700', '#5E5856', 'lm')
    cv.t(x0 + 24, 80, '옆에 띄운 다른 앱 · 최근 항목', 12, '500', '#8C8582', 'lm')
    for k, (nm, sub, col) in enumerate(FILES):
        yy = 104 + k * 66
        cv.rect(x0 + 16, yy, x1 - 16, yy + 58, fill='#F6F4F3', r=12)
        doc_icon(cv, x0 + 30, yy + 10, col)
        cv.t(x0 + 74, yy + 20, nm, 14, '700', '#4A4446', 'lm')
        cv.t(x0 + 74, yy + 40, sub, 12, '500', '#8C8582', 'lm')
        if k == drag:
            tint(cv, x0 + 16, yy, x1 - 16, yy + 58, '#FFFFFF', 0.6)
            dash_box(cv, x0 + 18, yy + 2, x1 - 18, yy + 56, '#8C8582', 1.5, 5, 4)


def split_drop(cv):
    W, H = cv.W, cv.H
    land = W > 1000
    ow = 392 if land else 290
    aw = W - ow - 10
    im = compact_app(aw, H)
    cv.im.paste(im, (int((ow + 10) * S), 0))
    cv.d = _Dr.Draw(cv.im)
    divider(cv, ow + 5, H)
    return ow, ow + 10


def finger(cv, x, y):
    cv.circle(x, y, 20, outline='#9B9391', w=2)
    cv.circle(x, y, 13, '#D8D2D0')


@screen('상태_끌어붙이기')
def st_drag_in(cv):
    # A50: 분할 화면에서 사진을 끌어 오면 종이 전체가 놓을 곳으로 표시
    W, H = cv.W, cv.H
    land = W > 1000
    ow, ax = split_drop(cv)
    zx0, zy0, zx1, zy1 = ax + 12, 130, W - 12, H - 12
    tint(cv, zx0, zy0, zx1, zy1, C['accLL'], 0.45)
    dash_box(cv, zx0, zy0, zx1, zy1, C['acc'], 2.4, 12, 7)
    tw_ = photo_app(cv, 0, ow, H, drag=4)
    # 출발 칸 → 지금 손가락
    sx = 24 + (tw_ + 6) * 1 + tw_ / 2
    sy = 104 + (tw_ + 6) * 1 + tw_ / 2
    gw, gh = (180, 136) if land else (160, 120)
    gx, gy = (ax + 150, 430) if land else (ax + 80, 560)
    cv.dash(sx, sy, gx + 20, sy, C['acc'], 1.6, 6, 5)
    cv.dash(gx + 20, sy, gx + 20, gy + 10, C['acc'], 1.6, 6, 5)
    cv.rect(gx + 6, gy + 8, gx + gw + 6, gy + gh + 8, fill='#D9CCC9', r=8)
    cv.rect(gx, gy, gx + gw, gy + gh, fill='#FFFFFF', r=8)
    photo_tile(cv, gx + 6, gy + 6, gx + gw - 6, gy + gh - 6, 4)
    cv.circle(gx + gw, gy, 15, C['green'])
    cv.t(gx + gw, gy - 1, '+', 20, '700', '#FFFFFF', 'mm')
    finger(cv, gx + gw / 2, gy + gh - 18)
    # 위 안내 (두 줄, 종이 머리 위에만)
    lab = '여기에 놓으면 이 쪽에 사진이 붙어요'
    lab2 = '사진(JPG·PNG·HEIC)과 PDF를 넣을 수 있어요'
    lw = max(cv.tw(lab, 15, '700'), cv.tw(lab2, 12, '500')) + 44
    lx = zx1 - lw - 20 if land else (zx0 + zx1) / 2 - lw / 2
    ly = zy0 + 14 if land else zy1 - 96
    cv.card(lx, ly, lx + lw, ly + 60, r=18, fill=C['ink'])
    cv.t(lx + 22, ly + 20, lab, 15, '700', '#FFFFFF', 'lm')
    cv.t(lx + 22, ly + 43, lab2, 12, '500', '#E4DFDD', 'lm')


@screen('상태_끌어붙이기안됨')
def st_drag_no(cv):
    # A50: 넣을 수 없는 형식을 끌어 오면 놓을 곳이 회색으로, 놓기 전에 이유와 방법을 보여 줌 (회색 = 정보)
    W, H = cv.W, cv.H
    land = W > 1000
    ow, ax = split_drop(cv)
    zx0, zy0, zx1, zy1 = ax + 12, 130, W - 12, H - 12
    tint(cv, zx0, zy0, zx1, zy1, '#BDB8B6', 0.3)
    dash_box(cv, zx0, zy0, zx1, zy1, '#8C8582', 2.4, 12, 7)
    files_app(cv, 0, ow, H, drag=0)
    gw, gh = (250, 64) if land else (230, 64)
    gx, gy = (ax + 140, 440) if land else (ax + 70, 560)
    cv.dash(ow - 30, 133, gx + 24, 133, '#8C8582', 1.6, 6, 5)
    cv.dash(gx + 24, 133, gx + 24, gy, '#8C8582', 1.6, 6, 5)
    cv.rect(gx + 6, gy + 8, gx + gw + 6, gy + gh + 8, fill='#D5CFCC', r=12)
    cv.rect(gx, gy, gx + gw, gy + gh, fill='#FFFFFF', r=12)
    doc_icon(cv, gx + 14, gy + 13, '#E9A23B')
    cv.t(gx + 58, gy + 24, '여행 일정.pages', 14, '700', C['ink'], 'lm')
    cv.t(gx + 58, gy + 44, 'Pages 문서', 12, '500', C['mute'], 'lm')
    cv.circle(gx + gw, gy, 15, '#8C8582')
    cv.circle(gx + gw, gy, 7, outline='#FFFFFF', w=2)
    cv.line([(gx + gw - 5, gy + 5), (gx + gw + 5, gy - 5)], '#FFFFFF', 2)
    finger(cv, gx + gw - 44, gy + gh - 8)
    cw = cv.tw('사진이나 PDF로 바꿔서 끌어 오면 돼요', 13, '500') + 70
    cx = zx1 - cw - 20 if land else (zx0 + zx1) / 2 - cw / 2
    cy = zy0 + 14 if land else zy1 - 126
    cv.card(cx, cy, cx + cw, cy + 92, r=18, fill='#4A4446')
    cv.circle(cx + 26, cy + 30, 6, '#C9C4C2')
    cv.t(cx + 42, cy + 30, 'Pages 파일은 넣을 수 없어요', 16, '700', '#FFFFFF', 'lm')
    cv.t(cx + 42, cy + 58, '사진이나 PDF로 바꿔서 끌어 오면 돼요', 13, '500', '#E4DFDD', 'lm')
    cv.t(cx + 42, cy + 78, '놓아도 쓰던 쪽은 그대로예요', 12, '500', '#C9C4C2', 'lm')


def sel_handles(cv, x0, y0, x1, y1, corners=4):
    dash_box(cv, x0, y0, x1, y1, C['acc'], 1.6, 6, 4)
    if corners == 4:
        pts = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
    else:
        # 작은 것: 손잡이를 모서리에서 바깥으로 빼서 누르는 자리가 도장을 덮지 않게
        pts = [(x1 + 22, y1 + 22)]
        cv.line([(x1, y1), (x1 + 14, y1 + 14)], C['acc'], 1.6)
    for cx, cy in pts:
        cv.circle(cx, cy, 22, C['accLL'])
        cv.circle(cx, cy, 22, outline=C['accL'], w=1)
        cv.circle(cx, cy, 8, '#FFFFFF', outline=C['acc'], w=2)


def menu_bar(cv, cx, y, labels, W):
    mw = sum(cv.tw(l, 13, '700') + 30 for l, _ in labels) + 16
    mx = max(16, min(cx - mw / 2, W - 16 - mw))
    cv.card(mx, y, mx + mw, y + 50, r=25, fill='#FFFFFF')
    xx = mx + 8
    for lab, sel in labels:
        xx = cv.pill(xx, y + 8, lab, 13, '700', C['ink'] if sel else '#FFFFFF',
                     '#FFFFFF' if sel else (C['sun'] if lab == '지우기' else C['ink']), h=34, padx=14) + 2
    return mx, mw


def gap_mark(cv, x, y0, y1, lab):
    cv.line([(x, y0), (x, y1)], C['acc'], 1.4)
    cv.line([(x - 5, y0), (x + 5, y0)], C['acc'], 1.4)
    cv.line([(x - 5, y1), (x + 5, y1)], C['acc'], 1.4)
    cv.t(x + 9, (y0 + y1) / 2, lab, 11, '700', C['acc'], 'lm')


def dark_tip(cv, x0, y0, w, lines):
    h = 26 + 22 * len(lines)
    cv.card(x0, y0, x0 + w, y0 + h, r=18, fill=C['ink'])
    for i, l in enumerate(lines):
        cv.t(x0 + 20, y0 + 24 + i * 22, l, 13, '700' if i == 0 else '500', '#FFFFFF' if i == 0 else '#E4DFDD', 'lm')


NOTES = False  # 설계 메모(치수·설명 띠)는 시안 이미지에 넣지 않음 (15회차, 디자인개선 감점 점검)


def note_tip(cv, *a):
    if NOTES:
        dark_tip(cv, *a)


def note_gap(cv, *a):
    if NOTES:
        gap_mark(cv, *a)


@screen('상태_사진선택상자')
def st_photo_select(cv):
    # A51: 고른 사진의 손잡이·회전·메뉴가 서로 겹치지 않게. 누르는 자리 44pt, 메뉴는 손잡이에서 16pt 떨어짐
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    fx0, fy0 = (820, 470) if land else (W - 330, 540)
    fw, fh = 250, 290
    cv.rect(fx0 + 4, fy0 + 6, fx0 + fw + 4, fy0 + fh + 6, fill='#E3D6D3', r=4)
    cv.rect(fx0, fy0, fx0 + fw, fy0 + fh, fill='#FFFFFF', r=4, outline='#EADFDC')
    photo(cv, fx0 + 14, fy0 + 14, fx0 + fw - 14, fy0 + fh - 66)
    cv.hand(fx0 + 20, fy0 + fh - 56, '친구 생일 케이크', 24, C['ink'])
    cv.rect(fx0 + fw / 2 - 46, fy0 - 12, fx0 + fw / 2 + 46, fy0 + 14, fill='#F2B8C8')
    sx0, sy0, sx1, sy1 = fx0 - 10, fy0 - 22, fx0 + fw + 10, fy0 + fh + 10
    sel_handles(cv, sx0, sy0, sx1, sy1)
    # 회전 손잡이는 아래로 (메뉴와 반대쪽)
    rx, ry = (sx0 + sx1) / 2, sy1 + 40
    cv.line([(rx, sy1), (rx, ry - 14)], C['acc'], 1.6)
    cv.circle(rx, ry, 22, C['accLL'])
    cv.iconbtn(rx, ry, 'redo', r=13, fill=C['acc'], fg='#FFFFFF')
    # 메뉴: 위 손잡이 누르는 자리(22)에서 16 떨어짐
    my = sy0 - 22 - 16 - 50
    menu_bar(cv, (sx0 + sx1) / 2, my, [('틀', False), ('자르기', False), ('테이프', False), ('맨 앞', False), ('복제', False), ('지우기', False)], W)
    note_gap(cv, sx1 + 30, my + 50, sy0 - 22, '16')
    if land:
        note_tip(cv, 430, 150, 440, ['손잡이·회전·메뉴가 서로 겹치지 않아요',
                                         '손잡이 누르는 자리 44pt · 회전은 아래', '메뉴는 손잡이에서 위로 16pt 떨어져요'])
    else:
        note_tip(cv, 40, H - 182, W - 80, ['손잡이·회전·메뉴가 서로 겹치지 않아요',
                                           '손잡이 누르는 자리는 44pt · 회전은 아래, 메뉴는 위로 16pt 떨어져요'])


@screen('상태_작은도장선택')
def st_small_stamp(cv):
    # A51: 작은 도장은 손잡이 하나만 바깥에, 메뉴는 짧게. 회전은 두 손가락
    W, H = cv.W, cv.H
    land = W > 1000
    s_daily(cv)
    bx, by = (430, 432) if land else (W - 230, 512)
    s_ = 40
    cv.t(bx + s_ / 2, by + s_ / 2, '♥', 34, '400', C['acc'], 'mm')
    cv.t(bx + s_ + 70, by + s_ / 2, '★', 22, '400', '#E9B949', 'mm')
    sx0, sy0, sx1, sy1 = bx - 8, by - 8, bx + s_ + 8, by + s_ + 8
    sel_handles(cv, sx0, sy0, sx1, sy1, corners=1)
    # 큰 사진과 달리 손잡이 하나 (오른쪽 아래, 바깥)
    my = sy0 - 16 - 50
    menu_bar(cv, (sx0 + sx1) / 2, my, [('크기', False), ('복제', False), ('맨 앞', False), ('지우기', False)], W)
    note_gap(cv, sx0 - 26, my + 50, sy0, '16')
    if land:
        note_tip(cv, 430, 150, 440, ['작은 도장은 손잡이를 하나만 바깥에 둬요',
                                         '도장보다 손잡이가 크면 도장을 못 누르니까요',
                                         '돌리기는 두 손가락으로 · 손잡이를 끌면 크기'])
    else:
        note_tip(cv, 40, H - 204, W - 80, ['작은 도장은 손잡이를 하나만 바깥에 둬요',
                                           '도장보다 손잡이가 크면 도장을 못 누르니까요',
                                           '돌리기는 두 손가락으로 · 손잡이를 끌면 크기'])


def draw_H(cv, x, y, s, missing=False):
    cv.line([(x, y), (x + 2, y + s)], C['ink'], 4)
    cv.line([(x + s * 0.7, y - 2), (x + s * 0.7 + 2, y + s)], C['ink'], 4)
    if missing:
        cv.dash(x + 2, y + s * 0.5, x + s * 0.7, y + s * 0.48, '#C9A3AC', 3, 6, 5)
    else:
        cv.line([(x + 2, y + s * 0.5), (x + s * 0.7, y + s * 0.47)], C['ink'], 4)


def help_head(cv, x0, y0, back, title):
    cv.chev(x0 + 6, y0 + 12, 'l', 5, C['acc'], 1.8)
    cv.t(x0 + 18, y0 + 12, back, 13, '700', C['acc'], 'lm')
    cv.t(x0, y0 + 46, title, 20, '700', C['ink'], 'lm')


@screen('팝업_획사라짐도움말')
def pp_stroke_help(cv):
    # A52: 빠르게 쓴 획이 사라질 때. 원인(아이패드 손글씨 입력)과 끄는 길 3단계
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = settings_shell(cv, '도움말·진단')
    help_head(cv, x0, y0, '자주 묻는 것', '글씨 획이 사라져요')
    yy = y0 + 76
    ch = 132
    cv.card(x0, yy, x1, yy + ch, r=14, shadow=False, outline='#EFE6E4')
    hw = (x1 - x0) / 2
    for k, (miss, lab) in enumerate([(True, '빠르게 쓴 H · 가로획이 사라짐'), (False, '손글씨 입력을 끈 뒤')]):
        cx = x0 + hw * k + hw / 2
        draw_H(cv, cx - 28, yy + 26, 56, miss)
        cv.t(cx, yy + 108, lab, 12, '700' if miss else '500', C['acc2'] if miss else C['mute'], 'mm')
    cv.line([(x0 + hw, yy + 18), (x0 + hw, yy + ch - 18)], '#EFE6E4', 1)
    yy += ch + 18
    cv.t(x0, yy + 10, '아이패드의 손글씨 입력이 빠른 획을 글자 입력으로 가져가서 그래요.', 13, '500', C['ink'], 'lm')
    cv.t(x0, yy + 32, '쓴 기록이 지워진 건 아니고, 그 획만 종이에 안 들어온 거예요.', 13, '500', C['mute'], 'lm')
    yy += 56
    rows = group(cv, x0, yy, x1, '이렇게 끄면 돼요', 3)
    for i, (r_, s) in enumerate(zip(rows, ['아이패드 설정 앱 열기', 'Apple Pencil 누르기', '손글씨 입력 끄기'])):
        cv.circle(x0 + 30, r_, 13, C['accL'])
        cv.t(x0 + 30, r_, str(i + 1), 13, '700', C['acc2'], 'mm')
        cv.t(x0 + 54, r_, s, 14, '500', C['ink'], 'lm')
        if i == 2:
            cv.toggle(x1 - 68, r_ - 13, False)
    yb = rows[2] + 50
    cv.pill(x0, yb, '펜 점검해 보기', 13, '700', C['ink'], '#FFFFFF', h=38)
    cv.pill(x0 + 150, yb, '그래도 사라지면 진단 정보 복사', 13, '500', '#FFFFFF', C['ink'], h=38, outline='#E3DADA')


@screen('상태_펜점검')
def st_pen_check(cv):
    # A53: 펜 점검 (빠른 짧은 획 20개, H·4 빠르게, 저전력 모드). 쓴 내용은 저장 안 함
    W, H = cv.W, cv.H
    land = W > 1000
    x0, y0, x1, y1 = settings_shell(cv, '도움말·진단')
    help_head(cv, x0, y0, '도움말·진단', '펜 점검')
    cv.t(x0 + 92, y0 + 47, '이 칸에 써 보면 펜 입력을 확인해요 · 쓴 내용은 저장 안 해요', 12, '500', C['mute'], 'lm')
    yy = y0 + 76
    ah = 128 if land else 220
    cv.rect(x0, yy, x1, yy + ah, fill='#FFFFFF', r=14, outline='#E3DADA')
    for j in range(1, int(ah / 36) + 1):
        cv.line([(x0 + 14, yy + j * 36), (x1 - 14, yy + j * 36)], '#F1EAEA', 1)
    import random
    rnd = random.Random(3)
    n = 0
    for r_ in range(2):
        for c_ in range(10):
            px = x0 + 24 + c_ * 24
            py = yy + 14 + r_ * 36
            cv.line([(px, py + 18), (px + 10 + rnd.random() * 4, py + 2 + rnd.random() * 4)], C['ink'], 3)
            n += 1
    hx = x0 + 300
    for k, ch in enumerate('H4H4'):
        if ch == 'H':
            draw_H(cv, hx + k * 54, yy + 18, 40, missing=(k == 2))
        else:
            fx, fy, fs = hx + k * 54, yy + 18, 40
            cv.line([(fx + fs * 0.55, fy), (fx, fy + fs * 0.66), (fx + fs * 0.8, fy + fs * 0.64)], C['ink'], 4)
            cv.line([(fx + fs * 0.55, fy), (fx + fs * 0.57, fy + fs)], C['ink'], 4)
    cv.t(hx + 2 * 54 + 14, yy + 80, '사라진 획', 11, '700', '#B3641A', 'mm')
    cv.t(x1 - 18, yy + ah - 18, '쓰는 칸', 11, '500', C['faint'], 'rm')
    yy += ah + 14
    rows = group(cv, x0, yy - 22, x1, '', 3)
    res = [('짧은 획 20개 빠르게', '20개 모두 그려졌어요', 'ok'),
           ('H·4를 빠르게', '가로획 1개가 사라졌어요', 'warn'),
           ('저전력 모드', '꺼짐 · 켜면 점이 절반만 들어와요', 'info')]
    for r_, (a, b, st) in zip(rows, res):
        col = {'ok': C['green'], 'warn': '#D9822B', 'info': '#9A9496'}[st]
        cv.circle(x0 + 28, r_, 11, col)
        if st == 'ok':
            cv.line([(x0 + 22, r_), (x0 + 27, r_ + 5), (x0 + 34, r_ - 5)], '#FFFFFF', 2.2)
        elif st == 'warn':
            cv.t(x0 + 28, r_, '!', 13, '700', '#FFFFFF', 'mm')
        else:
            cv.t(x0 + 28, r_, 'i', 13, '700', '#FFFFFF', 'mm')
        cv.t(x0 + 50, r_, a, 14, '700', C['ink'], 'lm')
        bx = x0 + (230 if land else 200)
        cv.t(bx, r_, b, 13, '500', '#B3641A' if st == 'warn' else C['mute'], 'lm')
        if st == 'warn':
            cv.chev(x1 - 28, r_, 'r', 5, '#D9822B', 1.8)
    yy = rows[2] + 44
    for k, (v, l) in enumerate([('240', '초당 들어오는 점'), ('1프레임', '그리기 늦음'), ('0', '빠진 점')]):
        cw = (x1 - x0 - 16) / 3
        cx = x0 + k * (cw + 8)
        cv.rect(cx, yy, cx + cw, yy + 58, fill='#FFFFFF', r=12, outline='#EFE6E4')
        cv.t(cx + 14, yy + 22, v, 17, '700', C['ink'], 'lm')
        cv.t(cx + 14, yy + 44, l, 11, '500', C['mute'], 'lm')
    yb = yy + 74
    if yb + 38 < y1:
        cv.pill(x0, yb, '다시 써 보기', 13, '700', C['ink'], '#FFFFFF', h=38)
        cv.pill(x0 + 128, yb, '사라진 획 도움말', 13, '500', '#FFFFFF', '#B3641A', h=38, outline='#F1D2B0')

if __name__ == '__main__':
    names = sys.argv[1:] or list(REG)
    for n in names:
        for suf, (W, H) in SIZES.items():
            cv = Cv(W, H)
            REG[n](cv)
            cv.save(f'{OUT}{n}_{suf}.png')
            print('ok', n, suf)
