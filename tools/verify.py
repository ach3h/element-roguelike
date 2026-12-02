"""Playwright acceptance for the Element Roguelike MVP (mvp_spec §10 / brief a–g).
Usage: /workspace/pwvenv/bin/python tools/verify.py  -> writes previews/mvp_0*.png and tools-out/verify_report.json
Starts its own static server on an ephemeral port and shuts it down at the end."""
import functools, http.server, socketserver, threading, json, math, os, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools-out'); os.makedirs(OUT, exist_ok=True)
PREV = os.path.join(ROOT, 'previews')
PROTECTED = ['01_palette_and_sprites.png', '02_elements_and_reactions.png', '03_gameplay_mockup_20x9.png']

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()

socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
PORT = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
REPORT = {'port': PORT, 'runs': {}}

class Driver:
    def __init__(self, pg, touch):
        self.pg = pg; self.touch = touch; self.cdp = pg.context.new_cdp_session(pg) if touch else None; self.tid = 10
    def ev(self, js): return self.pg.evaluate(js)
    def snap(self): return self.ev('__ELEMENT_GAME__.snapshot()')
    def w2c(self, x, y): return self.ev(f'__ELEMENT_GAME__.worldToClient({x},{y})')
    def l2c(self, x, y): return self.ev(f'__ELEMENT_GAME__.logicalToClient({x},{y})')
    def wait(self, ms): self.pg.wait_for_timeout(ms)
    # ---- touch primitives (CDP -> real pointer events with pointerType 'touch') ----
    def touch_ev(self, typ, pts): self.cdp.send('Input.dispatchTouchEvent', {'type': typ, 'touchPoints': [{'x': p[0], 'y': p[1], 'id': p[2], 'radiusX': 2, 'radiusY': 2, 'force': 1} for p in pts]})
    def tap(self, cx, cy):
        if self.touch:
            self.tid += 1; self.touch_ev('touchStart', [(cx, cy, self.tid)]); self.wait(60); self.touch_ev('touchEnd', []); self.wait(60)
        else:
            self.pg.mouse.click(cx, cy); self.wait(60)
    def select(self, el):
        if self.touch:
            b = [b for b in self.snap()['layout']['buttons'] if b['el'] == el][0]
            c = self.l2c((b['x0'] + b['x1']) / 2, (b['y0'] + b['y1']) / 2); self.tap(c['x'], c['y'])
        else:
            self.pg.keyboard.press(f'Digit{el + 1}'); self.wait(40)
    def stroke(self, el, pts, step=4, hold=None, sel=True):
        """Draw a world-space polyline with real input; `hold` = extra concurrent touch (e.g. joystick)."""
        if sel: self.select(el)
        dense = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
            dense += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
        dense.append(pts[-1])
        cl = [self.w2c(*p) for p in dense[:1]]
        base = self.w2c(0, 0); one = self.w2c(1, 0); s = one['x'] - base['x']
        cl = [(base['x'] + x * s, base['y'] + y * s) for x, y in dense]  # camera static during the stroke
        if self.touch:
            self.tid += 1; tid = self.tid; ext = [hold] if hold else []
            self.touch_ev('touchStart', ext + [(cl[0][0], cl[0][1], tid)]); self.wait(20)
            for x, y in cl[1:]: self.touch_ev('touchMove', ext + [(x, y, tid)]); self.wait(16)
            if hold: return  # caller inspects the live two-finger state, then lifts all fingers
            self.touch_ev('touchEnd', []); self.wait(40)
        else:
            self.pg.mouse.move(*cl[0]); self.pg.mouse.down(); self.wait(20)
            for x, y in cl[1:]: self.pg.mouse.move(x, y); self.wait(16)
            self.pg.mouse.up(); self.wait(40)
    def setup(self, px=640, py=340, mp=None):
        self.ev(f'''(()=>{{const G=__ELEMENT_GAME__; G.setSpawning(false); G.clearEnemies(); G.clearMagic(); G.setGod(true); G.setPlayer({px},{py}); G.game.combat.orbs.length=0; G.setMp({mp if mp is not None else 'G.game.player.maxMp'});}})()''')
        self.wait(120)

