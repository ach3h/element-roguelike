#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
元素肉鸽 · R2+R3 真像素预览生成器（v1.0）
- 所有图在 1× 逻辑像素画布上逐像素绘制（numpy 索引色），最后 Image.NEAREST 整数倍放大。
- 唯一色板 PALETTE（32 色），输出为 P 模式 PNG，并自动质检：唯一颜色 <= 32、整数倍块状像素（零 mixel）。
- 不使用任何 AI 生成、模糊、抗锯齿字体或半透明 alpha；“半透明”一律用棋盘抖动表现。
用法：python3 generate_pixel_previews.py   （输出到 ../previews/ 与 ./palettes/）
"""
import math, os, random, json
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.normpath(os.path.join(HERE, '..', 'previews'))
PALETTE_DIR = os.path.join(HERE, 'palettes')

# ------------------------------------------------------------------ 色板（唯一来源）
PALETTE = [  # (key, HEX, 用途)
    ('outline', '#0D0B14', '粗描边/最暗/投影'),
    ('g0',      '#171822', '地面最暗/砖缝/焦土'),
    ('g1',      '#202231', '地面基色'),
    ('g2',      '#2B2E40', '地砖亮面'),
    ('g3',      '#3B3F55', '砖缘高光/碎石/UI 底框'),
    ('stone',   '#6B7088', '石柱亮部/石像鬼/UI 灰'),
    ('white',   '#FFFFFF', '受击闪白/发光核心'),
    ('cream',   '#FFF1C9', '淡黄白/UI 文字'),
    ('fire0',   '#7A1E1A', '火-余烬暗红/火焰描边/HP 底'),
    ('fire1',   '#E8341C', '火-深红/熔岩裂纹/HP'),
    ('fire2',   '#FF6B2B', '火-炽橙'),
    ('fire3',   '#FFC23D', '火-明黄/金饰/XP'),
    ('water0',  '#1C3F8F', '水-深海蓝/MP 底'),
    ('water1',  '#3FA7FF', '水-亮天蓝/MP'),
    ('water2',  '#9BE3FF', '水-冰白青/泡沫'),
    ('earth0',  '#4A2E1E', '土-暗岩褐'),
    ('earth1',  '#8A5A33', '土-暖石棕'),
    ('earth2',  '#C79A5B', '土-浅土黄'),
    ('wind0',   '#1F8F84', '风-青绿/XP 球暗部'),
    ('wind1',   '#5FE0C0', '风-薄荷青/XP 球'),
    ('wind2',   '#BFF5E4', '风-白青'),
    ('obsid',   '#2A1E26', '熔岩墙黑曜石'),
    ('mud0',    '#3A3220', '泥潭最暗'),
    ('mud1',    '#5B4A2E', '泥潭深褐/苔藓'),
    ('mud2',    '#7A6A3F', '泥潭橄榄/史莱姆暗部'),
    ('moss',    '#A8B85A', '苔绿气泡/史莱姆'),
    ('foe1',    '#FF3EA5', '敌弹品红/敌方预警/敌眼'),
    ('foe2',    '#C04CFF', '敌方亮紫'),
    ('foe0',    '#5A2470', '敌方暗紫'),
    ('mage0',   '#3B4BA8', '主角斗篷暗'),
    ('mage1',   '#6E82E8', '主角斗篷亮/混沌紫光'),
    ('skin',    '#F2B48C', '肤色'),
]
assert len(PALETTE) <= 32 and len({h for _, h, _ in PALETTE}) == len(PALETTE)
KEY = {k: i for i, (k, _, _) in enumerate(PALETTE)}
RGB = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for _, h, _ in PALETTE]
T = 255  # 透明（仅用于图层/精灵，成品中不得残留）

# ASCII 精灵字符 → 色板键
CH = {'O': 'outline', '1': 'g0', '2': 'g1', '3': 'g2', '4': 'g3', 'x': 'stone', 'W': 'white', 'c': 'cream',
      'r': 'fire0', 'R': 'fire1', 'o': 'fire2', 'Y': 'fire3', 'd': 'water0', 'B': 'water1', 'L': 'water2',
      'b': 'earth0', 'n': 'earth1', 'y': 'earth2', 'g': 'wind0', 'G': 'wind1', 'm': 'wind2', 'k': 'obsid',
      'u': 'mud0', 'U': 'mud1', 'v': 'mud2', 'V': 'moss', 'P': 'foe1', 'p': 'foe2', 'q': 'foe0',
      'h': 'mage0', 'H': 'mage1', 's': 'skin'}

ELEM = {  # 元素三阶：暗 / 中 / 亮
    'fire': ('fire1', 'fire2', 'fire3'),
    'water': ('water0', 'water1', 'water2'),
    'earth': ('earth0', 'earth1', 'earth2'),
    'wind': ('wind0', 'wind1', 'wind2'),
}

# ------------------------------------------------------------------ 点阵字体
F3 = {  # 3x5
    '0': ["111", "101", "101", "101", "111"], '1': ["010", "110", "010", "010", "111"],
    '2': ["111", "001", "111", "100", "111"], '3': ["111", "001", "011", "001", "111"],
    '4': ["101", "101", "111", "001", "001"], '5': ["111", "100", "111", "001", "111"],
    '6': ["111", "100", "111", "101", "111"], '7': ["111", "001", "010", "010", "010"],
    '8': ["111", "101", "111", "101", "111"], '9': ["111", "101", "111", "001", "111"],
    'A': ["010", "101", "111", "101", "101"], 'B': ["110", "101", "110", "101", "110"],
    'C': ["011", "100", "100", "100", "011"], 'D': ["110", "101", "101", "101", "110"],
    'E': ["111", "100", "110", "100", "111"], 'F': ["111", "100", "110", "100", "100"],
    'G': ["011", "100", "101", "101", "011"], 'H': ["101", "101", "111", "101", "101"],
    'I': ["111", "010", "010", "010", "111"], 'J': ["001", "001", "001", "101", "010"],
    'K': ["101", "101", "110", "101", "101"], 'L': ["100", "100", "100", "100", "111"],
    'M': ["101", "111", "111", "101", "101"], 'N': ["111", "101", "101", "101", "101"],
    'O': ["111", "101", "101", "101", "111"], 'P': ["110", "101", "110", "100", "100"],
    'Q': ["010", "101", "101", "110", "011"], 'R': ["110", "101", "110", "101", "101"],
    'S': ["011", "100", "010", "001", "110"], 'T': ["111", "010", "010", "010", "010"],
    'U': ["101", "101", "101", "101", "111"], 'V': ["101", "101", "101", "101", "010"],
    'W': ["101", "101", "111", "111", "101"], 'X': ["101", "101", "010", "101", "101"],
    'Y': ["101", "101", "010", "010", "010"], 'Z': ["111", "001", "010", "100", "111"],
    '#': ["101", "111", "101", "111", "101"], ':': ["000", "010", "000", "010", "000"],
    '/': ["001", "001", "010", "100", "100"], '+': ["000", "010", "111", "010", "000"],
    '-': ["000", "000", "111", "000", "000"], '.': ["000", "000", "000", "000", "010"],
    '!': ["010", "010", "010", "000", "010"], '%': ["101", "001", "010", "100", "101"],
    '>': ["100", "010", "001", "010", "100"], '=': ["000", "111", "000", "111", "000"],
    ' ': ["000"] * 5,
}
F5 = {  # 5x7（HUD 数字）
    '0': [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    '1': ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    '2': [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    '3': ["#####", "   # ", "  #  ", "   # ", "    #", "#   #", " ### "],
    '4': ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    '5': ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    '6': ["  ## ", " #   ", "#    ", "#### ", "#   #", "#   #", " ### "],
    '7': ["#####", "    #", "   # ", "  #  ", " #   ", " #   ", " #   "],
    '8': [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    '9': [" ### ", "#   #", "#   #", " ####", "    #", "   # ", " ##  "],
    'A': [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    'E': ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    'H': ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    'L': ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    'M': ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    'P': ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    'V': ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    'W': ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
    '/': ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
    ':': ["     ", "  #  ", "  #  ", "     ", "  #  ", "  #  ", "     "],
    ' ': ["     "] * 7,
}


def text_width(s, font='3'):
    return len(s) * (4 if font == '3' else 6) - 1


# ------------------------------------------------------------------ 画布
class Canvas:
    def __init__(s, w, h, fill='g0'):
        s.w, s.h = w, h
        s.a = np.full((h, w), T if fill is None else KEY[fill], np.uint8)

    @staticmethod
    def idx(k):
        return int(k) if isinstance(k, (int, np.integer)) else KEY[k]

    def px(s, x, y, k):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h:
            s.a[y, x] = s.idx(k)

    def get(s, x, y):
        x, y = int(x), int(y)
        return int(s.a[y, x]) if (0 <= x < s.w and 0 <= y < s.h) else T

    def rect(s, x, y, w, h, k):
        x0, y0, x1, y1 = max(0, x), max(0, y), min(s.w, x + w), min(s.h, y + h)
        if x1 > x0 and y1 > y0:
            s.a[y0:y1, x0:x1] = s.idx(k)

    def frame(s, x, y, w, h, k):
        s.rect(x, y, w, 1, k); s.rect(x, y + h - 1, w, 1, k)
        s.rect(x, y, 1, h, k); s.rect(x + w - 1, y, 1, h, k)

    def blit(s, spr, x, y, flip=False, rows=None):
        if flip:
            spr = spr[:, ::-1]
        if rows is not None:
            spr = spr[:rows]
        h, w = spr.shape
        x, y = int(x), int(y)
        sx0, sy0 = max(0, -x), max(0, -y)
        sx1, sy1 = min(w, s.w - x), min(h, s.h - y)
        if sx1 <= sx0 or sy1 <= sy0:
            return
        sub = spr[sy0:sy1, sx0:sx1]
        reg = s.a[y + sy0:y + sy1, x + sx0:x + sx1]
        m = sub != T
        reg[m] = sub[m]

    def overlay(s, layer):
        m = layer.a != T
        s.a[m] = layer.a[m]

    def line(s, x0, y0, x1, y1, k):
        for (x, y) in bres(int(x0), int(y0), int(x1), int(y1)):
            s.px(x, y, k)

    def ellipse(s, cx, cy, rx, ry, k, checker=None):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((x - cx) / max(rx, .5)) ** 2 + ((y - cy) / max(ry, .5)) ** 2 <= 1.0:
                    if checker is None or (x + y) % 2 == checker:
                        s.px(x, y, k)

    def ring(s, cx, cy, rx, ry, k, dash=None, steps=None):
        steps = steps or int(8 * max(rx, ry)) + 8
        seen = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            p = (int(round(cx + rx * math.cos(t))), int(round(cy + ry * math.sin(t))))
            if not seen or seen[-1] != p:
                seen.append(p)
        for j, p in enumerate(seen):
            if dash is None or (j % dash[0]) < dash[1]:
                s.px(p[0], p[1], k)

    def text(s, x, y, txt, k, font='3', outline=None):
        lay = Canvas(s.w, s.h, None) if outline else s
        g, adv = (F3, 4) if font == '3' else (F5, 6)
        cx = x
        for ch in txt:
            rows = g.get(ch, g.get(ch.upper(), g[' ']))
            for yy, r in enumerate(rows):
                for xx, c in enumerate(r):
                    if c in '1#':
                        lay.px(cx + xx, y + yy, k)
            cx += adv
        if outline:
            lay.a = add_outline(lay.a, KEY[outline])
            s.overlay(lay)

    def save(s, path, scale):
        assert not (s.a == T).any(), 'transparent pixel left in final canvas'
        img = Image.fromarray(s.a, 'P')
        pal = [c for rgb in RGB for c in rgb]
        img.putpalette(pal + [0] * (768 - len(pal)))
        img = img.resize((s.w * scale, s.h * scale), Image.NEAREST)
        img.save(path, optimize=True)
        return path


def bres(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy
    return pts


def polyline(pts):
    out = []
    for a, b in zip(pts, pts[1:]):
        seg = bres(int(round(a[0])), int(round(a[1])), int(round(b[0])), int(round(b[1])))
        if out and seg[0] == out[-1]:
            seg = seg[1:]
        out += seg
    return out


def bezier(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def add_outline(a, oc, diag=False):
    m = a != T
    n = np.zeros_like(m)
    n[1:, :] |= m[:-1, :]; n[:-1, :] |= m[1:, :]
    n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    if diag:
        n[1:, 1:] |= m[:-1, :-1]; n[:-1, :-1] |= m[1:, 1:]
        n[1:, :-1] |= m[:-1, 1:]; n[:-1, 1:] |= m[1:, :-1]
    b = a.copy()
    b[n & ~m] = oc
    return b


def sprite(rows, outline='outline'):
    w = max(len(r) for r in rows)
    h = len(rows)
    a = np.full((h + 2, w + 2), T, np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch not in '. ':
                a[y + 1, x + 1] = KEY[CH[ch]]
    return add_outline(a, KEY[outline]) if outline else a


def recolor(spr, mapping):
    b = spr.copy()
    for src, dst in mapping.items():
        b[spr == KEY[src]] = KEY[dst]
    return b


def flash_white(spr):
    b = spr.copy()
    b[(spr != T) & (spr != KEY['outline'])] = KEY['white']
    return b


# ------------------------------------------------------------------ 精灵矩阵（手工逐行）
# 主角：16×20 画布（含 1px 描边）；碰撞/身体 16×16 对齐策划，尖帽向上超出 4px（Q 版大帽）
MAGE = [
    "..H...........",
    "..HH..........",
    "...HH.........",
    "...HHh......L.",
    "..HHhhh....LWL",
    "..HHhhhh....L.",
    ".HHhhhhhh...n.",
    ".YYYYYYYYY..n.",
    "HHhhhhhhhhh.y.",
    "..ssssssss..n.",
    "..ssOssOss..n.",
    "..ssWssWss.sn.",
    "..HHhhhhhhhsn.",
    "..HYhhhhhh..n.",
    ".HHhhhhhhhh.n.",
    ".HHhhhhhhhh.n.",
    "HHhhhhhhhhhhn.",
    "...bb..bb...b.",
]
SLIME = [  # 12×10
    "...VVVV...",
    "..VWVVVVv.",
    ".VWVVVVVVv",
    ".VVOVVOVVv",
    "VVVOVVOVVv",
    "VVVVVVVVvv",
    "VvVVVVVvvv",
    ".vvvvvvvv.",
]
BOAR = [  # 16×12，面朝左
    ".....b.b.b....",
    "....bnnybbbb..",
    "..ynnnyyyynbb.",
    ".yPnnnnnnnnnbb",
    "yynnnnnnnnnnnb",
    "Wyynnnnnnnnnnb",
    "yWbnnnnnnnnnbb",
    ".yybnnnnnnnbb.",
    "..bb.bb..bb.bb",
    "..bb.bb..bb.b.",
]
HEXER = [  # 12×16 远程法师
    "....qq....",
    "...qpqq...",
    "..qppqqq..",
    "..qOOOOq..",
    "..qPOOPq..",
    "..qqOOqq..",
    ".qpqqqqqq.",
    ".Pqpqqqqqq",
    "PWPpqqqqqq",
    ".Pqpqqqqq.",
    ".qpqqqqqq.",
    ".qpqqqqqqq",
    "qqpqqqqqqq",
    "q.q.qq.q.q",
]
GARGOYLE = [  # 16×18 重甲石像鬼
    ".x..........4.",
    ".xx........44.",
    "..xx.xxxx.44..",
    "...xxxxxx44...",
    "x..xPxxP444..4",
    "xx.xxOOx444.44",
    "xxx.xxxx44.444",
    "xxxxxxx4444444",
    "xx.xxxxx444.44",
    "x..xx4x4444..4",
    "...xxxx4444...",
    "...xx4x44.4...",
    "..xxx.4.444...",
    "..xx44..444...",
    ".xxx4...4444..",
    ".OxOx...4O4O..",
]
BOARKING = [  # 24×18 精英野猪王
    "........Y.Y.Y.........",
    "........YYYYY.........",
    ".......bbYrYbbb.b.....",
    ".....bbnnyyyynnbbbb...",
    "...yynnyyyyyynnnnbbb..",
    "..yynPnnnnnnnnnnnnnbb.",
    ".yyynnnnnnnnnnnnnnnnbb",
    "Wyyynnnnnnnnnnnnnnnnnb",
    "WWyynnnnnnnnnnnnnnnnnb",
    ".Wyybnnnnnnnnnnnnnnnbb",
    "..yybbnnnnnnnnnnnnnbb.",
    "...yybbbnnnnnnnnnnbb..",
    "....bbb..bbb...bbb.bb.",
    "....bbb..bbb...bbb.bb.",
    "....bb...bb.....bb..b.",
    "....OO...OO.....OO..O.",
]
BULLET = [".PPP.", "PPWPP", "PWWWP", "PPWPP", ".PPP."]
XPORB = [".m.", "mGg", ".g."]
ICON_FIRE = [
    "......o.......",
    ".....oo.......",
    ".....oY...o...",
    "....ooYo..o...",
    "....oYYo.oo...",
    "...ooYYoooo...",
    "..ooYYWYYoo...",
    "..oYYWWWYYo...",
    ".RoYWWWWWYoR..",
    ".RoYYWWWYYoR..",
    ".RooYYYYYooR..",
    "..RooYYYooR...",
    "...RRoooRR....",
]
ICON_WATER = [
    "......B.......",
    ".....BB.......",
    ".....LBB......",
    "....LLBBB.....",
    "....LBBBB.....",
    "...LWBBBBB....",
    "...LBBBBBB....",
    "..LLBBBBBBd...",
    "..LBBBBBBBd...",
    "..BBBBBBBdd...",
    "...BBBBBddd...",
    "....ddddd.....",
]
ICON_EARTH = [
    "....yyyyy.....",
    "...yyynnnnn...",
    "..yyynnnnnnb..",
    ".yyynnnnnnnbb.",
    ".yynnnnObnnnb.",
    "yynnnnnnOnnnbb",
    "yynnnnnOnnnnbb",
    "ynnnnnnnOnnbbb",
    "ynnnnnnnnnnbbb",
    ".nnnnnnnnnbbb.",
    "..bbbbbbbbbb..",
]


def mage(elem='water'):
    core = {'fire': 'fire2', 'water': 'water2', 'earth': 'earth2'}[elem]
    return sprite(MAGE) if elem == 'water' else recolor(sprite(MAGE), {'water2': core})


def golem(core='fire'):
    """Boss 元素巨像 32×36（含描边）：岩块拼合 + 胸口元素核心。"""
    W_, H_ = 30, 34
    a = np.full((H_, W_), T, np.uint8)

    def block(x, y, w, h):
        a[y:y + h, x:x + w] = KEY['outline']
        a[y + 1:y + h - 1, x + 1:x + w - 1] = KEY['earth1']
        a[y + 1, x + 1:x + w - 1] = KEY['earth2']
        a[y + 1:y + h - 1, x + 1] = KEY['earth2']
        a[y + h - 2, x + 2:x + w - 1] = KEY['earth0']
        a[y + 2:y + h - 1, x + w - 2] = KEY['earth0']

    block(7, 26, 7, 8); block(16, 26, 7, 8)          # 腿
    block(4, 10, 22, 18)                            # 躯干
    block(0, 11, 6, 12); block(24, 11, 6, 12)       # 臂
    block(0, 21, 7, 7); block(23, 21, 7, 7)         # 拳
    block(9, 1, 12, 10)                             # 头
    for (x, y) in [(1, 10), (2, 9), (27, 10), (28, 9), (10, 0), (19, 0)]:
        a[y, x] = KEY['stone']                      # 肩部晶刺 / 头角
    a[5, 12:14] = KEY['foe1']; a[5, 17:19] = KEY['foe1']   # 敌眼
    a[8, 13:18] = KEY['outline']                            # 嘴缝
    for (x, y) in [(8, 14), (9, 15), (9, 16), (21, 22), (20, 23), (12, 24)]:
        a[y, x] = KEY['earth0']                     # 裂纹
    d, m, l = ELEM[core]
    cx, cy = 15, 18
    for yy in range(-4, 5):
        for xx in range(-4, 5):
            dd = abs(xx) + abs(yy)
            if dd <= 4:
                a[cy + yy, cx + xx] = KEY['outline'] if dd == 4 else KEY[d] if dd == 3 else KEY[m] if dd == 2 else KEY[l]
    a[cy, cx] = KEY['white']
    b = np.full((H_ + 2, W_ + 2), T, np.uint8)
    b[1:-1, 1:-1] = a
    return add_outline(b, KEY['outline'])


# ------------------------------------------------------------------ 地面与环境
def draw_ground(cv, x0, y0, w, h, seed=1):
    rnd = random.Random(seed)
    cv.rect(x0, y0, w, h, 'g1')
    for ty in range(y0, y0 + h, 16):
        for tx in range(x0, x0 + w, 16):
            r = rnd.random()
            cv.rect(tx, ty, 16, 1, 'g2'); cv.rect(tx, ty, 1, 16, 'g2')          # 左上受光
            cv.rect(tx, ty + 15, 16, 1, 'g0'); cv.rect(tx + 15, ty, 1, 16, 'g0')  # 右下砖缝
            if r < 0.30:                                                     # 半砖
                cv.rect(tx + 1, ty + 7, 14, 1, 'g0'); cv.rect(tx + 1, ty + 8, 14, 1, 'g2')
            if 0.30 <= r < 0.45:                                             # 裂纹
                x, y = tx + rnd.randint(3, 10), ty + rnd.randint(3, 8)
                for _ in range(rnd.randint(4, 7)):
                    cv.px(x, y, 'g0'); x += rnd.choice((0, 1, 1)); y += 1
            if rnd.random() < 0.35:                                          # 碎石
                x, y = tx + rnd.randint(2, 12), ty + rnd.randint(2, 12)
                cv.px(x, y, 'g3'); cv.px(x, y + 1, 'g0')
            if 0.92 < r:                                                     # 苔藓
                x, y = tx + rnd.randint(1, 10), ty + rnd.randint(9, 13)
                for dx, dy in [(0, 0), (1, 0), (2, 0), (1, -1), (3, 1)]:
                    cv.px(x + dx, y + dy, 'mud1')


def shadow(cv, cx, by, w):
    cv.ellipse(cx, by, max(2, w * 0.42), 1.6, 'outline')


def put(cv, spr, cx, by, shadow_on=True, flip=False, lift=0, rows=None):
    """以脚底中心 (cx, by) 放置精灵；lift>0 表示浮空（阴影留在地面）。"""
    h, w = spr.shape
    if shadow_on:
        shadow(cv, cx, by, w - 2 if lift == 0 else max(4, w - 6))
    cv.blit(spr, cx - w // 2, by - h + 1 - lift, flip=flip, rows=rows)


def pillar(cv, x, y):
    """16×32 石柱（x,y 为左上）。"""
    lay = Canvas(cv.w, cv.h, None)
    lay.rect(x + 2, y + 6, 12, 24, 'g3')
    lay.rect(x + 2, y + 6, 3, 24, 'stone')
    lay.rect(x + 11, y + 6, 3, 24, 'g2')
    for yy in range(y + 10, y + 30, 6):
        lay.rect(x + 2, yy, 12, 1, 'g2')
    lay.rect(x, y, 16, 6, 'stone'); lay.rect(x, y + 4, 16, 2, 'g3'); lay.rect(x + 1, y + 1, 6, 1, 'cream')
    lay.rect(x, y + 28, 16, 4, 'g3'); lay.rect(x, y + 28, 16, 1, 'stone')
    lay.px(x + 8, y + 14, 'g2'); lay.px(x + 9, y + 15, 'g2'); lay.px(x + 9, y + 16, 'g2')
    lay.rect(x + 3, y + 26, 2, 2, 'mud1')
    lay.a = add_outline(lay.a, KEY['outline'])
    shadow(cv, x + 9, y + 32, 18)
    cv.overlay(lay)


# ------------------------------------------------------------------ 元素区域
def fire_zone(cv, cells, rnd):
    for (cx, cy) in cells:                       # 焦土 + 灰烬
        for yy in range(8):
            for xx in range(8):
                r = rnd.random()
                cv.px(cx + xx, cy + yy, 'g0' if r < .80 else 'fire0' if r < .93 else 'obsid')
    lay = Canvas(cv.w, cv.h, None)
    for (cx, cy) in sorted(cells, key=lambda c: c[1]):
        for xx in range(8):
            x = cx + xx
            hgt = 4 + int(6 * abs(math.sin(x * 0.55 + cy * 0.37))) + rnd.randint(0, 3)
            if (x % 5) == 0:
                hgt += 3                      # 火舌
            for k in range(hgt):
                f = k / hgt
                lay.px(x, cy + 7 - k, 'fire1' if f < .3 else 'fire2' if f < .72 else 'fire3')
            if hgt >= 7:
                lay.px(x, cy + 7 - hgt // 2, 'fire3')
                lay.px(x, cy + 6 - hgt // 2, 'white' if rnd.random() < .25 else 'fire3')
    lay.a = add_outline(lay.a, KEY['fire0'])
    cv.overlay(lay)
    for (cx, cy) in cells:                       # 火星
        for _ in range(rnd.randint(0, 2)):
            x, y = cx + rnd.randint(0, 7), cy - rnd.randint(6, 16)
            cv.px(x, y, rnd.choice(['fire3', 'fire3', 'fire2', 'white']))


def water_zone(cv, cells, rnd):
    S = set(cells)
    for (cx, cy) in cells:
        for yy in range(8):
            for xx in range(8):
                x, y = cx + xx, cy + yy
                col = 'water0'
                if (y + (x // 3) % 2) % 5 == 0:
                    col = 'water1'
                cv.px(x, y, col)
    for (cx, cy) in cells:                       # 泡沫边 + 外描边
        for side, (dx, dy) in enumerate([(0, -8), (0, 8), (-8, 0), (8, 0)]):
            if (cx + dx, cy + dy) in S:
                continue
            for i in range(8):
                if side == 0:   p, q = (cx + i, cy), (cx + i, cy - 1)
                elif side == 1: p, q = (cx + i, cy + 7), (cx + i, cy + 8)
                elif side == 2: p, q = (cx, cy + i), (cx - 1, cy + i)
                else:           p, q = (cx + 7, cy + i), (cx + 8, cy + i)
                cv.px(*p, 'white' if (p[0] + p[1]) % 5 == 0 else 'water2')
                cv.px(*q, 'outline')
    for _ in range(len(cells) // 2 + 1):        # 高光折线
        cx, cy = rnd.choice(cells)
        x, y = cx + rnd.randint(1, 4), cy + rnd.randint(2, 5)
        for i in range(rnd.randint(3, 5)):
            cv.px(x + i, y - (i % 2), 'water2')
    for _ in range(len(cells) // 3 + 1):        # 水花
        cx, cy = rnd.choice(cells)
        cv.px(cx + rnd.randint(1, 6), cy + rnd.randint(1, 6), 'white')


def wall_cells(cv, cells, states, kind='earth', rnd=None):
    """实体墙：cells 为 8×8 占格左上；states 同长度，0 完好 / 1 裂纹 / 2 濒碎。2.5D：顶面 + 立面。"""
    rnd = rnd or random.Random(3)
    hgt = 9 if kind == 'earth' else 12
    lay = Canvas(cv.w, cv.h, None)
    order = sorted(range(len(cells)), key=lambda i: cells[i][1])
    for i in order:
        x, y = cells[i]
        st = states[i]
        top_y, front_y = y - hgt, y + 8 - hgt
        if kind == 'earth':
            lay.rect(x, top_y, 8, 8, 'earth2')
            lay.rect(x + 7, top_y, 1, 8, 'earth1'); lay.rect(x, top_y + 7, 8, 1, 'earth1')
            lay.px(x + 2, top_y + 2, 'cream'); lay.px(x + 5, top_y + 4, 'earth1')
            lay.rect(x, front_y + 0, 8, hgt, 'earth1')
            lay.rect(x, front_y + 3, 8, 1, 'earth0'); lay.rect(x, front_y + 6, 8, 1, 'earth0')
            lay.px(x + (5 if (x // 8) % 2 else 2), front_y + 7, 'earth0')
            lay.rect(x, front_y, 8, 1, 'earth0')
            lay.px(x + (3 if (x // 8) % 2 else 6), front_y + 1, 'earth0'); lay.px(x + (3 if (x // 8) % 2 else 6), front_y + 2, 'earth0')
            lay.px(x + (1 if (x // 8) % 2 else 4), front_y + 4, 'earth0'); lay.px(x + (1 if (x // 8) % 2 else 4), front_y + 5, 'earth0')
            lay.rect(x, front_y + hgt - 1, 8, 1, 'earth0')
            crack, chip = 'outline', 'earth0'
        else:
            lay.rect(x, top_y - 1, 8, 9, 'obsid')
            lay.rect(x, top_y - 1, 8, 1, 'g3')
            lay.rect(x, front_y, 8, hgt, 'obsid')
            lay.rect(x, front_y + hgt - 1, 8, 1, 'fire0')
            # 贯穿岩浆裂纹（顶面 + 立面）
            k = (x // 8) % 3
            for (dx, dy) in [(1 + k, 1), (2 + k, 2), (2 + k, 3), (3 + k, 4), (4 + k % 2, 5), (4, 6)]:
                lay.px(x + dx, top_y + dy, 'fire2')
            lay.px(x + 2 + k, top_y + 2, 'fire3')
            for yy in range(hgt - 1):
                xx = 3 + int(1.5 * math.sin(yy * 1.3 + x))
                lay.px(x + xx, front_y + yy, 'fire2' if yy % 3 else 'fire3')
                if yy % 3 == 1:
                    lay.px(x + xx + 1, front_y + yy, 'fire1')
            lay.px(x + 3, front_y + hgt // 2, 'white')
            crack, chip = 'fire1', 'outline'
        if st >= 1:                               # 裂纹
            cx = x + 2 + (x // 8) % 3
            pts = [(cx, top_y + 1), (cx + 1, top_y + 2), (cx + 1, top_y + 3), (cx, top_y + 4), (cx + 1, top_y + 5),
                   (cx + 2, top_y + 6), (cx + 2, front_y + 0), (cx + 1, front_y + 1), (cx + 2, front_y + 2), (cx + 3, front_y + 3)]
            for p in pts:
                lay.px(*p, crack if kind == 'earth' else 'fire3')
            lay.px(cx + 3, top_y + 3, chip)
        if st >= 2:                               # 濒碎：缺块
            for yy in range(4):
                for xx in range(4 - yy):
                    lay.a[top_y + yy, x + 7 - xx] = T if 0 <= top_y + yy < cv.h and 0 <= x + 7 - xx < cv.w else lay.a[0, 0]
            lay.px(x + 5, front_y + 2, crack); lay.px(x + 6, front_y + 3, crack); lay.px(x + 5, front_y + 4, crack)
            lay.px(x + 1, front_y + hgt - 3, chip); lay.px(x + 6, front_y + hgt - 2, chip)
    lay.a = add_outline(lay.a, KEY['outline'])
    for i in order:                               # 墙脚阴影
        x, y = cells[i]
        cv.rect(x, y + 8, 8, 1, 'outline')
    cv.overlay(lay)
    for i in order:
        x, y = cells[i]
        if states[i] >= 2:
            rubble(cv, x - 2, y + 9, rnd, n=3, kind=kind)
    if kind == 'lava':                            # 喷溅火星
        for (x, y) in cells:
            for _ in range(rnd.randint(1, 3)):
                cv.px(x + rnd.randint(0, 7), y - hgt - rnd.randint(3, 12), rnd.choice(['fire3', 'fire2', 'white', 'fire3']))


def rubble(cv, x, y, rnd, n=4, kind='earth'):
    lay = Canvas(cv.w, cv.h, None)
    a, b = ('earth1', 'earth2') if kind == 'earth' else ('obsid', 'fire2')
    for _ in range(n):
        px, py = x + rnd.randint(0, 10), y + rnd.randint(-1, 3)
        w = rnd.choice((1, 2, 2, 3))
        lay.rect(px, py, w, 2, a)
        lay.px(px, py, b)
    lay.a = add_outline(lay.a, KEY['outline'])
    cv.overlay(lay)


def wind_zone(cv, cx, cy, R, rnd, arms=3):
    lay = Canvas(cv.w, cv.h, None)
    steps = 300
    for k in range(arms):
        off = 2 * math.pi * k / arms
        for i in range(steps):
            f = i / steps
            th = off + f * 3.4 * math.pi
            r = 3 + R * f
            x = cx + r * math.cos(th)
            y = cy + r * 0.62 * math.sin(th)
            if (i // 7) % 4 == 3:                 # 气流带断口 → 硬边“颗粒”
                continue
            col = 'white' if f < .18 else 'wind2' if f < .45 else 'wind1' if f < .75 else 'wind0'
            lay.px(x, y, col)
            if 0.15 < f < 0.9:
                lay.px(x, y + 1, 'wind2' if f < .4 else 'wind1' if f < .7 else 'wind0')
            if 0.3 < f < 0.8 and i % 2:
                lay.px(x + 1, y, col)
    for _ in range(int(R * 1.6)):                  # 风尘
        th, r = rnd.random() * 6.28, rnd.random() * R * 1.1
        lay.px(cx + r * math.cos(th), cy + r * .62 * math.sin(th) - rnd.randint(0, 6), rnd.choice(['wind2', 'wind1', 'white']))
    cv.overlay(lay)
    lay2 = Canvas(cv.w, cv.h, None)               # 卷起的碎片
    for _ in range(int(R / 4)):
        th, r = rnd.random() * 6.28, R * (0.35 + rnd.random() * .6)
        x, y = cx + r * math.cos(th), cy + r * .62 * math.sin(th) - rnd.randint(2, 10)
        c = rnd.choice(['earth1', 'stone', 'earth2', 'fire2'])
        lay2.px(x, y, c); lay2.px(x + 1, y, c)
    lay2.a = add_outline(lay2.a, KEY['outline'])
    cv.overlay(lay2)


def mud_zone(cv, cx, cy, rx, ry, rnd, seed=0):
    def inside(x, y, pad=0.0):
        th = math.atan2((y - cy) / ry, (x - cx) / rx)
        lim = 1 + 0.12 * math.sin(th * 5 + seed) + 0.06 * math.sin(th * 9 + seed * 2) + pad
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= lim
    for y in range(int(cy - ry * 1.4), int(cy + ry * 1.4)):
        for x in range(int(cx - rx * 1.4), int(cx + rx * 1.4)):
            if inside(x, y):
                n = math.sin(x * .45 + seed) + math.sin(y * .9 + x * .2)
                col = 'mud0' if n > 1.0 else 'mud1'
                if not inside(x, y - 1):
                    col = 'mud2'
                cv.px(x, y, col)
            elif inside(x, y - 1) or inside(x - 1, y) or inside(x + 1, y):
                cv.px(x, y, 'outline')
    big = sprite([".VVV.", "Vv.vV", "V.u.V", ".VVV."], outline=None)
    small = sprite([".V.", "VuV", ".V."], outline=None)
    pop = sprite(["V...V", ".v.v.", "..V.."], outline=None)
    for i in range(int(rx * ry / 55)):
        for _ in range(30):
            x, y = cx + rnd.uniform(-rx, rx) * .8, cy + rnd.uniform(-ry, ry) * .7
            if inside(x, y, -0.3):
                break
        spr = [big, small, small, pop][i % 4]
        cv.blit(spr, x, y)
        if spr is big:
            cv.px(x + 1, y + 1, 'white')


def cataclysm(cv, cx, cy, R, rnd):
    # 1 裂地纹（发光裂缝）
    cv.ellipse(cx, cy, R * .55, R * .33, 'g0')
    for k in range(9):
        th = 2 * math.pi * k / 9 + rnd.random() * .3
        x, y = cx, cy
        for i in range(int(R * .95)):
            th += rnd.uniform(-.35, .35)
            x += math.cos(th); y += math.sin(th) * .6
            cv.px(x, y, 'outline')
            if i % 3 == 1 and i < R * .6:
                cv.px(x, y - 1, 'fire2')
    # 2 星芒冲击波环（硬边、分段三色）
    seg_cols = ['white', 'fire2', 'white', 'water1', 'white', 'earth2', 'white', 'mage1']
    steps = int(R * 8)
    for i in range(steps):
        t = 2 * math.pi * i / steps
        col = seg_cols[(i * len(seg_cols)) // steps]
        x, y = cx + R * math.cos(t), cy + R * .6 * math.sin(t)
        if i % 3:
            cv.px(x, y, col)
            cv.px(cx + (R - 2) * math.cos(t), cy + (R - 2) * .6 * math.sin(t), 'wind2' if i % 2 else col)
    ray_cols = ['fire2', 'water1', 'earth2', 'mage1']
    lay = Canvas(cv.w, cv.h, None)
    for k in range(8):                            # 星芒
        t = 2 * math.pi * k / 8 + math.pi / 8
        L = R * (1.15 if k % 2 == 0 else .75)
        col = ray_cols[k % 4]
        for i in range(int(L)):
            f = i / L
            x, y = cx + i * math.cos(t), cy + i * .6 * math.sin(t) - 6
            wdt = 2 if f < .35 else 1 if f < .7 else 0
            for o in range(-wdt, wdt + 1):
                nx, ny = -math.sin(t), math.cos(t) * .6
                lay.px(x + o * nx, y + o * ny, 'white' if o == 0 and f < .6 else col)
    # 3 三色交缠冲击柱
    top = int(cy - R * 1.5)
    for y in range(top, int(cy) - 2):
        f = (y - top) / max(1, (cy - top))
        half = 3 + int(3 * f)
        for x in range(int(cx) - half, int(cx) + half + 1):
            band = ((y + (x - int(cx)) * 2) // 2) % 3
            col = ['fire2', 'water1', 'earth2'][band]
            if abs(x - cx) <= 1:
                col = 'white'
            lay.px(x, y, col)
    for i in range(5):                            # 柱顶星芒
        lay.px(cx - 2 + i, top - 1, 'white'); lay.px(cx, top - 3 + i, 'white')
    lay.px(cx, top - 4, 'white')
    lay.a = add_outline(lay.a, KEY['outline'])
    cv.overlay(lay)
    # 4 碎片飞溅
    frag = Canvas(cv.w, cv.h, None)
    for _ in range(int(R * .9)):
        th, r = rnd.random() * 6.28, R * rnd.uniform(.4, 1.25)
        x, y = cx + r * math.cos(th), cy + r * .6 * math.sin(th) - rnd.randint(0, int(R * .6))
        c = rnd.choice(['fire1', 'fire2', 'water1', 'water2', 'earth1', 'earth2', 'mage1', 'fire3'])
        w = rnd.choice((1, 2, 2))
        frag.rect(int(x), int(y), w, 2 if w > 1 else 1, c)
    frag.a = add_outline(frag.a, KEY['outline'])
    cv.overlay(frag)
    for _ in range(int(R)):
        th, r = rnd.random() * 6.28, R * rnd.uniform(.2, 1.3)
        cv.px(cx + r * math.cos(th), cy + r * .6 * math.sin(th) - rnd.randint(0, 20), rnd.choice(['white', 'fire3', 'water2', 'wind2']))
    cv.ellipse(cx, cy - 6, 2, 2, 'white')


def cross_flash(cv, x, y, big=True):
    L = 7 if big else 4
    for i in range(-L, L + 1):
        col = 'white' if abs(i) <= L - 3 else 'wind2'
        cv.px(x + i, y, col); cv.px(x, y + i, col)
    for i in range(1, 4 if big else 2):
        for sx, sy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
            cv.px(x + sx * i, y + sy * i, 'wind1' if i > 1 else 'white')
    if big:
        cv.ring(x, y, 10, 10, 'wind2', dash=(2, 1))


def rune_line(cv, pts, elem, crossings=(), tip=True, rnd=None):
    d, m, l = ELEM[elem]
    path = polyline(pts)
    lay = Canvas(cv.w, cv.h, None)
    for i, (x, y) in enumerate(path):
        if i % 6 < 4:                              # 虚线：4 亮 2 空
            lay.px(x, y, l)
            lay.px(x, y + 1, m)
    cv.overlay(lay)
    nodes = Canvas(cv.w, cv.h, None)
    for i in range(8, len(path) - 4, 8):           # 菱形符文节点（8px 采样间隔）
        x, y = path[i]
        if (i // 8) % 2 == 0:
            for (dx, dy) in [(0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)]:
                nodes.px(x + dx, y + dy, m)
            nodes.px(x, y - 1, l); nodes.px(x - 1, y, l)
            nodes.px(x, y, 'white')
        else:
            for (dx, dy) in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
                nodes.px(x + dx, y + dy, m)
            nodes.px(x, y, 'white')
    nodes.a = add_outline(nodes.a, KEY['outline'])
    cv.overlay(nodes)
    if tip:                                         # 笔尖 4×4 光点 + 3 帧拖尾
        x, y = path[-1]
        t = Canvas(cv.w, cv.h, None)
        t.rect(x - 2, y - 2, 4, 4, m); t.rect(x - 1, y - 2, 2, 1, l); t.rect(x - 2, y - 1, 1, 2, l)
        t.rect(x - 1, y - 1, 2, 2, 'white')
        t.a = add_outline(t.a, KEY['outline'])
        cv.overlay(t)
        for k, step in enumerate((5, 9, 13)):
            if len(path) > step:
                px, py = path[-1 - step]
                for (dx, dy) in [(0, -3), (2, 2), (-3, 1)][:3 - k]:
                    cv.px(px + dx, py + dy, l)
    for (x, y) in crossings:
        cross_flash(cv, x, y)


def element_button(cv, cx, cy, elem, selected=False, dim=False, hint=None, r=20):
    icon = {'fire': ICON_FIRE, 'water': ICON_WATER, 'earth': ICON_EARTH}[elem]
    d, m, l = ELEM[elem]
    lay = Canvas(cv.w, cv.h, None)
    cut = int(r * 0.42)
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            if abs(x) + abs(y) <= 2 * r - cut:
                edge = abs(x) + abs(y) >= 2 * r - cut - 1 or abs(x) >= r - 1 or abs(y) >= r - 1
                if selected:
                    col = (l if edge else 'water0' if elem == 'water' else 'g2')
                    if edge and abs(x) + abs(y) >= 2 * r - cut - 1 and y > 0:
                        col = m
                else:
                    col = ('g3' if edge else 'g1')
                lay.px(cx + x, cy + y, col)
    lay.a = add_outline(lay.a, KEY['outline'])
    cv.overlay(lay)
    spr = sprite(icon)
    if dim:                                         # 40% 灰化：棋盘抖动
        h, w = spr.shape
        for yy in range(h):
            for xx in range(w):
                if spr[yy, xx] not in (T, KEY['outline']) and (xx + yy) % 2 == 0:
                    spr[yy, xx] = KEY['g3']
    cv.blit(spr, cx - spr.shape[1] // 2, cy - spr.shape[0] // 2)
    if selected:                                    # 外圈像素光环（虚线 + 角星）
        R2 = r + 3
        for y in range(-R2, R2 + 1):
            for x in range(-R2, R2 + 1):
                s_ = abs(x) + abs(y)
                if (s_ == 2 * R2 - cut and abs(x) <= R2 and abs(y) <= R2) or ((abs(x) == R2 or abs(y) == R2) and s_ <= 2 * R2 - cut):
                    if (x + y) % 2 == 0:
                        cv.px(cx + x, cy + y, m)
        for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            px_, py_ = cx + sx * (r - 3), cy + sy * (r - 3)
            cv.px(px_ + sx * 4, py_ + sy * 4, 'white')
    if hint:
        cv.text(cx + r - 6, cy + r - 7, hint, 'stone')


# ------------------------------------------------------------------ 图 1：色板 + 精灵
def img_palette_and_sprites(path):
    W, H = 320, 180
    cv = Canvas(W, H, 'g0')
    cv.text(3, 2, 'R2+R3 PIXEL SPEC  PALETTE 32  1X GRID / 4X NEAREST', 'cream')
    for i, (k, hx, _) in enumerate(PALETTE):
        col, row = i % 8, i // 8
        x, y = col * 40 + 2, 10 + row * 13
        cv.frame(x, y, 11, 11, 'g3')
        cv.rect(x + 1, y + 1, 9, 9, k)
        cv.text(x + 13, y + 3, hx[1:], 'cream' if k not in ('cream',) else 'white')
    cv.rect(0, 64, W, 1, 'g2')
    # 主角三态
    cv.text(3, 68, 'MAGE 16X20 X3 ELEMENTS', 'cream')
    for j, e in enumerate(['fire', 'water', 'earth']):
        bx = 14 + j * 34
        cv.rect(bx - 12, 80, 26, 24, 'g1'); cv.frame(bx - 12, 80, 26, 24, 'g2')
        put(cv, mage(e), bx + 1, 99)
        rnd = random.Random(j)
        d, m, l = ELEM[e]
        for _ in range(5):                        # 披风微光颗粒
            cv.px(bx - 6 + rnd.randint(0, 14), 92 + rnd.randint(0, 8), rnd.choice([m, l]))
        cv.text(bx - 9, 106, e.upper(), {'fire': 'fire2', 'water': 'water1', 'earth': 'earth2'}[e])
    # 状态与特效精灵
    cv.text(116, 68, 'HIT FLASH / FOE BULLET / WARN / XP', 'cream')
    cv.rect(112, 78, 1, 36, 'g2')
    sl = sprite(SLIME)
    put(cv, sl, 128, 96); put(cv, flash_white(sl), 146, 96)
    cv.text(120, 106, 'HIT', 'white')
    b = sprite(BULLET)
    cv.blit(b, 166, 88)
    for i in range(3):
        cv.px(164 - i * 2, 91, 'foe2' if i else 'foe1')
    cv.text(162, 106, 'FOE', 'foe1')
    bo = sprite(BOAR)
    put(cv, bo, 196, 99)
    cv.text(196, 80, '!', 'foe1', outline='outline')
    for x in range(178, 186):
        if x % 3 != 2:
            cv.px(x, 95, 'foe1')
    cv.text(186, 106, 'WARN', 'foe1')
    cv.blit(sprite(XPORB), 218, 92)
    cv.text(216, 106, 'XP', 'wind1')
    for (dx, dy, c) in [(0, 0, 'white'), (-1, 0, 'cream'), (1, 0, 'cream'), (0, -1, 'cream'), (0, 1, 'cream'), (-2, 0, 'fire3'), (2, 0, 'fire3'), (0, -2, 'fire3'), (0, 2, 'fire3')]:
        cv.px(240 + dx, 94 + dy, c)
    cv.text(234, 106, 'HIT', 'cream')
    cv.text(254, 88, '12', 'cream', outline='outline')
    cv.text(266, 88, '8', 'foe1', outline='outline')
    cv.text(254, 106, 'DMG', 'cream')
    # 元素按钮图标
    for j, (ic, c) in enumerate([(ICON_FIRE, 'fire2'), (ICON_WATER, 'water1'), (ICON_EARTH, 'earth2')]):
        cv.blit(sprite(ic), 276 + (j % 2) * 20 - (0 if j < 2 else 10), 76 + (j // 2) * 18)
    cv.rect(0, 116, W, 1, 'g2')
    # 怪物
    cv.text(3, 120, 'FOES (MVP SPEC SIZES)  ELITE 24X18  BOSS 32X36 + 3 CORES', 'cream')
    base = 166
    cv.rect(0, 136, W, 36, 'g1')
    roster = [(sprite(SLIME), 'SLIME', 18), (sprite(BOAR), 'BOAR', 50), (sprite(HEXER), 'HEXER', 84),
              (sprite(GARGOYLE), 'GARGOYLE', 122), (sprite(BOARKING), 'BOAR KING', 170),
              (golem('fire'), 'GOLEM', 224), (golem('water'), 'CORE W', 262), (golem('earth'), 'CORE E', 298)]
    for spr, name, cx in roster:
        put(cv, spr, cx, base)
        cv.text(cx - text_width(name) // 2, 172, name, 'cream' if 'CORE' not in name else 'stone')
    return cv.save(path, 4)


# ------------------------------------------------------------------ 图 2：元素与反应
def img_elements(path):
    W, H = 320, 180
    cv = Canvas(W, H, 'g0')
    draw_ground(cv, 0, 0, W, H, seed=7)
    rnd = random.Random(11)
    labels = [('FIRE WALL', 'fire2'), ('WATER POOL', 'water1'), ('EARTH WALL', 'earth2'), ('F+W WIND', 'wind1'),
              ('F+E LAVA WALL', 'fire1'), ('W+E MUD', 'moss'), ('F+W+E CATACLYSM', 'white'), ('RUNE LINE', 'water2')]
    capt = ['4S 14DPS BURN', '5S SLOW PUSH', '30HP PER CELL', '3S PULL 90', '60HP BURN +8', '6S -55% ROOT', '80DMG KNOCKUP', '']
    for i, (lab, c) in enumerate(labels):
        x0, y0 = (i % 4) * 80, (i // 4) * 90
        cv.rect(x0, y0, 80, 9, 'outline')
        cv.text(x0 + 3, y0 + 2, lab, c)
        if capt[i]:
            cv.rect(x0, y0 + 82, 80, 8, 'outline')
            cv.text(x0 + 3, y0 + 83, capt[i], 'stone')
    for x in (79, 159, 239):
        cv.rect(x, 0, 1, H, 'outline')
    cv.rect(0, 89, W, 1, 'outline')
    # 1 火墙
    fire_zone(cv, [(8 + 8 * i, 52 + 8 * j) for j in range(2) for i in range(8) if not (j == 1 and i in (0, 7))], rnd)
    # 2 水域
    rows = [(104, 136), (96, 144), (88, 152), (88, 152), (96, 144), (104, 136)]
    cells = [(x, 26 + 8 * j) for j, (a, b) in enumerate(rows) for x in range(a, b, 8)]
    water_zone(cv, cells, rnd)
    for i in range(5):                              # 沿笔画方向的气泡
        cv.px(100 + i * 10, 46 + (i % 2) * 14, 'white'); cv.px(101 + i * 10, 46 + (i % 2) * 14, 'water2')
    # 3 土墙 4 状态
    for j, (st, name) in enumerate([(0, 'FULL'), (1, 'CRACK'), (2, 'BREAK')]):
        x, y = (166, 34) if j == 0 else (204, 34) if j == 1 else (166, 70)
        cv.text(x, y - 21, name, 'earth2')
        wall_cells(cv, [(x + 8 * i, y) for i in range(4 if j != 1 else 4)], [st] * 4, 'earth', rnd)
    cv.text(204, 49, 'FALL', 'earth2')
    rubble(cv, 206, 70, random.Random(5), n=9)
    rubble(cv, 220, 72, random.Random(8), n=5)
    for i in range(6):
        cv.px(206 + i * 5, 66 - (i % 2) * 2, 'g3')
    # 4 风场
    fire_zone(cv, [(244, 60), (244, 68)], rnd)
    water_zone(cv, [(300, 58), (300, 66)], rnd)
    wind_zone(cv, 280, 50, 28, rnd)
    put(cv, sprite(SLIME), 268, 50, lift=8)
    put(cv, sprite(SLIME), 294, 44, lift=12, flip=True)
    # 5 熔岩墙（对比普通土墙）
    wall_cells(cv, [(8 + 8 * i, 150) for i in range(6)], [0, 0, 1, 0, 2, 0], 'lava', rnd)
    wall_cells(cv, [(62, 150)], [0], 'earth', rnd)
    bo = sprite(BOAR)
    put(cv, bo, 34, 130)
    for (dx, dy, c) in [(-4, -12, 'fire2'), (-2, -14, 'fire3'), (3, -13, 'fire2'), (5, -11, 'fire1'), (0, -16, 'fire3')]:
        cv.px(34 + dx, 130 + dy, c)
    cv.text(44, 112, '8', 'foe1', outline='outline')
    cv.text(56, 120, 'VS', 'stone'); cv.text(52, 126, 'EARTH', 'stone')
    # 6 泥潭
    mud_zone(cv, 120, 144, 30, 15, rnd, seed=2)
    put(cv, sprite(SLIME), 108, 146, shadow_on=False, rows=7)
    put(cv, sprite(GARGOYLE), 134, 148, shadow_on=False, rows=13)
    for (dx, dy) in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
        cv.px(134 + dx, 130 + dy, 'cream')
    cv.px(130, 132, 'cream'); cv.px(138, 131, 'cream')
    # 7 混沌天灾
    cataclysm(cv, 200, 150, 30, rnd)
    # 8 画线符文预览（水线穿过火区 → 十字闪光融合提示）
    fire_zone(cv, [(272, 128), (280, 128), (272, 136), (280, 136)], rnd)
    pts = bezier((246, 160), (262, 150), (284, 136), (312, 106), 50)
    rune_line(cv, pts, 'water', crossings=[(281, 138)])
    rune_line(cv, [(246, 174), (276, 174)], 'fire', tip=False)
    rune_line(cv, [(284, 174), (314, 174)], 'earth', tip=False)
    return cv.save(path, 4)


# ------------------------------------------------------------------ 图 3：20:9 实机模拟（800×360）
def img_gameplay(path):
    W, H = 800, 360
    safeL, safeR, safeT, safeB = 24, 24, 4, 6     # 模拟挖孔 / 横条（逻辑像素）
    cv = Canvas(W, H, 'g0')
    rnd = random.Random(2026)
    draw_ground(cv, 0, 0, W, H, seed=42)
    # 顶部竞技场墙
    for x in range(0, W, 16):
        cv.rect(x, 0, 16, 20, 'g2'); cv.rect(x, 20, 16, 12, 'g3')
        cv.rect(x, 0, 1, 32, 'g0'); cv.rect(x + (8 if (x // 16) % 2 else 0), 26, 1, 6, 'g2')
        cv.rect(x, 25, 16, 1, 'g2')
    cv.rect(0, 32, W, 2, 'outline')
    for (x, y) in [(110, 52), (672, 40), (52, 312), (300, 316)]:
        pillar(cv, x, y)
    # ---- 地面区域：泥潭 / 早先的水域 / 火墙（被风场吃掉的格不再画火）
    mud_zone(cv, 560, 314, 58, 22, rnd, seed=4)
    water_zone(cv, [(x, y) for y in (276, 284) for x in range(352, 448, 8)] + [(x, 268) for x in range(368, 432, 8)], rnd)
    wcx, wcy, wR = 488, 178, 46
    fire_cells = []
    for r in range(16):
        y = 104 + 8 * r
        x0 = 8 * round((508 - r * 3.2) / 8)
        for c in (x0 - 8, x0, x0 + 8):
            if ((c + 4 - wcx) / wR) ** 2 + ((y + 4 - wcy) / (wR * .62)) ** 2 > 0.42:
                fire_cells.append((c, y))
    fire_zone(cv, fire_cells, rnd)
    # ---- 实体墙
    earth = [(x, 152 + 8 * i) for i in range(16) for x in (224, 232)]
    est = []
    for i in range(16):
        st = {5: 1, 6: 2, 7: 1, 10: 1}.get(i, 0)
        est += [st, st]
    wall_cells(cv, earth, est, 'earth', rnd)
    lava = [(x, y) for y in (100, 108) for x in range(584, 688, 8)]
    lst = [0] * len(lava)
    lst[3], lst[6], lst[9] = 1, 2, 1
    wall_cells(cv, lava, lst, 'lava', rnd)
    # ---- 单位（按 y 排序）
    S, B, G, X = sprite(SLIME), sprite(BOAR), sprite(GARGOYLE), sprite(HEXER)
    units = [(B, 176, 222, {}), (G, 210, 214, {}), (S, 214, 192, {}), (S, 208, 240, {}), (S, 214, 258, {'flip': True}),
             (S, 196, 182, {}), (S, 200, 270, {}), (S, 188, 250, {}), (B, 150, 168, {}),
             (B, 628, 84, {}), (G, 662, 86, {'flip': True}), (S, 606, 82, {}),
             (X, 646, 196, {'flip': True}), (X, 674, 150, {'flip': True}),
             (S, 612, 222, {'flip': True}), (S, 624, 236, {'flip': True}), (S, 640, 250, {'flip': True}),
             (sprite(BOARKING), 360, 92, {}),
             (mage('water'), 392, 238, {})]
    for (x, y) in [(318, 118), (330, 128), (306, 132), (342, 112), (322, 142), (296, 120), (338, 146), (350, 134)]:
        units.append((S, x, y, {'flip': x > 320}))
    for (x, y) in [(372, 282), (404, 288), (428, 278)]:               # 水域里潮湿减速的史莱姆
        units.append((S, x, y, {}))
    for spr, x, y, kw in sorted(units, key=lambda u: u[2]):
        put(cv, spr, x, y, **kw)
    for (x, y) in [(372, 282), (404, 288), (428, 278)]:
        cv.px(x - 3, y - 11, 'water2'); cv.px(x + 2, y - 12, 'water1')
    # 泥潭里的减速 / 禁锢
    put(cv, S, 540, 316, shadow_on=False, rows=7)
    put(cv, S, 578, 322, shadow_on=False, rows=6, flip=True)
    put(cv, G, 600, 310, shadow_on=False, rows=14)
    for (dx, dy) in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
        cv.px(600 + dx, 290 + dy, 'cream')
    # 野猪冲锋预警（品红，与火系区分）
    cv.text(175, 200, '!', 'foe1', outline='outline')
    cv.text(359, 64, '!', 'foe1', outline='outline')
    for x in range(186, 222):
        if x % 4 != 3:
            cv.px(x, 218, 'foe1')
    for (x, y) in [(221, 211), (222, 189), (221, 237), (221, 255)]:          # 砸墙火花
        for (dx, dy, c) in [(0, 0, 'white'), (-1, 0, 'cream'), (0, -1, 'cream'), (0, 1, 'cream'), (1, 1, 'cream')]:
            cv.px(x + dx, y + dy, c)
    # 熔岩墙灼烧 + 反伤
    for (bx, by) in [(628, 84), (662, 86), (606, 82)]:
        for _ in range(6):
            cv.px(bx + rnd.randint(-6, 6), by - rnd.randint(8, 18), rnd.choice(['fire2', 'fire3', 'fire1']))
    cv.text(636, 56, '8', 'foe1', outline='outline')
    cv.text(670, 60, '24', 'cream', outline='outline')
    # 远程法师品红弹幕（被风减速 / 被墙挡）
    for (sx, sy, tx, ty) in [(640, 186, 410, 228), (668, 142, 410, 224)]:
        for f in (0.2, 0.42, 0.66):
            bx, by = sx + (tx - sx) * f, sy + (ty - sy) * f
            cv.blit(sprite(BULLET), bx - 3, by - 3)
            cv.px(bx + 5, by, 'foe2'); cv.px(bx + 7, by, 'foe2'); cv.px(bx + 10, by, 'foe0')
    # 风场：卷起小怪
    wind_zone(cv, wcx, wcy, wR, rnd)
    put(cv, S, 468, 174, lift=14)
    put(cv, S, 506, 160, lift=22, flip=True)
    put(cv, S, 486, 150, lift=26)
    put(cv, B, 498, 198, lift=10, flip=True)
    cv.text(458, 140, '4', 'cream', outline='outline')
    cv.text(514, 126, '10', 'cream', outline='outline')
    # 画线符文轨迹（水）：穿过火墙 → 十字闪光融合提示
    pts = bezier((399, 222), (440, 214), (500, 190), (600, 150), 80)
    rune_line(cv, pts, 'water', crossings=[(456, 207)])
    # 经验球
    for (x, y) in [(352, 250), (360, 258), (440, 250), (300, 210), (338, 196), (268, 230), (280, 160)]:
        cv.blit(sprite(XPORB), x, y)
    # ================= HUD =================
    xl, xr = safeL, W - safeR
    cv.rect(xl, safeT, xr - xl, 6, 'outline')                              # 顶部 XP 条
    cv.rect(xl + 1, safeT + 1, xr - xl - 2, 4, 'g1')
    xpw = int((xr - xl - 2) * .62)
    cv.rect(xl + 1, safeT + 1, xpw, 4, 'fire3'); cv.rect(xl + 1, safeT + 1, xpw, 1, 'cream')
    for x in range(xl + 1, xr - 1, 48):
        cv.rect(x, safeT + 1, 1, 4, 'outline')
    y0 = safeT + 10
    lay = Canvas(W, H, None)                                               # LV 徽章
    lay.rect(xl, y0, 28, 26, 'g2'); lay.rect(xl, y0, 28, 1, 'g3')
    lay.a = add_outline(lay.a, KEY['outline'])
    cv.overlay(lay)
    cv.text(xl + 8, y0 + 3, 'LV', 'fire3')
    cv.text(xl + 11, y0 + 12, '4', 'cream', font='5')
    hx = xl + 32
    cv.rect(hx, y0, 136, 13, 'outline'); cv.rect(hx + 1, y0 + 1, 134, 11, 'fire0')   # HP
    hpw = int(134 * .86)
    cv.rect(hx + 1, y0 + 1, hpw, 11, 'fire1'); cv.rect(hx + 1, y0 + 1, hpw, 2, 'fire2')
    cv.rect(hx + 1 + hpw, y0 + 1, 5, 11, 'cream')                          # 受伤白色残影
    cv.text(hx + 4, y0 + 3, 'HP', 'cream', font='5', outline='outline')
    cv.text(hx + 136 - 39, y0 + 3, '86/100', 'cream', font='5', outline='outline')
    my = y0 + 15
    cv.rect(hx, my, 116, 11, 'outline'); cv.rect(hx + 1, my + 1, 114, 9, 'water0')   # MP
    fill = int(114 * .58)
    cv.rect(hx + 1, my + 1, fill, 9, 'water1'); cv.rect(hx + 1, my + 1, fill, 1, 'water2')
    for x in range(hx + 1 + fill - 22, hx + 1 + fill):                     # 当前笔画预估消耗：斜线条纹
        for y in range(my + 1, my + 10):
            if (x + y) % 4 == 0:
                cv.px(x, y, 'cream')
    for x in range(hx + 11, hx + 115, 11):                                 # 每 10 节点一刻度
        cv.px(x, my + 9, 'outline')
    cv.text(hx + 4, my + 2, 'MP', 'cream', font='5', outline='outline')
    cv.text(hx + 116 - 33, my + 2, '38/66', 'cream', font='5', outline='outline')
    # 右上：击杀 / 波次 / 计时 / 暂停
    rx = W - safeR
    pz = Canvas(W, H, None)
    pz.rect(rx - 22, y0, 22, 22, 'g2'); pz.rect(rx - 22, y0, 22, 1, 'g3')
    pz.a = add_outline(pz.a, KEY['outline'])
    cv.overlay(pz)
    cv.rect(rx - 15, y0 + 6, 3, 10, 'cream'); cv.rect(rx - 10, y0 + 6, 3, 10, 'cream')
    cv.text(rx - 62, y0 + 1, 'TIME', 'stone', outline='outline')
    cv.text(rx - 62, y0 + 9, '1:42', 'cream', font='5', outline='outline')
    cv.text(rx - 100, y0 + 1, 'WAVE', 'stone', outline='outline')
    cv.text(rx - 100, y0 + 9, '3/9', 'cream', font='5', outline='outline')
    skull = sprite([".ccc.", "cOcOc", "ccccc", ".c.c."])
    cv.blit(skull, rx - 140, y0 + 1)
    cv.text(rx - 132, y0 + 2, 'KILL', 'stone', outline='outline')
    cv.text(rx - 140, y0 + 9, '128', 'cream', font='5', outline='outline')
    # 左下：浮动摇杆（棋盘抖动＝半透明）
    jx, jy, jr = safeL + 80, 280, 46
    for y in range(jy - jr, jy + jr + 1):
        for x in range(jx - jr, jx + jr + 1):
            if (x - jx) ** 2 + (y - jy) ** 2 <= jr * jr and (x + y) % 2 == 0:
                cv.px(x, y, 'outline')
    cv.ring(jx, jy, jr, jr, 'stone', dash=(3, 2))
    cv.ring(jx, jy, jr - 2, jr - 2, 'g3', dash=(2, 1))
    for (dx, dy) in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        tx, ty = jx + dx * (jr - 7), jy + dy * (jr - 7)
        for i in range(3):
            for j in range(-i, i + 1):
                cv.px(tx + (j if dy else -dx * i), ty + (j if dx else -dy * i), 'stone')
    kx, ky = jx + 14, jy - 9
    kn = Canvas(W, H, None)
    for y in range(-13, 14):
        for x in range(-13, 14):
            if x * x + y * y <= 13 * 13:
                kn.px(kx + x, ky + y, 'stone' if (x + y) % 2 == 0 else 'g3')
                if x * x + y * y > 11 * 11:
                    kn.px(kx + x, ky + y, 'cream' if (x + y) < 0 else 'stone')
    kn.a = add_outline(kn.a, KEY['outline'])
    cv.overlay(kn)
    # 右侧元素键列（火/水/土 竖排，中心 y≈0.62H，贴右安全区；画线中非选中键 40% 灰化）
    bx = W - safeR - 8 - 24
    for (elem, by, hint) in [('fire', 171, '1'), ('water', 223, '2'), ('earth', 275, '3')]:
        element_button(cv, bx, by, elem, selected=(elem == 'water'), dim=(elem != 'water'), hint=hint)
    return cv.save(path, 2)


# ------------------------------------------------------------------ 质检
def qc(path, scale, max_colors=32):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im)
    H, W, _ = a.shape
    uniq = np.unique(a.reshape(-1, 3), axis=0)
    pal = set(RGB)
    off_palette = [tuple(map(int, c)) for c in uniq if tuple(map(int, c)) not in pal]
    assert H % scale == 0 and W % scale == 0
    blocks = a.reshape(H // scale, scale, W // scale, scale, 3)
    ref = blocks[:, :1, :, :1, :]
    mixel_ok = bool((blocks == ref).all())
    res = dict(file=os.path.basename(path), size=f'{W}x{H}', logical=f'{W // scale}x{H // scale}', scale=scale,
               unique_colors=int(len(uniq)), off_palette=len(off_palette), integer_blocks=mixel_ok,
               mode=Image.open(path).mode)
    assert res['unique_colors'] <= max_colors, res
    assert not off_palette, res
    assert mixel_ok, res
    return res


def export_palette():
    os.makedirs(PALETTE_DIR, exist_ok=True)
    with open(os.path.join(PALETTE_DIR, 'palette_32.json'), 'w', encoding='utf-8') as f:
        json.dump([{'index': i, 'key': k, 'hex': h, 'use': u} for i, (k, h, u) in enumerate(PALETTE)], f, ensure_ascii=False, indent=1)
    with open(os.path.join(PALETTE_DIR, 'palette_32.gpl'), 'w', encoding='utf-8') as f:
        f.write('GIMP Palette\nName: element-roguelike-32\nColumns: 8\n#\n')
        for (k, h, _), (r, g, b) in zip(PALETTE, RGB):
            f.write(f'{r:3d} {g:3d} {b:3d}\t{k}\n')
    strip = Canvas(32, 1, 'outline')
    for i in range(32):
        strip.px(i, 0, i)
    strip.save(os.path.join(PALETTE_DIR, 'palette_32.png'), 1)


if __name__ == '__main__':
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    export_palette()
    jobs = [(img_palette_and_sprites, '01_palette_and_sprites.png', 4),
            (img_elements, '02_elements_and_reactions.png', 4),
            (img_gameplay, '03_gameplay_mockup_20x9.png', 2)]
    report = []
    for fn, name, sc in jobs:
        p = fn(os.path.join(PREVIEW_DIR, name))
        report.append(qc(p, sc))
    for r in report:
        print(json.dumps(r, ensure_ascii=False))
    with open(os.path.join(PREVIEW_DIR, 'qc_report.json'), 'w', encoding='utf-8') as f:
        json.dump({'palette_size': len(PALETTE), 'images': report}, f, ensure_ascii=False, indent=1)
    print('QC PASS')
