"""Pruebas del modelo: python3 -m pytest -q  (o  python3 test_duelo_rl.py)"""
import os, tempfile, math
from duelo_rl import *

def test_estados_en_rango():
    s = Sesion(3, 2)
    while not s.p.fin:
        s.p.frame(); assert 0 <= observar(s.p.c, 0) < NEST

def test_mulberry_reproducible():
    a, b = mulberry32(5), mulberry32(5); assert [a() for _ in range(5)] == [b() for _ in range(5)]
    assert all(0 <= x < 1 for x in [a() for _ in range(100)])

def test_regla_q_learning():
    ag = AgenteQ(alpha=0.1, gamma=0.95); ag.prev = (10, 4); ag.R = 1.0; ag.Q[20 * 8 + 3] = 2.0
    ag.aprender(20); assert math.isclose(float(ag.Q[10 * 8 + 4]), 0.1 * (1.0 + 0.95 * 2.0), rel_tol=1e-5)

def test_recompensa_final():
    ag = AgenteQ(); ag.prev = (1, 1); ag.R = 0; ag.aprender_final(5); assert math.isclose(float(ag.Q[9]), 0.5, rel_tol=1e-6) and ag.prev is None

def test_ronda_termina_y_hp_valido():
    s = Sesion(1, 2); r = s.jugar_ronda(); assert r["t"] <= ROUND_FRAMES
    assert all(0 <= p.hp <= 100 for p in s.p.c.f)

def test_bot_no_aprende():
    s = Sesion(2, 2); q0 = s.rayo.Q.copy(); s.entrenar(5); assert (s.rayo.Q != q0).any() and not hasattr(s.bot, "Q")

def test_equivalencia_con_el_juego_js():          # valores obtenidos del core.js del juego (node) con semilla 11, nivel 2, 60 rondas
    s = Sesion(11, 2).entrenar(60)
    assert "".join(x["res"][2] for x in s.hist) == "cccccccyccccycccyycccyycycycycyyyyyyyycccccccyyyyyyyyyyccccy"
    assert abs(float(s.rayo.Q.astype("float64").sum()) - 14.3688) < 1e-3

def test_guardar_cargar():
    s = Sesion(4, 1).entrenar(3); f = tempfile.mktemp(suffix=".json"); guardar(s.rayo, f, 3); ag, n = cargar(f); os.remove(f)
    assert n == 3 and (ag.Q == s.rayo.Q).all()

def test_aprende_mejora():
    base = evaluar(AgenteQ(), 2, n=40); s = Sesion(11, 2).entrenar(600); fin = evaluar(s.rayo, 2, n=40)
    assert fin["pct"] > base["pct"] + 20

if __name__ == "__main__":
    n = 0
    for k, v in list(globals().items()):
        if k.startswith("test_"): v(); n += 1; print("OK", k)
    print(n, "pruebas pasadas")