def run(pw, name, vw, vh, touch, shots):
    browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width': vw, 'height': vh}, has_touch=touch, is_mobile=touch, device_scale_factor=1)
    pg = ctx.new_page(); errs = []; warns = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else (warns.append(m.text) if m.type == 'warning' else None))
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('response', lambda r: errs.append(f'http {r.status} {r.url}') if r.status >= 400 else None)
    pg.goto(f'http://127.0.0.1:{PORT}/?seed=7&mute'); pg.wait_for_function('window.__ELEMENT_GAME__ && __ELEMENT_GAME__.game.ui'); pg.wait_for_timeout(600)
    d = Driver(pg, touch); R = {'viewport': [vw, vh], 'touch': touch, 'checks': {}}
    s0 = d.snap(); R['logical'] = [s0['logicalW'], s0['logicalH']]; R['scale'] = s0['scale']; R['palette'] = s0['palette']; R['spriteSource'] = s0['spriteSource']
    R['canvas'] = pg.evaluate('(()=>{const c=document.getElementById("game");const r=c.getBoundingClientRect();const x=c.getContext("2d");return {w:c.width,h:c.height,css:[r.left,r.top,r.width,r.height],smoothing:x.imageSmoothingEnabled,rendering:getComputedStyle(c).imageRendering}})()')
    # start via real tap/click on the title button
    hit = [h for h in s0['uiHits'] if h['action'] == 'start'][0]; c = d.l2c((hit['x0'] + hit['x1']) / 2, (hit['y0'] + hit['y1']) / 2); d.tap(c['x'], c['y']); d.wait(300)
    assert d.snap()['state'] == 'play', 'start failed'
    C = R['checks']
    if touch:  # joystick + simultaneous draw (pointerId isolation)
        d.setup(); d.select(1); jz = d.snap()['layout']['joyZone']; jc = d.l2c(jz['x0'] + 70, jz['y1'] - 70); p0 = d.snap()['player']
        d.touch_ev('touchStart', [(jc['x'], jc['y'], 1)]); d.wait(50)
        for i in range(1, 9): d.touch_ev('touchMove', [(jc['x'] + i * 5, jc['y'], 1)]); d.wait(16)
        d.wait(400)
        # draw in stable logical-screen space (camera is already following the moving mage)
        W=d.snap()['logicalW']; a=d.l2c(W*0.42, 160); b=d.l2c(W*0.42+90, 160); hold=(jc['x']+40, jc['y'], 1)
        def two_finger_stroke():
            d.tid += 1; tid=d.tid
            d.touch_ev('touchStart', [hold, (a['x'], a['y'], tid)]); d.wait(80)
            n=12
            for i in range(1, n+1):
                x=a['x']+(b['x']-a['x'])*i/n; y=a['y']+(b['y']-a['y'])*i/n
                d.touch_ev('touchMove', [hold, (x, y, tid)]); d.wait(20)
            return d.snap()
        s = two_finger_stroke()
        if 'DRAW' not in {r['role'] for r in s['roles']}:
            d.touch_ev('touchMove', [hold]); d.wait(60); s = two_finger_stroke()
        d.touch_ev('touchEnd', []); d.wait(200); R['inputTrace'] = d.ev('__ELEMENT_GAME__.game.input.trace.slice(-30)')
        live = s['stroke'] or {}; rl = sorted(r['role'] for r in s['roles'])
        C['touch_joystick_and_draw'] = {'pass': s['player']['x'] > p0['x'] + 15 and live.get('nodes', 0) >= 3 and rl == ['DRAW', 'JOYSTICK'] and s['player']['element'] == 1, 'playerDx': round(s['player']['x'] - p0['x'], 1), 'rolesWhileBothFingersDown': s['roles'], 'liveStroke': live, 'inputTrace': R['inputTrace']}
        # element button drag-out starts a stroke directly
        d.setup(); b = [b for b in d.snap()['layout']['buttons'] if b['el'] == 2][0]; bc = d.l2c((b['x0'] + b['x1']) / 2, (b['y0'] + b['y1']) / 2)
        d.tid += 1; d.touch_ev('touchStart', [(bc['x'], bc['y'], d.tid)]); d.wait(30)
        for i in range(1, 46): d.touch_ev('touchMove', [(bc['x'] - i * 8, bc['y'] - i * 1, d.tid)]); d.wait(16)
        d.touch_ev('touchEnd', []); d.wait(150); s = d.snap()
        C['touch_button_dragout'] = {'pass': len(s['strokeLog']) > 0 and s['strokeLog'][-1]['element'] == 2, 'lastStroke': s['strokeLog'][-1] if s['strokeLog'] else None}
    # (a) MP cost, fizzle (drawn part stays), regen delay
    d.setup(); mp0 = d.snap()['player']['mp']
    zig = [(640 + 140 * math.cos(t / 10), 330 + 140 * math.sin(t / 10) * 0.7) for t in range(0, 48)]
    d.stroke(0, zig, step=8); s1 = d.snap(); last = s1['strokeLog'][-1]
    d.wait(700); s2 = d.snap(); d.wait(1500); s3 = d.snap()
    d.setMp = None; d.ev('__ELEMENT_GAME__.setMp(2)'); n0 = len(d.snap()['strokeLog']); d.stroke(0, [(600, 300), (660, 300)]); denied = len(d.snap()['strokeLog']) == n0
    C['a_mp_fizzle_regen'] = {'pass': last['reason'] == 'fizzle' and s1['cells']['fire'] > 20 and s1['player']['mp'] < 1.5 and s2['player']['mp'] - s1['player']['mp'] < 0.5 and s3['player']['mp'] > s2['player']['mp'] + 2 and denied,
        'mpStart': mp0, 'stroke': last, 'fireCellsKept': s1['cells']['fire'], 'mpAfter': s1['player']['mp'], 'mpAfter0.7s': s2['player']['mp'], 'mpAfter2.2s': s3['player']['mp'], 'regenRate': s3['regenRate'], 'startDeniedAtMp2': denied, 'costTable': d.ev('__ELEMENT_GAME__.costTable([10,20,40,60])')}
    # (b) earth wall blocks, enemies bash it
    d.setup(); d.ev('__ELEMENT_GAME__.game.player.maxMp=999'); d.ev('__ELEMENT_GAME__.setMp(999)')
    d.stroke(2, [(640 + 72 * math.cos(a / 28 * 2 * math.pi + 0.3), 340 + 60 * math.sin(a / 28 * 2 * math.pi + 0.3)) for a in range(30)]); d.wait(300); wall0 = d.snap()['cells']['earthWall']
    ids = [d.ev(f"__ELEMENT_GAME__.spawn(\"slime\",548,{310 + i * 30})") for i in range(3)] + [d.ev("__ELEMENT_GAME__.spawn(\"boar\",470,340)")]
    maxx = 0; mind = 999; t0 = time.time(); broke_at = None; ai = set()
    while time.time() - t0 < 9:
        s = d.snap(); es = [e for e in s['enemies'] if e['id'] in ids]
        for e in es: ai.add(e['ai'])
        if s['stats']['wallsBroken'] > 0 and broke_at is None: broke_at = round(s['time'], 2); maxx_before = maxx
        if broke_at is None and es: mind = min(mind, min(math.hypot(e['x'] - 640, e['y'] - 340) for e in es))
        if broke_at is not None and time.time() - t0 > 3: break
        d.wait(150)
    s = d.snap()
    C['b_earth_wall_block_break'] = {'pass': wall0 >= 30 and mind > 50 and s['stats']['wallAttackStarts'] > 0 and s['stats']['wallHits'] > 0 and s['stats']['wallsBroken'] > 0,
        'wallCells': wall0, 'closestEnemyDistBeforeBreak(ring r60-72)': round(mind, 1), 'firstBreakSimT': broke_at, 'aiStates': sorted(ai), 'wallAttackStarts': s['stats']['wallAttackStarts'], 'wallHits': s['stats']['wallHits'], 'wallsBroken': s['stats']['wallsBroken'], 'chargeCrashes': s['stats']['chargeCrashes']}
    d.ev('__ELEMENT_GAME__.game.player.recomputeMax()')
    # (c) wind: fire + water
    d.setup(); d.stroke(0, [(560, 300), (720, 300)]); d.stroke(1, [(560, 304), (720, 304)]); d.wait(400); s = d.snap()
    C['c_wind'] = {'pass': s['stats']['reactions']['wind'] >= 1 and any(z['kind'] == 'wind' for z in s['zones']), 'zones': s['zones'], 'log': s['reactions']}
    # (d) lava wall: fire + earth -> higher HP, contact damage, reflect
    d.setup(); d.stroke(2, [(560, 260), (720, 260)]); earth_hp = max([w['max'] for w in d.ev('__ELEMENT_GAME__.wallCells()')] or [0])
    d.stroke(0, [(560, 262), (720, 262)]); d.wait(350); walls = d.ev('__ELEMENT_GAME__.wallCells()'); lava = [w for w in walls if w['kind'] == 2]
    eid = d.ev('__ELEMENT_GAME__.spawn("slime",640,236)'); d.wait(1500); s = d.snap()
    C['d_lava_wall'] = {'pass': s['stats']['reactions']['lava'] >= 1 and len(lava) >= 4 and (lava[0]['max'] > earth_hp) and (s['stats']['damage'].get('lava', 0) + s['stats']['damage'].get('lavaReflect', 0)) > 0,
        'earthCellHp': earth_hp, 'lavaCells': len(lava), 'lavaCellHp': lava[0]['max'] if lava else None, 'lavaDamage': round(s['stats']['damage'].get('lava', 0), 1), 'reflectDamage': round(s['stats']['damage'].get('lavaReflect', 0), 1), 'contactTicks': s['stats']['lavaContactTicks'], 'lavaReflects': s['stats']['lavaReflects']}
    shot_reactions = None
    # (e) mud: water + earth -> slow / root
    d.setup(); d.stroke(1, [(560, 400), (720, 400)]); d.stroke(2, [(560, 404), (720, 404)]); d.wait(400)
    for x in (600, 650, 700): d.ev(f'__ELEMENT_GAME__.spawn("slime",{x},400)')
    d.wait(2200); s = d.snap()
    C['e_mud'] = {'pass': s['stats']['reactions']['mud'] >= 1 and any(z['kind'] == 'mud' for z in s['zones']) and s['stats']['roots'] >= 1, 'zones': s['zones'], 'roots': s['stats']['roots']}
    # (f) cataclysm: all three on one area (path α) and binary zone + missing element (path β)
    d.setup(); d.stroke(0, [(570, 330), (710, 330)]); d.stroke(1, [(570, 334), (710, 334)])
    [d.ev(f'__ELEMENT_GAME__.setEnemy(__ELEMENT_GAME__.spawn("gargoyle",{x},332),{{hp:900,maxHp:900,stunUntil:1e9}})') for x in (590, 640, 690)]  # pinned targets
    d.stroke(2, [(570, 332), (710, 332)]); d.wait(500); s = d.snap()
    cata = [r for r in s['reactions'] if r['kind'] == 'cataclysm']
    shots and shots.get('chaos') and (d.wait(50), pg.screenshot(path=os.path.join(PREV, shots['chaos'])))
    C['f_cataclysm'] = {'pass': len(cata) >= 1 and s['stats']['damage'].get('cataclysm', 0) > 0, 'events': cata, 'cataStats': s['stats']['cata'], 'cataDamage': round(s['stats']['damage'].get('cataclysm', 0), 1), 'hitsTotal': sum(e.get('hits') or 0 for e in cata)}
    # (g) level-up: pause, 3 cards, no frame jump on resume
    d.setup(); lv0 = d.snap()['player']; d.ev('__ELEMENT_GAME__.setSpawning(true)')
    if touch: d.ev('(()=>{const g=__ELEMENT_GAME__.game; g.progress.addXp(g.progress.xpNeed(g.player.level)-g.player.xp);})()')  # mobile has no F-keys; same code path as F3
    else: pg.keyboard.press('F3')
    d.wait(200); s1 = d.snap(); d.wait(1200); s2 = d.snap()
    if shots and shots.get('level'): pg.screenshot(path=os.path.join(PREV, shots['level']))
    cards = [h for h in s2['uiHits'] if h['action'].startswith('card')]
    h = cards[1]; c = d.l2c((h['x0'] + h['x1']) / 2, (h['y0'] + h['y1']) / 2); d.tap(c['x'], c['y']); d.wait(40); s3 = d.snap(); d.wait(500); s4 = d.snap()
    fl = s4['frameLog'][-30:]
    C['g_levelup'] = {'pass': s1['state'] == 'levelup' and len(s1['levelUp']['offer']) == 3 and len(cards) == 3 and s2['time'] == s1['time'] and s2['simSteps'] == s1['simSteps'] and s3['state'] == 'play' and (s3['time'] - s2['time']) <= 0.15 and max(fl) <= 2 and s4['player']['level'] == lv0['level'] + 1 and s4['player']['maxHp'] > lv0['maxHp'] and s4['player']['maxMp'] > lv0['maxMp'],
        'offer': s1['levelUp']['offer'], 'simTimeFrozen': [s1['time'], s2['time']], 'simTimeJustAfterPick': s3['time'], 'deltaOnResume': round(s3['time'] - s2['time'], 3), 'stepsPerFrameAfterResume(max)': max(fl), 'picked': s4['cards'][-1] if s4['cards'] else None, 'hp': [lv0['maxHp'], s4['player']['maxHp']], 'mp': [lv0['maxMp'], s4['player']['maxMp']], 'level': [lv0['level'], s4['player']['level']], 'cardHits': len(cards), 'simStepsFrozen': [s1['simSteps'], s2['simSteps']], 'stateAfterPick': s3['state']}
    # free play screenshot: real waves running, then results via death
    d.ev('(()=>{const G=__ELEMENT_GAME__;G.setGod(true);G.clearMagic();G.setPlayer(640,340);G.setMp(G.game.player.maxMp)})()'); d.ev('__ELEMENT_GAME__.game.spawner.forceNextWave()'); d.ev('__ELEMENT_GAME__.game.spawner.forceNextWave()')
    d.wait(2500)
    mpfill = lambda: d.ev('__ELEMENT_GAME__.setMp(__ELEMENT_GAME__.game.player.maxMp)')
    d.stroke(1, [(560, 420), (720, 420)], step=8); d.stroke(2, [(560, 424), (720, 424)], step=8); mpfill()
    d.stroke(2, [(560, 260), (720, 260)], step=8); d.stroke(0, [(560, 262), (720, 262)], step=8); mpfill()
    d.stroke(0, [(500, 330), (560, 300), (600, 360)], step=8); d.stroke(1, [(680, 300), (740, 340), (780, 300)], step=8)
    d.wait(250); sp = d.snap(); R['freeplay'] = {'strokes': sp['strokeLog'][-5:], 'zones': [(z['kind'], z['cells']) for z in sp['zones']], 'cells': sp['cells'], 'enemies': len(sp['enemies'])}
    if shots and shots.get('play'): pg.screenshot(path=os.path.join(PREV, shots['play']))
    d.ev('(()=>{const G=__ELEMENT_GAME__;G.setGod(false);G.setHp(0.01);G.game.player.hurt(5,null)})()'); d.wait(400); s = d.snap()
    rh = [h for h in s['uiHits'] if h['action'] == 'restart']
    ok_res = s['state'] == 'over' and len(rh) == 1
    if rh: c = d.l2c((rh[0]['x0'] + rh[0]['x1']) / 2, (rh[0]['y0'] + rh[0]['y1']) / 2); d.tap(c['x'], c['y']); d.wait(300)
    s = d.snap(); C['loop_results_restart'] = {'pass': ok_res and s['state'] == 'play' and s['time'] < 1, 'stateAfter': s['state']}
    # portrait hint (rotate) check
    pg.set_viewport_size({'width': vh, 'height': vw}); d.wait(300); rot = pg.evaluate('getComputedStyle(document.getElementById("rotate-hint")).display') != 'none'; st = d.snap()['time']; d.wait(400); frozen = d.snap()['time'] == st
    pg.set_viewport_size({'width': vw, 'height': vh}); d.wait(300)
    C['portrait_rotate_hint'] = {'pass': rot and frozen, 'shown': rot, 'simPaused': frozen}
    R['consoleErrors'] = errs; R['warnings'] = warns[:10]; R['pass'] = all(v['pass'] for v in C.values()) and not errs
    ctx.close(); browser.close(); return R

