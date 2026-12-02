/*CORE-START*/
/* ##########################################################################
   DUELO DE PUÑOS IA · PRO
   PARTE 1 · EL JUEGO  (reglas de la pelea, sin inteligencia artificial)
   PARTE 2 · EL APRENDIZAJE POR REFUERZO  ★  (lo que hace que Rayo aprenda)
   PARTE 3 · LAS PELEAS Y EL ENTRENAMIENTO
   ########################################################################## */

/* ===================== PARTE 1 · EL JUEGO ===================== */
const XMIN = 50, XMAX = 750, ROUND_FRAMES = 2700, DECIDE_CADA = 5, SEPARACION = 46, COSTO_ESPECIAL = 50, DUR_SALTO = 34, ALTURA_SALTO = 84;

/*@@ACCIONES*/
// Las 8 cosas que un luchador puede hacer en cada decisión (cada 5 cuadros = 12 decisiones por segundo)
const A = { IDLE: 0, FWD: 1, BACK: 2, BLOCK: 3, PUNCH: 4, KICK: 5, JUMP: 6, SPECIAL: 7 }, NACT = 8;
const NOM_ACT = ["esperar", "avanzar", "retroceder", "bloquear", "puñetazo", "patada", "saltar", "rayo especial"];
const EMO_ACT = ["·", "➡️", "⬅️", "🛡", "👊", "🦵", "⤴️", "⚡"];
/*@@FIN*/

