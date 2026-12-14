# BO_CHARGE_BATTERY · Análisis del ecosistema y líneas matemáticas para carga de baterías

*14 de diciembre de 2026. Documento de partida; las afirmaciones de novedad son provisionales hasta hacer la revisión de prioridad bibliográfica (una «Fase 0» como la de PRISM-BO).*

## 1. Qué hay en tus repositorios

Revisé los proyectos de optimización bayesiana (BO). `BO_CHARGE_BATTERY` y `BO_BIO` están vacíos.

| Repositorio | Núcleo matemático | Qué se puede reutilizar para baterías |
|---|---|---|
| **AXISFORGE3D / `axisforge_bo`** (copia en `NEW_BO_IDEA`) | `ExactGP` y kernels compuestos, `ReplicatedNoiseGP` (ruido heterocedástico log-χ²), `TrustRegion`, `discrete_knowledge_gradient`, `entropy_search`, `upper_cvar`, Pareto e hipervolumen, `unscented_improvement`, `TaskArchive`/`ContextMemory` | Todo el motor de BO: replicados de celdas, riesgo (CVaR), multiobjetivo tiempo de carga ↔ vida, multifidelidad y transferencia entre químicas |
| **coupled-harm-bo** (JMLR, en revisión) | La tasa de daño por transferencia depende del acoplamiento ρ entre las dos ejecuciones; con ruido renovado, la curva de daño es un **polinomio de Bernstein en ρ** → certificación simultánea en ρ∈[0,1] (`BernsteinBand`, Clopper-Pearson, LP) | Comparar protocolos de carga con celdas hermanas (mismo lote/canal/cámara) frente a celdas independientes es justo un problema de acoplamiento |
| **PRISM-BO** | Auditoría secuencial con acoplamiento desconocido; familia Π_γ de emparejamientos; certificado de coste mínimo O(n log n); cotas de Makarov; demostraciones en Lean 4 | Los ensayos de vida son destructivos: nunca ves la misma celda con dos protocolos → la distribución conjunta no está identificada |
| **NEW_BO_IDEA (BIFROST-BO)** | Métricas cociente (SE(3) módulo Kabsch), certificado triangular sin verdad de referencia, `GP-p-Balance` paralelo con razones competitivas, BO multifidelidad con KG, detección de «acantilados de bifurcación» | Cicladores con decenas de canales en paralelo; curvas de degradación módulo simetrías; codo (*knee*) de capacidad como bifurcación |
| **AXISBO-ML** | Selector de transferencia con 3 consultas; comité con 8 líneas (SPECTRAL, GUARDIAN, WASSERSTEIN, RMT, ZETA…) | Lección clave: el selector aprendido no superó un umbral simple → exigir comparadores fuertes desde el diseño |
| **BO_PROJECT_PROTEINS (PRISM-FOLD)** | Coste de llegar a una decisión fiable con emparejamiento desconocido; revelación simulada de mediciones | La misma pregunta transferida a ciclado: ¿cuántos ciclos/celdas hacen falta para decidir? |

**Tu sello diferencial** (lo que casi nadie hace en baterías): protocolos congelados por SHA-256, prerregistro (OSF), certificados con garantía exacta, identificación parcial bajo acoplamiento desconocido y pruebas verificadas en Lean. La literatura de carga rápida con BO (Attia *et al.*, *Nature* 2020, «closed-loop optimization»; Severson *et al.*, *Nature Energy* 2019, predicción temprana con ΔQ(V)) es fuerte en ML pero no tiene ninguna de esas garantías. Ese es el hueco.

## 2. Ideas, ordenadas por relación originalidad × viabilidad

### Idea 1 · Carga geodésica: la solución exacta es un *water-filling* en el dominio de SOC (la más elegante)

Modelo de daño dependiente del camino: tasa de degradación `a(q,T)·|I|^p` con `p>1` (la dependencia potencial con la C-rate es habitual en modelos semiempíricos). Para cargar ΔQ en un tiempo τ:

$$\min_{I(\cdot)} D=\int_0^\tau a(q)\,I^p\,dt \quad\text{s.a. } \dot q=I,\; q(0)=0,\; q(\tau)=1,\; I\le u(q)$$

Cambio de variable clave: pasar del tiempo al SOC con `s(q)=dt/dq=1/I`. Entonces

$$D=\int_0^1 a(q)\,s(q)^{1-p}\,dq,\qquad \tau=\int_0^1 s(q)\,dq,\qquad s\ge 1/u(q).$$

`s^{1-p}` es **convexa** para `p>1` → problema convexo en dimensión infinita. Las condiciones KKT dan:

- **Sin límite de corriente:** `a(q)·I(q)^p = constante` (carga a tasa de daño constante, «iso-daño»). Óptimo cerrado: `I*(q) ∝ a(q)^{-1/p}` y
  $$D^*=\frac{\Lambda^p}{\tau^{p-1}},\qquad \Lambda=\int_0^1 a(q)^{1/p}\,dq .$$
  Para `p=2`, Λ es la **longitud termodinámica** (Salamon–Berry; Sivak–Crooks 2012) de la métrica de Riemann `a(q)dq²` y el protocolo óptimo es su geodésica a velocidad constante; para `p≠2` es una métrica de Finsler.
