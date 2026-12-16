# 펜슬 다이어리 시안 렌더러 (Pillow). 좌표는 CSS px, 2배로 그린 뒤 줄여서 저장.
import math
from PIL import Image, ImageDraw, ImageFont

FONTS = '/mnt/project-files/pencil-diary/fonts/'
S = 2
C = dict(bg='#F4E6E4', dot='#E6D0CD', acc='#A8475F', acc2='#7E2444', accL='#F3DDE3', accLL='#FAF1F4',
         ink='#2A2224', mute='#6B5A5D', faint='#A39396', line='#E4DCDB', card='#FFFFFF', cream='#FEFBF6',
         dlg='#FBF8F1', sun='#D9403A', sat='#2F5BD8', seg='#E8D9D6', nav='#F5F6FA',
         blue='#3E63C9', green='#3D8B5A', yellow='#F2C94C', hl='#FCE8A6',
         p1='#F8D9E0', p2='#DCE9F7', p3='#DDF1E4', p4='#FBEBD0', p5='#E9E0F6')
_fc = {}


def F(size, w='400'):
    key = (size, w)
    if key not in _fc:
        name = {'400': 'NotoKR-400', '500': 'NotoKR-500', '700': 'NotoKR-700', 'pen': 'NanumPen',
                'serif': 'Playfair-500', 'serifi': 'Playfair-500i'}[w]
        _fc[key] = ImageFont.truetype(FONTS + name + '.ttf', int(size * S))
    return _fc[key]


