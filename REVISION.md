# Revisión adversarial del envío

*Revisión hecha por el mismo agente que desarrolló el trabajo, así que no sustituye a una auditoría independiente. Está escrita para encontrar los puntos débiles antes de que lo haga un revisor.*

## A. Lo que debe decidir o hacer el autor antes de enviar (bloqueante)

1. **Correo y afiliación.** El manuscrito dice «Independent researcher» y no tiene correo de contacto, porque el repositorio es público y no he querido escribir tu correo en él. Añade ambos en `paper/main.tex` (`\author`, `\address`, `\ead`).
2. **Declaración de uso de IA** (`paper/sections/ai_statement.tex`). Es obligatoria en Elsevier. Afirma que revisaste el contenido y asumes la responsabilidad: solo es cierta después de que lo hagas.
3. **Revista.** El formato es `elsarticle` para *Applied Energy*, donde se publicó el trabajo de BO de Jiang *et al.* (2022). Alternativas razonables: *Journal of Power Sources*, *Journal of Energy Storage* o *IEEE Transactions on Transportation Electrification*. Si el foco es la teoría y la verificación formal, también *IEEE Control Systems Letters*, que exige 6 páginas y obligaría a recortar.
4. **Disponibilidad del código.** El artículo enlaza `github.com/untiojovial/BO_CHARGE_BATTERY`, pero el trabajo está en la rama `claude/cool-hawking-9z6ytj`. Fusiónala en `main` (o crea una versión etiquetada, idealmente con DOI de Zenodo) antes de enviar.
5. **Bibliografía.** Comprobé en la web los datos de Attia *et al.* (2020), Jiang *et al.* (2022), Perez *et al.* (2017), O'Kane *et al.* (2022), Chen *et al.* (2020), Abdollahi *et al.* (2016) y Nnorom *et al.* (2026), y añadí DOI a los cinco primeros. De Jiang solo pude confirmar el primer autor; la lista completa sigue sin comprobar. El resto se escribió de memoria y hay que verificarlo contra el DOI.
6. **Prioridad.** La búsqueda de antecedentes fue limitada (buscador web). Hay que repetirla en Google Scholar e IEEE Xplore con: «state of charge domain» charging optimization, «charging profile» Hölder, «thermodynamic length» battery, «iso-damage» / «constant degradation rate» charging. El cambio al dominio del SOC es sencillo; puede que alguien lo haya usado sin llamarlo así.

## B. Debilidades científicas y cómo las trata el manuscrito

| # | Debilidad | Gravedad | Tratamiento |
|---|---|---|---|
| 1 | Todo lo físico es simulación (DFN, OKane2022). No hay celdas reales. | Alta | Se dice explícitamente; los resultados físicos se presentan como evidencia de modelo, no como validación. |
| 2 | Daño de **una carga**, no vida útil: no recoge el codo de capacidad ni la retroalimentación del *plating*. | Alta | Limitación declarada; el codo es otra línea de trabajo (Idea 4 de ANALISIS_E_IDEAS.md). |
| 3 | En OKane2022, la mayor parte del daño por carga no depende de la corriente (término b). El poco margen que deja la forma del protocolo puede ser propio de esta parametrización. | Media | Se presenta como hallazgo condicionado al modelo. Falta repetirlo con otra parametrización del *plating*. |
| 4 | p común a todos los tramos de SOC, aunque el p por tramo varía de 2,4 a 7,0. | Media | Declarado. El resolvedor general admite p por tramo; no se ha probado en el DFN. |
| 5 | WF-CV es una proyección miope del principio de Pontriaguin, no el óptimo con restricción de estado. | Media | Se dice en la sección 4 del artículo. |
| 6 | La comparación sintética la diseñó el mismo autor del método, y la BO de 4 escalones es un comparador mejorable (GP isótropo, EI). | Media | Se incluyen referencias con la ley verdadera (mejor 4 escalones). Un revisor puede pedir TuRBO, BO en más dimensiones o la estructura de Attia con predicción temprana. |
| 7 | El ajuste al tiempo usa ~110 cargas solo de tiempo por ejecución de 2b, contadas como gratis. Una carga dura 20–60 min y también daña algo. | Media | El número se reporta. Hay que argumentar que es pequeño frente a un ensayo de vida, o sustituirlo por un modelo de tiempo. |
| 8 | Lean cubre las proposiciones 1 y 2, no la 3 ni la 4 ni nada de la BO. | Baja | Dicho con precisión en el texto. |
| 9 | 2b tiene 16 pares. | Baja | Ganó en 16 de 16 (p = 1,5·10⁻⁵), así que la potencia no es el problema; sí lo es que solo hay dos temperaturas, una celda y un parámetro de ruido (2 %). |
| 10 | La congelación de la fase 2 la hizo el mismo agente que desarrolló, sin custodio independiente, y hubo una desviación tras ver resultados a 10 °C. | Media | La desviación está documentada con su motivo, el log del intento fallido se conserva y la regla corregida no depende de los resultados. Lo ideal sería que otra persona repita `fase2/run_test.sh`. |
| 11 | En 2b, geocharge solo propone formas iso-daño, que en este modelo ya están cerca de la mejor. Parte de su ventaja sobre la BO viene de esa estructura, no solo de aprender mejor. | Media | Se dice en la discusión. Un revisor puede pedir una BO con la misma familia de formas (p. ej. BO sobre los parámetros de a(q)) para separar ambos efectos. |
| 12 | H3 (aditividad < 5 %) falló a 10 °C (5,4 %). El modelo aditivo es aproximado justo donde el *plating* importa más. | Media | Se reporta como fallo en el resumen y en el texto. Aun así, el lazo cerrado funcionó a 10 °C porque el desplazamiento constante y los rasgos de traza absorben parte del sesgo. |
| 13 | En el exploratorio con autocalentamiento (25 °C, modelo concentrado, 3C) el modelo separable falla: R² = 0,39 y WF-CV no completa en ninguna de las 4 condiciones. La conclusión «la forma importa poco» es solo isoterma. | Alta para la aplicación práctica | Se reporta en el texto, la figura, la discusión y la conclusión. Es la extensión teórica más urgente: a(q) debe depender de un estado térmico. |

## C. Comprobaciones hechas

* Resultado de la fase 2 (test): H1 ✔ (5/6), H2 ✔, H3 ✘ a 10 °C y ✔ a 40 °C, H4 ✔ (16/16); exploratorio térmico: WF-CV no completa. Detalle en `results/fase2/RESULTADOS_FASE2.md`; el resumen del artículo da los cuatro.

* Tests: `python -m pytest -q tests` (112, pasan; repetido tras el test de la fase 2).
* Lean: `cd formal && lake build`, sin `sorry`; `#print axioms` muestra solo los tres estándar.
* Cifras: `python paper/check_numbers.py` recalcula todas las macros desde los JSON y falla si alguna está desactualizada o pendiente.
* Código congelado: `sha256sum -c fase2/FROZEN_CODE.sha256`.
