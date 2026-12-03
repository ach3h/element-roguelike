"""Pixel-matrix painter for the 3 hero proposals. Writes ../hero_options.px.js (claude-pxl source).
Digits 0-4 in the paint strings are placeholders for the CURRENT element ramp (dark -> light); they are
substituted per state (fire / water / earth). Everything else is an ER-48 key (T U V P Q R S = floor/stone 1..7)."""
import os
W, H = 24, 28
ER = {"fire": "abcde", "water": "fghij", "earth": "lmnop"}
GLOW = {"fire": "abcde", "water": "fghij", "earth": "mnopw"}     # brightest end for glows
class G:
    def __init__(s): s.g = [["."] * W for _ in range(H)]
    def p(s, x, y, txt):
        for i, ch in enumerate(txt):
            if ch != "." and 0 <= x + i < W and 0 <= y < H: s.g[y][x + i] = ch
    def rows(s, x, y, rows):
        for j, r in enumerate(rows): s.p(x, y + j, r)
    def col(s, x, y0, y1, ch):
        for y in range(y0, y1 + 1): s.p(x, y, ch)
    def line(s, x0, y0, x1, y1, ch):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(n + 1):
            s.p(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), ch)
    def out(s, el):
        m = dict(zip("01234", GLOW[el]))
        return ["".join(m.get(c, c) for c in r) for r in s.g]

# =============================================================== H1  star-hat arcanist + long scarf
def h1(pose):
    g = G()
    cast = pose == "cast"
    # scarf tails (behind), flowing left; lifted when casting
    if not cast:
        g.p(0, 15, "432"); g.p(1, 16, "3222"); g.p(0, 18, "4221"); g.p(0, 19, "32"); g.p(2, 13, "3"); g.p(1, 21, "4")
    else:
        g.p(0, 11, "4"); g.p(0, 12, "32"); g.p(1, 13, "3221"); g.p(2, 14, "2221"); g.p(0, 16, "43221"); g.p(0, 17, "3"); g.p(3, 9, "4")
    # hat: bent star-patterned cone, crooked brim drooping on the left
    g.p(10, 0, "IJJK"); g.p(9, 1, "IJJKKKJ"); g.p(9, 2, "IJJKLKKJJ")
    g.p(8, 3, "IJJKLKJIJJ"); g.p(8, 4, "IJKeKKJ.IJ"); g.p(17, 2, "I"); g.p(17, 5, "e")
    g.p(7, 5, "IJKeweKJJ"); g.p(16, 6, "ewe"); g.p(7, 6, "IJJKeKKJJ"); g.p(17, 7, "e")
    g.p(6, 7, "IJJJKKKKJJJ"); g.p(6, 8, "IJJeJKKKLKJJ")
    g.p(5, 9, "IddddeewdddddI")
    g.p(3, 10, "IJJJJJJJJKKKKKLLKJ"); g.p(1, 11, "IIJJJJJJJJJJJJKKJI"); g.p(0, 12, "IJJJJI")
    # face in brim shadow, glowing element eyes
    g.p(6, 12, "IMMMMMMMI"); g.p(7, 13, "M44MM44M"); g.p(7, 14, "MNNNNNNM"); g.p(8, 15, "MNOONM")
    # scarf wrap
    g.p(5, 16, "2233333321"); g.p(4, 17, "122222222211")
    # robe (lit from upper left: L/K left, J mid, I right)
    g.p(6, 18, "KKJJeJJJJI"); g.p(5, 19, "LKKJJJJJJJII"); g.p(5, 20, "LKJJJJJJJJJI")
    g.p(6, 21, "KJJJJJJJJJI"); g.p(6, 22, "KJJdJJJJdJI"); g.p(5, 23, "OKJJJeJJJJJJI"); g.p(4, 24, "LKKJJJJJJJJJJI"); g.p(3, 25, "LKJJJJJJJJJJJJI")
    g.p(3, 26, "ddddedddddeddcc"); g.p(3, 27, ".bbbbbbbbbbbbb."); 
    if not cast:
        # floating orb in the left hand
        g.rows(0, 21, [".123.", "12344", "01234", "01123", ".001."]); g.p(1, 27, "3")
        # right arm + crescent-moon staff
        g.p(17, 19, "JJ"); g.p(17, 20, "JJK"); g.p(19, 21, "JO")
        g.p(21, 0, "ee"); g.p(20, 1, "ed"); g.p(19, 2, "ed"); g.p(19, 3, "e"); g.p(22, 3, "4"); g.p(19, 4, "ed"); g.p(20, 5, "ed"); g.p(21, 6, "e")
        g.col(21, 7, 27, "n"); g.p(21, 12, "o"); g.p(21, 22, "m")
    else:
        # orb thrown up & brighter, arm raised, staff swung overhead drawing a rune stroke
        g.rows(0, 18, [".234.", "23444", "12344", ".123."]); g.p(4, 22, "O"); g.p(0, 23, "4"); g.p(3, 23, "3")
        g.p(17, 17, "JK"); g.p(18, 16, "JK"); g.p(19, 15, "O")
        g.line(14, 24, 21, 8, "n"); g.p(19, 13, "o")
        g.p(22, 3, "ee"); g.p(21, 4, "ed"); g.p(20, 5, "e"); g.p(20, 6, "ed"); g.p(21, 7, "ee"); g.p(23, 5, "4")
        g.p(23, 1, "4"); g.p(22, 0, "3"); g.p(20, 1, "W")
    return g

