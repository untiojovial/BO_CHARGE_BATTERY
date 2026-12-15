# Fase 2 · Resultados

Generado por `python -m fase2.report` a partir de `results/fase2/*.json`. Hipótesis en [fase2/PROTOCOLO_FASE2.md](../../fase2/PROTOCOLO_FASE2.md).

## 2a · Estructura, test (confirmatorio)

| T (°C) | térmico | τ/τmín | τ (min) | CC-CV (mAh) | WF-CV | dec-CV | mejor 4-CV | WF-CV vs CC-CV | dec-CV vs CC-CV | mejor 4-CV vs CC-CV | T máx WF-CV (°C) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | isothermal | 1.15 | 33.7 | 93.10 | **91.72** | 91.69 | 91.79 | -1.48 % | -1.51 % | -1.41 % | 10.0 |
| 10 | isothermal | 1.3 | 38.1 | 83.00 | **81.46** | 81.58 | 81.63 | -1.85 % | -1.70 % | -1.65 % | 10.0 |
| 10 | isothermal | 1.6 | 46.9 | 73.97 | **72.19** | 72.42 | 72.41 | -2.42 % | -2.10 % | -2.11 % | 10.0 |
| 10 | isothermal | 2.0 | 58.7 | 67.46 | **65.86** | 66.05 | 66.04 | -2.37 % | -2.09 % | -2.10 % | 10.0 |
| 40 | isothermal | 1.15 | 15.2 | 27.65 | **27.35** | 27.15 | 27.21 | -1.07 % | -1.82 % | -1.59 % | 40.0 |
| 40 | isothermal | 1.3 | 17.2 | 24.46 | **24.12** | 24.01 | 24.04 | -1.39 % | -1.84 % | -1.70 % | 40.0 |
| 40 | isothermal | 1.6 | 21.1 | 21.82 | **21.62** | 21.45 | 21.46 | -0.92 % | -1.70 % | -1.67 % | 40.0 |
| 40 | isothermal | 2.0 | 26.4 | 20.26 | **20.52** | 20.09 | 20.09 | +1.29 % | -0.83 % | -0.84 % | 40.0 |

* **H1** WF-CV < CC-CV con τ ∈ {1,3; 1,6; 2,0}: 5 de 6 (criterio: ≥ 5 de 6) → **se cumple**
* **H2** WF-CV ≤ CC-CV con τ = 1,15: diferencias -1.48 %, -1.07 % → **se cumple**
* **H3** aditividad 10 °C isothermal: mediana 5.4 % (n = 24, cargas a ±10 % de τ) → **no se cumple**
* **H3** aditividad 40 °C isothermal: mediana 4.2 % (n = 24, cargas a ±10 % de τ) → **se cumple**

## 2b · Lazo cerrado, test (confirmatorio)

| T (°C) | τ/τmín | semilla | geo-ts | ms-bo | ms-rand | mejor observado (cualquier método) |
|---|---|---|---|---|---|---|
| 10 | 1.3 | 0 | **81.62** | 84.20 | 83.22 | 81.41 |
| 10 | 1.3 | 1 | **81.47** | 86.15 | 82.61 | 81.45 |
| 10 | 1.3 | 2 | **82.09** | 82.27 | 86.50 | 81.54 |
| 10 | 1.3 | 3 | **81.70** | 82.19 | 88.03 | 81.35 |
| 10 | 1.6 | 0 | **72.23** | 73.84 | 75.43 | 72.19 |
| 10 | 1.6 | 1 | **72.67** | 79.09 | 73.27 | 72.49 |
| 10 | 1.6 | 2 | **73.05** | 76.05 | 76.51 | 72.36 |
| 10 | 1.6 | 3 | **72.26** | 75.27 | 79.36 | 72.22 |
| 40 | 1.3 | 0 | **24.06** | 24.59 | 24.56 | 23.97 |
| 40 | 1.3 | 1 | **24.01** | 25.85 | 24.29 | 23.98 |
| 40 | 1.3 | 2 | **24.23** | 24.72 | 25.68 | 23.95 |
| 40 | 1.3 | 3 | **24.14** | 24.36 | 26.31 | 23.97 |
| 40 | 1.6 | 0 | **21.44** | 21.94 | 21.95 | 21.42 |
| 40 | 1.6 | 1 | **21.56** | 23.45 | 21.62 | 21.43 |
| 40 | 1.6 | 2 | **21.73** | 22.67 | 22.72 | 21.43 |
| 40 | 1.6 | 3 | **21.46** | 22.35 | 23.51 | 21.44 |

* **H4** geo-ts < ms-bo: gana en 16 de 16; mediana de (ms-bo / geo-ts − 1) = +3.64 %; Wilcoxon unilateral p = 1.53e-05 → **se cumple**
* Frente a ms-rand: mediana de (ms-rand / geo-ts − 1) = +4.48 %
* Cargas solo de tiempo por ejecución (mediana): 110

## 2a · Térmico concentrado, 25 °C, cargador 3C (exploratorio)

| T (°C) | térmico | τ/τmín | τ (min) | CC-CV (mAh) | WF-CV | dec-CV | mejor 4-CV | WF-CV vs CC-CV | dec-CV vs CC-CV | mejor 4-CV vs CC-CV | T máx WF-CV (°C) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | lumped | 1.15 | 13.8 | 10.96 | **no completa** | 10.86 | 10.73 | +nan % | -0.95 % | -2.12 % | nan |
| 25 | lumped | 1.3 | 15.6 | 11.85 | **no completa** | 11.75 | 11.44 | +nan % | -0.91 % | -3.49 % | nan |
| 25 | lumped | 1.6 | 19.2 | 13.63 | **no completa** | 13.45 | 12.93 | +nan % | -1.31 % | -5.16 % | nan |
| 25 | lumped | 2.0 | 24.0 | 15.81 | **no completa** | 15.66 | 14.90 | +nan % | -0.96 % | -5.73 % | nan |

* **H1** WF-CV < CC-CV con τ ∈ {1,3; 1,6; 2,0}: 0 de 3 (criterio: ≥ 5 de 6) → exploratorio
* **H2** WF-CV ≤ CC-CV con τ = 1,15: diferencias +nan % → exploratorio
* **H3** aditividad 25 °C lumped: mediana nan % (n = 0, cargas a ±10 % de τ) → exploratorio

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

