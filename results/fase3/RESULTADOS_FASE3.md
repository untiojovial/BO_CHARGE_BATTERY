# Fase 3 · Resultados

Generado por `python -m fase3.report3`. Hipótesis en [fase3/PROTOCOLO_FASE3.md](../../fase3/PROTOCOLO_FASE3.md).

## 3a-fino · margen de la forma (OKane2022)

| variante | T (°C) | τ/τmín | τ (min) | CC-CV | WF-CV | WF-pk-CV | dec-CV | mejor-4-CV | mejor-12-CV | WF-CV vs CC-CV | p (un p) | R² (un p) | R² (p por tramo) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| okane | 10 | 1.3 | 38.1 | 82.996 | 81.466 | 81.579 | 81.587 | 81.628 | **81.199** | -1.84 % | 3.83 | 0.999 | 1.000 |
| okane | 10 | 1.6 | 46.9 | 73.974 | 72.187 | 72.292 | 72.422 | 72.412 | **72.045** | -2.42 % | 3.83 | 0.999 | 1.000 |
| okane | 40 | 1.3 | 17.2 | 24.458 | 24.118 | no completa | 24.009 | 24.044 | **23.927** | -1.39 % | 4.95 | 0.989 | 0.992 |
| okane | 40 | 1.6 | 21.1 | 21.823 | 21.623 | no completa | 21.453 | 21.458 | **21.411** | -0.92 % | 4.95 | 0.989 | 0.992 |

* **H5** mejora de mejor-12-CV sobre la mejor otra familia: 0.33 %, 0.20 %, 0.34 %, 0.19 % → < 1 % en 4 de 4 (criterio ≥ 3 de 4) → **se cumple**
* WF-CV respecto a mejor-12-CV: +0.33 %, +0.20 %, +0.80 %, +0.99 %
* Evaluaciones de la búsqueda fina (mediana): 309; cargas DFN (mediana): 753

## 3a-variantes · otras parametrizaciones del *plating*

| variante | T (°C) | τ/τmín | τ (min) | CC-CV | WF-CV | WF-pk-CV | dec-CV | mejor-4-CV | WF-CV vs CC-CV | p (un p) | R² (un p) | R² (p por tramo) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| slowplating | 10 | 1.15 | 34.4 | 9.981 | 9.825 | 10.021 | **9.798** | 9.804 | -1.56 % | 3.99 | 0.999 | 1.000 |
| slowplating | 10 | 1.3 | 38.9 | 8.853 | **8.663** | 8.815 | 8.673 | 8.676 | -2.14 % | 3.99 | 0.999 | 1.000 |
| slowplating | 10 | 1.6 | 47.9 | 7.854 | **7.629** | 7.667 | 7.661 | 7.651 | -2.87 % | 3.99 | 0.999 | 1.000 |
| slowplating | 10 | 2.0 | 59.9 | 7.140 | **6.944** | 6.954 | 6.966 | 6.963 | -2.74 % | 3.99 | 0.999 | 1.000 |
| slowplating | 40 | 1.15 | 15.3 | 2.842 | 2.812 | no completa | **2.787** | 2.794 | -1.06 % | 5.30 | 0.988 | 0.990 |
| slowplating | 40 | 1.3 | 17.3 | 2.513 | 2.477 | no completa | **2.464** | 2.467 | -1.46 % | 5.30 | 0.988 | 0.990 |
| slowplating | 40 | 1.6 | 21.3 | 2.246 | 2.225 | no completa | **2.205** | 2.206 | -0.93 % | 5.30 | 0.988 | 0.990 |
| slowplating | 40 | 2.0 | 26.6 | 2.092 | 2.120 | no completa | **2.073** | 2.073 | +1.34 % | 5.30 | 0.988 | 0.990 |
| steepplating | 10 | 1.15 | 34.3 | 12.793 | **11.784** | 11.924 | 12.033 | 11.960 | -7.89 % | 6.15 | 0.996 | 1.000 |
| steepplating | 10 | 1.3 | 38.8 | 9.707 | **8.746** | 8.789 | 8.995 | 8.959 | -9.90 % | 6.15 | 0.996 | 1.000 |
| steepplating | 10 | 1.6 | 47.7 | 7.174 | 6.326 | **6.281** | 6.499 | 6.404 | -11.83 % | 6.15 | 0.996 | 1.000 |
| steepplating | 10 | 2.0 | 59.6 | 5.496 | 4.821 | **4.758** | 4.944 | 4.882 | -12.28 % | 6.15 | 0.996 | 1.000 |
| steepplating | 40 | 1.15 | 15.3 | 3.231 | 3.024 | 3.026 | **3.016** | 3.021 | -6.40 % | 5.66 | 0.992 | 0.997 |
| steepplating | 40 | 1.3 | 17.3 | 2.446 | **2.234** | 2.246 | 2.248 | 2.246 | -8.69 % | 5.66 | 0.992 | 0.997 |
| steepplating | 40 | 1.6 | 21.3 | 1.796 | **1.592** | 1.600 | 1.630 | 1.620 | -11.35 % | 5.66 | 0.992 | 0.997 |
| steepplating | 40 | 2.0 | 26.6 | 1.395 | **1.261** | 1.271 | 1.290 | 1.287 | -9.62 % | 5.66 | 0.992 | 0.997 |