class Cv:
    def __init__(self, W, H, bg=True):
        self.W, self.H = W, H
        self.im = Image.new('RGB', (W * S, H * S), C['bg'])
        self.d = ImageDraw.Draw(self.im)
        if bg:
            for y in range(10, H, 20):
                for x in range(10, W, 20):
                    self.circle(x, y, 0.9, C['dot'])

    def p(self, *v):
        return [round(a * S) for a in v]

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, w=1, r=0):
        if r:
            self.d.rounded_rectangle(self.p(x0, y0, x1, y1), r * S, fill=fill, outline=outline, width=max(1, int(w * S)) if outline else 0)
        else:
            self.d.rectangle(self.p(x0, y0, x1, y1), fill=fill, outline=outline, width=max(1, int(w * S)) if outline else 0)

    def card(self, x0, y0, x1, y1, r=20, fill='#FFFFFF', shadow=True, outline=None):
        if shadow:
            for i, a in enumerate(['#EBDAD7', '#EFE0DD']):
                self.rect(x0 - 1 + i, y0 + 2 + i, x1 + 1 - i, y1 + 3 + i, fill=a, r=r)
        self.rect(x0, y0, x1, y1, fill=fill, r=r, outline=outline)

    def circle(self, cx, cy, rad, fill=None, outline=None, w=1):
        self.d.ellipse(self.p(cx - rad, cy - rad, cx + rad, cy + rad), fill=fill, outline=outline, width=max(1, int(w * S)) if outline else 0)

    def line(self, pts, fill=None, w=1):
        self.d.line([round(v * S) for xy in pts for v in xy], fill=fill or C['line'], width=max(1, round(w * S)), joint='curve')

    def dash(self, x0, y0, x1, y1, fill=None, w=1, on=4, off=4):
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L // (on + off)) + 1
        for i in range(n):
            a = i * (on + off) / L
            b = min(1, (i * (on + off) + on) / L)
            self.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill, w)

    def t(self, x, y, s, size=14, w='400', fill=None, anchor='la', sp=0):
        s = s.replace('▾', '⌄').replace('↻', '⟳').replace('✕', '×')
        f = F(size, w)
        if sp:
            for ch in s:
                self.d.text((x * S, y * S), ch, font=f, fill=fill or C['ink'], anchor=anchor)
                x += f.getlength(ch) / S + sp
            return x
        self.d.text((x * S, y * S), s, font=f, fill=fill or C['ink'], anchor=anchor)
        return x + f.getlength(s) / S

    def tw(self, s, size=14, w='400'):
        return F(size, w).getlength(s) / S

    def pill(self, x, y, s, size=14, w='500', fill='#FFFFFF', fg=None, h=34, padx=14, outline=None, r=None):
        wd = self.tw(s, size, w) + padx * 2
        self.rect(x, y, x + wd, y + h, fill=fill, r=r if r is not None else h / 2, outline=outline)
        self.t(x + wd / 2, y + h / 2, s, size, w, fg or C['ink'], 'mm')
        return x + wd

    def chev(self, cx, cy, d='l', sz=6, fill=None, w=2):
        k = -1 if d == 'l' else 1
        if d in 'lr':
            self.line([(cx - k * sz / 2, cy - sz), (cx + k * sz / 2, cy), (cx - k * sz / 2, cy + sz)], fill or C['ink'], w)
        else:
            k = 1 if d == 'd' else -1
            self.line([(cx - sz, cy - k * sz / 2), (cx, cy + k * sz / 2), (cx + sz, cy - k * sz / 2)], fill or C['ink'], w)

    def iconbtn(self, cx, cy, kind, r=22, fill='#FFFFFF', fg=None):
        if fill:
            self.circle(cx, cy, r, fill)
        fg = fg or C['ink']
        if kind == 'back':
            self.chev(cx, cy, 'l', 7, fg)
        elif kind == 'search':
            self.circle(cx - 2, cy - 2, 7, outline=fg, w=1.8)
            self.line([(cx + 3, cy + 3), (cx + 8, cy + 8)], fg, 2)
        elif kind == 'gear':
            for i in range(8):
                a = i * math.pi / 4
                self.line([(cx + 7 * math.cos(a), cy + 7 * math.sin(a)), (cx + 10 * math.cos(a), cy + 10 * math.sin(a))], fg, 3)
            self.circle(cx, cy, 7.5, outline=fg, w=1.8)
            self.circle(cx, cy, 3, outline=fg, w=1.6)
        elif kind == 'sun':
            self.circle(cx, cy, 5, outline=fg, w=1.6)
            for i in range(8):
                a = i * math.pi / 4
                self.line([(cx + 8 * math.cos(a), cy + 8 * math.sin(a)), (cx + 11 * math.cos(a), cy + 11 * math.sin(a))], fg, 1.6)
        elif kind == 'panel':
            self.rect(cx - 10, cy - 8, cx + 10, cy + 8, outline=fg, w=1.8, r=3)
            self.line([(cx + 3, cy - 8), (cx + 3, cy + 8)], fg, 1.8)
        elif kind == 'focus':
            for sx, sy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
                self.line([(cx + sx * 9, cy + sy * 4), (cx + sx * 9, cy + sy * 9), (cx + sx * 4, cy + sy * 9)], fg, 1.8)
        elif kind == 'inbox':
            self.rect(cx - 10, cy - 8, cx + 10, cy + 8, outline=fg, w=1.8, r=3)
            self.line([(cx - 10, cy + 1), (cx - 4, cy + 1), (cx - 2, cy + 4), (cx + 2, cy + 4), (cx + 4, cy + 1), (cx + 10, cy + 1)], fg, 1.6)
        elif kind == 'grid':
            for i in range(3):
                for j in range(3):
                    self.rect(cx - 9 + i * 6.5, cy - 9 + j * 6.5, cx - 5 + i * 6.5, cy - 5 + j * 6.5, fill=fg, r=1)
        elif kind == 'x':
            self.line([(cx - 6, cy - 6), (cx + 6, cy + 6)], fg, 2)
            self.line([(cx - 6, cy + 6), (cx + 6, cy - 6)], fg, 2)
        elif kind == 'undo' or kind == 'redo':
            k = -1 if kind == 'undo' else 1
            self.d.arc(self.p(cx - 8, cy - 7, cx + 8, cy + 9), 200 if k < 0 else -110, 110 if k < 0 else -20 + 360, fill=fg, width=int(1.8 * S))
            self.line([(cx + k * -8, cy - 7), (cx + k * -8, cy - 1), (cx + k * -2, cy - 1)], fg, 1.8)
        elif kind == 'eraser':
            self.d.polygon(self.p(cx - 9, cy + 3, cx - 1, cy - 7, cx + 9, cy + 1, cx + 1, cy + 9), outline=fg, width=int(1.7 * S))
            self.line([(cx - 4, cy - 2), (cx + 4, cy + 6)], fg, 1.5)
        elif kind == 'lasso':
            self.d.ellipse(self.p(cx - 10, cy - 8, cx + 10, cy + 4), outline=fg, width=int(1.7 * S))
            self.line([(cx - 4, cy + 3), (cx - 6, cy + 9), (cx - 2, cy + 7)], fg, 1.6)
        elif kind == 'star':
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                rr = 9 if i % 2 == 0 else 4
                pts += [cx + rr * math.cos(a), cy + rr * math.sin(a)]
            self.d.polygon(self.p(*pts), outline=fg, width=int(1.6 * S))
        elif kind == 'more':
            for dx in (-7, 0, 7):
                self.circle(cx + dx, cy, 1.8, fg)

    def pen(self, cx, cy, kind='ball', color=None, sz=1.0):
        # 펜 아이콘: 비스듬한 몸통 + 촉 색
        color = color or C['ink']
        a = (cx - 9 * sz, cy + 9 * sz)
        b = (cx + 7 * sz, cy - 7 * sz)
        wd = {'ball': 4, 'fountain': 5, 'hl': 7, 'marker': 6, 'pencil': 4}.get(kind, 4) * sz
        self.line([a, b], '#3B3436', wd + 2)
        self.line([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], color, wd)
        self.circle(a[0], a[1], wd / 2 + 0.5, color)

    def hand(self, x, y, s, size=24, fill='#2A2224'):
        return self.t(x, y, s, size, 'pen', fill)

    def face(self, cx, cy, r, mood=1, col=None):
        col = col or C['mute']
        self.circle(cx, cy, r, outline=col, w=1.3)
        self.circle(cx - r * 0.35, cy - r * 0.2, r * 0.09 + 0.5, col)
        self.circle(cx + r * 0.35, cy - r * 0.2, r * 0.09 + 0.5, col)
        if mood == 0:
            self.d.arc(self.p(cx - r * .45, cy - r * .1, cx + r * .45, cy + r * .55), 20, 160, fill=col, width=int(1.3 * S))
        elif mood == 1:
            self.d.arc(self.p(cx - r * .35, cy + 0, cx + r * .35, cy + r * .45), 30, 150, fill=col, width=int(1.3 * S))
        elif mood == 2:
            self.line([(cx - r * .3, cy + r * .3), (cx + r * .3, cy + r * .3)], col, 1.3)
        else:
            self.d.arc(self.p(cx - r * .35, cy + r * .25, cx + r * .35, cy + r * .7), 200, 340, fill=col, width=int(1.3 * S))

    def toggle(self, x, y, on=True):
        self.rect(x, y, x + 44, y + 26, fill=C['acc'] if on else '#D9CACA', r=13)
        self.circle(x + (31 if on else 13), y + 13, 10, '#FFFFFF')

    def seg(self, x, y, items, sel, h=32, size=13, bgc=None):
        wds = [self.tw(s, size, '500') + 24 for s in items]
        tot = sum(wds) + 8
        self.rect(x, y, x + tot, y + h, fill=bgc or C['seg'], r=h / 2)
        cx = x + 4
        for i, s in enumerate(items):
            if i == sel:
                self.rect(cx, y + 3, cx + wds[i], y + h - 3, fill='#FFFFFF', r=(h - 6) / 2)
            self.t(cx + wds[i] / 2, y + h / 2, s, size, '700' if i == sel else '500', C['ink'] if i == sel else C['mute'], 'mm')
            cx += wds[i]
        return x + tot

    def badge(self, x, y, s, fill=None, fg=None, size=11):
        f = fill or C['acc']
        return self.pill(x, y, s, size, '700', f, fg or '#FFFFFF', h=20, padx=7, outline='#E6D3D8' if f.upper() == '#FFFFFF' else None)

    def note(self, x, y, s, w=260):
        # 시안 메모 쪽지 (근거 표시용)
        lines = s.split('\n')
        h = 14 + 18 * len(lines)
        self.rect(x, y, x + w, y + h, fill='#FFF4C2', r=6, outline='#E8D486')
        for i, ln in enumerate(lines):
            self.t(x + 10, y + 8 + 18 * i, ln, 12, '500', '#5A4A10')

    def save(self, path):
        self.im.resize((self.W, self.H), Image.LANCZOS).save(path, optimize=True)


