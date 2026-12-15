# Revisión adversarial del envío

*Revisión hecha por el mismo agente que desarrolló el trabajo, así que no sustituye a una auditoría independiente. Está escrita para encontrar los puntos débiles antes de que lo haga un revisor.*

## A. Lo que debe decidir o hacer el autor antes de enviar (bloqueante)

1. **Correo y afiliación.** El manuscrito dice «Independent researcher» y no tiene correo de contacto, porque el repositorio es público y no he querido escribir tu correo en él. Añade ambos en `paper/main.tex` (`\author`, `\address`, `\ead`).
2. **Declaración de uso de IA** (`paper/sections/ai_statement.tex`). Es obligatoria en Elsevier. Afirma que revisaste el contenido y asumes la responsabilidad: solo es cierta después de que lo hagas.
3. **Revista.** *Applied Energy* (Q1). El manuscrito ya sigue su guía: referencias numeradas, doble espacio y números de línea, nomenclatura, *highlights*, abstract gráfico y la declaración de IA de Elsevier. El paquete completo está en `paper/submission/` (ver su `README.md`). Plan B: *Journal of Power Sources*.
4. **Disponibilidad del código.** La rama ya está en `main`. Desde esta sesión no se puede cambiar la configuración del repositorio, así que quedan dos pasos en GitHub: (a) en *Settings → General → Default branch*, elegir `main` (ahora sigue siendo `claude/cool-hawking-9z6ytj`); (b) en *Releases → Draft a new release*, crear la etiqueta `v1.0.0` sobre `main`. Si conectas antes el repositorio a Zenodo (zenodo.org → GitHub), la *release* recibe un DOI permanente para citar en el artículo.
5. **Bibliografía.** Hecho: las 28 referencias se cotejaron con Crossref (DOI) y con arXiv, y se añadieron DOI a todas las publicadas. Se corrigieron: el autor que faltaba en Shi *et al.* 2025 (Rolf Findeisen), los nombres de Nnorom *et al.* 2026 (sin «Jr.», «Mehmet Giray Ogut») y los números de fascículo. La referencia de Hardy, Littlewood y Pólya (1952, 2.ª ed.) se comprobó por su reseña; no tiene DOI.
6. **Prioridad.** La búsqueda de antecedentes fue limitada (buscador web). Hay que repetirla en Google Scholar e IEEE Xplore con: «state of charge domain» charging optimization, «charging profile» Hölder, «thermodynamic length» battery, «iso-damage» / «constant degradation rate» charging. El cambio al dominio del SOC es sencillo; puede que alguien lo haya usado sin llamarlo así.
7. **Licencia.** Hecho: MIT (`LICENSE`), también declarada en `CITATION.cff`. Los datos de Attia *et al.* no se redistribuyen: `fase3/attia.py` los descarga de su repositorio, fijado a un commit y comprobado con SHA-256, en `data/external/`, que está en `.gitignore`.
8. **Preprint.** El paquete de arXiv está listo (`paper/submission/arxiv_source.zip`, probado sin BibTeX como lo compila arXiv). Los pasos, incluido el aval que arXiv puede pedir la primera vez, están en `paper/submission/ARXIV.md`.


## B. Debilidades científicas y cómo las trata el manuscrito

La fase 3 se diseñó para responder a las críticas 1, 2, 3, 4, 6 y 11 de la versión anterior. Sus hipótesis y su código se congelaron antes del test.

