import json, csv
from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
R = json.load(open("resultados/resumen.json")); CV = list(csv.DictReader(open("resultados/curvas.csv")))
AUT = "[Nombre del autor]"; INST = "[Institución]"; CURSO = "[Curso]"; DOC = "[Docente]"; FECHA = "2 de diciembre de 2026"
fm = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
d = Document(); sec = d.sections[0]; sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, a, Inches(1))
st = d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12); st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE; st.paragraph_format.space_after = Pt(0); st.paragraph_format.space_before = Pt(0)
# número de página arriba a la derecha
hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; r = hp.add_run()
for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if t: e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
    else: e = OxmlElement("w:instrText"); e.text = txt
    r._r.append(e)
def P(txt="", bold=False, ital=False, al=None, ind=True, sp=None, keep=False):
    p = d.add_paragraph(); 
    if al == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if ind and al is None: p.paragraph_format.first_line_indent = Inches(.5)
    if keep: p.paragraph_format.keep_with_next = True
    if sp: p.paragraph_format.line_spacing = sp
    runs(p, txt, bold, ital); return p
def runs(p, txt, bold=False, ital=False):               # *cursiva* con asteriscos
    for i, seg in enumerate(txt.split("*")):
        if seg: x = p.add_run(seg); x.bold = bold; x.italic = ital != (i % 2 == 1)
def H1(t): P(t, bold=True, al="c", keep=True)
def H2(t): P(t, bold=True, ind=False, keep=True)
def pb(): d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
nT = [0]; nF = [0]
def tabla(titulo, cab, filas, nota, anchos=None):
    nT[0] += 1; P(f"Tabla {nT[0]}", bold=True, ind=False, keep=True); P(titulo, ital=True, ind=False, keep=True)
    t = d.add_table(rows=1 + len(filas), cols=len(cab)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate([cab] + filas):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; p = c.paragraphs[0]; p.paragraph_format.line_spacing = 1.0; p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            x = p.add_run(str(v)); x.font.size = Pt(11)
            tcPr = c._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
            for side, on in (("top", i == 0 or i == len(filas) + 0 and False), ("bottom", i == 0 or i == len(filas))):
                e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single" if on else "nil"); e.set(qn("w:sz"), "8"); b.append(e)
            for side in ("left", "right"): e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "nil"); b.append(e)
            tcPr.append(b)
    if anchos:
        for row in t.rows:
            for j, w in enumerate(anchos): row.cells[j].width = Inches(w)
    p = P("", ind=False, sp=1.0); runs(p, "*Nota.* " + nota); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(12); p.paragraph_format.line_spacing = 1.0
def figura(titulo, ruta, nota, ancho=6.0):
    nF[0] += 1; P(f"Figura {nF[0]}", bold=True, ind=False, keep=True); P(titulo, ital=True, ind=False, keep=True)
    p = d.add_paragraph(); p.paragraph_format.keep_with_next = True; p.paragraph_format.line_spacing = 1.0; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(ruta, width=Inches(ancho))
    p = P("", ind=False, sp=1.0); runs(p, "*Nota.* " + nota); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(12)