* **H6a** (slowplating) WF-CV < CC-CV con τ ≥ 1,3: 5 de 6 (criterio ≥ 5 de 6) → **se cumple**
  * dispersión entre WF-CV, dec-CV y mejor-4-CV: hasta 2.2 %; mejor forma frente a CC-CV: 0.9–2.9 %
* **H6b** (steepplating) WF-CV < CC-CV con τ ≥ 1,3: 6 de 6 (criterio ≥ 5 de 6) → **se cumple**
  * dispersión entre WF-CV, dec-CV y mejor-4-CV: hasta 2.8 %; mejor forma frente a CC-CV: 6.7–13.4 %

* **H7** WF-pk-CV < WF-CV en 2 de 24 condiciones (criterio ≥ 16 de 24); mediana +0.36 % → **no se cumple**

### WF-pk-CV en las condiciones restantes de la fase 2

| variante | T (°C) | τ/τmín | τ (min) | CC-CV | WF-CV | WF-pk-CV | dec-CV | WF-CV vs CC-CV | p (un p) | R² (un p) | R² (p por tramo) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| okane | 10 | 1.15 | 33.7 | 93.104 | 91.725 | 91.817 | **91.700** | -1.48 % | 3.83 | 0.999 | 1.000 |
| okane | 10 | 2.0 | 58.7 | 67.464 | **65.864** | 66.015 | 66.051 | -2.37 % | 3.83 | 0.999 | 1.000 |
| okane | 40 | 1.15 | 15.2 | 27.651 | 27.360 | no completa | **27.151** | -1.05 % | 4.95 | 0.989 | 0.992 |
| okane | 40 | 2.0 | 26.4 | 20.261 | 20.522 | no completa | **20.093** | +1.29 % | 4.95 | 0.989 | 0.992 |

## 3b · rivales más fuertes en el lazo cerrado

| T (°C) | τ/τmín | semilla | geo-ts (fase 2) | ms-bo-ard | wf-bo |
|---|---|---|---|---|---|
| 10 | 1.3 | 0 | 81.62 | 82.27 | 84.58 |
| 10 | 1.3 | 1 | 81.47 | 83.83 | 82.72 |
| 10 | 1.3 | 2 | 82.09 | 83.11 | 83.80 |
| 10 | 1.3 | 3 | 81.70 | 86.81 | 84.11 |
| 10 | 1.6 | 0 | 72.23 | 74.87 | 76.04 |
| 10 | 1.6 | 1 | 72.67 | 74.14 | 72.73 |
| 10 | 1.6 | 2 | 73.05 | 75.07 | 75.17 |
| 10 | 1.6 | 3 | 72.26 | 79.36 | 75.89 |
| 40 | 1.3 | 0 | 24.06 | 25.95 | 24.47 |
| 40 | 1.3 | 1 | 24.01 | 24.59 | 24.17 |
| 40 | 1.3 | 2 | 24.23 | 24.45 | 24.55 |
| 40 | 1.3 | 3 | 24.14 | 26.09 | 26.86 |
| 40 | 1.6 | 0 | 21.44 | 22.11 | 22.37 |
| 40 | 1.6 | 1 | 21.56 | 22.60 | 22.10 |
| 40 | 1.6 | 2 | 21.73 | 22.65 | 22.34 |
| 40 | 1.6 | 3 | 21.46 | 23.37 | 22.67 |

* **H8** geo-ts < ms-bo-ard: gana en 16 de 16; mediana de (ms-bo-ard / geo-ts − 1) = +3.39 %; Wilcoxon unilateral p = 1.5e-05 → **se cumple**
* **H9** geo-ts < wf-bo: gana en 16 de 16; mediana de (wf-bo / geo-ts − 1) = +2.86 %; Wilcoxon unilateral p = 1.5e-05 → **se cumple**

## 3c · de una carga a la vida útil (20 % de pérdida)