- **Con límite de *plating* `I≤u(q)`:** `s(q)=max{(a(q)(p−1)/λ)^{1/p}, 1/u(q)}` con un único multiplicador λ que se fija por bisección para cumplir τ → **water-filling**.

Comprobación numérica que hice (`a` creciendo cerca de SOC alto, `p=1,8`, `τ=0,6 h`): el water-filling coincide con SLSQP (D = 0,92265 frente a 0,92265) y con la cota cerrada Λ^p/τ^{p−1}; el **mejor protocolo de 2 escalones** de una rejilla densa da 0,9515 (**+3,1 % de daño**), y la CC del mismo tiempo viola el límite.

**Por qué es potente para BO.** En lugar de buscar en el espacio de protocolos multipaso (Attia: 4 escalones, 224 candidatos), la BO aprende **una función unidimensional `a(q)`** (o `a(q,T)`) con un GP y el protocolo se obtiene en forma cerrada. Además:
- `D^* = Λ^p/τ^{p−1}` da una **frontera de Pareto tiempo–daño analítica**: cada punto del Pareto es un solo parámetro λ.
- Con un GP sobre `a`, Λ es un funcional del GP → **intervalo creíble para el daño mínimo alcanzable** (cota inferior certificada: ningún protocolo puede hacerlo mejor que eso con esa duración). Encaja con tus certificados de coste mínimo.
- Adquisición natural: *knowledge gradient* sobre el funcional Λ (dónde de SOC medir `a` reduce más la incertidumbre del óptimo).
- **Lean:** la convexidad, la optimalidad KKT y la fórmula cerrada son demostrables en Mathlib (desigualdad de Hölder: `τ^{p−1}·D ≥ Λ^p` es exactamente Hölder con exponentes `p` y `p/(p−1)`). Eso sería, que yo sepa, la primera garantía formal de optimalidad de un protocolo de carga.

Extensión profunda: con temperatura, el estado es `(q,T)` con dinámica térmica `ṫ = f(I,T)`; deja de ser convexo y entra Pontriaguin. Estructura esperada: arcos interiores de iso-daño + arcos de frontera sobre la superficie de potencial de *plating* = 0 (arcos que siguen la restricción de estado). La BO se hace entonces sobre los **puntos de conmutación** de esa estructura, no sobre corrientes libres.

### Idea 2 · Comparar protocolos cuando la conjunta no existe: cotas de Makarov + curva de daño en ρ

Un ensayo de vida destruye la celda: para cada celda solo observas `L_A` **o** `L_B`, nunca ambos. Preguntas como «¿en qué fracción de celdas el protocolo nuevo acorta la vida más de δ?», `P(L_B − L_A < −δ)`, **no están identificadas** con las marginales. Las **cotas de Makarov** dan el intervalo exacto (sharp):

$$\max\Big(\sup_x [F_B(x)-F_A(x+\delta)],0\Big)\le P(L_B-L_A<-\delta)\le 1+\min\Big(\inf_x [F_B(x)-F_A(x+\delta)],0\Big)$$

(salvo detalles de desigualdad estricta en los átomos). Con celdas hermanas (mismo lote, misma posición en cámara) el acoplamiento ρ es parcial → tu familia Π_γ de PRISM y la **curva de Bernstein en ρ** de coupled-harm-bo se aplican casi literalmente. Aporta:
- Un estudio prerregistrado sobre los datos públicos de Severson/Attia (data.matr.io; ~124 + ~45 celdas LFP/grafito A123) mostrando que la conclusión «A es más seguro que B» **cambia con el acoplamiento** (por canal, por lote, por tanda).
- Un estándar de reporte para la industria (garantías): daño certificado sobre todo ρ∈[0,1].

### Idea 3 · Certificación secuencial con predicción temprana (*prediction-powered* + e-procesos)

El cuello de botella son los meses de ciclado. Propuesta: un **e-proceso** (supermartingala; Ville da validez en cualquier instante de parada) cuya evidencia combina pocas vidas reales con muchas predicciones tempranas (ΔQ₁₀₀₋₁₀(V)) corregidas por su sesgo, al estilo *prediction-powered inference* (Angelopoulos *et al.* 2023). El predictor puede estar mal sin invalidar la garantía: solo pierde potencia. Encaje directo con el certificado de coste mínimo de PRISM (qué celda «comprar» después) y con `GP-p-Balance` (qué canales del ciclador dedicar a cada protocolo cuando las celdas mueren a ritmos distintos). Resultado publicable: «decisiones con error tipo I garantizado usando X % menos ciclos que Attia 2020».

### Idea 4 · El codo de capacidad como bifurcación: señales de alerta temprana