# ---------------- portada (formato de trabajo estudiantil APA 7)
for _ in range(3): P("", ind=False)
P("Duelo de Puños IA Pro: un videojuego de combate con un personaje que aprende por refuerzo", bold=True, al="c")
P("", ind=False); P(AUT, al="c"); P(INST, al="c"); P(CURSO, al="c"); P(DOC, al="c"); P(FECHA, al="c"); pb()
# ---------------- resumen
H1("Resumen")
c1, c2, c3 = R["curva"]["1"], R["curva"]["2"], R["curva"]["3"]; tb = R["tabla"]
P(f"Se desarrolló un videojuego de combate uno contra uno, con estética de juego de peleas clásico, en el que un personaje (Rayo) aprende a pelear mediante Q-learning tabular y su rival (Roca) sigue reglas fijas. El estado del agente se resume en 1 728 situaciones, dispone de ocho acciones y recibe recompensas moldeadas por el daño causado y recibido. Se entrenó a Rayo durante 1 500 rondas con 10 semillas aleatorias frente a tres niveles de dificultad de Roca. Sin entrenamiento, Rayo ganó entre {fm(tb['3|Sin entrenar'][0])} % y {fm(tb['1|Sin entrenar'][0])} % de las rondas de evaluación; tras el entrenamiento ganó {fm(tb['2|Entrenado (1 500 rondas)'][0],0)} % en los tres niveles. La mayor parte de la mejora ocurrió antes de la ronda 500. Una tasa de aprendizaje α menor produjo un aprendizaje más estable en las primeras 200 rondas. El agente solo se evaluó contra Roca, por lo que no se puede afirmar que generalice a rivales humanos.")
p = P("", ind=True); runs(p, "*Palabras clave:* aprendizaje por refuerzo, Q-learning, videojuegos, inteligencia artificial, agentes inteligentes")
pb()
# ---------------- cuerpo
P("Duelo de Puños IA Pro: un videojuego de combate con un personaje que aprende por refuerzo", bold=True, al="c")
H1("Introducción")
P("El aprendizaje por refuerzo (AR) estudia cómo un agente puede aprender a decidir por ensayo y error, guiado únicamente por una señal de recompensa (Sutton y Barto, 2018). Los videojuegos son un banco de pruebas habitual para esta técnica porque ofrecen reglas claras, resultados medibles y simulación barata. Entre los casos más conocidos están los agentes que aprendieron a jugar videojuegos de Atari a partir de píxeles (Mnih et al., 2015) y el sistema que venció a campeones humanos de Go (Silver et al., 2016).")
P("Este trabajo presenta *Duelo de Puños IA Pro*, un videojuego de combate con dos personajes: Rayo, que aprende, y Roca, que no aprende. Una persona también puede jugar contra la IA o contra otra persona en el mismo teclado. El objetivo es mostrar, con un sistema completo y ejecutable en el navegador, dónde y cómo se produce el aprendizaje, y medir su efecto con un diseño experimental simple. El proyecto incluye además un modelo en Python equivalente al del juego, pruebas automáticas y los experimentos descritos aquí.")
P("Las preguntas que guían el trabajo son: (a) ¿cuánto tarda Rayo en superar a un rival de reglas fijas?, (b) ¿cómo cambia el resultado con la dificultad del rival? y (c) ¿cómo influye la tasa de aprendizaje α?")
H1("Método")
H2("Entorno de juego")
P("El combate se simula a 60 cuadros por segundo en un escenario de una dimensión (posición horizontal entre 50 y 750 unidades). Cada ronda dura como máximo 45 s (2 700 cuadros) y termina antes si un luchador llega a 0 puntos de vida. Cada luchador puede esperar, avanzar, retroceder, bloquear, dar un puñetazo, dar una patada, saltar o lanzar un rayo especial, que gasta 50 de energía. El puñetazo es rápido y corto (7 de daño); la patada es lenta y larga (13 de daño); el golpe aéreo causa 9 y el rayo 12. Un golpe recibido mientras el rival ataca (contragolpe) aumenta el daño un 30 %. Los agentes deciden cada cinco cuadros, es decir, 12 veces por segundo.")
H2("Agente de aprendizaje por refuerzo")
P("Rayo usa Q-learning tabular (Watkins y Dayan, 1992). El agente mantiene una tabla *Q(s, a)* con el valor esperado de cada acción *a* en cada situación *s*, y tras cada decisión la corrige con la regla *Q(s, a) ← Q(s, a) + α [r + γ máx Q(s′, a′) − Q(s, a)]*. La situación se resume en seis rasgos: distancia al rival (6 niveles), acción del rival (8), rayo rival acercándose (3), energía suficiente para un rayo (2), quién va ganando (3) y si está contra la pared (2), lo que da 6 × 8 × 3 × 2 × 3 × 2 = 1 728 situaciones. La Tabla 1 resume los parámetros.")
tabla("Parámetros del agente y del entrenamiento", ["Parámetro", "Valor"], [["Tasa de aprendizaje (α)", "0,10"], ["Factor de descuento (γ)", "0,95"], ["Exploración inicial (ε₀)", "0,60"], ["Decaimiento de ε", "ε = máx(0,05; 0,60·e^(−rondas/300))"], ["Situaciones (estados)", "1 728"], ["Acciones", "8"], ["Decisiones por segundo", "12"], ["Rondas de entrenamiento", "1 500"], ["Semillas aleatorias", "10"]], "Valores usados en todos los experimentos, salvo α en el análisis de sensibilidad.", [3.0, 3.3])
P("La única guía de Rayo es la recompensa (Tabla 2). Se usó una recompensa moldeada: además del resultado final de la ronda, se premia o penaliza el daño en cada golpe para que el agente reciba señal sin esperar al final de la ronda (Ng et al., 1999).")
tabla("Recompensas recibidas por el agente", ["Evento", "Recompensa"], [["Golpear al rival", "+0,1 × daño (+0,05 si es contragolpe)"], ["Ser golpeado", "−0,1 × daño"], ["Bloquear un golpe", "+0,04 (−0,02 para quien atacó)"], ["Atacar al aire", "−0,15"], ["Desperdiciar un rayo", "−0,10"], ["Cada cuadro", "−0,002"], ["Ganar / perder la ronda", "+5 / −5"]], "Las recompensas se acumulan entre decisiones y se aplican al actualizar la tabla.", [2.6, 3.7])
H2("Rival sin aprendizaje")
P("Roca no aprende: elige sus acciones con reglas fijas y azar (bloquear ataques cercanos, castigar al rival tras un fallo, avanzar si está lejos). Tiene tres niveles de dificultad (Fácil, Normal y Difícil) que cambian la probabilidad de bloquear, castigar, saltar y usar el rayo.")
H2("Implementación")
P("El juego se programó en JavaScript con canvas 2D, con personajes dibujados con huesos y cinemática inversa, dos escenarios animados, efectos visuales (destellos, cámara con zoom y sacudida) y sonido y música generados por código con la API Web Audio (Mozilla Developer Network, s. f.). El mismo motor y el mismo agente se reimplementaron en Python con NumPy (Harris et al., 2020), usando el mismo generador pseudoaleatorio. Una prueba automática verifica que, con la misma semilla, el modelo en Python reproduce la secuencia de resultados y la suma de la tabla Q del juego en JavaScript. Las figuras de resultados se hicieron con Matplotlib (Hunter, 2007). Las Figuras 1 y 2 muestran el aspecto del juego en sus dos escenarios.")
figura("Captura del juego en el escenario Azotea neón", "resultados/fig6_juego_azotea.png", "Captura de pantalla del juego durante una pelea contra la IA. Imagen del propio proyecto.", 5.6)
figura("Captura del juego en el escenario Templo en llamas", "resultados/fig7_juego_templo.png", "Captura de pantalla del juego durante una pelea, con el rayo especial activo. Imagen del propio proyecto.", 5.6)
H2("Diseño experimental")
P("Se entrenó a Rayo durante 1 500 rondas contra cada nivel de Roca, con 10 semillas distintas por nivel (30 entrenamientos). Cada ronda alterna el lado de salida. El rendimiento durante el entrenamiento se midió con el porcentaje de victorias en una ventana móvil de 50 rondas. Al terminar, cada cerebro se evaluó durante 100 rondas sin explorar ni aprender (ε = 0) y se comparó con un agente sin entrenar con la misma evaluación. Para la sensibilidad a α se entrenaron 6 semillas durante 200 rondas con α ∈ {0,02; 0,05; 0,10; 0,20; 0,40} contra Roca Normal.")
H1("Resultados")
H2("Curva de aprendizaje")
def v(nv, r): return float(CV[r - 1][f"victorias_pct_{nv}"])
P(f"La Figura 3 muestra que Rayo mejora rápido en los tres niveles. Al llegar a la ronda 50, la ventana de victorias promedio era de {fm(v(1,50),0)} % contra Roca Fácil, {fm(v(2,50),0)} % contra Normal y {fm(v(3,50),0)} % contra Difícil; en la ronda 500 era de {fm(c1['r500'])} %, {fm(c2['r500'])} % y {fm(c3['r500'])} %, respectivamente (Tabla 3). La recompensa por ronda pasó de valores cercanos a cero o negativos al inicio a unos 13 puntos al final (Figura 4).")
figura("Porcentaje de victorias de Rayo durante el entrenamiento", "resultados/fig1_curva_victorias.png", "Media de 10 semillas con ventana móvil de 50 rondas; la banda sombreada indica ±1 desviación típica. Datos generados por simulación propia.")
figura("Recompensa por ronda durante el entrenamiento", "resultados/fig2_recompensa.png", "Media de 10 semillas con ventana móvil de 50 rondas; la banda sombreada indica ±1 desviación típica. Datos generados por simulación propia.")
tabla("Victorias de Rayo durante el entrenamiento (%)", ["Nivel de Roca", "Ronda 50", "Ronda 250", "Ronda 500", "Ronda 1 000", "Ronda 1 500"], [[NIVELES_N, *[fm(v(n, r)) for r in (50, 250, 500, 1000, 1500)]] for n, NIVELES_N in ((1, "Fácil"), (2, "Normal"), (3, "Difícil"))], "Cada valor es la media de 10 semillas del porcentaje de victorias en las 50 rondas anteriores a la ronda indicada.", [1.4, .95, .95, .95, 1.05, 1.05])
H2("Evaluación final")
P(f"Sin explorar ni aprender, el agente sin entrenar ganó {fm(tb['1|Sin entrenar'][0])} %, {fm(tb['2|Sin entrenar'][0])} % y {fm(tb['3|Sin entrenar'][0])} % de las rondas contra Roca Fácil, Normal y Difícil. El agente entrenado ganó el 100 % de las rondas en los tres niveles (Tabla 4 y Figura 5), con un daño recibido de entre {fm(tb['1|Entrenado (1 500 rondas)'][3])} y {fm(tb['3|Entrenado (1 500 rondas)'][3])} puntos de vida por ronda, frente a más de 95 sin entrenar.")
filas = []
for n, nm in ((1, "Fácil"), (2, "Normal"), (3, "Difícil")):
    for ag in ("Sin entrenar", "Entrenado (1 500 rondas)"):
        t_ = tb[f"{n}|{ag}"]; filas.append([nm, ag.replace(" (1 500 rondas)", ""), fm(t_[0]), fm(t_[1]), fm(t_[2]), fm(t_[3])])