# ---------- 공통 화면 조각 ----------
DOW = ['일', '월', '화', '수', '목', '금', '토']


def dec_cells():
    # 2026년 12월, 일요일 시작 6주 (11/29 ~ 2027/1/9)
    out = []
    for i in range(42):
        if i < 2:
            out.append((29 + i, 11))
        elif i < 33:
            out.append((i - 1, 12))
        else:
            out.append((i - 32, 1))
    return out


REC = {1: 2, 2: 3, 3: 1, 4: 2, 5: 0, 6: 1, 7: 3, 8: 2, 9: 3, 10: 1, 11: 2, 12: 0, 13: 1, 14: 2}
MOOD = {1: 1, 2: 0, 3: 2, 4: 1, 6: 0, 7: 1, 8: 3, 9: 1, 10: 2, 11: 0, 13: 1, 14: 1}


def cal_header(cv, view='월', big='12', title='December', sub='2026'):
    W = cv.W
    land = W > 1000
    x = 16
    x = cv.t(x, 38, big, 44, 'serif', C['acc'], 'lm') + 10
    if land:
        cv.t(x, 30, title, 24, 'serifi', C['ink'], 'lm')
        cv.t(x + 1, 52, sub, 10, '700', C['mute'], 'lm', sp=1.2) if sub else None
    # 오른쪽부터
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
    wds = [cv.tw(s, 15, '500') + (22 if land else 18) for s in items]
    vx0 = px0 - 10 - sum(wds) - 8
    cv.rect(vx0, 16, px0 - 10, 56, fill=C['seg'], r=20)
    xx = vx0 + 4
    for s, wd in zip(items, wds):
        if s == view:
            cv.rect(xx, 20, xx + wd, 52, fill='#FFFFFF', r=16)
        cv.t(xx + wd / 2, 36, s, 15, '700' if s == view else '500', C['ink'] if s == view else C['mute'], 'mm')
        if s == '일':
            cv.circle(xx + wd - 7, 22, 3, C['acc'])
        xx += wd
    nw = 132 if land else 104
    nx0 = vx0 - 10 - nw
    cv.rect(nx0, 16, nx0 + nw, 56, fill=C['nav'], r=12)
    cv.chev(nx0 + 20, 36, 'l', 6, C['ink'], 1.8)
    cv.chev(nx0 + nw - 20, 36, 'r', 6, C['ink'], 1.8)
    cv.t(nx0 + nw / 2, 36, '오늘', 14, '500', C['ink'], 'mm')


