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
| [`results/RESULTADOS.md`](results/RESULTADOS.md) | Tablas del estudio sintético y del piloto |
| [`fase2/`](fase2/) | Fase 2 confirmatoria: WF-CV con fase CV, lazo cerrado sobre el DFN, [protocolo congelado](fase2/PROTOCOLO_FASE2.md) y hashes SHA-256 |
| [`results/fase2/RESULTADOS_FASE2.md`](results/fase2/RESULTADOS_FASE2.md) | Resultados de la fase 2 (desarrollo y test) |
| [`paper/`](paper/) | Manuscrito (`main.pdf`), figuras y cifras generadas desde los JSON; material de envío en `paper/submission/` |
| [`REVISION.md`](REVISION.md) | Revisión adversarial y lo que falta decidir antes de enviar |
| [`ANALISIS_E_IDEAS.md`](ANALISIS_E_IDEAS.md) | Análisis de los repositorios y las ocho líneas de investigación |

## Reproducir

```bash
python3 -m pip install numpy scipy pytest pybamm
python3 -m pytest -q tests                                   # 112 tests
OMP_NUM_THREADS=1 python3 -m experiments.synthetic --tasks 30 --budget 16 --out results/synthetic.json
OMP_NUM_THREADS=1 python3 -m experiments.pybamm_pilot --temps 10 25 40 --out results/pybamm_pilot.json
python3 -m experiments.summarize
bash fase2/run_test.sh                                       # fase 2 (comprueba los hashes; ~4 h con 4 núcleos)
PYTHONPATH=. python3 -m fase2.report
python3 paper/make_macros.py && PYTHONPATH=. python3 paper/make_figures.py && python3 paper/check_numbers.py
cd paper && latexmk -pdf main.tex && cd ..
cd formal && lake build                                      # Lean 4.19.0 + Mathlib v4.19.0
```

## Resultados ([fase 1](results/RESULTADOS.md), [fase 2](results/fase2/RESULTADOS_FASE2.md))

* **Teoría verificada:** cota de Hölder, su igualdad y optimalidad del water-filling demostradas en Lean (sin `sorry`).
* **Sintético:** regret mediano de 1,2–2,0 % frente a 3,9–4,6 % de la BO sobre protocolos de 4 escalones, con 16 experimentos (gana en el 67–93 % de las tareas).
* **Piloto DFN (exploratorio):** la aditividad se cumple (error mediano 3,5 %). Sin fase CV, con el tiempo más ajustado manda el límite de voltaje y la CC-CV gana.
* **Fase 2, test prerregistrado (10 y 40 °C, DFN):**
  * H1 ✔ WF-CV (water-filling + fase CV) daña menos que la CC-CV al mismo tiempo en 5 de 6 casos (hasta −2,4 %); la excepción es 40 °C con el presupuesto más holgado (+1,3 %).
  * H2 ✔ con el tiempo más ajustado ya no pierde: −1,5 % y −1,1 %.
  * H3 ✘/✔ aditividad: error mediano 5,4 % a 10 °C (umbral 5 %, no se cumple) y 4,2 % a 40 °C.
  * H4 ✔ aprendiendo a(q) con 10 medidas de daño, geocharge gana a la BO de 4 tramos en 16 de 16 ejecuciones (mediana 3,6 %, Wilcoxon p = 1,5·10⁻⁵) y queda a un 0,2 % (mediana) de la mejor forma encontrada con cientos de simulaciones.
  * Hallazgo de fondo (isotermo): a tiempo igual, la forma del protocolo cambia el daño de una carga como mucho un 2–3 %; la temperatura lo cambia unas 3 veces y el tiempo de carga un ~28 %.
  * Exploratorio con autocalentamiento (25 °C, modelo térmico concentrado, 3C): cargar más despacio daña *más* (+44 % de 1,15 a 2 τmín, coherente con que una carga lenta calienta menos la celda y favorece el *plating*); el modelo separable falla (R² = 0,39) y WF-CV no completa a tiempo. Aquí la forma sí pesa más: la mejor de 4 tramos gana a la CC-CV un 2–6 %. Añadir un estado térmico a la teoría es la extensión más importante.
  * Una desviación del protocolo (ajuste NNLS tras un fallo numérico a 40 °C) está documentada en [`fase2/PROTOCOLO_FASE2.md`](fase2/PROTOCOLO_FASE2.md).

## Estado

Manuscrito completo en [`paper/main.pdf`](paper/main.pdf) (formato *Applied Energy*). No se ha enviado: antes, el autor debe resolver los puntos bloqueantes de [`REVISION.md`](REVISION.md) (correo y afiliación, declaración de IA, revista, fusionar esta rama en `main`, verificar bibliografía y prioridad).