| # | Debilidad | Gravedad | Tratamiento |
|---|---|---|---|
| 1 | No se cicló ninguna celda real. | Media (antes alta) | Fase 3d: con los datos públicos de 185 celdas de Attia *et al.*, el modelo separable ordena los 9 protocolos de validación por vida observada (ρ = 0,90, p = 0,001) y su forma cerrada cae junto al mejor protocolo de Attia. Sigue siendo un análisis secundario y observacional, y el protocolo *water-filling* no se ha ciclado en celdas reales. Se dice en las limitaciones (i) y (ii). |
| 2 | El objetivo es el daño de una carga, no la vida útil. | Media (antes alta) | Fase 3c: H10 falló. Con corrientes fijas, la CC-CV se vuelve más lenta al envejecer y la comparación deja de ser a igual tiempo. *Post hoc*, reajustando el tiempo en cada ciclo, las formas viven más que la CC-CV en 12 de 12 comparaciones (+0,5 a +1,4 %). La parametrización llega al 20 % de pérdida en 13–38 ciclos y no tiene codo. Un revisor puede insistir en esto: está en la limitación (iii). |
| 3 | El poco margen que deja la forma podría ser propio de OKane2022. | Tratada | Fase 3a: con *plating* 10 veces más lento la conclusión se mantiene. Con *plating* más empinado en sobrepotencial la forma sí importa (WF-CV −6 a −12 %), y así se dice en el resumen, la discusión y la conclusión. El mensaje es ahora «cuánto vale la forma depende de la cinética y se puede medir». |
| 4 | Un solo p para todos los tramos. | Tratada | H7: p por tramo no ayuda (2 de 24) y a 40 °C da formas degeneradas con los sondeos disponibles. |
| 5 | WF-CV es una proyección miope de Pontriaguin. | Media | Fase 3a-fino: una búsqueda libre sobre los 12 tramos (CMA-ES, ~750 cargas DFN) solo mejora un 0,2–1,0 % a WF-CV, y la forma que encuentra es el mismo decrecimiento monótono. |
| 6 | La BO de 4 escalones es un rival débil. | Tratada | H8 y H9: geo-ts gana en 16 de 16 a una BO con ARD y en 16 de 16 a una BO sobre una familia suave que contiene las formas óptimas. Se podría pedir aún TuRBO o BO de alta dimensión; ninguna de las dos se ha probado. |
| 7 | ~110 cargas solo de tiempo por ejecución de 2b. | Media | El número se reporta y está en la limitación (vi). |
| 8 | Lean cubre las proposiciones 1 y 2, no el aprendizaje. | Baja | Dicho con precisión. |
| 9 | Solo dos temperaturas, una química (NMC/grafito, LG M50) en el DFN y ruido fijo del 2 %. | Media | Los datos de Attia añaden otra química (LFP/grafito), pero solo como análisis de rango. |
| 10 | Congelación sin custodio independiente; una desviación en la fase 2. | Media | Documentado. En la fase 3 no hubo desviaciones del test congelado. El análisis *post hoc* (PH1) está separado, se llama así en el texto y su historial de correcciones técnicas, incluido un diagnóstico erróneo, está en `fase3/POSTHOC.md`. |
| 11 | Parte de la ventaja de geocharge podría venir de buscar solo formas iso-daño. | Tratada en parte | H9 (wf-bo busca en una familia suave con esa estructura y pierde 16 de 16). |
| 12 | H3 (aditividad) falló a 10 °C (5,4 %). | Media | En el resumen y en el texto. |
| 13 | Con autocalentamiento el modelo separable falla (exploratorio). | Alta para la aplicación | En el texto, la figura, la discusión y la conclusión. Sigue siendo la extensión más urgente. |
| 14 | Los datos de Attia son públicos desde 2020: el test no es ciego. | Media | Se dice expresamente. Lo que se congeló fue el análisis, antes de ejecutarlo, y el ajuste usa solo las predicciones tempranas. |
| 15 | Las vidas predichas (escala de las predicciones tempranas) sobreestiman la vida final. | Baja | La prueba es de rango y así se dice en el pie de la figura 5. |

## C. Comprobaciones hechas

* Fase 2 (test): H1 ✔ (5/6), H2 ✔, H3 ✘ a 10 °C y ✔ a 40 °C, H4 ✔ (16/16); exploratorio térmico: WF-CV no completa. Detalle en `results/fase2/RESULTADOS_FASE2.md`.
* Fase 3 (test): HA ✔, H5 ✔ (4/4), H6a ✔ (5/6), H6b ✔ (6/6), H7 ✘ (2/24), H8 ✔ (16/16), H9 ✔ (16/16), H10 ✘ (τ = −0,50); *post hoc* PH1: 12/12 a favor de las formas a igual tiempo. Detalle en `results/fase3/RESULTADOS_FASE3.md` y `fase3/POSTHOC.md`.
* Tests: `python -m pytest -q tests` (119, pasan).
* Lean: `cd formal && lake build`, sin `sorry`; `#print axioms` muestra solo los tres estándar.
* Cifras: `python paper/check_numbers.py` recalcula todas las macros desde los JSON y falla si alguna está desactualizada o pendiente.
* Código congelado: `sha256sum -c fase2/FROZEN_CODE.sha256` y `sha256sum -c fase3/FROZEN_CODE.sha256`.
