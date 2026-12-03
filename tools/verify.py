"""Playwright acceptance for Element Roguelike v0.2.0 (mvp_spec v0.2.0 §10 + v3.1 art integration).
Usage: /workspace/pwvenv/bin/python tools/verify.py  -> writes previews/v02_0*.png and tools-out/verify_report.json
Only the four v02_* screenshots are written; every other file in previews/ is mtime-checked as protected.
Starts its own static server on an ephemeral port and shuts it down at the end."""
import functools, http.server, socketserver, threading, json, math, os, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools-out'); os.makedirs(OUT, exist_ok=True)
PREV = os.path.join(ROOT, 'previews')
NEW_SHOTS = ['v02_01_desktop_16x9.png', 'v02_02_mobile_20x9.png', 'v02_03_reactions_boss.png', 'v02_04_levelup_cards.png']
PROTECTED = sorted(f for f in os.listdir(PREV) if f not in NEW_SHOTS)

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
    def up_all(self):
        try: self.touch_ev('touchEnd', [])
        except Exception: pass  # no active touch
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

def v02_checks(d, pg, touch, shots, C):
    G = '__ELEMENT_GAME__'
    def pillar(pid): return [p for p in d.snap()['pillars'] if p['id'] == pid][0]
    # (h) resonance pillars: binary (wind/mud/lava ring), cooldown ignore, same-colour ignore, triple -> pillar cataclysm
    d.setup(640, 236); d.ev(f'{G}.resetPillars()'); d.ev(f'{G}.game.player.maxMp=999'); d.ev(f'{G}.setMp(999)')
    d.stroke(1, [(600, 150), (680, 150)], step=6); d.wait(250); s = d.snap(); bz = pillar('brazier'); wind = [z for z in s['zones'] if z['kind'] == 'wind']
    d.stroke(1, [(600, 156), (680, 156)], step=6); d.wait(150); s_cd = d.snap()
    d.setup(304, 380); d.ev(f'{G}.setMp(999)'); d.stroke(2, [(260, 446), (350, 446)], step=6); d.wait(250); s2 = d.snap(); sp = pillar('spring')
    d.setup(976, 380); d.ev(f'{G}.setMp(999)'); d.stroke(0, [(930, 446), (1020, 446)], step=6); d.wait(300); s3 = d.snap(); rn = pillar('rune'); lava = [w for w in d.ev(f'{G}.wallCells()') if w['kind'] == 2]
    lava_d = [math.hypot((w['i'] % 160) * 8 + 4 - 976, (w['i'] // 160) * 8 + 4 - 448) for w in lava]
    ps = s3['pillarStats']
    C['h_pillar_binary'] = {'pass': bz['state'] == 'cooldown' and 9 < bz['cooldownLeft'] <= 10 and len(wind) >= 1 and sp['state'] == 'cooldown' and any(z['kind'] == 'mud' for z in s2['zones']) and rn['state'] == 'cooldown' and len(lava) > 40 and min(lava_d) >= 15 and max(lava_d) <= 122 and ps['binary'] == 3 and s_cd['pillarStats']['cooldownIgnored'] >= 1 and s_cd['stats']['reactions']['wind'] == s['stats']['reactions']['wind'],
        'brazier': bz, 'windZones': wind, 'spring': sp, 'mudZones': [z for z in s2['zones'] if z['kind'] == 'mud'], 'rune': rn, 'lavaRingCells': len(lava), 'lavaRingRadius': [round(min(lava_d or [0]), 1), round(max(lava_d or [0]), 1)], 'pillarStats': ps, 'pillarLog': s3['pillarLog'][-6:]}
    # same colour ignored (no cooldown)
    d.setup(640, 236); d.ev(f'{G}.resetPillars()'); d.ev(f'{G}.setMp(999)'); pre = d.snap(); d.stroke(0, [(600, 150), (680, 150)], step=6); d.wait(200); s = d.snap(); bz = pillar('brazier')
    C['h_pillar_same_colour_ignored'] = {'pass': bz['state'] == 'ready' and s['pillarStats']['sameIgnored'] > pre['pillarStats']['sameIgnored'] and s['pillarStats']['binary'] == pre['pillarStats']['binary'] and s['pillarStats']['triple'] == pre['pillarStats']['triple'], 'brazier': bz, 'pillarStats': s['pillarStats']}
    # triple: fire cells near the rune (earth) pillar, then a water line touches it -> enlarged pillar cataclysm, 15 s cooldown
    d.setup(976, 380); d.ev(f'{G}.resetPillars()'); d.ev(f'{G}.setMp(999)')
    for x in (930, 1000): d.ev(f'{G}.setEnemy({G}.spawn("gargoyle",{x},420),{{hp:900,maxHp:900,stunUntil:1e9}})')
    d.stroke(0, [(920, 395), (1030, 395)], step=6); d.wait(150); d.stroke(1, [(976, 470), (976, 440)], step=4); d.wait(250); s = d.snap(); rn = pillar('rune')
    cata = [r for r in s['reactions'] if r['kind'] == 'cataclysm' and r.get('path') == 'pillar']
    if shots and shots.get('boss') and touch is False: pass
    C['h_pillar_triple_cataclysm'] = {'pass': len(cata) == 1 and s['stats']['cata']['pillar'] == 1 and rn['state'] == 'cooldown' and 14 < rn['cooldownLeft'] <= 15 and rn['lastKind'] == 'cataclysm' and (cata[0].get('hits') or 0) >= 2 and s['pillarStats']['triple'] == 1, 'event': cata, 'rune': rn, 'pillarStats': s['pillarStats']}
    # F8 resets pillars (keyboard on desktop; same hook on mobile)
    if touch: d.ev(f'{G}.debugKey("F8")')
    else: pg.keyboard.press('F8')
    d.wait(80); C['h_pillar_F8_reset'] = {'pass': all(p['state'] == 'ready' for p in d.snap()['pillars'])}
    # (i) ember bomber: arms near player (0.70 s), full blast; wall target when walled off; killed while arming -> spark only
    d.setup(640, 340); b0 = d.snap()['stats']
    eid = d.ev(f'{G}.spawn("ember_bomber",760,340,4)'); t0 = time.time(); arm_seen = None; armed_left = []
    while time.time() - t0 < 4:
        s = d.snap(); e = [q for q in s['enemies'] if q['id'] == eid]
        if e and e[0]['arming']: arm_seen = arm_seen or s['time']; armed_left.append(e[0]['armLeft'])
        if not e: break
        d.wait(50)
    s = d.snap(); bl = s['bomberLog'][-1] if s['bomberLog'] else None
    full_ok = s['stats']['bomberArms'] - b0['bomberArms'] >= 1 and s['stats']['bomberBlasts'] - b0['bomberBlasts'] == 1 and bl and bl['full'] and 0.6 <= bl['armed'] <= 0.8 and not any(q['id'] == eid for q in s['enemies'])
    # walled off: earth ring around the player, bomber outside targets a wall cell and blasts it
    d.setup(640, 340); d.ev(f'{G}.game.player.maxMp=999'); d.ev(f'{G}.setMp(999)')
    d.stroke(2, [(640 + 72 * math.cos(a / 28 * 2 * math.pi + 0.3), 340 + 60 * math.sin(a / 28 * 2 * math.pi + 0.3)) for a in range(30)]); d.wait(300)
    w0 = sum(w['hp'] for w in d.ev(f'{G}.wallCells()')); sb = d.snap()['stats']
    eid = d.ev(f'{G}.spawn("ember_bomber",470,340,4)'); t0 = time.time()
    while time.time() - t0 < 7 and any(q['id'] == eid for q in d.snap()['enemies']): d.wait(100)
    s = d.snap(); w1 = sum(w['hp'] for w in d.ev(f'{G}.wallCells()')); blw = s['bomberLog'][-1] if s['bomberLog'] else None
    wall_ok = s['stats']['bomberWallTargets'] > sb['bomberWallTargets'] and s['stats']['bomberBlasts'] > sb['bomberBlasts'] and s['stats']['bomberWallCellsHit'] > sb['bomberWallCellsHit'] and w1 < w0 - 50 and s['stats']['wallAttackStarts'] == sb['wallAttackStarts']
    d.ev(f'{G}.game.player.recomputeMax()')
    # killed while arming -> small spark (fizzle), never a full blast
    d.setup(640, 340); sb = d.snap()['stats']; eid = d.ev(f'{G}.spawn("ember_bomber",700,340,4)'); t0 = time.time()
    while time.time() - t0 < 3:
        e = [q for q in d.snap()['enemies'] if q['id'] == eid]
        if e and e[0]['arming']: d.ev(f'{G}.killEnemy({eid})'); break
        d.wait(30)
    d.wait(100); s = d.snap(); blf = s['bomberLog'][-1] if s['bomberLog'] else None
    fizzle_ok = s['stats']['bomberFizzles'] == sb['bomberFizzles'] + 1 and s['stats']['bomberBlasts'] == sb['bomberBlasts'] and blf and not blf['full']
    # killed before arming -> nothing
    d.setup(640, 340); sb = d.snap()['stats']; eid = d.ev(f'{G}.spawn("ember_bomber",900,340,4)'); d.wait(100); d.ev(f'{G}.killEnemy({eid})'); d.wait(100); s = d.snap()
    quiet_ok = s['stats']['bomberFizzles'] == sb['bomberFizzles'] and s['stats']['bomberBlasts'] == sb['bomberBlasts']
    C['i_ember_bomber'] = {'pass': bool(full_ok and wall_ok and fizzle_ok and quiet_ok), 'fullBlast': full_ok, 'armedSec': bl and bl['armed'], 'armLeftSamples': armed_left[:4], 'wallTarget': wall_ok, 'wallHpDrop': round(w0 - w1, 1), 'wallBlast': blw, 'fizzleWhenKilledArming': fizzle_ok, 'fizzleLog': blf, 'noBlastIfKilledBeforeArming': quiet_ok, 'stats': {k: s['stats'][k] for k in ('bomberArms', 'bomberBlasts', 'bomberFizzles', 'bomberWallTargets', 'bomberWallCellsHit', 'wallAttackStarts')}}
    # (j) spore shroom split -> 2..3 sporelings (0 XP, never re-split); cap -> split fewer / none (splitCapped)
    d.setup(640, 340); eid = d.ev(f'{G}.spawn("spore_shroom",760,340,3)'); d.wait(60); orbs0 = d.ev(f'{G}.game.combat.orbs.length')
    pos = d.ev(f'(()=>{{const e={G}.game.enemies.list.find(q=>q.id=={eid}); {G}.killEnemy({eid}); {G}.pumpSplits(); return {{x:e.x,y:e.y,kids:{G}.game.enemies.list.filter(q=>q.splitFrom=={eid}).map(q=>Math.hypot(q.x-e.x,q.y-e.y))}}}})()')
    d.wait(120); s = d.snap()
    kids = [e for e in s['enemies'] if e['type'] == 'sporeling' and e['splitFrom'] == eid]; kd = [round(x, 1) for x in pos['kids']]
    orbs1 = d.ev(f'{G}.game.combat.orbs.length')
    for k in kids: d.ev(f'{G}.killEnemy({k["id"]})')
    d.wait(120); s2 = d.snap(); orbs2 = d.ev(f'{G}.game.combat.orbs.length')
    resplit = [e for e in s2['enemies'] if e['type'] == 'sporeling']
    d.setup(640, 340); d.ev(f'(()=>{{for(let i=0;i<59;i++){G}.spawn("slime",300+(i%10)*20,120+Math.floor(i/10)*14,1)}})()'); d.ev(f'{G}.game.enemies.list.forEach(e=>e.stunUntil=1e9)')
    sc0 = d.snap()['stats']['splitCapped']; eid = d.ev(f'{G}.spawn("spore_shroom",760,340,3)'); d.ev(f'{G}.killEnemy({eid})'); d.wait(120); s3 = d.snap()
    capped_kids = len([e for e in s3['enemies'] if e['type'] == 'sporeling'])
    C['j_shroom_split'] = {'pass': 2 <= len(kids) <= 3 and all(11.5 <= x <= 20.5 for x in kd) and orbs1 == orbs0 + 1 and orbs2 == orbs1 and not resplit and s3['stats']['splitCapped'] > sc0 and len(s3['enemies']) <= 60,
        'sporelings': len(kids), 'distances': kd, 'xpOrbs(shroom,+sporelings)': [orbs0, orbs1, orbs2], 'reSplit': len(resplit), 'capCase': {'enemiesAtCap': len(s3['enemies']), 'sporelings': capped_kids, 'splitCapped': s3['stats']['splitCapped']}}
    # (k) elite / Boss HP bars + debug spawn keys (F9 bomber at cursor, Shift+F9 shroom)
    d.setup(640, 340); kid = d.ev(f'{G}.spawn("boar_king",780,300,6)'); d.ev(f'{G}.setEnemy({kid},{{stunUntil:1e9}})'); d.wait(150); s = d.snap(); bb1 = s['bossBar']
    d.ev(f'{G}.game.combat.damage({G}.game.enemies.list.find(e=>e.id=={kid}),60,[0],"test")'); d.wait(100); bb1b = d.snap()['bossBar']
    gid = d.ev(f'{G}.spawn("golem",520,300,10)'); d.ev(f'{G}.setEnemy({gid},{{stunUntil:1e9}})'); d.wait(150); s = d.snap(); bb2 = s['bossBar']
    if touch: d.ev(f'{G}.debugKey("F9")'); d.ev(f'{G}.debugKey("F9",true)')
    else:
        c = d.w2c(700, 420); pg.mouse.move(c['x'], c['y']); d.wait(50); pg.keyboard.press('F9'); pg.keyboard.down('Shift'); pg.keyboard.press('F9'); pg.keyboard.up('Shift')
    d.wait(100); ty = [e['type'] for e in d.snap()['enemies']]
    C['k_elite_boss_bars'] = {'pass': bool(bb1 and bb1['type'] == 'boar_king' and bb1['maxHp'] == round(260 * (1 + 0.06 * 5)) and bb1b['hp'] < bb1['hp'] and bb2 and bb2['type'] == 'golem' and bb2['maxHp'] == round(1200 * (1 + 0.06 * 9)) and bb2['core'] is not None) and 'ember_bomber' in ty and 'spore_shroom' in ty,
        'expectedMaxHp(spec §6.1 hpMul)': {'boar_king@w6': round(260 * 1.3), 'golem@w10': round(1200 * 1.54)}, 'eliteBar': bb1, 'eliteAfterHit': bb1b, 'bossBar': bb2, 'F9_spawned': [t for t in ty if t in ('ember_bomber', 'spore_shroom')]}
    # reactions + Boss screenshot (desktop): pillar giant cyclone, lava wall, mud, elite + boss bar
    if shots and shots.get('boss'):
        d.setup(640, 236); d.ev(f'{G}.resetPillars()'); d.ev(f'{G}.game.player.maxMp=999'); d.ev(f'{G}.setMp(999)')
        gid = d.ev(f'{G}.spawn("golem",760,250,10)'); d.ev(f'{G}.setEnemy({gid},{{stunUntil:1e9}})'); kid = d.ev(f'{G}.spawn("boar_king",500,270,6)'); d.ev(f'{G}.setEnemy({kid},{{stunUntil:1e9}})')
        for (x, y) in ((560, 120), (700, 110), (580, 200), (720, 190), (430, 230)): d.ev(f'{G}.spawn("slime",{x},{y},2)')
        d.ev(f'{G}.spawn("spore_shroom",820,320,3)'); d.ev(f'{G}.spawn("ember_bomber",470,180,4)'); d.ev(f'{G}.spawn("hexer",860,190,3)')
        d.stroke(2, [(520, 300), (600, 300)], step=6); d.stroke(0, [(520, 302), (600, 302)], step=6)
        d.stroke(1, [(690, 320), (780, 320)], step=6); d.stroke(2, [(690, 324), (780, 324)], step=6)
        d.stroke(1, [(610, 150), (680, 150)], step=6); d.wait(650)
        pg.screenshot(path=os.path.join(PREV, shots['boss'])); d.ev(f'{G}.game.player.recomputeMax()')

def run(pw, name, vw, vh, touch, shots):
    browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width': vw, 'height': vh}, has_touch=touch, is_mobile=touch, device_scale_factor=1)
    pg = ctx.new_page(); errs = []; warns = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else (warns.append(m.text) if m.type == 'warning' else None))
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    reqs = []
    pg.on('response', lambda r: (reqs.append((r.status, r.url)), errs.append(f'http {r.status} {r.url}') if r.status >= 400 else None))
    pg.on('requestfailed', lambda r: errs.append(f'requestfailed {r.url}'))
    pg.goto((os.environ.get('BASE_URL') or f'http://127.0.0.1:{PORT}/') + '?seed=7&mute'); pg.wait_for_function('window.__ELEMENT_GAME__ && __ELEMENT_GAME__.game.ui'); pg.wait_for_timeout(600)
    d = Driver(pg, touch); R = {'viewport': [vw, vh], 'touch': touch, 'checks': {}}
    s0 = d.snap(); R['logical'] = [s0['logicalW'], s0['logicalH']]; R['scale'] = s0['scale']; R['palette'] = s0['palette']; R['spriteSource'] = s0['spriteSource']
    R['canvas'] = pg.evaluate('(()=>{const c=document.getElementById("game");const r=c.getBoundingClientRect();const x=c.getContext("2d");return {w:c.width,h:c.height,css:[r.left,r.top,r.width,r.height],smoothing:x.imageSmoothingEnabled,rendering:getComputedStyle(c).imageRendering}})()')
    # start via real tap/click on the title button
    hit = [h for h in s0['uiHits'] if h['action'] == 'start'][0]; c = d.l2c((hit['x0'] + hit['x1']) / 2, (hit['y0'] + hit['y1']) / 2); d.tap(c['x'], c['y']); d.wait(300)
    assert d.snap()['state'] == 'play', 'start failed'
    C = R['checks']
    at = s0['atlas']; pngs = [u for st, u in reqs if u.endswith('.png')]; jsons = [u for st, u in reqs if u.endswith('.json')]
    C['assets_preloaded_no_404'] = {'pass': at['failed'] == 0 and at['requests'] >= 30 and all(st == 200 or st == 304 for st, u in reqs) and at['qc']['offPalette'] == 0 and at['qc']['semiAlpha'] == 0, 'atlasRequests': at['requests'], 'frames': at['frames'], 'anims': at['anims'], 'paletteQC': at['qc'], 'httpResponses': len(reqs), 'pngs': len(pngs), 'jsons': len(jsons), 'non200': [(st, u) for st, u in reqs if st not in (200, 304)]}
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
    if touch:  # ---- v0.2.1 true multi-touch: joystick finger + draw finger + element buttons, all simultaneously ----
        def mt():
            """Run the multi-touch scenarios with native multi-finger touch (CDP Input.dispatchTouchEvent). Returns dict of checks."""
            out = {}; ev = d.ev; W = d.snap()['logicalW']; G = '__ELEMENT_GAME__'
            def fresh(el=0):
                d.up_all(); d.wait(120); d.setup(640, 340); ev(f'{G}.game.player.maxMp=60'); ev(f'{G}.setMp(60)'); ev(f'{G}.game.player.setElement({el})'); d.wait(80)
            def joy_pt(dx=0, dy=0):
                jz = d.snap()['layout']['joyZone']; c = d.l2c(jz['x0'] + 70, jz['y1'] - 70); return (c['x'] + dx, c['y'] + dy, 1)
            def pt(lx, ly, i): c = d.l2c(lx, ly); return (c['x'], c['y'], i)
            def btn(el, i):
                b = [b for b in d.snap()['layout']['buttons'] if b['el'] == el][0]; return pt((b['x0'] + b['x1']) / 2, (b['y0'] + b['y1']) / 2, i)
            def roles(): return sorted(r['role'] for r in d.snap()['roles'])
            def nodes(): st = d.snap()['stroke']; return (st or {}).get('nodes', 0)
            def joy_run(n=8, dx=5):
                for i in range(1, n + 1): d.touch_ev('touchMove', [joy_pt(i * dx)]); d.wait(16)
            # 1) joystick first, then draw with finger 2 (finger 1 never lifts)
            fresh(1); jp = joy_pt(40); d.touch_ev('touchStart', [joy_pt()]); d.wait(40); joy_run(); d.wait(250); s0 = d.snap(); x0 = s0['player']['x']
            a = (W * 0.42, 150); d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(40)
            for i in range(1, 30): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1] + 8 * math.sin(i / 3), 2)]); d.wait(20)
            s1 = d.snap(); r1 = roles(); n1 = nodes()
            d.up_all(); d.wait(80)
            out['mt1_joystick_then_draw'] = {'pass': s1['player']['x'] > x0 + 10 and n1 >= 3 and r1 == ['DRAW', 'JOYSTICK'] and s1['player']['mp'] < 60 - 1 and s1['cells']['water'] > 0, 'playerDxDuringDraw': round(s1['player']['x'] - x0, 1), 'nodes': n1, 'roles': r1, 'mp': s1['player']['mp'], 'waterCells': s1['cells']['water']}
            # 2) draw first, then joystick with finger 2
            fresh(0); a = (W * 0.45, 150); d.touch_ev('touchStart', [pt(*a, 2)]); d.wait(30)
            for i in range(1, 8): d.touch_ev('touchMove', [pt(a[0] + i * 3, a[1], 2)]); d.wait(20)
            xs = d.snap()['player']['x']; n_before = nodes(); last = (a[0] + 21, a[1]); d.touch_ev('touchStart', [pt(*last, 2), joy_pt()]); d.wait(40)
            for i in range(1, 30):
                d.touch_ev('touchMove', [pt(last[0] + i * 3, last[1] + 6 * math.sin(i / 4), 2), joy_pt(min(i, 8) * 5)]); d.wait(20)
            s2 = d.snap(); r2 = roles(); n2 = nodes()
            d.up_all(); d.wait(80)
            out['mt2_draw_then_joystick'] = {'pass': r2 == ['DRAW', 'JOYSTICK'] and n_before >= 1 and n2 > n_before + 2 and s2['player']['x'] > xs + 10 and s2['cells']['fire'] > 0, 'nodesBefore': n_before, 'nodesAfter': n2, 'playerDx': round(s2['player']['x'] - xs, 1), 'roles': r2, 'fireCells': s2['cells']['fire']}
            # 3) joystick held; finger 2 taps water then earth button (switch must not interrupt the joystick), then draws at once
            fresh(0); d.touch_ev('touchStart', [joy_pt()]); d.wait(40); joy_run(); d.wait(150); res = []
            for el in (1, 2):
                xb = d.snap()['player']['x']; jp = joy_pt(40); b = btn(el, 2)
                d.touch_ev('touchStart', [jp, b]); d.wait(60); d.touch_ev('touchEnd', [b]); d.wait(200)
                s = d.snap(); moved = s['player']['x'] > xb + 3; kept = 'JOYSTICK' in roles() and len(roles()) == 1
                a = (W * 0.45, 140 + el * 30); d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(30)
                for i in range(1, 22): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1], 2)]); d.wait(20)
                st = d.snap(); drew = (st['stroke'] or {}).get('nodes', 0) >= 3; live_el = d.ev('__ELEMENT_GAME__.game.strokes.stroke?.element')
                d.touch_ev('touchEnd', [pt(a[0] + 21 * 3, a[1], 2)]); d.wait(120); d.ev(f'{G}.setMp(60)'); st2 = d.snap()
                res.append({'el': el, 'switched': s['player']['element'] == el, 'joystickKept': kept, 'movedWhileSwitching': moved, 'drewNewElement': bool(drew and live_el == el), 'log': st2['strokeLog'][-1]['element'] if st2['strokeLog'] else None})
            d.up_all(); d.wait(100)
            out['mt3_switch_element_while_moving'] = {'pass': all(r['switched'] and r['joystickKept'] and r['movedWhileSwitching'] and r['drewNewElement'] and r['log'] == r['el'] for r in res), 'steps': res}
            # 4a) lift the draw finger -> joystick keeps moving
            fresh(1); jp = joy_pt(40); d.touch_ev('touchStart', [joy_pt()]); d.wait(40); joy_run(); a = (W * 0.45, 150)
            d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(30)
            for i in range(1, 14): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1], 2)]); d.wait(20)
            d.touch_ev('touchEnd', [pt(a[0] + 13 * 3, a[1], 2)]); d.wait(60); xa = d.snap()['player']['x']; ra = roles(); d.wait(300); sa = d.snap()
            # 4b) lift the joystick finger -> stroke keeps being drawn
            d.up_all(); d.wait(100); fresh(1); jp = joy_pt(40); d.touch_ev('touchStart', [joy_pt()]); d.wait(40); joy_run(); a = (W * 0.45, 150)
            d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(30)
            for i in range(1, 10): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1], 2)]); d.wait(20)
            dpt = (a[0] + 27, a[1]); d.touch_ev('touchEnd', [jp]); d.wait(60); nb = nodes(); rb = roles()
            for i in range(1, 18): d.touch_ev('touchMove', [pt(dpt[0] + i * 3, dpt[1] + 5 * math.sin(i / 3), 2)]); d.wait(20)
            sb = d.snap(); nbb = nodes(); rb2 = [r['role'] for r in sb['roles']]; d.up_all(); d.wait(80)
            # 4c) a single-finger touchcancel (synthetic TouchEvent) must not wipe the other finger
            fresh(0); jp = joy_pt(40); d.touch_ev('touchStart', [joy_pt()]); d.wait(40); joy_run(); a = (W * 0.45, 150)
            d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(30)
            for i in range(1, 8): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1], 2)]); d.wait(20)
            drawid = [r['id'] for r in d.snap()['roles'] if r['role'] == 'DRAW'][0]
            d.ev("""((id)=>{const cv=document.getElementById("game");const mk=(n)=>new Touch({identifier:n,target:cv,clientX:10,clientY:10});
              const keep=[...__ELEMENT_GAME__.game.input.roles.keys()].filter(k=>k!==id).map(k=>mk(+String(k).slice(1)));
              cv.dispatchEvent(new TouchEvent("touchcancel",{bubbles:true,cancelable:true,changedTouches:[mk(+id.slice(1))],touches:keep,targetTouches:keep}));})(%s)""" % json.dumps(drawid)); d.wait(60)
            rc = roles(); xc = d.snap()['player']['x']; jx = [d.touch_ev('touchMove', [joy_pt(40 + i)]) or d.wait(16) for i in range(5)]; d.wait(250); xc2 = d.snap()['player']['x']
            d.up_all(); d.wait(100); stuck = roles()
            out['mt4_lift_one_finger'] = {'pass': ra == ['JOYSTICK'] and sa['player']['x'] > xa + 5 and rb == ['DRAW'] and nbb > nb + 2 and rb2 == ['DRAW'] and rc == ['JOYSTICK'] and xc2 > xc + 3 and stuck == [],
                'liftDraw': {'roles': ra, 'dxAfter': round(sa['player']['x'] - xa, 1)}, 'liftJoystick': {'roles': rb, 'nodesBefore': nb, 'nodesAfter': nbb}, 'cancelOneFinger': {'rolesAfter': rc, 'dx': round(xc2 - xc, 1), 'drawId': drawid}, 'rolesAfterAllUp': stuck}
            # 5) joystick finger held + 2nd finger starts in the LEFT zone -> draws (does not get ignored)
            fresh(0); jp = joy_pt(); d.touch_ev('touchStart', [jp]); d.wait(40); jz = d.snap()['layout']['joyZone']; a = (jz['x0'] + 60, jz['y0'] + 30)
            d.touch_ev('touchStart', [jp, pt(*a, 2)]); d.wait(30)
            for i in range(1, 14): d.touch_ev('touchMove', [jp, pt(a[0] + i * 3, a[1] + i, 2)]); d.wait(20)
            r5 = roles(); d.up_all(); d.wait(80)
            out['mt5_second_finger_in_joy_zone_draws'] = {'pass': r5 == ['DRAW', 'JOYSTICK'], 'roles': r5}
            return out
        C.update(mt())
        if os.environ.get('MT_ONLY'): R['consoleErrors'] = errs; R['pass'] = all(v['pass'] for v in C.values()) and not errs; ctx.close(); browser.close(); return R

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
    v02_checks(d, pg, touch, shots, C)
    # free play screenshot: real waves running, then results via death
    d.ev('(()=>{const G=__ELEMENT_GAME__;G.setGod(true);G.clearEnemies();G.clearMagic();G.resetPillars();G.setPlayer(640,340);G.setMp(G.game.player.maxMp);G.setSpawning(true);const sp=G.game.spawner;sp.runTime=3*30-0.5;})()')
    d.wait(5000)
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
        if not os.environ.get('MT_ONLY'): REPORT['runs']['desktop_16x9'] = run(pw, 'desktop', 1280, 720, False, {'play': 'v02_01_desktop_16x9.png', 'chaos': None, 'level': 'v02_04_levelup_cards.png', 'boss': 'v02_03_reactions_boss.png'})
        REPORT['runs']['mobile_20x9'] = run(pw, 'mobile', 915, 412, True, {'play': 'v02_02_mobile_20x9.png', 'chaos': None})
    REPORT['protectedPreviewsUntouched'] = all(os.path.getmtime(os.path.join(PREV, p)) == t for p, t in before.items())
finally:
    srv.shutdown(); srv.server_close()
json.dump(REPORT, open(os.path.join(OUT, 'verify_report.json'), 'w'), ensure_ascii=False, indent=1)
for k, r in REPORT['runs'].items():
    print(k, 'PASS' if r['pass'] else 'FAIL', 'logical', r['logical'], 'errors', len(r['consoleErrors']))
    for n, c in r['checks'].items(): print('  ', 'ok ' if c['pass'] else 'BAD', n, json.dumps({x: y for x, y in c.items() if x != 'pass'}, ensure_ascii=False)[:400])
    if r['consoleErrors']: print('   errors:', r['consoleErrors'][:5])
print('protected previews untouched:', REPORT.get('protectedPreviewsUntouched'), len(PROTECTED), 'files')
sys.exit(0 if all(r['pass'] for r in REPORT['runs'].values()) and REPORT.get('protectedPreviewsUntouched') else 1)