try:
    before = {p: os.path.getmtime(os.path.join(PREV, p)) for p in PROTECTED if os.path.exists(os.path.join(PREV, p))}
    with sync_playwright() as pw:
        REPORT['runs']['desktop_16x9'] = run(pw, 'desktop', 1280, 720, False, {'play': 'mvp_01_desktop_16x9.png', 'chaos': None, 'level': 'mvp_04_levelup_cards.png'})
        REPORT['runs']['mobile_20x9'] = run(pw, 'mobile', 915, 412, True, {'play': 'mvp_02_mobile_20x9.png', 'chaos': 'mvp_03_reactions_chaos.png'})
    REPORT['protectedPreviewsUntouched'] = all(os.path.getmtime(os.path.join(PREV, p)) == t for p, t in before.items())
finally:
    srv.shutdown(); srv.server_close()
json.dump(REPORT, open(os.path.join(OUT, 'verify_report.json'), 'w'), ensure_ascii=False, indent=1)
for k, r in REPORT['runs'].items():
    print(k, 'PASS' if r['pass'] else 'FAIL', 'logical', r['logical'], 'errors', len(r['consoleErrors']))
    for n, c in r['checks'].items(): print('  ', 'ok ' if c['pass'] else 'BAD', n, json.dumps({x: y for x, y in c.items() if x != 'pass'}, ensure_ascii=False)[:400])
    if r['consoleErrors']: print('   errors:', r['consoleErrors'][:5])
print('protected previews untouched:', REPORT.get('protectedPreviewsUntouched'))
sys.exit(0 if all(r['pass'] for r in REPORT['runs'].values()) else 1)
