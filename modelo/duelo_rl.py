"""
Duelo de Puños IA · Pro  —  modelo de Aprendizaje por Refuerzo (Python)
Port fiel del motor y del agente Q-learning del videojuego (core.js).
Usa el mismo generador pseudoaleatorio (mulberry32), por lo que con la misma semilla
produce exactamente las mismas peleas que el juego en el navegador.
"""
import json, math
import numpy as np

XMIN, XMAX, ROUND_FRAMES, DECIDE_CADA, SEPARACION = 50, 750, 2700, 5, 46
COSTO_ESPECIAL, DUR_SALTO, ALTURA_SALTO = 50, 34, 84
IDLE, FWD, BACK, BLOCK, PUNCH, KICK, JUMP, SPECIAL = range(8)
NACT = 8
NOM_ACT = ["esperar", "avanzar", "retroceder", "bloquear", "puñetazo", "patada", "saltar", "rayo especial"]
NEST = 6 * 8 * 3 * 2 * 3 * 2          # 1728 situaciones
MOV = {4: dict(su=5, ac=3, rec=8, dmg=7, rango=82, stun=13, kb=9),
       5: dict(su=10, ac=4, rec=16, dmg=13, rango=110, stun=20, kb=20),
       6: dict(dmg=9, rango=72, stun=14, kb=8),
       7: dict(su=12, ac=0, rec=14, dmg=12, stun=16, kb=12)}
NIVELES = {1: dict(nom="Fácil", bloq=.25, castigo=.4, esp=.08, salta=0),
           2: dict(nom="Normal", bloq=.55, castigo=.7, esp=.25, salta=.05),
           3: dict(nom="Difícil", bloq=.75, castigo=.9, esp=.45, salta=.1)}
M32 = 0xFFFFFFFF


def jsround(x):                       # Math.round de JavaScript (.5 hacia arriba)
    return math.floor(x + 0.5)


