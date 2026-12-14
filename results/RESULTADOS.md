# Resultados

Generado por `python -m experiments.summarize`.

## Estudio sintético (`experiments/synthetic.py`)

Presupuesto 16 experimentos (4 iniciales comunes), ruido multiplicativo 5 %. Regret relativo del protocolo recomendado, en %. * = referencia que usa la ley verdadera.

| Régimen | Mundo | n | geocharge + KG | geocharge + Thompson | BO 4 escalones (EI) | 4 escalones aleatorios | límite + holgura uniforme (sin aprender) | mejor 4 escalones* | KG mejor que BO-4 (pareado) | p Wilcoxon |
|---|---|---|---|---|---|---|---|---|---|---|
| tight | spec | 30 | 2.02 (2.20) | 1.60 (2.50) | 4.09 (4.34) | 2.96 (3.88) | 2.81 (3.54) | 1.24 (1.45) | 67% | 1.9e-03 |
| tight | misspec | 30 | 1.47 (2.36) | 1.96 (2.21) | 3.91 (4.33) | 3.76 (4.19) | 3.77 (4.22) | 1.36 (1.49) | 83% | 3.1e-04 |
| slack | spec | 30 | 1.39 (2.02) | 1.55 (2.01) | 4.42 (5.24) | 6.51 (7.39) | 3.53 (4.35) | 1.23 (1.33) | 93% | 1.0e-06 |
| slack | misspec | 30 | 1.19 (2.36) | 1.55 (1.68) | 4.63 (5.64) | 7.18 (8.04) | 4.51 (4.85) | 1.11 (1.20) | 87% | 2.6e-04 |

Celdas: mediana (media).

## Piloto físico DFN (`experiments/pybamm_pilot.py`)

**10 °C** · ajuste ψ = b + a·I^(p−1) con p común = 3.83 (R² = 0.9989; p por celda 2.38–5.32). Aditividad en 12 protocolos aleatorios: error relativo mediano 2.9 % (máx. 9.0 %). Tiempo mínimo factible 32.7 min.

| Tiempo (× mínimo) | min | C media | Water-filling (sim.) | CC-CV mismo tiempo | Decreciente | Mejor 4 escalones (búsqueda DFN) | CC | Reducción vs CC-CV: total / controlable |
|---|---|---|---|---|---|---|---|---|
| ×1.1 | 36.0 | 1.00 | **no completa** (4) | 86.91 | no completa | no completa (60 sim.) | no completa | — |
| ×1.3 | 42.5 | 0.85 | **76.53** (1) | 77.68 | 76.42 | 79.00 (60 sim.) | no completa | 1.5 % / 6 % |
| ×1.6 | 52.3 | 0.69 | **68.80** (1) | 70.59 | 68.99 | 69.33 (60 sim.) | no completa | 2.5 % / 16 % |
| ×2.0 | 65.4 | 0.55 | **63.81** (1) | 64.92 | 63.71 | 63.54 (60 sim.) | 64.90 | 1.7 % / 21 % |

**25 °C** · ajuste ψ = b + a·I^(p−1) con p común = 4.09 (R² = 0.9977; p por celda 3.32–6.32). Aditividad en 12 protocolos aleatorios: error relativo mediano 4.4 % (máx. 9.2 %). Tiempo mínimo factible 22.0 min.

| Tiempo (× mínimo) | min | C media | Water-filling (sim.) | CC-CV mismo tiempo | Decreciente | Mejor 4 escalones (búsqueda DFN) | CC | Reducción vs CC-CV: total / controlable |
|---|---|---|---|---|---|---|---|---|
| ×1.1 | 24.2 | 1.49 | **46.78** (1) | 45.03 | 45.06 | no completa (60 sim.) | no completa | -3.9 % / -13 % |
| ×1.3 | 28.6 | 1.26 | **39.98** (1) | 40.48 | 39.78 | 41.43 (60 sim.) | no completa | 1.3 % / 5 % |
| ×1.6 | 35.2 | 1.02 | **36.40** (1) | 37.00 | 36.28 | 36.50 (60 sim.) | no completa | 1.6 % / 11 % |
| ×2.0 | 44.0 | 0.82 | **34.27** (1) | 34.46 | 34.07 | 34.05 (60 sim.) | 34.46 | 0.5 % / 6 % |

**40 °C** · ajuste ψ = b + a·I^(p−1) con p común = 4.89 (R² = 0.9909; p por celda 3.3–7.0). Aditividad en 12 protocolos aleatorios: error relativo mediano 2.9 % (máx. 8.0 %). Tiempo mínimo factible 15.0 min.