def planner_bar(cv, active='데일리', title='12월 14일 월요일', extra=True):
    # A3: 두 줄 → 한 줄 (뒤로·제목·플래너 탭·집중·패널·설정)
    W = cv.W
    land = W > 1000
    cv.iconbtn(38, 34, 'back', r=22)
    x = cv.t(70, 34, title, 17 if land else 16, '700', C['ink'], 'lm')
    cv.chev(x + 10, 35, 'd', 4, C['mute'], 1.5)
    tabs = [('월간', '12월'), ('주간', 'W51'), ('데일리', '12/14'), ('습관', '12월'), ('할 일', '')]
    labels = [(a if not land or not b else f'{b} {a}') for a, b in tabs]
    tx0 = x + 30
    xx = cv.seg(tx0, 18, labels, [t[0] for t in tabs].index(active) if active in [t[0] for t in tabs] else -1, h=34, size=13 if land else 12)
    rx = W - 36
    cv.iconbtn(rx, 34, 'sun', r=21)
    cv.iconbtn(rx - 50, 34, 'panel', r=21)
    if extra:
        fw = cv.tw('집중', 13, '700') + 44
        cv.rect(rx - 80 - fw, 14, rx - 80, 54, fill='#FFFFFF', r=20)
        cv.iconbtn(rx - 80 - fw + 20, 34, 'focus', r=0, fill=None, fg=C['acc'])
        cv.t(rx - 80 - fw + 34, 34, '집중', 13, '700', C['acc'], 'lm')