def mulberry32(a):
    s = [a & M32]
    def rnd():
        s[0] = (s[0] + 0x6D2B79F5) & M32
        t = s[0]
        t = ((t ^ (t >> 15)) * (1 | t)) & M32
        t = (t ^ ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return rnd


def limitar(x):
    return max(XMIN, min(XMAX, x))


class Luchador:
    def __init__(s, x):
        s.x = x; s.h = 0; s.hp = 100; s.en = 30; s.st = "libre"; s.t = 0; s.mov = 0
        s.golpeo = False; s.act = 0; s.dir = 1; s.bloq = False; s.stun = 0


class Combate:
    def __init__(s, x0, x1):
        s.f = [Luchador(x0), Luchador(x1)]; s.proy = []; s.t = 0; s.fin = None
        s.f[0].dir = 1 if x0 < x1 else -1; s.f[1].dir = -s.f[0].dir

    def proyDe(s, i):
        return any(p["dueno"] == i and p["vivo"] for p in s.proy)

    def empujar(s, q, p, kb):
        sg = 1 if q.x >= p.x else -1
        nx = limitar(q.x + sg * kb); resto = kb - abs(nx - q.x); q.x = nx
        if resto > 0: p.x = limitar(p.x - sg * resto)

    def herir(s, i, q, m, ct, ev, proy):
        p = s.f[i]; bloqueado = q.bloq and q.st == "libre"
        if bloqueado:
            d = max(1, jsround(m["dmg"] * 0.12)); q.hp -= d; s.empujar(q, p, m["kb"] * 0.5)
            ev.append(dict(tipo="bloqueo", por=i, contra=1 - i, dmg=d, mov=p.mov, proy=proy))
        else:
            d = jsround(m["dmg"] * (1.3 if ct else 1)); q.hp -= d; q.st = "herido"; q.t = 0; q.h = 0
            q.stun = jsround(m["stun"] * (1.2 if ct else 1)); s.empujar(q, p, m["kb"])
            ev.append(dict(tipo="golpe", por=i, contra=1 - i, dmg=d, mov=(7 if proy else p.mov), ct=ct, proy=proy))
            p.en = min(100, p.en + 8); q.en = min(100, q.en + 5)

    def paso(s, acts):
        f = s.f; ev = []
        if s.fin: return ev
        for i in range(2):
            p = f[i]; p.bloq = False
            if p.st != "libre": continue
            a = acts[i]; p.act = a
            if a == FWD: p.x = limitar(p.x + p.dir * 3)
            elif a == BACK: p.x = limitar(p.x - p.dir * 2.4)
            elif a == BLOCK: p.bloq = True
            elif a in (PUNCH, KICK): p.st = "ataque"; p.mov = a; p.t = 0; p.golpeo = False; ev.append(dict(tipo="ataque", por=i, mov=a))
            elif a == JUMP: p.st = "aire"; p.mov = 6; p.t = 0; p.golpeo = False; ev.append(dict(tipo="salto", por=i))
            elif a == SPECIAL and p.en >= COSTO_ESPECIAL and not s.proyDe(i):
                p.en -= COSTO_ESPECIAL; p.st = "ataque"; p.mov = 7; p.t = 0; p.golpeo = True; ev.append(dict(tipo="especial", por=i))
        golpes = []
        for i in range(2):
            p = f[i]; q = f[1 - i]; p.en = min(100, p.en + 0.04)
            if p.st == "ataque":
                m = MOV[p.mov]; p.t += 1
                if p.mov == 7:
                    if p.t == m["su"]: s.proy.append(dict(x=p.x + p.dir * 45, dir=p.dir, dueno=i, vivo=True))
                    if p.t >= m["su"] + m["rec"]: p.st = "libre"; p.t = 0
                else:
                    if m["su"] < p.t <= m["su"] + m["ac"] and not p.golpeo and q.st != "ko" and q.h <= 28 and abs(q.x - p.x) <= m["rango"]:
                        p.golpeo = True; golpes.append(i)
                    if p.t >= m["su"] + m["ac"] + m["rec"]:
                        if not p.golpeo: ev.append(dict(tipo="fallo", por=i, mov=p.mov))
                        p.st = "libre"; p.t = 0
            elif p.st == "aire":
                p.t += 1; p.x = limitar(p.x + p.dir * 2.4); u = p.t / DUR_SALTO; p.h = ALTURA_SALTO * 4 * u * (1 - u)
                if 14 <= p.t <= 30 and not p.golpeo and q.st != "ko" and abs(q.x - p.x) <= MOV[6]["rango"]:
                    p.golpeo = True; golpes.append(i)
                if p.t >= DUR_SALTO: p.h = 0; p.st = "aterriza"; p.t = 0
            elif p.st == "aterriza":
                p.t += 1
                if p.t >= 5: p.st = "libre"; p.t = 0
            elif p.st == "herido":
                p.t += 1
                if p.t >= p.stun: p.st = "libre"; p.t = 0
            elif p.st == "ko": p.t += 1
        antes = [p.st == "ataque" and p.mov != 7 for p in f]
        for i in golpes: s.herir(i, f[1 - i], MOV[f[i].mov], antes[1 - i], ev, False)
        for pr in s.proy:
            if not pr["vivo"]: continue
            pr["x"] += pr["dir"] * 7; q = f[1 - pr["dueno"]]
            if abs(pr["x"] - q.x) < 30 and q.h <= 45 and q.st != "ko":
                pr["vivo"] = False; s.herir(pr["dueno"], q, MOV[7], q.st == "ataque" and q.mov != 7, ev, True)
            elif pr["x"] < 0 or pr["x"] > 800:
                pr["vivo"] = False; ev.append(dict(tipo="proyfallo", por=pr["dueno"]))
        v = [p for p in s.proy if p["vivo"]]
        if len(v) == 2 and abs(v[0]["x"] - v[1]["x"]) < 24:
            v[0]["vivo"] = v[1]["vivo"] = False; ev.append(dict(tipo="choque"))
        s.proy = [p for p in s.proy if p["vivo"]]
        d = abs(f[0].x - f[1].x)
        if d < SEPARACION and f[0].h <= 30 and f[1].h <= 30:
            sg = 1 if f[0].x <= f[1].x else -1; ov = (SEPARACION - d) / 2
            f[0].x = limitar(f[0].x - sg * ov); f[1].x = limitar(f[1].x + sg * ov)
            d2 = abs(f[0].x - f[1].x)
            if d2 < SEPARACION:
                izq = 0 if f[0].x < f[1].x else 1
                if f[izq].x <= XMIN + 0.01: f[izq].x = XMIN; f[1 - izq].x = XMIN + SEPARACION
                else: f[1 - izq].x = XMAX; f[izq].x = XMAX - SEPARACION
        for i in range(2): f[i].dir = 1 if f[1 - i].x >= f[i].x else -1
        s.t += 1
        for p in f:
            if p.hp <= 0: p.hp = 0; p.st = "ko"; p.h = 0
        if f[0].hp <= 0 or f[1].hp <= 0 or s.t >= ROUND_FRAMES:
            g = 0 if f[0].hp > f[1].hp else 1 if f[1].hp > f[0].hp else -1
            s.fin = dict(ganador=g, ko=f[0].hp <= 0 or f[1].hp <= 0, t=s.t, perfecto=g >= 0 and f[g].hp == 100)
        return ev


# ------------------------------------------------------------------ APRENDIZAJE POR REFUERZO
def observar(c, i):
    """Estado: 1728 situaciones = distancia(6) x rival(8) x rayo rival(3) x energia(2) x ventaja(3) x pared(2)."""
    p, q = c.f[i], c.f[1 - i]; d = abs(p.x - q.x)
    db = 0 if d <= 60 else 1 if d <= 85 else 2 if d <= 112 else 3 if d <= 150 else 4 if d <= 230 else 5
    if q.st == "herido": os_ = 5
    elif q.st == "aire": os_ = 6
    elif q.st == "ataque":
        m = MOV[q.mov]
        if q.mov == 7: os_ = 7 if q.t < m["su"] else 4
        else: os_ = 4 if q.t >= m["su"] + m["ac"] else (1 if q.mov == PUNCH else 2)
    elif q.st == "aterriza": os_ = 4
    elif q.bloq: os_ = 3
    else: os_ = 0
    proy = 0
    for r in c.proy:
        if r["dueno"] != i and ((r["dir"] > 0 and r["x"] < p.x) or (r["dir"] < 0 and r["x"] > p.x)):
            dd = abs(r["x"] - p.x); proy = max(proy, 2 if dd <= 150 else 1 if dd <= 420 else 0)
    listo = 1 if (p.en >= COSTO_ESPECIAL and not c.proyDe(i)) else 0
    dh = p.hp - q.hp; ven = 0 if dh < -12 else 2 if dh > 12 else 1
    pared = 1 if (p.x < XMIN + 60 or p.x > XMAX - 60) else 0
    return (((((db * 8 + os_) * 3 + proy) * 2 + listo) * 3 + ven) * 2 + pared)


class AgenteQ:
    def __init__(s, alpha=0.10, gamma=0.95):
        s.Q = np.zeros(NEST * NACT, dtype=np.float32); s.visitas = np.zeros(NEST * NACT, dtype=np.uint32)
        s.alpha, s.gamma, s.prev, s.R = alpha, gamma, None, 0.0

    def maxQ(s, st): return float(s.Q[st * NACT: st * NACT + NACT].max())

    def mejor(s, st, rnd):
        m, c = -1e9, []
        for a in range(NACT):
            v = float(s.Q[st * NACT + a])
            if v > m + 1e-9: m = v; c = [a]
            elif abs(v - m) <= 1e-9: c.append(a)
        return c[int(math.floor(rnd() * len(c)))] if rnd else c[0], m

    def aprender(s, sn):
        """Regla de Q-learning:  Q <- Q + alpha * (R + gamma * max Q(s') - Q)"""
        if not s.prev: return
        k = s.prev[0] * NACT + s.prev[1]; q = float(s.Q[k])
        s.Q[k] = np.float32(q + s.alpha * (s.R + s.gamma * s.maxQ(sn) - q)); s.visitas[k] += 1; s.R = 0.0

    def aprender_final(s, R):
        if not s.prev: return
        k = s.prev[0] * NACT + s.prev[1]; q = float(s.Q[k])
        s.Q[k] = np.float32(q + s.alpha * (s.R + R - q)); s.visitas[k] += 1; s.R = 0.0; s.prev = None

    def exportar(s): return dict(v=2, Q=[float(x) for x in s.Q], visitas=[int(x) for x in s.visitas])

    def importar(s, o):
        if o.get("v") != 2 or len(o["Q"]) != len(s.Q): raise ValueError("cerebro no compatible")
        s.Q[:] = np.array(o["Q"], dtype=np.float32); s.visitas[:] = np.array(o["visitas"], dtype=np.uint32); s.prev = None; s.R = 0.0


class CtrlQ:
    def __init__(s, ag, rnd, aprende, eps): s.ag, s.rnd, s.aprende, s.eps, s.ult, s.Racum = ag, rnd, aprende, eps, None, 0.0
    def actuar(s, c, i):
        st = observar(c, i); ag = s.ag
        if s.aprende: ag.aprender(st)
        explora = False
        if s.rnd() < s.eps: a = int(math.floor(s.rnd() * NACT)); explora = True
        else: a = ag.mejor(st, s.rnd)[0]
        if s.aprende: ag.prev = (st, a)
        s.ult = (st, a, explora); return a
    def recompensa(s, r):
        s.Racum += r
        if s.aprende: s.ag.R += r
    def terminar(s, r):
        s.Racum += r
        if s.aprende: s.ag.aprender_final(r)


class Bot:
    """Roca: reglas fijas, no aprende."""
    def __init__(s, rnd, nivel=2): s.rnd = rnd; s.N = NIVELES[nivel]
    def actuar(s, c, i):
        p, q = c.f[i], c.f[1 - i]; d = abs(p.x - q.x); r = s.rnd(); N = s.N
        rayo = next((x for x in c.proy if x["dueno"] != i and ((x["dir"] > 0 and x["x"] < p.x) or (x["dir"] < 0 and x["x"] > p.x)) and abs(x["x"] - p.x) < 170), None)
        if rayo and r < N["bloq"]: return JUMP if s.rnd() < N["salta"] * 3 else BLOCK
        if p.en >= COSTO_ESPECIAL and not c.proyDe(i) and d > 160 and r < N["esp"] * 0.2: return SPECIAL
        if q.st == "aire" and d < 105 and r < N["bloq"] * N["bloq"]: return BLOCK
        atacando = q.st == "ataque" and q.mov != 7 and q.t < MOV[q.mov]["su"] + MOV[q.mov]["ac"]
        if atacando and d < 118 and r < N["bloq"]: return BLOCK
        if (q.st == "aterriza" or (q.st == "ataque" and q.mov != 7 and q.t >= MOV[q.mov]["su"] + MOV[q.mov]["ac"])) and d < 112 and r < N["castigo"]:
            return PUNCH if d < 86 else KICK
        if d > 114: return JUMP if (d < 170 and r < N["salta"]) else FWD
        if d > 86: return KICK if r < 0.4 else FWD if r < 0.85 else IDLE
        return PUNCH if r < 0.55 else KICK if r < 0.8 else BLOCK if r < 0.9 else BACK


class Pelea:
    def __init__(s, c0, c1, x0, x1): s.c = Combate(x0, x1); s.ctrl = [c0, c1]; s.acts = [0, 0]; s.fin = None
    def frame(s):
        c = s.c
        if s.fin: return []
        for i in range(2):
            if c.f[i].st != "libre": s.acts[i] = IDLE
            elif c.t % DECIDE_CADA == 0: s.acts[i] = s.ctrl[i].actuar(c, i)
        ev = c.paso(s.acts)
        r = [-0.002, -0.002]                      # recompensas
        for e in ev:
            if e["tipo"] == "golpe": r[e["por"]] += e["dmg"] * 0.1 + (0.05 if e["ct"] else 0); r[e["contra"]] -= e["dmg"] * 0.1
            elif e["tipo"] == "bloqueo": r[e["contra"]] += 0.04; r[e["por"]] -= 0.02
            elif e["tipo"] == "fallo": r[e["por"]] -= 0.15
            elif e["tipo"] == "proyfallo": r[e["por"]] -= 0.10
        for i in range(2):
            if hasattr(s.ctrl[i], "recompensa"): s.ctrl[i].recompensa(r[i])
        if c.fin:
            s.fin = c.fin
            for i in range(2):
                if hasattr(s.ctrl[i], "terminar"): s.ctrl[i].terminar(0 if c.fin["ganador"] == -1 else 5 if c.fin["ganador"] == i else -5)
        return ev


class Sesion:
    """Entrenamiento: Rayo (aprende) contra Roca (no aprende), ronda tras ronda."""
    def __init__(s, semilla=11, nivel=2, agente=None, alpha=0.10, eps0=0.6, tau=300):
        s.nivel = nivel; s.rnd = mulberry32(semilla); s.rndBot = mulberry32(semilla + 5)
        s.rayo = agente or AgenteQ(alpha); s.rondas = 0; s.hist = []; s.eps0, s.tau = eps0, tau; s.nueva()
    def eps(s): return max(0.05, s.eps0 * math.exp(-s.rondas / s.tau))
    def nueva(s):
        izq = s.rondas % 2 == 0; s.cq = CtrlQ(s.rayo, s.rnd, True, s.eps()); s.bot = Bot(s.rndBot, s.nivel)
        s.p = Pelea(s.cq, s.bot, 260 if izq else 540, 540 if izq else 260)
        s.st = dict(dano=0, rec=0, bloq=0, esp=0, salt=0, fall=0); s.cerrada = False
    def jugar_ronda(s):
        while not s.p.fin:
            for e in s.p.frame():
                if e["tipo"] == "golpe":
                    if e["por"] == 0: s.st["dano"] += e["dmg"]
                    else: s.st["rec"] += e["dmg"]
                elif e["tipo"] == "bloqueo" and e["contra"] == 0: s.st["bloq"] += 1
                elif e["tipo"] == "especial" and e["por"] == 0: s.st["esp"] += 1
                elif e["tipo"] == "salto" and e["por"] == 0: s.st["salt"] += 1
                elif e["tipo"] == "fallo" and e["por"] == 0: s.st["fall"] += 1
        g = s.p.fin["ganador"]; res = "rayo" if g == 0 else "roca" if g == 1 else "empate"
        s.rondas += 1; reg = dict(res=res, ko=s.p.fin["ko"], t=s.p.fin["t"], R=s.cq.Racum, **s.st); s.hist.append(reg); s.nueva(); return reg

    def entrenar(s, n):
        for _ in range(n): s.jugar_ronda()
        return s


def evaluar(agente, nivel, n=100, semilla=777, eps=0.0):
    """Evalúa un cerebro SIN aprender (política greedy/ε fijo) contra Roca."""
    rnd, rb = mulberry32(semilla), mulberry32(semilla + 5); res = dict(rayo=0, roca=0, empate=0); dano = rec = 0
    for k in range(n):
        izq = k % 2 == 0; cq = CtrlQ(agente, rnd, False, eps); bot = Bot(rb, nivel)
        p = Pelea(cq, bot, 260 if izq else 540, 540 if izq else 260)
        while not p.fin:
            p.frame()
        g = p.fin["ganador"]; res["rayo" if g == 0 else "roca" if g == 1 else "empate"] += 1
        dano += 100 - p.c.f[1].hp; rec += 100 - p.c.f[0].hp
    return dict(n=n, victorias=res["rayo"], derrotas=res["roca"], empates=res["empate"], pct=100 * res["rayo"] / n, dano=dano / n, recibido=rec / n)


def guardar(ag, ruta, rondas=0):
    o = ag.exportar(); o["rondas"] = rondas
    with open(ruta, "w") as fh: json.dump(o, fh)


def cargar(ruta):
    ag = AgenteQ()
    with open(ruta) as fh: o = json.load(fh)
    ag.importar(o); return ag, o.get("rondas", 0)
