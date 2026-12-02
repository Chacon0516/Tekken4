# Duelo de Puños IA Pro

Videojuego de combate (estilo Tekken / Mortal Kombat) donde **Rayo aprende por refuerzo (Q-learning)** y **Roca no aprende**. Puedes jugar contra la IA o con otra persona en el mismo teclado.

- **Jugar:** abre `index.html` (sin instalar nada) o la página de GitHub Pages.
- **Controles J1:** A/D mover · S bloquear · W saltar · F puñetazo · G patada · H rayo (o Z/X/C). **J2:** flechas · 1 puñetazo · 2 patada · 3 rayo.
- **Pestaña «Código y guía para exponer»:** muestra el código real del aprendizaje con sus números de línea.
- **Modelo en Python:** `modelo/duelo_rl.py` (mismo motor y mismo generador aleatorio que el juego).
  - Pruebas: `cd modelo && python3 test_duelo_rl.py` (9 pruebas, incluye equivalencia con el juego).
  - Experimentos y figuras: `python3 experimentos.py` (≈90 s) → `modelo/resultados/`.
  - Informe: `Informe_APA7_Duelo_IA_Pro.docx` (APA 7.ª ed.; completa tus datos en la portada).
- **Cerebro entrenado:** `modelo/resultados/cerebro_rayo_entrenado.json` (se puede cargar con el botón «Cargar» del juego).

Requisitos Python: `pip install numpy matplotlib python-docx`.

## Publicar en GitHub Pages
1. Crea un repositorio y sube esta carpeta (rama `main`).
2. En *Settings → Pages → Source* elige **GitHub Actions** (el flujo ya está en `.github/workflows/pages.yml`).
3. La página quedará en `https://TU_USUARIO.github.io/NOMBRE_DEL_REPO/`.