def toolbar(cv, y=62, cur=0):
    # A4·A20: 지금 펜 크게 + 즐겨찾기 3묶음 + 지우개(내 글씨만)·올가미·되돌리기 + 펜 서랍
    W = cv.W
    x0, x1 = 16, W - 16
    cv.rect(x0, y, x1, y + 52, fill=C['cream'], r=26)
    for i in range(2):
        for j in range(3):
            cv.circle(36 + i * 6, y + 18 + j * 8, 1.4, '#B9AEAE')
    # 지금 펜
    pens = [('볼펜', 'ball', C['ink'], 3), ('형광펜', 'hl', C['yellow'], 8), ('만년필', 'fountain', C['blue'], 4)]
    nm, kd, col, th = pens[cur]
    cv.rect(56, y + 6, 196, y + 46, fill='#FFFFFF', r=20, outline=C['acc'], w=1.5)
    cv.pen(80, y + 26, kd, col, 1.1)
    cv.t(100, y + 19, '지금 펜', 10, '500', C['mute'], 'lm')
    cv.t(100, y + 34, f'{nm} · {th}', 13, '700', C['ink'], 'lm')
    cv.circle(182, y + 26, min(th, 7), col)
    x = 210
    for i, (nm2, kd2, col2, th2) in enumerate(pens):
        sel = i == cur
        cv.circle(x + 20, y + 26, 19, C['accL'] if sel else None)
        cv.pen(x + 20, y + 26, kd2, col2, 0.9)
        cv.circle(x + 33, y + 38, 4, col2, outline='#FFFFFF', w=1)
        x += 46
    cv.t(x + 2, y + 26, '묶음', 13, '500', C['ink'], 'lm')
    x += 36
    cv.line([(x, y + 14), (x, y + 38)], '#E5D9D2', 1)
    x += 22
    cv.iconbtn(x, y + 26, 'eraser', r=0, fill=None)
    cv.t(x + 14, y + 26, '내 글씨만', 12, '500', C['ink'], 'lm')
    x += 86
    cv.iconbtn(x, y + 26, 'lasso', r=0, fill=None)
    x += 40
    cv.iconbtn(x, y + 26, 'undo', r=0, fill=None)
    x += 36
    cv.iconbtn(x, y + 26, 'redo', r=0, fill=None)
    if W > 1000:
        x += 34
        cv.iconbtn(x, y + 26, 'star', r=0, fill=None)
    # 오른쪽: 펜 서랍
    dw = 84
    cv.rect(x1 - 8 - dw, y + 9, x1 - 8, y + 43, fill='#FFFFFF', r=17)
    cv.t(x1 - 8 - dw / 2, y + 26, '펜 서랍', 12, '500', C['ink'], 'mm')


def side_arrows(cv, y0, y1, x0, x1):
    cy = (y0 + y1) / 2
    for x, d, lab in [(x0 - 22, 'l', '13일'), (x1 + 22, 'r', '15일')]:
        cv.rect(x - 16, cy - 34, x + 16, cy + 34, fill='#FFFFFF', r=16)
        cv.chev(x, cy - 8, d, 6, C['acc'], 2)
        cv.t(x, cy + 16, lab, 10, '500', C['mute'], 'mm')


