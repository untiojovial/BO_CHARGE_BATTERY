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