El *knee* aparece cuando el *plating* se autorrefuerza (pérdida de porosidad → mayor densidad de corriente local → más *plating*): es una realimentación positiva que cruza un umbral, típico de una bifurcación silla-nodo. Cerca de ella hay **ralentización crítica**: la varianza de las fluctuaciones escala como `1/|μ|` (μ = distancia a la bifurcación) y la autocorrelación tiende a 1. Hipótesis contrastable: la característica ganadora de Severson (varianza de ΔQ(V)) es precisamente un indicador de ralentización crítica. Si se confirma:
- Extrapolar `1/Var` a cero estima el ciclo del codo con base teórica, no solo estadística.
- Tu `ReplicatedNoiseGP` (varianza log-χ² de réplicas) es el estimador natural; los «acantilados de bifurcación» de BIFROST pasan a ser restricciones en la BO (evitar regiones del protocolo con μ pequeño).

### Idea 5 · Métrica cociente sobre curvas de degradación (modos LLI/LAM)

Igual que en BIFROST comparas trayectorias módulo SE(3), la curva de voltaje `V(Q)` de una celda envejecida es la de la celda nueva **módulo una acción afín por electrodo** (desplazamiento = pérdida de inventario de litio, LLI; escala = pérdida de material activo, LAM_PE y LAM_NE). Definir

$$d_\mathcal{Q}(V_1,V_2)=\min_{g\in \mathrm{Aff}(1)^2}\lVert V_1-g\cdot V_2\rVert$$

da una pseudométrica en el espacio cociente. Consecuencias:
- Tu **certificado triangular** vale para cualquier pseudométrica: `d(cand, real) − d(inc, real) ≤ d(cand, inc)`; compara protocolos sin conocer el estado real de la celda.
- La BO pasa a ser **multisalida sobre (LLI, LAM_PE, LAM_NE)**, coordenadas del grupo, en vez de un escalar de capacidad: más información por ensayo y un diagnóstico de *por qué* un protocolo daña.
- Versión más profunda: análisis elástico de formas (SRVF, métrica de Fisher-Rao) de las curvas dQ/dV módulo reparametrizaciones.

### Idea 6 · Kernels de firma (caminos rugosos) para degradación dependiente del orden

La degradación depende del **orden** de los escalones (cargar fuerte en frío y suave en caliente no es lo mismo que al revés). La **firma** de un camino `(t, I(t), T(t), V(t))` —integrales iteradas de Chen— es una representación universal de funcionales del camino; el nivel 2 contiene el **área de Lévy** entre corriente y temperatura, interpretable físicamente como «corriente aplicada mientras la celda está caliente». Un GP con **kernel de firma** (resolución por una EDP de Goursat, Salvi *et al.* 2021) permite BO sobre protocolos de forma arbitraria y transfiere datos de protocolos con distinto número de escalones. Poco explorado en carga de baterías.

### Idea 7 · Multifidelidad física con coste real

Fidelidades: SPM → SPMe → DFN con submodelos de *plating* y SEI (PyBaMM, parámetros Chen2020 / O'Kane 2022) → primeros 100 ciclos reales → vida completa. Cokriging autorregresivo (Kennedy–O'Hagan) + tu `discrete_knowledge_gradient` por unidad de coste. Con la Idea 1, la fidelidad barata solo necesita estimar `a(q)`, lo que reduce mucho el desajuste entre modelos.

### Idea 8 · Seguridad verificada: certificados de barrera en Lean

Para un modelo de circuito equivalente con incertidumbre acotada en `R(q,T)` y en la capacidad térmica, demostrar en Lean que el protocolo (p. ej. el water-filling de la Idea 1) **nunca** supera `V_max` ni `T_max`: una función de barrera `B(x)` con `Ḃ ≤ 0` en la frontera. Combinado con BO segura (tipo SafeOpt), cada protocolo que pruebe la BO llevaría un certificado de seguridad comprobado por máquina.

## 3. Hoja de ruta propuesta (mismo estilo que tus otros proyectos)

1. **Fase 0 · Prioridad bibliográfica:** buscar específicamente «thermodynamic length / geodesic charging», «Makarov bounds battery», «signature kernel battery», «critical slowing down knee».
2. **Fase 1 · Teoría + Lean:** Idea 1 (Hölder ⇒ cota, KKT ⇒ water-filling) y certificado triangular en el cociente afín (Idea 5).
3. **Fase 2 · Simulación (PyBaMM):** estimar `a(q,T)` con BO multifidelidad; comparar contra los 224 protocolos multipaso de Attia con el mismo presupuesto.
4. **Fase 3 · Datos públicos (Severson/Attia), prerregistrado:** Ideas 2 y 4 sin ciclar una sola celda.
5. **Fase 4 · Celdas reales:** solo si se dispone de ciclador; diseño con celdas hermanas para medir ρ.

**Mi recomendación:** empezar por la **Idea 1** (resultado matemático limpio, verificable en Lean, aplicable en simulación de inmediato) y la **Idea 2** (reutiliza casi tal cual coupled-harm-bo y PRISM sobre datos públicos). Juntas forman un artículo: *protocolo óptimo con cota certificada + forma correcta de compararlo cuando la conjunta no es identificable*.