def mini_month(cv, x, y, cw=28, size=11, today=14):
    for i, dname in enumerate(DOW):
        cv.t(x + i * cw + cw / 2, y, dname, size - 1, '500', C['acc'] if i == 0 else C['mute'], 'mm')
    for i, (dd, mm) in enumerate(dec_cells()[:35]):
        if mm != 12:
            continue
        r, c = divmod(i, 7)
        cx, cy = x + c * cw + cw / 2, y + 21 + r * 21
        if dd == today:
            cv.circle(cx, cy, 10, C['acc'])
            cv.t(cx, cy, str(dd), size, '700', '#FFFFFF', 'mm')
        else:
            cv.t(cx, cy, str(dd), size, '400', C['acc'] if c == 0 else C['ink'], 'mm')


def sec_head(cv, x0, y0, x1, title, right=None, h=34):
    cv.rect(x0, y0, x1, y0 + h, fill=C['accLL'], r=0)
    cv.t(x0 + 16, y0 + h / 2, title, 14, '700', C['acc2'], 'lm')
    if right:
        cv.t(x1 - 14, y0 + h / 2, right, 11, '400', C['acc'], 'rm')


def box(cv, x0, y0, x1, y1, title, right=None):
    cv.rect(x0, y0, x1, y1, fill='#FFFFFF', r=14, outline='#EADFDF')
    cv.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 34, fill=C['accLL'], r=13)
    cv.rect(x0 + 1, y0 + 20, x1 - 1, y0 + 35, fill=C['accLL'])
    cv.line([(x0, y0 + 35), (x1, y0 + 35)], '#EADFDF', 1)
    cv.t(x0 + 16, y0 + 18, title, 14, '700', C['acc2'], 'lm')
    if right:
        cv.t(x1 - 14, y0 + 18, right, 11, '400', C['acc'], 'rm')
    return y0 + 36


TODOS = [('블로그 글 마무리', 2, None), ('치과 예약 전화', 1, None), ('운동 30분', 0, None),
         ('택배 반품 접수', 0, '어제에서'), ('장보기 목록 정리', 0, None), ('보고서 표 고치기', 3, None)]


def todo_row(cv, x0, y, x1, text, st, tag=None):
    # st: 0 할 일, 1 진행 중, 2 완료, 3 내일로
    bx = x0 + 18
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
    col = '#7A6B6E' if st in (2, 3) else '#2A2224'  # 16회차: 흰 바탕 대비 5.0 (감점 점검 0630-2)
    ex = cv.hand(bx + 30, y - 15, text, 22, col)
    if st == 2:
        cv.line([(bx + 30, y + 1), (ex, y + 1)], '#7A6B6E', 1.4)
    cv.line([(bx + 28, y + 13), (x1 - 40, y + 13)], '#EEE6E5', 1)
    if tag:
        cv.badge(ex + 8, y - 10, tag, C['accL'], C['acc2'], 10)
    if st == 3:
        cv.badge(ex + 8, y - 10, '내일로 →', '#EFE8E6', C['mute'], 10)
    else:
        cv.t(x1 - 22, y, '→', 13, '400', '#D79AAE', 'mm')


