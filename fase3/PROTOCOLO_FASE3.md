# Fase 3 · Robustez: protocolo congelado

*Escrito el 15 de diciembre de 2026, después de ver los resultados de la fase 2 y antes de ejecutar las condiciones de test de la fase 3. El código se congela por SHA-256 en `fase3/FROZEN_CODE.sha256` en el commit que añade este archivo.*

## 1. Motivo

La fase 3 no estaba prevista. Responde a las críticas previsibles de la revisión adversarial (`REVISION.md`):

| Crítica | Estudio |
|---|---|
| No hay celdas reales | 3d: el modelo separable sobre los datos públicos de Attia *et al.* (2020) |
| No se compara con control óptimo numérico | 3a-fino: búsqueda directa CMA-ES sobre los 12 tramos (con fase CV) en el DFN |
| La BO de comparación es débil y la ventaja puede ser estructural | 3b: BO con ARD y BO sobre una familia suave de formas que contiene las de iso-daño |
| La conclusión depende de OKane2022, donde casi todo el daño no depende de la corriente | 3a-variantes: dos parametrizaciones del *plating* |
| Un único exponente p | 3a: water-filling con p por tramo (WF-pk-CV) |
| Daño de una carga, no vida útil | 3c: ciclos hasta perder el 20 % de la capacidad nominal, con realimentación de la degradación |

Todo es exploratorio en su motivación (se diseñó después de ver la fase 2), pero las hipótesis y el análisis se fijan aquí antes de ver los datos de test.

## 2. Condiciones de test

* **3a-fino** (`structure3`, variante `okane`): 10 y 40 °C × τ/τmín ∈ {1,3; 1,6}. Familias CC-CV, WF-CV, WF-pk-CV, decreciente-CV, mejor-4-CV (Nelder–Mead, 25 evaluaciones, como en la fase 2) y mejor-12-CV (CMA-ES, 300 evaluaciones, σ₀ = 0,15 en log, empezando en la mejor de las anteriores; la forma final se vuelve a ajustar al tiempo con el mismo método que las demás).
* **3a-pk** (`structure3`, `okane`): 10 y 40 °C × τ/τmín ∈ {1,15; 2,0}, sin búsquedas, para tener WF-pk-CV en las 8 condiciones de la fase 2.
* **3a-variantes** (`structure3`, `slowplating` y `steepplating`): 10 y 40 °C × τ/τmín ∈ {1,15; 1,3; 1,6; 2,0}; familias CC-CV, WF-CV, WF-pk-CV, decreciente-CV, mejor-4-CV.
* **3b** (`loop3`): 10 y 40 °C × τ/τmín ∈ {1,3; 1,6} × semillas 0–3; métodos `ms-bo-ard` y `wf-bo`, presupuesto 10, ruido 2 %. Se comparan con `geo-ts` de `results/fase2/loop_test.json` (mismas semillas; `geo-ts` es determinista dada la semilla).
* **3c** (`cycles`): 10 y 40 °C × τ/τmín ∈ {1,3; 1,6}; las cuatro familias de la fase 2a, ajustadas a τ en celda nueva y cicladas hasta perder el 20 % de la capacidad nominal (o 300 ciclos).
* **3d** (`attia`): entrenamiento con las 185 predicciones tempranas de las 4 rondas; validación con las vidas observadas de los 9 protocolos de validación (5 celdas cada uno).

## 3. Hipótesis

* **H5 (margen de la forma).** En al menos 3 de las 4 condiciones de 3a-fino, mejor-12-CV daña menos de un 1 % menos que la mejor de las otras cinco familias.
* **H6a / H6b (robustez de H1).** Con `slowplating` (H6a) y con `steepplating` (H6b), WF-CV daña menos que CC-CV en al menos 5 de las 6 condiciones con τ ≥ 1,3 τmín.
* **H7 (p por tramo).** WF-pk-CV daña menos que WF-CV en al menos 16 de las 24 condiciones en que ambas se ejecutan (8 `okane` + 16 de variantes).
* **H8.** `geo-ts` recomienda protocolos con menos daño que `ms-bo-ard`: Wilcoxon unilateral pareado sobre 16 pares, α = 0,05.
* **H9.** `geo-ts` recomienda protocolos con menos daño que `wf-bo`: igual que H8.
* **H10 (de una carga a la vida).** La media, sobre las 4 condiciones de 3c, de la τ de Kendall entre el daño de una carga y el inverso de los ciclos hasta el 20 % de pérdida (dentro de cada condición, 4 familias) es al menos 0,5.
* **HA (celdas reales).** La predicción del modelo separable, ajustado solo con las predicciones tempranas, se correlaciona positivamente con la vida media observada de los 9 protocolos de validación: ρ de Spearman > 0 con p de permutación exacta unilateral < 0,05.

Se informará además, sin hipótesis: la distancia de WF-CV a mejor-12-CV; la dispersión entre formas con las variantes; la vida relativa de cada familia en 3c; para 3d, ρ y r de los modelos `gp`, `quad` y de las estimaciones publicadas de Attia, el error de validación cruzada dejando fuera un protocolo, el protocolo de water-filling del modelo ajustado y su vida predicha, y la dispersión entre protocolos frente a la variabilidad entre celdas.

## 4. Lo que se vio antes de congelar (transparencia)

* Pruebas de humo a 25 °C (temperatura de desarrollo): `structure3` (`steepplating` y `okane`, τ = 1,3, búsqueda fina corta), `loop3` (presupuesto 6, semilla 0) y `cycles` (τ = 1,3, fila de desarrollo de la fase 2).
* Para elegir las variantes se ejecutaron cargas CC sueltas (0,5–5C) a 10 y 40 °C con varias modificaciones del *plating* y del SEI; no se comparó ningún protocolo con ellas.
* Datos de Attia: al inspeccionar los archivos se vieron las vidas de validación (están publicadas en su artículo). Con los datos de entrenamiento solo se comprobó que se leen y que los ajustes se ejecutan; no se calculó ninguna métrica.

## 5. Análisis

`fase3/report3.py` produce todas las cifras desde los JSON de `results/fase3/`. No se excluye ningún resultado. Una carga que no completa cuenta como fallo de la familia o del método. Si mejor-12-CV no completa, H5 se evalúa con las condiciones restantes y se informa.

## 6. Desviaciones

Ninguna por ahora.