# =============================================================== H2  rune-mask warlock + 3-orb halo
ORB = {"fire": "abcde", "water": "fghij", "earth": "lmnop"}
def h2(pose, el):
    """Final ER-48 keys: cloak plum (u dark / v mid / M rim / N hi) + gold trim d/e, hair U-Q, ivory mask w/W."""
    g = G(); cast = pose == "cast"
    import math
    for i in range(48):                                   # dotted orbit ring behind
        t = 2 * math.pi * i / 48
        if i % 3 == 0: g.p(round(12 + 11 * math.cos(t)), round(8 + 4 * math.sin(t)), "Q")
    # three element orbs; the current one is big and bright
    slots = [(0, 7), (18, 0), (2, 0)] if not cast else [(0, 0), (0, 5), (17, 0)]
    for (x, y), e in zip(slots, ["fire", "water", "earth"]):
        r = ORB[e]; pat = [".233.", "23443", "12344", "11233", ".112."] if e == el else [".2.", "232", ".1."]
        for j, row in enumerate(pat):
            g.p(x, y + j, "".join(r[int(c)] if c in "01234" else c for c in row))
        if e == el: g.p(x + 3, y + 1, "W")
    # hair (dark, so the ivory mask pops)
    g.p(9, 2, "UVPPV"); g.p(7, 3, "UVPPQPPVU"); g.p(6, 4, "UVPPPPPPVVVU")
    # tall asymmetric collar (right high, left low)
    g.p(18, 4, "v"); g.p(17, 5, "vM"); g.p(17, 6, "uvM"); g.p(16, 7, "uvMd"); g.p(16, 8, "uvMd"); g.p(16, 9, "uvMd"); g.p(15, 10, "uvvMd")
    g.p(4, 11, "dMMvvu..uvvvMd")
    # cloak: tattered wind cape flaring left (gold-edged), dark tunic centre
    g.p(3, 12, "dMMvvvuVVVPVuvvMd"); g.p(2, 13, "dNMvvvvuVPPVuvvvMd"); g.p(2, 14, "dMvvvvvuVPPVuvvvud")
    g.p(1, 15, "NMvvvvvvuVPPVuvvvu"); g.p(1, 16, "MMvvvvvvuVPPVuvvvu"); g.p(1, 17, "dvvvvvvvuVPPVuvvu")
    g.p(1, 18, "Mvvvvvulclhlolu.."); g.p(9, 17, "w.w.w")          # belt with 3 element vials
    g.p(0, 19, "dvvvvvvuVVPPVwuvu"); g.p(0, 20, "Mvvvvvvu.VPPVbuvu"); g.p(0, 21, "dvv.vvvuVPPPVwuv")
    g.p(0, 22, "d.v.vvuuVPVPVbu"); g.p(1, 23, "d..duuVPV.VPu"); g.p(5, 24, "u.VPV.VPV")
    g.p(8, 25, "VPV.VPV"); g.p(8, 26, "PQV.VQP"); g.p(7, 27, "kPPk.kPPk"); g.p(8, 20, "VP")
    # ivory half-face rune mask: gold crest, rune groove, glowing eye slit; uncovered side in deep shadow
    g.p(8, 3, "e"); g.p(8, 4, "ede")
    g.p(6, 5, "VwwwWwwuuVVU"); g.p(6, 6, "UwWwkwwuuuVU"); g.p(7, 7, "wwwkwwuuuV")
    g.p(6, 8, "kk344kkuMuV"); g.p(7, 9, "wwwkwwuuu"); g.p(7, 10, "dwwkwduu"); g.p(9, 11, "ed")
    if not cast:
        g.p(17, 15, "vv"); g.p(18, 16, "vO"); g.col(20, 13, 24, "v"); g.p(20, 16, "u")
        g.rows(19, 9, [".4.", "434", "323", ".2."]); g.p(22, 8, "4"); g.p(23, 12, "3")
    else:
        g.p(17, 14, "vvv"); g.p(19, 13, "vvO"); g.line(21, 15, 23, 10, "v")
        g.rows(20, 7, [".44", "4W4", "34."]); g.p(19, 4, "4"); g.p(22, 4, "3"); g.p(16, 3, "4")
        g.line(23, 13, 23, 21, "3"); g.p(22, 22, "4"); g.p(21, 23, "3"); g.p(20, 23, "4"); g.p(23, 17, "4")
    return g

