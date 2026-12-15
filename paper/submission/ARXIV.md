# Guía para publicar el preprint en arXiv

Todo lo necesario está en esta carpeta:

| Archivo | Para qué |
|---|---|
| `arxiv_source.zip` | Lo que se sube: `main.tex` en modo preprint (un espacio, sin números de línea), `main.bbl`, secciones, cifras generadas y 7 figuras PDF. Probado como lo compila arXiv: `pdflatex` sin BibTeX, 25 páginas, sin referencias rotas. |
| `arxiv_metadata.txt` | Título, autor, resumen (1782 de 1920 caracteres), comentarios, categorías, MSC y licencia, para copiar y pegar en el formulario. |
| `preprint.pdf` | El PDF que debería salir en arXiv, para compararlo. |

Si cambias algo del artículo, regenera todo con `bash paper/make_submission.sh` desde la raíz del repositorio.

## Antes de empezar: ¿enviar primero a la revista o a arXiv?

Elsevier permite publicar el preprint en arXiv en cualquier momento, antes o después del envío ([política de Elsevier](https://www.elsevier.com/about/policies-and-standards/sharing)). Lo más limpio:

1. Envía a *Applied Energy* y, ese mismo día o al siguiente, sube a arXiv.
2. En Editorial Manager, si te pregunta por preprints, declara el de arXiv y pon el enlace cuando lo tengas.

Así el preprint fija la fecha de prioridad y el editor sabe que existe.

## Paso a paso

1. **Cuenta.** Regístrate en https://arxiv.org/user/register con tu nombre real (Eduardo Pérez González). Si tienes un correo institucional, úsalo: facilita el aval.

2. **Aval (*endorsement*).** La primera vez que envías a una categoría, arXiv puede pedirte que te avale alguien que ya haya publicado en ella.
   * Si al empezar el envío aparece «endorsement required», arXiv te da un **código de aval**.
   * Envía ese código a un investigador que haya publicado en eess.SY o math.OC (un profesor de control o de optimización, por ejemplo). Le basta con pegarlo en https://arxiv.org/auth/endorse.
   * Puede tardar días: pídelo con tiempo.
   * Si no consigues aval en eess.SY, prueba con physics.app-ph como categoría principal.

3. **Iniciar el envío.** https://arxiv.org/submit → *Start new submission*.
   * Licencia: elige **«arXiv.org perpetual, non-exclusive license»**. Es la opción más flexible: conservas el copyright y no limita nada de lo que firmes después con Elsevier. Elsevier acepta preprints con cualquier licencia, pero una licencia Creative Commons no se puede retirar una vez puesta.
   * Categoría principal: **eess.SY (Systems and Control)**.
   * Confirma que eres el autor y que tienes derecho a distribuir el trabajo.

4. **Subir archivos.** Sube `arxiv_source.zip` tal cual; arXiv lo descomprime solo. No subas `preprint.pdf`: arXiv debe compilar las fuentes.

5. **Procesar.** Pulsa *Process*. arXiv compila con `pdflatex` y usa `main.bbl` para la bibliografía. Abre el PDF que genera y compáralo con `preprint.pdf`:
   * 25 páginas;
   * referencias numeradas [1]–[28] con DOI enlazados;
   * sin «??»;
   * sin números de línea.

6. **Metadatos.** Copia de `arxiv_metadata.txt`:
   * **Title**, **Authors** (`Eduardo P\'erez Gonz\'alez`), **Abstract** (ya trae las cifras sustituidas; las fórmulas entre `$...$` las acepta arXiv) y **Comments** (`25 pages, 7 figures. Submitted to Applied Energy. Code, ...`).
   * **Cross-lists:** math.OC, physics.app-ph, cs.LG.
   * **MSC class:** 49K15, 90C25, 62F15. Opcional.
   * Deja vacíos **Journal-ref** y **DOI** hasta que se publique.

7. **Revisar y enviar.** arXiv muestra una vista previa. Si todo está bien, *Submit*.
   * El corte diario es a las 14:00 de Nueva York (20:00 en España peninsular en invierno). Lo que llega antes del corte de lunes a jueves se anuncia esa misma noche (20:00 de Nueva York, 02:00 en España). Lo que llega entre el corte del jueves y el del viernes se anuncia el domingo por la noche, y lo que llega durante el fin de semana, el lunes por la noche.
   * Recibirás el identificador (`arXiv:2612.xxxxx`).
   * Antes del anuncio puedes corregir el envío sin crear una versión nueva.

8. **Después del anuncio.**
   * Añade el enlace de arXiv al `README.md` del repositorio y al campo de preprint de Editorial Manager.
   * Si conectas el repositorio a Zenodo y publicas la *release* `v1.0.0`, puedes citar el DOI de Zenodo en «Data availability».

## Durante y después de la revisión

* **Versiones nuevas.** Si cambias el artículo por la revisión, sube una versión nueva (*Replace*) con un comentario breve: «v2: revised after peer review». Las versiones anteriores quedan visibles.
* **Al aceptarse:**
  * Elsevier permite actualizar el preprint de arXiv con el **manuscrito aceptado** (no el PDF maquetado por la revista), con licencia **CC BY-NC-ND** y un enlace al DOI del artículo publicado.
  * Rellena entonces *Journal-ref* («Applied Energy XXX (2027) YYYYYY») y *DOI*.
* **No subas a arXiv el PDF final de la revista** salvo que lo publiques en acceso abierto con licencia CC BY.

## Si algo falla

| Síntoma | Causa probable | Solución |
|---|---|---|
| «Bibliography not found» o referencias como [?] | El `.bbl` no se llama igual que el `.tex` | Ya está resuelto: ambos se llaman `main`. No renombres uno sin el otro. |
| Error por un paquete que no existe | Versión distinta de TeX Live en arXiv | Todos los paquetes usados (`elsarticle`, `siunitx`, `cleveref`, `lineno`, `tabularx`) están en TeX Live. Si falla uno, lee el log que muestra arXiv; normalmente basta con quitar una opción nueva del paquete. |
| «Your submission has been put on hold» | Revisión de moderación, habitual en la primera vez | Esperar; a veces piden reclasificar la categoría. Acepta su sugerencia. |
| Avisos sobre archivos que no se usan | Archivos de más en el zip | No hay ninguno; el zip contiene solo lo que se compila. |
