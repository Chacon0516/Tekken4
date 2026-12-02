"""Experimentos del informe. Ejecuta: python3 experimentos.py  (genera resultados/*.csv y *.png)"""
import csv, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from duelo_rl import *
C = {1: "#257de0", 2: "#f47230", 3: "#00b894"}; INK, GR = "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": GR, "xtick.color": GR, "ytick.color": GR,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": .8, "figure.dpi": 150})
SEMS, RONDAS, W = list(range(1, 11)), 1500, 50

def curva(nivel, sem, alpha=0.10, n=RONDAS):
    s = Sesion(sem, nivel, alpha=alpha).entrenar(n)
    win = np.array([x["res"] == "rayo" for x in s.hist], float); rec = np.array([x["R"] for x in s.hist])
    return s, win, rec

def mm(x, w=W): return np.array([x[max(0, i - w + 1):i + 1].mean() for i in range(len(x))])

# 1) curvas de aprendizaje por nivel (10 semillas)
res = {}; agentes = {}
for nv in (1, 2, 3):
    ws, rs = [], []
    for sm in SEMS:
        s, w, r = curva(nv, sm); ws.append(mm(w) * 100); rs.append(mm(r)); agentes[(nv, sm)] = s.rayo
    res[nv] = (np.array(ws), np.array(rs))
x = np.arange(1, RONDAS + 1)
for clave, fn, yl, tt in ((0, "fig1_curva_victorias.png", "Victorias de Rayo (%)", None), (1, "fig2_recompensa.png", "Recompensa por ronda", None)):
    fig, ax = plt.subplots(figsize=(7, 4))
    for nv in (1, 2, 3):
        m = res[nv][clave].mean(0); sd = res[nv][clave].std(0); ax.plot(x, m, color=C[nv], lw=2, label=f"Roca {NIVELES[nv]['nom']}"); ax.fill_between(x, m - sd, m + sd, color=C[nv], alpha=.15, lw=0)
    ax.set_xlabel("Rondas de entrenamiento"); ax.set_ylabel(yl); ax.legend(frameon=False, loc="lower right")
    if clave == 0: ax.set_ylim(0, 102)
    fig.tight_layout(); fig.savefig("resultados/" + fn); plt.close(fig)
