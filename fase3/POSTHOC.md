# Fase 3 · Análisis añadidos después de ver resultados (no prerregistrados)

`PROTOCOLO_FASE3.md` está congelado por SHA-256 y no se modifica. Aquí se anota cada análisis añadido después de ver datos del test, con su motivo. En el artículo se presentan como exploratorios.

## PH1 · Ciclado a igual tiempo en cada ciclo (`fase3/cycles_matched.py`)

**Qué se vio antes.** Los resultados de `cycles_test.json` (H10). Con las corrientes fijadas en la celda nueva, el tiempo de carga crece al envejecer la celda, y crece de forma distinta en cada familia. A 10 °C y τ = 1,3 τmín, CC-CV pasó de 38,1 a 49,2 min (media 43,7) y WF-CV de 38,1 a 47,1 min (media 42,2). La familia que más se alarga carga, de media, más despacio y daña menos por ciclo. Por eso la vida en ciclos deja de comparar protocolos a igual tiempo, que es la pregunta del artículo.

**Qué se hace.** Cada familia se cicla igual que en `cycles.py` (misma tensión de fondo, descansos, descarga con CV y objetivo del 20 %), pero en cada ciclo la escala del protocolo se reajusta a τ desde el estado envejecido. Para ello se usa una búsqueda secante en log(escala) con tolerancia del 0,3 %. Es lo que haría un cargador con un objetivo de tiempo. El resultado se informa junto al prerregistrado, no en su lugar.

**Qué no cambia.** H10 se evalúa como estaba escrita, con `cycles_test.json`.

*Corrección técnica (mismo día):* la primera ejecución de PH1 se detuvo en una condición con un error de PyBaMM: el vector de tiempo no era creciente al encadenar el descanso tras la carga. El descanso arranca ahora desde el último estado de la carga (`last_state`), igual que la descarga. No cambia nada del método, y se repitieron las cuatro condiciones.

*Segunda corrección técnica:* en una condición, la celda envejecida dejó de poder cargar la ventana 10→70 % por debajo de V_max: la fase CV terminaba en C/200 antes de llegar a Q1, así que ninguna carga candidata se completaba. Ahora se acepta la carga más cercana a τ y se cuenta como incompleta (`incomplete_charges`). El estudio prerregistrado (`cycles.py`) tampoco exige que cada ciclo complete la ventana.

*Tercera corrección técnica, que revisa la segunda:* el diagnóstico de la segunda corrección era erróneo. En tres familias de las condiciones ×1,6, a partir del segundo ciclo todas las cargas duraban 0 s y la pérdida dejaba de crecer, hasta agotar los 300 ciclos (vida `nan`). Al reproducirlo se vio la causa real: la descarga, lanzada como experimento separado desde el final del descanso, era rechazada por PyBaMM como inviable («Event exceeded in initial conditions») y la celda se quedaba arriba (descarga acumulada −3,0 Ah, 4,19 V). La carga siguiente terminaba entonces al instante. La primera corrección (descanso en un experimento aparte) fue la que abrió este hueco. Ahora la carga y el descanso de 600 s van en un mismo experimento, como en `cycles.py`, y la descarga arranca de esa solución completa. El tiempo de carga se mide sobre la parte con corriente de carga, también como en `cycles.py`. Además, el script se detiene con un error si una descarga no avanza, para que este fallo no vuelva a pasar en silencio. Se repitieron las cuatro condiciones. La salida defectuosa no se usa, pero se describe aquí: en ×1,3 coincidía con la buena, porque la descarga sí se ejecutó; en ×1,6 daba vida `nan` en las familias afectadas. La regla de la segunda corrección (aceptar la carga más cercana si ninguna completa) se mantiene solo como salvaguarda, y `incomplete_charges` indica si llegó a usarse.

### Resultado de PH1 (ejecución corregida, `results/fase3/cycles_matched.json`)

| T (°C) | τ/τmín | τ (min) | CC-CV | WF-CV | dec-CV | mejor-4-CV | tiempo de carga máx. / τ |
|---|---|---|---|---|---|---|---|
| 10 | 1.3 | 38.1 | 10.89 | 10.98 (+0.8 %) | 10.96 (+0.6 %) | 10.95 (+0.5 %) | 1.130 |
| 10 | 1.6 | 46.9 | 13.11 | 13.30 (+1.4 %) | 13.26 (+1.1 %) | 13.26 (+1.1 %) | 1.003 |
| 40 | 1.3 | 17.2 | 32.92 | 33.33 (+1.2 %) | 33.15 (+0.7 %) | 33.12 (+0.6 %) | 1.100 |
| 40 | 1.6 | 21.1 | 37.55 | 37.80 (+0.7 %) | 37.83 (+0.8 %) | 37.83 (+0.8 %) | 1.003 |

Ciclos hasta el 20 % de pérdida. Con el tiempo reajustado en cada ciclo, las tres formas viven más que CC-CV en las 12 comparaciones (+0,5 a +1,4 %). Ninguna carga quedó incompleta. Con ×1,3, en los últimos ciclos ninguna familia podía cumplir τ: todas cargaban al límite de 6C y tardaban hasta un 13 % más que τ, todas por igual. Con ×1,6, el tiempo se cumplió con un margen del 0,3 %. Es un análisis *post hoc*: no cambia el veredicto de H10, que se mantiene como fallido.