# =============================================================== H3  eared-hood apprentice + giant rune brush
def h3(pose):
    g = G(); cast = pose == "cast"
    # ears (left ear notched), hood
    g.p(4, 1, "r"); g.p(4, 2, "rs"); g.p(4, 3, "rNs"); g.p(4, 4, "rONs")
    g.p(15, 1, "r.r"); g.p(14, 2, "rs.r"); g.p(14, 3, "rsONr"); g.p(14, 4, "rsONr")
    g.rows(2, 5, ["..rssttttssssssr..", ".qrstssssssssssrq.", "qrstssssssssssssrq",
                  "qrsOOOOOOOOOOOOsrq", "qrOOkkkOOOOkkkOOrq", "qrOOWkkOOOOWkkOOrq", "qrOOk33OOOOk33OOrq",
                  "qrONNOOOMMOOONNOrq", ".qrOOOOOOOOOOOOrq.", "..qqrrrrrrrrrrqq.."])
    g.rows(0, 15, ["..qr", ".qrs", "qrst", "qrst", "qrst", ".qrst", ".qrrst", "..qrrs", "...qqr"])
    g.p(0, 17, "q"); g.p(1, 18, "rW")
    # cape + clasp, little body
    g.p(5, 15, "pwwwweewwwp"); g.p(4, 16, "pwwwwwddwwwwp"); g.p(4, 17, "owwwwwwwwwwpo")
    g.p(4, 18, "opwwwwwwwwwpo"); g.p(4, 19, "oppwwwwwwwppo"); g.p(5, 20, "oop.ppp.ppo")
    g.p(6, 21, "JJKKKKJJJ"); g.p(6, 22, "JKKKKKKJJ"); g.p(6, 23, "IJJJJJJJI")
    g.p(7, 24, "IJI.IJI"); g.p(7, 25, "mnm.mnm"); g.p(6, 26, "mnnm.mnnm"); g.p(6, 27, "llll.llll")
    if not cast:
        # giant brush upright on the right: element-dipped tip + flame, gold ferrule, ringed handle
        g.p(20, 0, "4"); g.p(19, 1, "343"); g.rows(18, 2, [".2342", "12332", "1pwp1", ".ppw.", ".opp."])
        g.p(19, 7, "ede"); g.p(19, 8, "ddd")
        g.col(20, 9, 27, "n"); g.col(21, 9, 26, "m"); g.p(20, 14, "e"); g.p(21, 14, "d"); g.p(20, 20, "e"); g.p(21, 20, "d")
        g.p(16, 17, "wO"); g.p(18, 18, "OO"); g.p(17, 12, "3"); g.p(23, 4, "4"); g.p(22, 10, "3")
    else:
        # brush swung across: diagonal, tip low-left leaving a fat element stroke
        g.line(22, 2, 12, 22, "n"); g.line(23, 3, 13, 23, "m")
        g.p(21, 3, "e"); g.p(22, 4, "d")
        g.p(15, 15, "wwO"); g.p(17, 14, "O")
        g.rows(9, 21, ["..pwp", ".2332", "13442"]); g.p(9, 24, "34"); g.p(5, 24, "2")
        g.p(0, 25, "1223344"); g.p(0, 26, ".11223"); g.p(1, 23, "4"); g.p(3, 22, "3"); g.p(0, 21, "4")
        g.p(4, 0, "4"); g.p(16, 0, "3")
    return g