| T (°C) | τ/τmín | familia | daño de una carga (mAh) | ciclos hasta 20 % | vida vs CC-CV | daño vs CC-CV | tiempo de carga medio (min) |
|---|---|---|---|---|---|---|---|
| 10 | 1.3 | CC-CV | 83.00 | 12.6 | +0.0 % | +0.0 % | 43.6 |
| 10 | 1.3 | WF-CV | 81.46 | 12.4 | -1.4 % | -1.8 % | 42.2 |
| 10 | 1.3 | dec-CV | 81.58 | 12.5 | -0.4 % | -1.7 % | 42.8 |
| 10 | 1.3 | mejor-4-CV | 81.63 | 12.5 | -0.7 % | -1.6 % | 42.7 |
| 10 | 1.6 | CC-CV | 73.97 | 13.6 | +0.0 % | +0.0 % | 50.8 |
| 10 | 1.6 | WF-CV | 72.19 | 13.6 | -0.2 % | -2.4 % | 48.7 |
| 10 | 1.6 | dec-CV | 72.42 | 13.6 | -0.3 % | -2.1 % | 49.1 |
| 10 | 1.6 | mejor-4-CV | 72.41 | 13.5 | -0.5 % | -2.1 % | 48.8 |
| 40 | 1.3 | CC-CV | 24.46 | 36.0 | +0.0 % | +0.0 % | 19.1 |
| 40 | 1.3 | WF-CV | 24.12 | 35.4 | -1.6 % | -1.4 % | 18.4 |
| 40 | 1.3 | dec-CV | 24.01 | 35.8 | -0.4 % | -1.8 % | 18.7 |
| 40 | 1.3 | mejor-4-CV | 24.04 | 35.8 | -0.5 % | -1.7 % | 18.7 |
| 40 | 1.6 | CC-CV | 21.82 | 38.2 | +0.0 % | +0.0 % | 22.4 |
| 40 | 1.6 | WF-CV | 21.62 | 38.2 | -0.0 % | -0.9 % | 21.9 |
| 40 | 1.6 | dec-CV | 21.45 | 38.1 | -0.2 % | -1.7 % | 21.7 |
| 40 | 1.6 | mejor-4-CV | 21.46 | 38.2 | -0.1 % | -1.7 % | 21.7 |

* **H10** τ de Kendall por condición: -0.67, -0.33, 0.00, -1.00; media -0.50 (criterio ≥ 0,5) → **no se cumple**

## 3d · celdas reales (Attia et al. 2020)

Entrenamiento: 185 celdas, 107 protocolos (predicciones tempranas). Modelo separable: p = 3.50.

| protocolo (C1-C2-C3-C4) | vida observada (media ± DE) | separable | gp | quad | Attia (CLO) |
|---|---|---|---|---|---|
| 3.6-6-5.6-4.75 | 755 ± 103 | 1082 | 1104 | 1137 | 1103 |
| 4.4-5.6-5.2-4.25 | 884 ± 169 | 1173 | 1148 | 1160 | 1174 |
| 4.8-5.2-5.2-4.16 | 890 ± 114 | 1177 | 1139 | 1144 | 1185 |
| 5.2-5.2-4.8-4.16 | 912 ± 150 | 1148 | 1100 | 1122 | 1183 |
| 6-5.6-4.4-3.83 | 880 ± 109 | 1021 | 961 | 1019 | 954 |
| 7-4.8-4.8-3.65 | 870 ± 89 | 891 | 839 | 914 | 876 |
| 8-4.4-4.4-3.94 | 702 ± 65 | 741 | 794 | 770 | 818 |
| 8-6-4.8-3.00 | 584 ± 77 | 689 | 662 | 714 | 775 |
| 8-7-5.2-2.68 | 496 ± 63 | 624 | 632 | 586 | 648 |

| modelo | ρ Spearman | r Pearson | p permutación | RMSE log (LOPO, entrenamiento) |
|---|---|---|---|---|
| separable | 0.90 | 0.88 | 0.00101 | 0.124 |
| gp | 0.80 | 0.83 | 0.00691 | 0.124 |
| quad | 0.80 | 0.87 | 0.00691 | 0.123 |
| attia | 0.93 | 0.82 | 0.000375 | — |

* **HA** ρ = 0.90, p = 0.00101 → **se cumple**
* Water-filling del modelo ajustado: 4.55-5.12-5.23-4.41 C, vida predicha 1186 (mejor protocolo de validación según el modelo: 1177; mejor de Attia 4,8-5,2-5,2-4,16: 1177)
* DE entre celdas del mismo protocolo: 110 ciclos; rango de las medias de los 5 mejores: 870–912; de los 9: 496–912

