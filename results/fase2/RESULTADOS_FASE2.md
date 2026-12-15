# Fase 2 · Resultados

Generado por `python -m fase2.report` a partir de `results/fase2/*.json`. Hipótesis en [fase2/PROTOCOLO_FASE2.md](../../fase2/PROTOCOLO_FASE2.md).

## 2a · Desarrollo, 25 °C

| T (°C) | térmico | τ/τmín | τ (min) | CC-CV (mAh) | WF-CV | dec-CV | mejor 4-CV | WF-CV vs CC-CV | dec-CV vs CC-CV | mejor 4-CV vs CC-CV | T máx WF-CV (°C) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | isothermal | 1.15 | 22.0 | 49.80 | **49.52** | 48.93 | 49.02 | -0.57 % | -1.74 % | -1.57 % | nan |
| 25 | isothermal | 1.3 | 24.9 | 44.09 | **43.59** | 43.26 | 43.30 | -1.13 % | -1.88 % | -1.79 % | nan |
| 25 | isothermal | 1.6 | 30.6 | 39.19 | **38.44** | 38.38 | 38.38 | -1.92 % | -2.07 % | -2.06 % | nan |
| 25 | isothermal | 2.0 | 38.3 | 35.92 | **35.39** | 35.33 | 35.30 | -1.48 % | -1.64 % | -1.72 % | nan |

* **H1** WF-CV < CC-CV con τ ∈ {1,3; 1,6; 2,0}: 3 de 3 (criterio: ≥ 5 de 6) → exploratorio
* **H2** WF-CV ≤ CC-CV con τ = 1,15: diferencias -0.57 % → exploratorio
* **H3** aditividad 25 °C isothermal: mediana nan % (n = 0, cargas a ±10 % de τ) → exploratorio

## 2b · Desarrollo, 25 °C

| T (°C) | τ/τmín | semilla | geo-ts | ms-bo | ms-rand | mejor observado (cualquier método) |
|---|---|---|---|---|---|---|
| 25 | 1.3 | 0 | **43.54** | 44.74 | 44.23 | 43.23 |
| 25 | 1.3 | 1 | **43.26** | 46.24 | 43.82 | 43.18 |
| 25 | 1.6 | 0 | **38.32** | 39.32 | 39.39 | 38.34 |
| 25 | 1.6 | 1 | **38.57** | 42.12 | 38.80 | 38.31 |

* **H4** geo-ts < ms-bo: gana en 4 de 4; mediana de (ms-bo / geo-ts − 1) = +4.82 %; Wilcoxon unilateral p = 0.0625 → exploratorio
* Frente a ms-rand: mediana de (ms-rand / geo-ts − 1) = +1.44 %
* Cargas solo de tiempo por ejecución (mediana): 110