const MOV = {
  4: { nom: "puñetazo", su: 5, ac: 3, rec: 8, dmg: 7, rango: 82, stun: 13, kb: 9 },     // rápido y corto
  5: { nom: "patada", su: 10, ac: 4, rec: 16, dmg: 13, rango: 110, stun: 20, kb: 20 },  // lenta y larga
  6: { nom: "golpe aéreo", dmg: 9, rango: 72, stun: 14, kb: 8 },                        // al caer de un salto
  7: { nom: "rayo", su: 12, ac: 0, rec: 14, dmg: 12, stun: 16, kb: 12 }                  // proyectil
};
function mulberry32(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const limitar = x => Math.max(XMIN, Math.min(XMAX, x));

class Luchador {
  constructor(x) { this.x = x; this.h = 0; this.hp = 100; this.en = 30; this.st = "libre"; this.t = 0; this.mov = 0; this.golpeo = false; this.act = 0; this.dir = 1; this.bloq = false; this.stun = 0; }
}
class Combate {
  constructor(x0, x1) { this.f = [new Luchador(x0), new Luchador(x1)]; this.proy = []; this.t = 0; this.fin = null; this.f[0].dir = x0 < x1 ? 1 : -1; this.f[1].dir = -this.f[0].dir; }
  proyDe(i) { return this.proy.some(p => p.dueno === i && p.vivo); }
  empujar(q, p, kb) {                       // q sale despedido; si choca con la pared, p retrocede el resto
    const s = q.x >= p.x ? 1 : -1, nx = limitar(q.x + s * kb), resto = kb - Math.abs(nx - q.x); q.x = nx; if (resto > 0) p.x = limitar(p.x - s * resto);
  }
  herir(i, q, m, ct, ev, proy) {            // aplica un golpe (cuerpo a cuerpo o rayo) de i sobre q
    const p = this.f[i], bloqueado = q.bloq && q.st === "libre";
    if (bloqueado) { const d = Math.max(1, Math.round(m.dmg * 0.12)); q.hp -= d; this.empujar(q, p, m.kb * 0.5); ev.push({ tipo: "bloqueo", por: i, contra: 1 - i, dmg: d, mov: p.mov, proy }); }
    else { const d = Math.round(m.dmg * (ct ? 1.3 : 1)); q.hp -= d; q.st = "herido"; q.t = 0; q.h = 0; q.stun = Math.round(m.stun * (ct ? 1.2 : 1)); this.empujar(q, p, m.kb); ev.push({ tipo: "golpe", por: i, contra: 1 - i, dmg: d, mov: proy ? 7 : p.mov, ct, proy }); p.en = Math.min(100, p.en + 8); q.en = Math.min(100, q.en + 5); }
  }
  paso(acts) {
    const f = this.f, ev = []; if (this.fin) return ev;
    for (let i = 0; i < 2; i++) {            // 1) acciones de quien está libre
      const p = f[i]; p.bloq = false; if (p.st !== "libre") continue;
      const a = acts[i]; p.act = a;
      if (a === A.FWD) p.x = limitar(p.x + p.dir * 3); else if (a === A.BACK) p.x = limitar(p.x - p.dir * 2.4); else if (a === A.BLOCK) p.bloq = true;
      else if (a === A.PUNCH || a === A.KICK) { p.st = "ataque"; p.mov = a; p.t = 0; p.golpeo = false; ev.push({ tipo: "ataque", por: i, mov: a }); }
      else if (a === A.JUMP) { p.st = "aire"; p.mov = 6; p.t = 0; p.golpeo = false; ev.push({ tipo: "salto", por: i }); }
      else if (a === A.SPECIAL && p.en >= COSTO_ESPECIAL && !this.proyDe(i)) { p.en -= COSTO_ESPECIAL; p.st = "ataque"; p.mov = 7; p.t = 0; p.golpeo = true; ev.push({ tipo: "especial", por: i }); }
    }
    const golpes = [];                       // 2) avanzar estados y ver quién conecta (antes de aplicar, para que los trueques sean simétricos)
    for (let i = 0; i < 2; i++) {
      const p = f[i], q = f[1 - i]; p.en = Math.min(100, p.en + 0.04);
      if (p.st === "ataque") {
        const m = MOV[p.mov]; p.t++;
        if (p.mov === 7) { if (p.t === m.su) this.proy.push({ x: p.x + p.dir * 45, dir: p.dir, dueno: i, vivo: true }); if (p.t >= m.su + m.rec) { p.st = "libre"; p.t = 0; } }
        else {
          if (p.t > m.su && p.t <= m.su + m.ac && !p.golpeo && q.st !== "ko" && q.h <= 28 && Math.abs(q.x - p.x) <= m.rango) { p.golpeo = true; golpes.push(i); }
          if (p.t >= m.su + m.ac + m.rec) { if (!p.golpeo) ev.push({ tipo: "fallo", por: i, mov: p.mov }); p.st = "libre"; p.t = 0; }
        }
      } else if (p.st === "aire") {
        p.t++; p.x = limitar(p.x + p.dir * 2.4); const u = p.t / DUR_SALTO; p.h = ALTURA_SALTO * 4 * u * (1 - u);
        if (p.t >= 14 && p.t <= 30 && !p.golpeo && q.st !== "ko" && Math.abs(q.x - p.x) <= MOV[6].rango) { p.golpeo = true; golpes.push(i); }
        if (p.t >= DUR_SALTO) { p.h = 0; p.st = "aterriza"; p.t = 0; }
      } else if (p.st === "aterriza") { p.t++; if (p.t >= 5) { p.st = "libre"; p.t = 0; } }
      else if (p.st === "herido") { p.t++; if (p.t >= p.stun) { p.st = "libre"; p.t = 0; } }
      else if (p.st === "ko") p.t++;
    }
    const antes = f.map(p => ({ ct: p.st === "ataque" && p.mov !== 7 }));
    for (const i of golpes) this.herir(i, f[1 - i], MOV[f[i].mov], antes[1 - i].ct, ev, false);   // 3) aplicar golpes
    for (const pr of this.proy) {            // 4) rayos en vuelo
      if (!pr.vivo) continue; pr.x += pr.dir * 7; const q = f[1 - pr.dueno];
      if (Math.abs(pr.x - q.x) < 30 && q.h <= 45 && q.st !== "ko") { pr.vivo = false; this.herir(pr.dueno, q, MOV[7], q.st === "ataque" && q.mov !== 7, ev, true); }
      else if (pr.x < 0 || pr.x > 800) { pr.vivo = false; ev.push({ tipo: "proyfallo", por: pr.dueno }); }
    }
    const v = this.proy.filter(p => p.vivo); if (v.length === 2 && Math.abs(v[0].x - v[1].x) < 24) { v[0].vivo = v[1].vivo = false; ev.push({ tipo: "choque" }); }
    this.proy = this.proy.filter(p => p.vivo);
    const d = Math.abs(f[0].x - f[1].x);     // 5) no se atraviesan (salvo si alguien está saltando)
    if (d < SEPARACION && f[0].h <= 30 && f[1].h <= 30) {
      const s = f[0].x <= f[1].x ? 1 : -1, ov = (SEPARACION - d) / 2; f[0].x = limitar(f[0].x - s * ov); f[1].x = limitar(f[1].x + s * ov);
      const d2 = Math.abs(f[0].x - f[1].x); if (d2 < SEPARACION) { const izq = f[0].x < f[1].x ? 0 : 1; if (f[izq].x <= XMIN + 0.01) { f[izq].x = XMIN; f[1 - izq].x = XMIN + SEPARACION; } else { f[1 - izq].x = XMAX; f[izq].x = XMAX - SEPARACION; } }
    }
    for (let i = 0; i < 2; i++) f[i].dir = f[1 - i].x >= f[i].x ? 1 : -1;
    this.t++;
    for (const p of f) if (p.hp <= 0) { p.hp = 0; p.st = "ko"; p.h = 0; }
    if (f[0].hp <= 0 || f[1].hp <= 0 || this.t >= ROUND_FRAMES) {
      const g = f[0].hp > f[1].hp ? 0 : f[1].hp > f[0].hp ? 1 : -1;
      this.fin = { ganador: g, ko: f[0].hp <= 0 || f[1].hp <= 0, t: this.t, perfecto: g >= 0 && f[g].hp === 100 };
    }
    return ev;
  }
  animarFin() { for (const p of this.f) if (p.st === "ko") p.t++; }
}

/* ===================== PARTE 2 · APRENDIZAJE POR REFUERZO ★ ===================== */
/*@@ESTADO*/
// ESTADO = lo que Rayo "ve" de la pelea. Se resume en un solo número entre 0 y 1727 (1728 situaciones posibles):
//   distancia al rival (6) × qué está haciendo el rival (8) × rayo rival acercándose (3) × ¿tengo energía para el rayo? (2)
//   × quién va ganando (3) × ¿estoy contra la pared? (2)
const NEST = 6 * 8 * 3 * 2 * 3 * 2;
function observar(c, i) {
  const p = c.f[i], q = c.f[1 - i], d = Math.abs(p.x - q.x);
  const db = d <= 60 ? 0 : d <= 85 ? 1 : d <= 112 ? 2 : d <= 150 ? 3 : d <= 230 ? 4 : 5;                  // distancia
  let os;                                                                                                // qué hace el rival
  if (q.st === "herido") os = 5; else if (q.st === "aire") os = 6;
  else if (q.st === "ataque") { const m = MOV[q.mov]; if (q.mov === 7) os = q.t < m.su ? 7 : 4; else os = q.t >= m.su + m.ac ? 4 : (q.mov === A.PUNCH ? 1 : 2); }
  else if (q.st === "aterriza") os = 4; else if (q.bloq) os = 3; else os = 0;
  let proy = 0; for (const r of c.proy) if (r.dueno !== i && ((r.dir > 0 && r.x < p.x) || (r.dir < 0 && r.x > p.x))) { const dd = Math.abs(r.x - p.x); proy = Math.max(proy, dd <= 150 ? 2 : dd <= 420 ? 1 : 0); }
  const listo = p.en >= COSTO_ESPECIAL && !c.proyDe(i) ? 1 : 0, dh = p.hp - q.hp, ven = dh < -12 ? 0 : dh > 12 ? 2 : 1, pared = (p.x < XMIN + 60 || p.x > XMAX - 60) ? 1 : 0;
  return (((((db * 8 + os) * 3 + proy) * 2 + listo) * 3 + ven) * 2 + pared);
}
function decodificar(s) { const pared = s % 2, ven = Math.floor(s / 2) % 3, listo = Math.floor(s / 6) % 2, proy = Math.floor(s / 12) % 3, os = Math.floor(s / 36) % 8, db = Math.floor(s / 288); return { pared, ven, listo, proy, os, db }; }
function codificar(db, os, proy, listo, ven, pared) { return (((((db * 8 + os) * 3 + proy) * 2 + listo) * 3 + ven) * 2 + pared); }
/*@@FIN*/
const DESC_DIST = ["pegado al rival", "muy cerca", "a distancia de patada", "algo lejos", "lejos", "muy lejos"];
const DESC_RIVAL = ["rival quieto/caminando", "rival lanzando puñetazo", "rival lanzando patada", "rival bloqueando", "rival recuperándose", "rival golpeado", "rival en el aire", "rival cargando un rayo"];

class AgenteQ {
  constructor() { this.Q = new Float32Array(NEST * NACT); this.visitas = new Uint32Array(NEST * NACT); this.alpha = 0.10; this.gamma = 0.95; this.prev = null; this.R = 0; }
  maxQ(s) { let m = -1e9; for (let a = 0; a < NACT; a++) m = Math.max(m, this.Q[s * NACT + a]); return m; }
  mejor(s, rnd) { let m = -1e9, c = []; for (let a = 0; a < NACT; a++) { const v = this.Q[s * NACT + a]; if (v > m + 1e-9) { m = v; c = [a]; } else if (Math.abs(v - m) <= 1e-9) c.push(a); } return { a: c[rnd ? Math.floor(rnd() * c.length) : 0], q: m }; }
  /*@@APRENDER*/
  // ★ AQUÍ APRENDE RAYO (Q-learning). Q[situación][acción] = "qué tan buena es esta acción en esta situación".
  // Después de actuar, Rayo compara lo que esperaba con lo que pasó y corrige su tabla:
  //     Q nuevo = Q viejo + α × ( recompensa + γ × (mejor Q de la situación siguiente) − Q viejo )
  aprender(sNuevo) {
    if (!this.prev) return;
    const k = this.prev.s * NACT + this.prev.a;                                       // la casilla de la tabla que usó
    const objetivo = this.R + this.gamma * this.maxQ(sNuevo);                         // lo que realmente obtuvo (+ lo que espera obtener después)
    this.Q[k] += this.alpha * (objetivo - this.Q[k]);                                 // ★ corrige su creencia, un pasito (α = 0.10)
    this.visitas[k]++; this.R = 0;
  }
  aprenderFinal(R) {                                                                   // al terminar la ronda: aprende del resultado (+5 ganó, −5 perdió)
    if (!this.prev) return; const k = this.prev.s * NACT + this.prev.a;
    this.Q[k] += this.alpha * (this.R + R - this.Q[k]); this.visitas[k]++; this.R = 0; this.prev = null;
  }
  /*@@FIN*/
  exportar() { return { v: 2, Q: Array.from(this.Q), visitas: Array.from(this.visitas) }; }
  importar(o) { if (!o || o.v !== 2 || o.Q.length !== this.Q.length) throw new Error("archivo de cerebro no compatible"); this.Q.set(o.Q); this.visitas.set(o.visitas); this.prev = null; this.R = 0; }
}
class CtrlQ {                                // el "piloto" de Rayo: decide cada 5 cuadros y aprende
  constructor(ag, rnd, aprende, eps) { this.ag = ag; this.rnd = rnd; this.aprende = aprende; this.eps = eps; this.ult = null; this.Racum = 0; }
  /*@@ELEGIR*/
  // ELEGIR ACCIÓN (ε-greedy): con probabilidad ε prueba algo al azar (explorar); si no, hace lo que cree mejor (explotar).
  actuar(c, i) {
    const s = observar(c, i), ag = this.ag;                                           // 1. mira la situación
    if (this.aprende) ag.aprender(s);                                                  // 2. aprende de lo que pasó desde su última decisión
    let a, explora = false;
    if (this.rnd() < this.eps) { a = Math.floor(this.rnd() * NACT); explora = true; }  // 3a. explorar: acción al azar
    else a = ag.mejor(s, this.rnd).a;                                                  // 3b. explotar: la acción con mayor Q
    if (this.aprende) ag.prev = { s, a };
    this.ult = { s, a, explora, q: ag.Q[s * NACT + a] }; return a;
  }
  /*@@FIN*/
  recompensa(r) { this.Racum += r; if (this.aprende) this.ag.R += r; }
  terminar(r) { this.Racum += r; if (this.aprende) this.ag.aprenderFinal(r); }
}

/* ---- Roca: personaje que NO aprende. Reglas fijas, tres niveles de dificultad. ---- */
const NIVELES = { 1: { nom: "Fácil", bloq: .25, castigo: .4, esp: .08, salta: 0 }, 2: { nom: "Normal", bloq: .55, castigo: .7, esp: .25, salta: .05 }, 3: { nom: "Difícil", bloq: .75, castigo: .9, esp: .45, salta: .1 } };
class Bot {
  constructor(rnd, nivel = 2) { this.rnd = rnd; this.N = NIVELES[nivel]; }
  actuar(c, i) {
    const p = c.f[i], q = c.f[1 - i], d = Math.abs(p.x - q.x), r = this.rnd(), N = this.N;
    const rayo = c.proy.find(x => x.dueno !== i && ((x.dir > 0 && x.x < p.x) || (x.dir < 0 && x.x > p.x)) && Math.abs(x.x - p.x) < 170);
    if (rayo && r < N.bloq) return this.rnd() < N.salta * 3 ? A.JUMP : A.BLOCK;
    if (p.en >= COSTO_ESPECIAL && !c.proyDe(i) && d > 160 && r < N.esp * 0.2) return A.SPECIAL;
    if (q.st === "aire" && d < 105 && r < N.bloq * N.bloq) return A.BLOCK;                // se cubre de los saltos encima
    const atacando = q.st === "ataque" && q.mov !== 7 && q.t < MOV[q.mov].su + MOV[q.mov].ac;
    if (atacando && d < 118 && r < N.bloq) return A.BLOCK;
    if ((q.st === "aterriza" || (q.st === "ataque" && q.mov !== 7 && q.t >= MOV[q.mov].su + MOV[q.mov].ac)) && d < 112 && r < N.castigo) return d < 86 ? A.PUNCH : A.KICK;
    if (d > 114) return d < 170 && r < N.salta ? A.JUMP : A.FWD;
    if (d > 86) return r < 0.4 ? A.KICK : r < 0.85 ? A.FWD : A.IDLE;
    return r < 0.55 ? A.PUNCH : r < 0.8 ? A.KICK : r < 0.9 ? A.BLOCK : A.BACK;
  }
}

/* ===================== PARTE 3 · PELEAS Y ENTRENAMIENTO ===================== */
class Pelea {
  constructor(c0, c1, x0, x1) { this.c = new Combate(x0, x1); this.ctrl = [c0, c1]; this.acts = [0, 0]; this.fin = null; }
  frame() {
    const c = this.c; if (this.fin) return [];
    for (let i = 0; i < 2; i++) { if (c.f[i].st !== "libre") this.acts[i] = A.IDLE; else if (this.ctrl[i].cadaFrame || c.t % DECIDE_CADA === 0) this.acts[i] = this.ctrl[i].actuar(c, i); }
    const ev = c.paso(this.acts);
    /*@@RECOMPENSAS*/
    // RECOMPENSA = los "puntos" que recibe cada luchador en cada cuadro. Es la ÚNICA guía que tiene Rayo: nadie le dice qué jugada es buena.
    const r = [-0.002, -0.002];                                                         // cada instante cuesta un poquito: lo empuja a actuar
    for (const e of ev) {
      if (e.tipo === "golpe") { r[e.por] += e.dmg * 0.1 + (e.ct ? 0.05 : 0); r[e.contra] -= e.dmg * 0.1; }   // + por golpear, − por ser golpeado
      else if (e.tipo === "bloqueo") { r[e.contra] += 0.04; r[e.por] -= 0.02; }                          // + por bloquear bien
      else if (e.tipo === "fallo") r[e.por] -= 0.15;                                                     // − por atacar al aire
      else if (e.tipo === "proyfallo") r[e.por] -= 0.10;                                                 // − por desperdiciar un rayo
    }
    // al terminar la ronda: +5 al ganador, −5 al perdedor (se aplica en terminar())
    /*@@FIN*/
    for (let i = 0; i < 2; i++) if (this.ctrl[i].recompensa) this.ctrl[i].recompensa(r[i]);
    if (c.fin) { this.fin = c.fin; for (let i = 0; i < 2; i++) if (this.ctrl[i].terminar) this.ctrl[i].terminar(c.fin.ganador === -1 ? 0 : c.fin.ganador === i ? 5 : -5); }
    return ev;
  }
}

class Sesion {                                // entrenamiento: Rayo (aprende) vs Roca (no aprende), ronda tras ronda
  constructor(semilla = 11, nivel = 2, agente = null) {
    this.semilla = semilla; this.nivel = nivel; this.rnd = mulberry32(semilla); this.rndBot = mulberry32(semilla + 5); this.rayo = agente || new AgenteQ();
    this.rondas = 0; this.hist = []; this.marcador = { rayo: 0, roca: 0, empate: 0 }; this.nueva();
  }
  /*@@EXPLORACION*/
  // EXPLORACIÓN: al inicio Rayo prueba al azar el 60% de las veces; con las rondas baja hasta un 5% (ya sabe bastante).
  eps() { return Math.max(0.05, 0.6 * Math.exp(-this.rondas / 300)); }
  /*@@FIN*/
  nueva() {
    const izq = this.rondas % 2 === 0; this.cq = new CtrlQ(this.rayo, this.rnd, true, this.eps()); this.bot = new Bot(this.rndBot, this.nivel);
    this.p = new Pelea(this.cq, this.bot, izq ? 260 : 540, izq ? 540 : 260); this.st = { dano: 0, rec: 0, gol: 0, fall: 0, golRec: 0, golRecAtq: 0, bloq: 0, esp: 0, salt: 0 }; this.cerrada = false;
  }
  frame() {
    const ev = this.p.frame();
    for (const e of ev) {
      if (e.tipo === "golpe") { if (e.por === 0) { this.st.dano += e.dmg; this.st.gol++; } else { this.st.rec += e.dmg; this.st.golRec++; if (e.ct) this.st.golRecAtq++; } }
      else if (e.tipo === "bloqueo") { if (e.contra === 0) this.st.bloq++; }
      else if (e.tipo === "fallo" && e.por === 0) this.st.fall++;
      else if (e.tipo === "especial" && e.por === 0) this.st.esp++;
      else if (e.tipo === "salto" && e.por === 0) this.st.salt++;
    }
    if (this.p.fin && !this.cerrada) {
      this.cerrada = true; const g = this.p.fin.ganador, r = g === 0 ? "rayo" : g === 1 ? "roca" : "empate";
      this.marcador[r]++; this.rondas++; this.hist.push(Object.assign({ res: r, ko: this.p.fin.ko, t: this.p.fin.t, R: this.cq.Racum }, this.st));
    }
    return ev;
  }
  siguiente() { this.nueva(); }
}
/*CORE-END*/
if (typeof module !== "undefined") module.exports = { Combate, Pelea, Sesion, AgenteQ, CtrlQ, Bot, A, MOV, observar, NEST, NACT, NIVELES, decodificar, codificar };