| Tiempo (× mínimo) | min | C media | Water-filling (sim.) | CC-CV mismo tiempo | Decreciente | Mejor 4 escalones (búsqueda DFN) | CC | Reducción vs CC-CV: total / controlable |
|---|---|---|---|---|---|---|---|---|
| ×1.1 | 16.5 | 2.19 | **26.54** (1) | 25.31 | no completa | no completa (60 sim.) | no completa | -4.9 % / -24 % |
| ×1.3 | 19.4 | 1.85 | **22.61** (1) | 22.67 | 22.47 | 25.20 (60 sim.) | no completa | 0.3 % / 3 % |
| ×1.6 | 23.9 | 1.50 | **20.65** (1) | 20.85 | 20.61 | 20.91 (60 sim.) | no completa | — |
| ×2.0 | 29.9 | 1.20 | **19.80** (1) | 19.74 | 19.70 | 19.81 (60 sim.) | 19.74 | — |

Parte controlable = daño − Σ h·b, el daño que no depende de la corriente según el ajuste de las cargas CC (≈ 60, 31 y 20 mAh a 10, 25 y 40 °C). Es una extrapolación del ajuste: solo se muestra si ambos daños la superan en más de 1,5 mAh; a 40 °C el término b llega a superar el daño simulado. Water-filling: se calcula con las 10 cargas CC de sondeo (comunes a todos los tiempos) y las simulaciones indicadas, que incluyen las reparaciones del límite de voltaje.
Daño = capacidad perdida por *plating* + SEI en una carga 10→70 % [mAh], celda LG M50 (5 Ah), DFN isotermo de PyBaMM con parámetros OKane2022.

## Lectura (exploratoria, 14 de diciembre de 2026)

**Sintético.** Con 16 experimentos, aprender a(q) y cargar con water-filling deja un regret
mediano de 1,2–2,0 %, frente a 3,9–4,6 % de la BO sobre protocolos de 4 escalones (gana en el
67–93 % de las tareas, Wilcoxon p ≤ 2·10⁻³), y se acerca al mejor protocolo de 4 escalones
posible conociendo la ley verdadera (1,1–1,4 %). Se mantiene cuando el modelo está mal
especificado (umbral de *plating* + término SEI). La BO de 4 escalones no supera a elegir el mejor
de 16 protocolos aleatorios con poca holgura; es un comparador honesto pero mejorable.

**DFN.**
1. *Aditividad sin memoria:* el daño de protocolos aleatorios se predice desde cargas CC con un
   error mediano del 3–4 % (máx. 9 %). El supuesto central se sostiene en el modelo isotermo.
2. *Ley de potencia:* ψ = b + a·I^(p−1) ajusta con R² ≥ 0,99, con p común de 3,8 a 4,9, pero el
   exponente por celda varía (2,4–7,0). Un p común es una aproximación.
3. *Comparación a igual tiempo:* con holgura (×1,3–×2,0), el water-filling daña menos que la CC-CV
   en 8 de 9 casos, pero por poco (0,3–2,5 % del daño total). Un perfil decreciente sencillo
   (I ∝ 1/(1,5 − q)) gana por décimas en 8 de 9: casi toda la ventaja sobre la CC-CV
   viene de la forma decreciente, y el error del modelo (3–4 %) es mayor que lo que queda por
   ganar. Con 60 simulaciones por tiempo, la búsqueda directa de 4 escalones solo
   lo mejora en 2 de 9 casos (por ≤ 0,3 mAh); el water-filling usa 10 cargas CC comunes.
4. *Sin holgura (×1,1)* manda el límite de voltaje. Aproximarlo por un límite de corriente u(q)
   medido con cargas CC falla: el water-filling no completa a 10 °C y pierde frente a la CC-CV
   a 25 y 40 °C (3,9–4,9 %). La fase CV de la CC-CV aprovecha el límite de voltaje mejor.
5. *Física:* en esta parametrización (OKane2022), la mayor parte del daño de una carga apenas
   depende de la forma del protocolo. La temperatura (×3,4 entre 10 y 40 °C al mismo múltiplo de tiempo) y el tiempo de carga
   (−17 % de 42 a 65 min a 10 °C) pesan mucho más que la forma.

**Qué implica.** La parte matemática está verificada (Lean) y la BO sobre a(q) es claramente más
eficiente que la BO en el espacio de protocolos cuando el modelo se cumple. En la física simulada,
el margen por la forma del protocolo es pequeño. El valor práctico estaría en (i) el límite de
voltaje como restricción de estado (fase de frontera, Pontriaguin) en lugar de u(q), (ii) la
temperatura como segundo estado, y (iii) la frontera tiempo–daño con su precio del tiempo λ, que
sí mueve el daño de forma sustancial.