def daily_paper(cv, x0, y0, x1, y1, carry=False, lasso=False, focus=False, qcol='#7A6B6E'):
    # 데일리 종이 (3차 양식: 오전·오후·저녁 + 내일 할 일 + 아침·저녁 3줄)
    cv.card(x0, y0, x1, y1 + 40, r=0)
    pw = x1 - x0
    sc = pw / 1000
    pad = 40 * min(1, sc + 0.05)
    L = x0 + pad
    R = x1 - pad
    yy = y0 + 46
    cv.t(L - 4, yy + 44, '14', 82, 'serif', C['acc'], 'lm')
    cv.t(L + 104, yy + 20, 'December', 32, 'serifi', C['ink'], 'lm')
    cv.t(L + 106, yy + 58, '2026 · 월요일 · WEEK 51', 14, '400', C['mute'], 'lm', sp=0.6)
    cv.t(L + 106, yy + 80, '날짜를 누르면 달력 ›', 11, '500', C['acc'], 'lm')
    mini_month(cv, R - 7 * 26, yy - 4, 26, 11)
    yy += 132
    cv.line([(L, yy), (R, yy)], '#ECE6E6', 1)
    cv.line([(L, yy), (L + 56, yy)], C['acc'], 2)
    yy += 18
    # 날씨·기분·물
    third = (R - L - 20) / 3
    labels = ['날씨', '기분', '물']
    for i in range(3):
        bx0 = L + i * (third + 10)
        cv.rect(bx0, yy, bx0 + third, yy + 44, fill='#FFFFFF', r=22, outline='#ECE3E3')
        cv.t(bx0 + 18, yy + 22, labels[i], 12, '500', C['acc2'], 'lm')
        n = [5, 5, 8][i]
        sx = bx0 + 62
        step = (third - 80) / n
        for k in range(n):
            cx = sx + k * step + step / 2
            if i == 0:
                if k == 0:
                    cv.circle(cx, yy + 22, 12, C['accL'])
                wc = '#6B5A5D'
                if k == 3:  # 눈송이 (15회차: 흐리던 ◇ → 눈송이 선)
                    import math as _m
                    for a in (90, 30, 150):
                        dx, dy = 7 * _m.cos(_m.radians(a)), 7 * _m.sin(_m.radians(a))
                        cv.line([(cx - dx, yy + 22 - dy), (cx + dx, yy + 22 + dy)], wc, 1.6)
                elif k == 4:  # 바람: 길이 다른 세 줄 + 끝 말림
                    for j, (ln, oy) in enumerate([(14, -5), (10, 0), (12, 5)]):
                        cv.line([(cx - 7, yy + 22 + oy), (cx - 7 + ln, yy + 22 + oy)], wc, 1.6)
                    cv.circle(cx + 8, yy + 15, 2.6, outline=wc, w=1.4)
                else:
                    cv.t(cx, yy + 22, ['☀', '☁', '☂'][k], 15, '400', '#E09A2B' if k == 0 else wc, 'mm')
            elif i == 1:
                if k == 1:
                    cv.circle(cx, yy + 22, 12, C['accL'])
                cv.face(cx, yy + 22, 9, [0, 1, 2, 3, 3][k])
            else:
                cv.d.polygon(cv.p(cx, yy + 13, cx - 5, yy + 24, cx, yy + 30, cx + 5, yy + 24), fill='#BFD6F2' if k < 3 else None, outline='#9DB7D6')
    yy += 62
    colL1 = L + (R - L) * 0.47
    colR0 = colL1 + 18
    # 왼쪽: 우선순위
    by = box(cv, L, yy, colL1, yy + 150, '오늘의 우선순위')
    pri = ['블로그 글 올리기', '치과 예약', '']
    for i in range(3):
        cy = by + 26 + i * 38
        cv.circle(L + 26, cy, 11, outline=C['acc'], w=1.4)
        cv.t(L + 26, cy, str(i + 1), 12, '500', C['acc'], 'mm')
        if pri[i]:
            cv.hand(L + 46, cy - 15, pri[i], 22)
        cv.line([(L + 44, cy + 13), (colL1 - 18, cy + 13)], '#ECE6E6', 1)
    yy2 = yy + 166
    tdh = 36 * len(TODOS) + 56
    by = box(cv, L, yy2, colL1, yy2 + tdh, '할 일', '네모를 눌러 진행 중 · 완료')
    todos = list(TODOS)
    for i, (tx, st, tg) in enumerate(todos):
        if carry and tg:
            tg = '어제에서'
        todo_row(cv, L, by + 24 + i * 36, colL1, tx, st, tg)
    yy3 = yy2 + tdh + 16
    by = box(cv, L, yy3, colL1, yy3 + 110, '내일 할 일', '미룬 일이 여기로')
    todo_row(cv, L, by + 24, colL1, '보고서 표 고치기', 0, None)
    cv.line([(L + 46, by + 75), (colL1 - 40, by + 75)], '#EEE6E5', 1)
    # 오른쪽: 하루 흐름 (오전·오후·저녁) + 타임 트래커
    ry = yy
    th = 12 * 40
    by = box(cv, colR0, ry, R, ry + th + 50, '하루 흐름 · 타임 트래커', '시각을 펜으로 그으면 일정')
    bands = [('오전', 6, 12, C['p2']), ('오후', 12, 18, C['p4']), ('저녁', 18, 24, C['p5'])]
    hh = 40
    gx = colR0 + 54
    for hr in range(6, 18):
        yh = by + (hr - 6) * hh
        band = [b for b in bands if b[1] <= hr < b[2]][0]
        if hr == band[1]:
            cv.rect(colR0 + 1, yh, colR0 + 22, yh + hh * (min(band[2], 18) - hr), fill=band[3])
            for k, ch in enumerate(band[0]):
                cv.t(colR0 + 11, yh + 18 + k * 16, ch, 11, '700', C['mute'], 'mm')
        lab = hr if hr <= 12 else hr - 12
        cv.t(colR0 + 38, yh + 16, str(lab), 13, '500', C['mute'], 'mm')
        if hr in (6, 12):
            cv.t(colR0 + 38, yh + 30, 'AM' if hr == 6 else 'PM', 7, '500', C['faint'], 'mm')
        cv.line([(colR0 + 22, yh + hh), (R, yh + hh)], '#ECE6E6', 1)
        for k in range(1, 6):
            cv.dash(gx + (R - gx) * k / 6, yh, gx + (R - gx) * k / 6, yh + hh, '#F1ECEC', 1, 2, 3)
    cv.line([(gx, by), (gx, by + th)], '#E6DEDE', 1)
    blocks = [(7, 0, 8, 0, C['p3'], '아침 운동'), (9, 30, 11, 0, C['p2'], '블로그 초안'),
              (13, 0, 14, 0, C['p1'], '점심 · 산책'), (15, 0, 16, 30, C['p4'], '치과')]
    for h0, m0, h1, m1, col, lab in blocks:
        ya = by + (h0 - 6 + m0 / 60) * hh + 3
        yb = by + (h1 - 6 + m1 / 60) * hh - 3
        cv.rect(gx + 6, ya, R - 10, yb, fill=col, r=8)
        cv.hand(gx + 16, ya + 2, lab, 21, '#3A3234')
    ny = by + (14 - 6 + 20 / 60) * hh
    cv.line([(gx - 4, ny), (R, ny)], C['acc'], 1.8)
    cv.circle(gx - 4, ny, 4, C['acc'])
    cv.badge(R - 80, ny - 22, '지금 2:20', C['acc'], '#FFFFFF', 10)
    # 아침·저녁 3줄 (흐린 질문)
    qy = ry + th + 66
    by = box(cv, colR0, qy, R, qy + 160, '아침 3줄 · 저녁 3줄')
    qs = ['오늘 가장 하고 싶은 한 가지는?', '오늘 고마운 사람은?', '내일의 나에게 한마디']
    for i, q in enumerate(qs):
        cy = by + 26 + i * 40
        cv.t(colR0 + 18, cy, q, 13, '400', qcol, 'lm')
        if i == 0:
            cv.hand(colR0 + 230, cy - 16, '블로그 끝내기!', 22, C['blue'])
        cv.line([(colR0 + 16, cy + 14), (R - 16, cy + 14)], '#ECE6E6', 1)
    if lasso:
        lx0, ly0 = L + 40, yy2 + 36 + 4
        cv.d.rounded_rectangle(cv.p(lx0 - 8, ly0 - 4, lx0 + 210, ly0 + 70), 18 * S, outline=None)
        for (a, b, c2, dd) in [(lx0 - 8, ly0 - 4, lx0 + 210, ly0 - 4), (lx0 + 210, ly0 - 4, lx0 + 210, ly0 + 70),
                               (lx0 + 210, ly0 + 70, lx0 - 8, ly0 + 70), (lx0 - 8, ly0 + 70, lx0 - 8, ly0 - 4)]:
            cv.dash(a, b, c2, dd, C['acc'], 1.6, 6, 4)
        return (lx0 - 8, ly0 - 4, lx0 + 210, ly0 + 70)
    return None