tabla("Evaluación final de Rayo sin explorar ni aprender", ["Nivel de Roca", "Agente", "Victorias (%)", "DT", "Daño causado", "Daño recibido"], filas, "Media de 10 semillas con 100 rondas de evaluación cada una. DT = desviación típica entre semillas del porcentaje de victorias. El daño se expresa en puntos de vida por ronda (máximo 100).", [1.2, 1.2, 1.1, .8, 1.1, 1.1])
figura("Victorias de Rayo antes y después del entrenamiento", "resultados/fig3_evaluacion.png", "Media de 10 semillas; las barras de error indican ±1 desviación típica. Datos generados por simulación propia.")
H2("Sensibilidad a la tasa de aprendizaje")
sens = R["sens"]; P(f"Con 200 rondas de entrenamiento, el porcentaje de victorias en las rondas 151 a 200 disminuyó al aumentar α: {fm(sens[0][0])} % con α = 0,02 y {fm(sens[4][0])} % con α = 0,40 (Tabla 5 y Figura 6). Las diferencias entre valores contiguos son pequeñas frente a la variación entre semillas, por lo que solo la comparación entre extremos es clara.")
tabla("Victorias según la tasa de aprendizaje α", ["α", "Victorias rondas 151–200 (%)", "DT"], [[fm(a, 2), fm(m), fm(s)] for a, (m, s) in zip((0.02, 0.05, 0.10, 0.20, 0.40), sens)], "Contra Roca Normal, 6 semillas, 200 rondas de entrenamiento. DT = desviación típica entre semillas.", [1.0, 3.2, 1.0])
figura("Efecto de la tasa de aprendizaje en las victorias", "resultados/fig4_alpha.png", "Media de 6 semillas; las barras de error indican ±1 desviación típica. Datos generados por simulación propia.")
H2("Política aprendida")
P(f"La Figura 7 muestra la acción preferida por Rayo según la distancia y la acción del rival. Rayo visitó {R['estados_visitados']} de las 1 728 situaciones, y las celdas vacías corresponden a combinaciones que casi nunca ocurren. El panel de entrenamiento del juego (Figura 8) permite ver esta misma información en tiempo real. La política es interpretable: bloquea cuando el rival ataca a corta distancia, usa el rayo cuando el rival está lejos o se está recuperando, y salta o patea para acercarse.")
figura("Acción preferida por Rayo según la situación", "resultados/fig5_politica.png", "Se muestra la acción con mayor valor Q medio ponderado por visitas, para el cerebro de la semilla 1 contra Roca Normal. Solo se incluyen combinaciones con más de 30 visitas. Datos generados por simulación propia.", 5.8)
figura("Panel de entrenamiento del juego", "resultados/fig8_entrenamiento.png", "Captura de la pestaña de entrenamiento: marcador, valores Q de la situación actual, gráficos de progreso y registro de la pelea. Imagen del propio proyecto.", 6.0)
H1("Discusión")
P("Los resultados muestran que un Q-learning tabular simple basta para que un personaje aprenda a vencer a un rival de reglas fijas en pocos cientos de rondas. El aprendizaje es más lento cuanto más difícil es Roca, pero en 1 500 rondas los tres niveles se dominan. Esto es coherente con la teoría: en un entorno pequeño y con recompensa frecuente, la tabla converge rápido (Sutton y Barto, 2018). El rendimiento más bajo con α alta sugiere que las actualizaciones grandes introducen ruido, aunque con este diseño solo se puede afirmar con claridad para los extremos.")
P("Un resultado de 100 % de victorias también indica una limitación: Roca es predecible, y Rayo aprendió a explotar sus reglas. Eso no demuestra que Rayo juegue bien contra una persona, cuyo comportamiento cambia. Además, la discretización en 1 728 situaciones simplifica el mundo y la recompensa moldeada fue diseñada a mano, lo que puede sesgar las conductas aprendidas. No se midió el desempeño contra jugadores humanos ni contra un agente que también aprenda.")
H1("Conclusiones")
P("Se construyó un videojuego de combate completo con un personaje que aprende por refuerzo, un rival fijo, modo para una persona y para dos, y un modelo equivalente en Python con pruebas automáticas. En 30 entrenamientos, Rayo pasó de ganar entre el 3 % y el 19 % de las rondas sin entrenar a ganar el 100 % tras 1 500 rondas, con la mayor parte de la mejora antes de la ronda 500. Como trabajo futuro se propone enfrentar a Rayo con un rival que también aprenda (autojuego), medir su desempeño frente a personas y probar métodos con aproximación de funciones.")
pb(); H1("Referencias")
refs = [
 "Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del Río, J. F., Wiebe, M., Peterson, P., … Oliphant, T. E. (2020). Array programming with NumPy. *Nature, 585*(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2",
 "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90–95. https://doi.org/10.1109/MCSE.2007.55",
 "Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A. A., Veness, J., Bellemare, M. G., Graves, A., Riedmiller, M., Fidjeland, A. K., Ostrovski, G., Petersen, S., Beattie, C., Sadik, A., Antonoglou, I., King, H., Kumaran, D., Wierstra, D., Legg, S., & Hassabis, D. (2015). Human-level control through deep reinforcement learning. *Nature, 518*(7540), 529–533. https://doi.org/10.1038/nature14236",
 "Mozilla Developer Network. (s. f.). *Web Audio API*. https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API",
 "Ng, A. Y., Harada, D., & Russell, S. (1999). Policy invariance under reward transformations: Theory and application to reward shaping. En *Proceedings of the Sixteenth International Conference on Machine Learning* (pp. 278–287). Morgan Kaufmann.",
 "Silver, D., Huang, A., Maddison, C. J., Guez, A., Sifre, L., van den Driessche, G., Schrittwieser, J., Antonoglou, I., Panneershelvam, V., Lanctot, M., Dieleman, S., Grewe, D., Nham, J., Kalchbrenner, N., Sutskever, I., Lillicrap, T., Leach, M., Kavukcuoglu, K., Graepel, T., & Hassabis, D. (2016). Mastering the game of Go with deep neural networks and tree search. *Nature, 529*(7587), 484–489. https://doi.org/10.1038/nature16961",
 "Sutton, R. S., & Barto, A. G. (2018). *Reinforcement learning: An introduction* (2.ª ed.). MIT Press.",
 "Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning, 8*(3–4), 279–292. https://doi.org/10.1007/BF00992698"]
for t in refs:
    p = d.add_paragraph(); p.paragraph_format.left_indent = Inches(.5); p.paragraph_format.first_line_indent = Inches(-.5); runs(p, t)
d.save("Informe_APA7_Duelo_IA_Pro.docx"); print("ok", nT[0], nF[0])