with open("resultados/curvas.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["ronda"] + [f"{k}_{n}" for n in (1, 2, 3) for k in ("victorias_pct", "recompensa")])
    for i in range(RONDAS): w.writerow([i + 1] + [round(res[n][k].mean(0)[i], 3) for n in (1, 2, 3) for k in (0, 1)])

# 2) evaluación final: cerebro entrenado vs sin entrenar (sin explorar), 200 rondas c/u, 10 semillas
filas = []; tabla = {}
for nv in (1, 2, 3):
    base = [evaluar(AgenteQ(), nv, n=100, semilla=900 + s) for s in SEMS]
    ent = [evaluar(agentes[(nv, s)], nv, n=100, semilla=900 + s) for s in SEMS]
    for nom, L in (("Sin entrenar", base), ("Entrenado (1 500 rondas)", ent)):
        pc = np.array([r["pct"] for r in L]); dn = np.array([r["dano"] for r in L]); rc = np.array([r["recibido"] for r in L])
        tabla[(nv, nom)] = (pc.mean(), pc.std(ddof=1), dn.mean(), rc.mean()); filas.append([NIVELES[nv]["nom"], nom, round(pc.mean(), 1), round(pc.std(ddof=1), 1), round(dn.mean(), 1), round(rc.mean(), 1)])
with open("resultados/evaluacion_final.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["nivel_roca", "agente", "victorias_pct_media", "dt", "dano_causado", "dano_recibido"]); w.writerows(filas)
fig, ax = plt.subplots(figsize=(7, 4)); bw = .36
for j, nom in enumerate(("Sin entrenar", "Entrenado (1 500 rondas)")):
    v = [tabla[(nv, nom)][0] for nv in (1, 2, 3)]; e = [tabla[(nv, nom)][1] for nv in (1, 2, 3)]
    ax.bar(np.arange(3) + (j - .5) * bw, v, bw - .03, yerr=e, capsize=3, color="#b9c0cc" if j == 0 else "#257de0", ecolor="#666666", label=nom)
ax.set_xticks(range(3)); ax.set_xticklabels([NIVELES[n]["nom"] for n in (1, 2, 3)]); ax.set_xlabel("Nivel de Roca"); ax.set_ylabel("Victorias de Rayo (%)"); ax.set_ylim(0, 118); ax.legend(frameon=False, loc="upper center", ncol=2); ax.grid(axis="x", visible=False)
fig.tight_layout(); fig.savefig("resultados/fig3_evaluacion.png"); plt.close(fig)

# 3) sensibilidad a alpha (nivel Normal, 6 semillas, 800 rondas)
alfas = [0.02, 0.05, 0.10, 0.20, 0.40]; sens = []
for a in alfas:
    f = [mm(curva(2, s, alpha=a, n=200)[1])[-1] * 100 for s in SEMS[:6]]; sens.append((np.mean(f), np.std(f, ddof=1)))
with open("resultados/sensibilidad_alpha.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["alpha", "victorias_pct_ult50", "dt"]); [w.writerow([a, round(m, 1), round(d, 1)]) for a, (m, d) in zip(alfas, sens)]
fig, ax = plt.subplots(figsize=(7, 4)); ax.errorbar(range(5), [m for m, _ in sens], yerr=[d for _, d in sens], color="#257de0", lw=2, marker="o", ms=8, capsize=3, mec="#fff", mew=2)
ax.set_xticks(range(5)); ax.set_xticklabels([str(a) for a in alfas]); ax.set_xlabel("Tasa de aprendizaje (α)"); ax.set_ylabel("Victorias en las rondas 151–200 (%)"); ax.set_ylim(0, 105)
fig.tight_layout(); fig.savefig("resultados/fig4_alpha.png"); plt.close(fig)

# 4) política aprendida: acción preferida según distancia y estado del rival (semilla 1, nivel Normal)
ag = agentes[(2, 1)]; Q = ag.Q.reshape(NEST, NACT); V = ag.visitas.reshape(NEST, NACT).sum(1)
dist_n = ["pegado", "muy cerca", "patada", "algo lejos", "lejos", "muy lejos"]; riv_n = ["quieto", "puñetazo", "patada", "bloquea", "recupera", "golpeado", "aire", "carga rayo"]
Mx = np.full((8, 6), -1); Vm = np.zeros((8, 6))
for db in range(6):
    for os_ in range(8):
        tot = np.zeros(NACT); n = 0
        for pr in range(3):
            for li in range(2):
                for ve in range(3):
                    for pa in range(2):
                        st = (((((db * 8 + os_) * 3 + pr) * 2 + li) * 3 + ve) * 2 + pa)
                        if V[st] > 0: tot += Q[st] * V[st]; n += V[st]
        if n > 30: Mx[os_, db] = int(np.argmax(tot / n)); Vm[os_, db] = n
cols = ["#d9d9d9", "#257de0", "#6aabf1", "#00b894", "#f47230", "#ec4647", "#6a4ce2", "#f2a600"]
from matplotlib.colors import ListedColormap
fig, ax = plt.subplots(figsize=(7.4, 4.4)); cm = ListedColormap(["#f4f4f4"] + cols); ax.imshow(Mx + 1, cmap=cm, vmin=0, vmax=8, aspect="auto"); ax.grid(False)
for i in range(8):
    for j in range(6):
        if Mx[i, j] >= 0: ax.text(j, i, NOM_ACT[int(Mx[i, j])].replace(" especial", ""), ha="center", va="center", fontsize=8, color="#fff" if Mx[i, j] in (1, 3, 4, 5, 6) else INK)
ax.set_xticks(range(6)); ax.set_xticklabels(dist_n, fontsize=8); ax.set_yticks(range(8)); ax.set_yticklabels(riv_n, fontsize=8); ax.set_xlabel("Distancia al rival"); ax.set_ylabel("Qué hace el rival")
for sp in ax.spines.values(): sp.set_visible(False)
fig.tight_layout(); fig.savefig("resultados/fig5_politica.png"); plt.close(fig)
guardar(agentes[(2, 1)], "resultados/cerebro_rayo_entrenado.json", RONDAS)
# resumen numérico para el informe
def primeras(nv, k=50): return res[nv][0][:, k - 1].mean()
out = {nv: dict(ini=primeras(nv), fin=res[nv][0][:, -1].mean(), fin_sd=res[nv][0][:, -1].std(ddof=1), r500=res[nv][0][:, 499].mean(), rini=res[nv][1][:, 49].mean(), rfin=res[nv][1][:, -1].mean()) for nv in (1, 2, 3)}
import json; json.dump({"curva": out, "tabla": {f"{k[0]}|{k[1]}": v for k, v in tabla.items()}, "sens": sens, "estados_visitados": int((V > 0).sum())}, open("resultados/resumen.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float)); print(tabla); print(sens, int((V > 0).sum()))
