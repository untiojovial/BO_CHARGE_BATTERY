# Fase 3 · Análisis añadidos después de ver resultados (no prerregistrados)

`PROTOCOLO_FASE3.md` está congelado por SHA-256 y no se modifica. Aquí se anota cada análisis añadido después de ver datos del test, con su motivo. En el artículo se presentan como exploratorios.

## PH1 · Ciclado a igual tiempo en cada ciclo (`fase3/cycles_matched.py`)

**Qué se vio antes.** Los resultados de `cycles_test.json` (H10). Con las corrientes fijadas en la celda nueva, el tiempo de carga crece al envejecer la celda, y crece de forma distinta en cada familia. A 10 °C y τ = 1,3 τmín, CC-CV pasó de 38,1 a 49,2 min (media 43,7) y WF-CV de 38,1 a 47,1 min (media 42,2). La familia que más se alarga carga, de media, más despacio y daña menos por ciclo. Por eso la vida en ciclos deja de comparar protocolos a igual tiempo, que es la pregunta del artículo.

**Qué se hace.** Cada familia se cicla igual que en `cycles.py` (misma tensión de fondo, descansos, descarga con CV y objetivo del 20 %), pero en cada ciclo la escala del protocolo se reajusta a τ desde el estado envejecido. Para ello se usa una búsqueda secante en log(escala) con tolerancia del 0,3 %. Es lo que haría un cargador con un objetivo de tiempo. El resultado se informa junto al prerregistrado, no en su lugar.

**Qué no cambia.** H10 se evalúa como estaba escrita, con `cycles_test.json`.

*Corrección técnica (mismo día):* la primera ejecución de PH1 se detuvo en una condición con un error de PyBaMM: el vector de tiempo no era creciente al encadenar el descanso tras la carga. El descanso arranca ahora desde el último estado de la carga (`last_state`), igual que la descarga. No cambia nada del método, y se repitieron las cuatro condiciones.

*Segunda corrección técnica:* en una condición, la celda envejecida dejó de poder cargar la ventana 10→70 % por debajo de V_max: la fase CV terminaba en C/200 antes de llegar a Q1, así que ninguna carga candidata se completaba. Ahora se acepta la carga más cercana a τ y se cuenta como incompleta (`incomplete_charges`). El estudio prerregistrado (`cycles.py`) tampoco exige que cada ciclo complete la ventana.
