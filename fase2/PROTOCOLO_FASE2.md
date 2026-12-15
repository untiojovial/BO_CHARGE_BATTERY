# Fase 2 · Protocolo congelado del test

*Redactado antes de ejecutar ninguna condición de test. El commit que contiene este archivo y `fase2/FROZEN_CODE.sha256` fija el código y las decisiones. Toda desviación posterior se anota en la sección 7 con su motivo.*

## 1. Pregunta

¿La estructura **water-filling + fase CV** (WF-CV, docs/teoria.md §6), calculada solo con 10 cargas CC de sondeo, carga con menos daño que la CC-CV estándar al mismo tiempo de carga? ¿Y el aprendizaje en lazo cerrado de a(q) (geocharge) encuentra mejores protocolos que la BO sobre protocolos de 4 escalones con el mismo número de mediciones de daño?

## 2. Simulador y condiciones

* DFN de PyBaMM 26.12 con *plating* irreversible y SEI limitado por difusión de disolvente, parámetros OKane2022 (LG M50, 5 Ah). Carga del 10 al 70 % de SOC, $V_{\max}=4{,}2$ V, cargador limitado a 6C. Daño = capacidad perdida por *plating* + SEI en una carga [mAh].
* **Desarrollo (ya ejecutado, solo para depurar):** 25 °C isotermo.
* **Test (confirmatorio):** 10 °C y 40 °C, isotermo.
* **Exploratorio (no confirmatorio):** 25 °C con modelo térmico concentrado y cargador limitado a 3C. Sin límite de temperatura, la CC-CV a 6C calienta la celda por encima de 130 °C (comprobado en desarrollo), y añadir ese límite sería otra restricción de estado no prevista en la teoría.
* Tiempo de carga: τ = estiramiento × tiempo de la CC-CV al límite del cargador, con estiramientos {1,15; 1,3; 1,6; 2,0} en 2a y {1,3; 1,6} en 2b.

## 3. Estudio 2a: estructura (determinista)

Para cada condición y τ, todas las familias se ejecutan con la pinza CV y se ajustan al tiempo τ por bisección de una escala (el daño se interpola en τ entre las dos cargas que lo encierran):

| Familia | Corriente planificada en la celda k |
|---|---|
| `cccv` | CC a x C hasta 4,2 V, luego CV |
| `wf_cv` | x · a_k^(−1/p), con a y p ajustados a las 10 cargas CC de sondeo |
| `dec_cv` | x · (1,5 − q_k) |
| `best4_cv` | 4 ventanas de SOC a x · f_w, con f buscada por Nelder-Mead en el DFN (25 evaluaciones, cada una con su bisección) |

**Hipótesis confirmatorias (2a):**
* **H1.** Con τ ∈ {1,3; 1,6; 2,0} × mínimo, `wf_cv` daña menos que `cccv` en al menos 5 de los 6 pares (condición, τ) del test.
* **H2.** Con τ = 1,15 × mínimo, `wf_cv` no daña más que `cccv` en ninguna de las 2 condiciones de test. Es la condición en la que el water-filling sin CV fallaba en la fase 1.
* **H3 (aditividad).** En las cargas `wf_cv` cuyo tiempo está a ±10 % de τ, la mediana del error relativo |predicción − simulación| / simulación del modelo b + Σ a_k F_k(p), con las características exactas de la traza, es < 5 % en cada condición. Se excluyen los extremos de la bisección (hasta 0,1C, con cargas de horas), porque quedan muy fuera del rango de los sondeos: en desarrollo daban errores de hasta el 56 %.

Se reportan también, sin hipótesis direccional, `dec_cv` y `best4_cv`, y la diferencia relativa de daño de cada familia frente a `cccv`.

## 4. Estudio 2b: aprendizaje en lazo cerrado

Presupuesto de **10 mediciones de daño** con ruido multiplicativo log-normal del 2 % (variabilidad entre celdas). Las 4 primeras son formas aleatorias de 4 ventanas, comunes a todos los métodos con la misma semilla. Las cargas solo para medir el tiempo no cuentan en el presupuesto, pero se registran.

* `geo-ts`: geocharge con término constante, características de la traza, rejilla p ∈ {1,5; …; 6}, muestreo de Thompson; la recomendación es el water-filling de la media posterior.
* `ms-bo`: GP Matérn 5/2 sobre el log-daño en las 3 razones logarítmicas de la forma de 4 ventanas, EI sobre 2000 candidatos; la recomendación es la forma evaluada con menor media posterior.
* `ms-rand`: formas aleatorias; la recomendación es la mejor observada.

Puntuación: daño sin ruido, a tiempo τ, del protocolo recomendado. Semillas 0–3, τ ∈ {1,3; 1,6} × mínimo, en las 2 condiciones de test (16 pares por método).

**Hipótesis confirmatoria (2b):**
* **H4.** El daño de la recomendación de `geo-ts` es menor que el de `ms-bo` en los pares (condición, τ, semilla): prueba de Wilcoxon de rangos con signo unilateral, α = 0,05, sobre las 16 diferencias pareadas. Se reportan también la proporción de victorias y la mediana de la diferencia relativa.

## 5. Lo que mostró el desarrollo (25 °C, ya visto antes de congelar)

* 2a: WF-CV dañó menos que CC-CV en los 4 tiempos (−0,6 % a −1,9 %), incluido ×1,15. Los perfiles decreciente-CV y mejor-4-CV quedaron entre 0,05 y 0,6 puntos por delante de WF-CV. No se ha cambiado nada para favorecer a WF-CV.
* 2b: en 4 pares (τ ∈ {1,3; 1,6} × semillas 0–1), `geo-ts` recomendó protocolos con menos daño que `ms-bo` en los 4 (mediana +4,8 % para ms-bo) y que `ms-rand` (+1,4 %). Cada ejecución usó una mediana de 110 cargas solo de tiempo. El desarrollo solo sirvió para comprobar que el código corre de principio a fin; no se ajustó ningún parámetro con él.

## 6. Análisis

`fase2/report.py` produce todas las cifras desde los JSON de `results/fase2/`. No se excluye ningún resultado. Una carga que no completa (no debería ocurrir con la pinza CV) cuenta como fallo del método que la propuso.

## 7. Lo que no se afirmará

El DFN con OKane2022 es un modelo, no una celda. Ningún resultado se presentará como validación experimental. Las cifras de daño son de una carga, no de vida útil.

## 8. Desviaciones

**Desviación 1 (15 de diciembre de 2026, tras el primer intento de test).** El primer intento (commit `860e895`) se detuvo con un error en la condición de 40 °C de 2a: el ajuste por mínimos cuadrados sin restricciones de ψ = b + a·I^(p−1) dio a < 0 en el último tramo de SOC (al que llegan pocas cargas de sondeo), y la corriente planificada a^(−1/p) resultó NaN. Antes del error se completaron y se vieron las 4 condiciones de 2a a 10 °C: WF-CV dañó menos que CC-CV en las cuatro (−1,1 % a −1,9 %); el log se conserva en `results/fase2/test_attempt1_failed.txt`. Cambio aplicado únicamente en `fase2/dfn.py: fit_power_law`: (i) mínimos cuadrados no negativos para (b, a); (ii) un tramo alcanzado por menos de 3 velocidades de sondeo toma el a del tramo más cercano con al menos 3; (iii) a ≥ 10⁻⁶ · max a. El cambio afecta a WF-CV en 2a (también a 10 °C, cuyos resultados se recalculan); no afecta a 2b, que no usa este ajuste. Hipótesis, condiciones y análisis no cambian. El código se vuelve a congelar en el commit que añade esta nota y se repite el test completo.