def emit():
    out = ["// Hero redesign proposals H1/H2/H3 — 24x28 (+1px auto outline). Generated by hero_src/paint_heroes.py;",
           "// edit the matrices there (or here) and run: node /workspace/tools/claude-pxl/bin/pxl.js build hero_options.px.js",
           open(os.path.join(os.path.dirname(__file__), "..", "_palette.inc.js")).read().strip(),
           'ramps("kTUVPQRS", "kabcdew", "kfghij", "klmnop", "kqrst", "kuv", "xyzABC", "kDEGH", "kIJKL", "MNO")']
    names = []
    for el in ["fire", "water", "earth"]:
        for pose in ["idle", "cast"]:
            for hid, fn in [("h1", lambda p: h1(p)), ("h2", lambda p: h2(p, el)), ("h3", lambda p: h3(p))]:
                n = f"{hid}_{el}_{pose}"; names.append(n)
                rows = fn(pose).out(el)
                out.append(f'sprite("{n}", {{ outline: "k" }}, `\n' + "\n".join(rows) + "`)")
    for hid in ["h1", "h2", "h3"]:
        out.append(f'sheet("{hid}_sheet", ["{hid}_*"], {{ pad: 1 }})')
    open(os.path.join(os.path.dirname(__file__), "..", "hero_options.px.js"), "w").write("\n".join(out) + "\n")
    print(len(names), "sprites")
def finalize():
    """H2 rune-mask warlock = FINAL player. Writes mage_{fire,water,earth}[_cast] into characters.px.js (marker block)."""
    blk = ["// <<HERO_H2 (auto-generated by hero_src/paint_heroes.py; FINAL hero = H2 rune-mask warlock, 24x28 -> 26x30 outlined)"]
    for el in ["fire", "water", "earth"]:
        for pose in ["idle", "cast"]:
            n = "mage_" + el + ("_cast" if pose == "cast" else "")
            blk.append(f'sprite("{n}", {{ outline: "k" }}, `\n' + "\n".join(h2(pose, el).out(el)) + "`)")
    blk.append("// HERO_H2>>")
    f = os.path.join(os.path.dirname(__file__), "..", "characters.px.js"); s = open(f).read()
    a, b = s.index("// <<HERO_H2"), s.index("// HERO_H2>>") + len("// HERO_H2>>")
    open(f, "w").write(s[:a] + "\n".join(blk) + s[b:])
emit()
finalize()
