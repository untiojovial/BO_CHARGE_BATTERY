# BO_CHARGE_BATTERY · geocharge

**Carga rápida óptima como *water-filling* en el dominio del estado de carga: forma cerrada, cota inferior certificada, verificación formal en Lean 4 y optimización bayesiana sobre la función de daño a(q).**

Si la degradación avanza a una tasa $a(q)\,I^p$ ($p>1$) y la carga se describe por el tiempo por unidad de carga $s(q)=1/I$, el problema «cargar en un tiempo τ con el mínimo daño» es convexo y su solución es

$$I^\star(q)=\min\Big\{u(q),\;\frac{a(q)^{-1/p}}{c}\Big\},$$

donde $u(q)$ es el límite físico de corriente y $c$ el único nivel que cumple el tiempo τ. Ningún protocolo de duración τ puede bajar de $\Lambda^p/\tau^{p-1}$, con $\Lambda=\int a^{1/p}\,dq$ (longitud termodinámica). Teoría y demostraciones: [docs/teoria.md](docs/teoria.md).

Como cada experimento de carga mide un **funcional lineal** de $a(q)$, un proceso gaussiano sobre $a$ es conjugado, y la BO aprende una función de una variable en lugar de explorar el espacio de protocolos multipaso.

## Contenido

| Ruta | Qué es |
|---|---|
| [`geocharge/waterfill.py`](geocharge/waterfill.py) | Solución exacta $O(n\log n)$, cota de Hölder, frontera de Pareto, resolvedor general para costes separables convexos (varios mecanismos, umbrales de *plating*) |
| [`geocharge/model.py`](geocharge/model.py) | GP sobre $a(q)$ con observaciones lineales y promediado bayesiano sobre $p$ |
| [`geocharge/design.py`](geocharge/design.py) | Protocolo de Bayes, *knowledge gradient* (no negativo por concavidad) y certificado de regret |
| [`formal/GeoCharge.lean`](formal/GeoCharge.lean) | Proposiciones 1 y 2 verificadas en Lean 4.19 + Mathlib |
| [`experiments/synthetic.py`](experiments/synthetic.py) | Estudio sintético: geocharge frente a BO sobre protocolos de 4 escalones (estilo Attia 2020) |
| [`experiments/pybamm_pilot.py`](experiments/pybamm_pilot.py) | Piloto físico con DFN (PyBaMM, *plating* irreversible + SEI, LG M50) |
| [`results/RESULTADOS.md`](results/RESULTADOS.md) | Tablas de ambos estudios |
| [`ANALISIS_E_IDEAS.md`](ANALISIS_E_IDEAS.md) | Análisis de los repositorios y las ocho líneas de investigación |

## Reproducir

```bash
python3 -m pip install numpy scipy pytest pybamm
python3 -m pytest -q tests                                   # 111 tests
OMP_NUM_THREADS=1 python3 -m experiments.synthetic --tasks 30 --budget 16 --out results/synthetic.json
OMP_NUM_THREADS=1 python3 -m experiments.pybamm_pilot --temps 10 25 40 --out results/pybamm_pilot.json
python3 -m experiments.summarize
cd formal && lake build                                      # Lean 4.19.0 + Mathlib v4.19.0
```

## Resultados hasta ahora ([detalle](results/RESULTADOS.md))

* **Teoría verificada:** cota de Hölder, su igualdad y optimalidad del water-filling demostradas en Lean (sin `sorry`).
* **Sintético:** regret mediano de 1,2–2,0 % frente a 3,9–4,6 % de la BO sobre protocolos de 4 escalones, con 16 experimentos (gana en el 67–93 % de las tareas).
* **DFN (PyBaMM):** la aditividad se cumple (error ~3–4 %). Con holgura de tiempo, el water-filling daña menos que la CC-CV en 8 de 9 casos, pero solo un 0,3–2,5 %, y un perfil decreciente simple rinde igual. Con el tiempo más ajustado manda el límite de voltaje y la CC-CV gana. Siguiente paso: tratar el voltaje como restricción de estado.

## Estado

Fase exploratoria: nada está prerregistrado todavía. Los dos estudios sirven para decidir si merece la pena congelar un protocolo confirmatorio. Antes de enviar nada hay que repetir la revisión de prioridad bibliográfica (véase la sección 5 de la teoría).
