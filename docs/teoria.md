# Carga óptima en el dominio del SOC: teoría con demostraciones

*Idea 1 de [ANALISIS_E_IDEAS.md](../ANALISIS_E_IDEAS.md). Las proposiciones 1 y 2 (cota de Hölder, su igualdad y la optimalidad del water-filling) están verificadas por máquina en Lean 4.19 + Mathlib ([formal/GeoCharge.lean](../formal/GeoCharge.lean), sin `sorry`, solo los axiomas estándar). La 3 y la 4 se comprueban numéricamente en `tests/`, junto con todo lo anterior, frente a SLSQP y búsqueda aleatoria.*

## 1. Planteamiento

Se carga desde el estado de carga normalizado $q=0$ hasta $q=1$ en un tiempo $\tau$. La ventana se divide en celdas $k=1,\dots,n$ de anchura $h_k>0$. Un protocolo se describe por $s_k=dt/dq>0$, el tiempo por unidad de carga (el inverso de la C-rate $I_k=1/s_k$). El modelo de daño es una tasa por unidad de tiempo $a(q)\,|I|^p$ con $a>0$ y $p>1$. Por unidad de carga vale $a\,I^{p-1}=a\,s^{1-p}$, así que:

$$D(s)=\sum_k h_k\,a_k\,s_k^{1-p},\qquad T(s)=\sum_k h_k\,s_k,\qquad s_k\ge m_k=1/u_k,$$

donde $u_k$ es el límite de corriente (*plating*, voltaje o temperatura) en la celda $k$. El problema es

$$\min_s D(s)\quad\text{s.a.}\quad T(s)=\tau,\; s\ge m. \tag{P}$$

En continuo es $\min\int_0^1 a(q)\,s(q)^{1-p}dq$ con $\int_0^1 s\,dq=\tau$; todo lo que sigue vale igual sustituyendo sumas por integrales.

**Observación clave (cambio de variable).** En el tiempo, el problema de control $\min\int a(q)\dot q^p dt$ con $\dot q=I$ no es convexo en $I(\cdot)$ porque $a$ depende del estado. En el dominio del SOC, $\varphi(s)=s^{1-p}$ es estrictamente convexa en $s>0$ cuando $p>1$, $T$ es lineal y las restricciones son cajas. **(P) es un problema convexo separable.**

## 2. Resultados

**Proposición 1 (cota de Hölder / longitud termodinámica).** Sea $\Lambda=\sum_k h_k a_k^{1/p}$. Para todo $s>0$ con $T(s)=\tau$,
$$D(s)\;\ge\;\frac{\Lambda^p}{\tau^{p-1}},$$
con igualdad si y solo si $s_k\propto a_k^{1/p}$, es decir, si la **tasa de daño $a_k I_k^p$ es constante** a lo largo de la carga.

*Demostración.* Escribimos $h a^{1/p}=(h\,a\,s^{1-p})^{1/p}\,(h\,s)^{(p-1)/p}$ y aplicamos Hölder con exponentes $p$ y $p/(p-1)$:
$$\Lambda=\sum_k (h_k a_k s_k^{1-p})^{1/p}(h_k s_k)^{(p-1)/p}\le D(s)^{1/p}\,T(s)^{(p-1)/p}.$$
Elevando a $p$: $\Lambda^p\le D\,\tau^{p-1}$. La igualdad en Hölder exige proporcionalidad de $h a s^{1-p}$ y $h s$, es decir $a s^{-p}$ constante. $\square$

Para $p=2$, $\Lambda=\int\sqrt{a}\,dq$ es la **longitud termodinámica** de la métrica de Riemann $a(q)\,dq^2$ (Salamon y Berry, 1983; Sivak y Crooks, 2012). El protocolo óptimo sin restricciones es la geodésica recorrida a velocidad constante, y la cota $\Lambda^2/\tau$ es la conocida cota de disipación. Para $p\ne2$ la métrica es de Finsler. Con $a=R(q)$ (resistencia) y $p=2$ se recupera la carga con mínimas pérdidas Joule, $I\propto R^{-1/2}$.

**Proposición 2 (water-filling).** Supongamos $\sum_k h_k m_k\le\tau$. El único minimizador de (P) es
$$s_k^\star=\max\{m_k,\;c\,a_k^{1/p}\}\qquad\Longleftrightarrow\qquad I_k^\star=\min\Big\{u_k,\;\frac{a_k^{-1/p}}{c}\Big\},$$
donde el nivel $c>0$ es la única solución de $\sum_k h_k\max\{m_k,c\,a_k^{1/p}\}=\tau$.

Es decir: **la corriente óptima es el mínimo entre el límite físico y la corriente de iso-daño.** Donde manda el límite se carga al máximo permitido (fase tipo CC); donde no, la corriente decrece como $a^{-1/p}$ (fase de decaimiento). La estructura CC → decaimiento de los protocolos empíricos aparece como consecuencia, no como hipótesis.

*Demostración (sin KKT; es la que se formaliza).* $\varphi(s)=s^{1-p}$ es convexa y derivable, con $\varphi'(s)=-(p-1)s^{-p}$, así que $\varphi(t)\ge\varphi(s)+\varphi'(s)(t-s)$ para todos $s,t>0$. Sea $\lambda=(p-1)c^{-p}$.

* En las celdas libres ($s_k^\star=c\,a_k^{1/p}>m_k$): $a_k\varphi'(s_k^\star)=-(p-1)a_k c^{-p}a_k^{-1}=-\lambda$.
* En las celdas saturadas ($s_k^\star=m_k\ge c\,a_k^{1/p}$): $a_k\varphi'(m_k)=-(p-1)a_k m_k^{-p}\ge-\lambda$, porque $m_k^{-p}\le c^{-p}a_k^{-1}$.

Sea $t$ factible. En las celdas saturadas $t_k-s_k^\star=t_k-m_k\ge0$, luego $a_k\varphi'(s^\star_k)(t_k-s^\star_k)\ge-\lambda(t_k-s^\star_k)$; en las libres hay igualdad. Sumando con pesos $h_k$:
$$D(t)-D(s^\star)\ge\sum_k h_k a_k\varphi'(s_k^\star)(t_k-s_k^\star)\ge-\lambda\sum_k h_k(t_k-s_k^\star)=-\lambda(\tau-\tau)=0.$$
La unicidad sale de la convexidad estricta. La existencia y unicidad de $c$: $c\mapsto\sum h\max\{m,c\,a^{1/p}\}$ es continua, estrictamente creciente donde alguna celda está libre, vale $\sum h m$ para $c$ pequeño y tiende a $\infty$. $\square$

El argumento solo usa (i) convexidad de cada coste por celda y (ii) que el multiplicador iguala pendientes. Por eso vale para **cualquier coste separable convexo** $\sum_k h_k\psi_k(s_k)$: varios mecanismos con exponentes distintos (*plating* $p\approx 3$–$4$, SEI, Joule $p=2$), umbrales de *plating* $(I-\theta)_+^2$ o mezclas posteriores sobre $p$. La condición es $-\psi_k'(s_k)=\lambda$ en celdas libres y $\le\lambda$ en saturadas (`waterfill_convex`).

**Proposición 3 (frontera tiempo–daño y precio del tiempo).** $D^\star(\tau)$ es convexa y decreciente, y $\dfrac{dD^\star}{d\tau}=-\lambda(\tau)=-(p-1)c(\tau)^{-p}$. Mientras no haya restricciones activas, $D^\star(\tau)=\Lambda^p/\tau^{p-1}$ exactamente.

*Demostración.* Convexidad: si $s,s'$ son óptimos para $\tau,\tau'$, la combinación convexa es factible para la combinación de tiempos y $D$ es convexa. La derivada es el teorema de la envolvente para el multiplicador de $T(s)=\tau$. La forma cerrada es la Proposición 1 con igualdad. $\square$

Consecuencia práctica: **cada punto de la frontera de Pareto tiempo–daño se describe con un solo número** ($c$ o $\lambda$), y $\lambda$ dice cuánto daño cuesta un minuto menos de carga.

**Algoritmo exacto.** $T(c)=\sum_{k:\,c\le c_k}h_k m_k+c\sum_{k:\,c>c_k}h_k a_k^{1/p}$, con puntos de ruptura $c_k=m_k/a_k^{1/p}$, es lineal a trozos. Ordenando los $c_k$ se encuentra el nivel en $O(n\log n)$ (`waterfill`).

## 3. Aprendizaje de $a(q)$: por qué el problema de BO se vuelve lineal

Un experimento carga una celda con el protocolo $s$ y mide el daño por ciclo. Con el modelo anterior,
$$y=\sum_k h_k s_k^{1-p}a_k+\varepsilon=w(s)^\top a+\varepsilon:$$
**la medida es un funcional lineal de la función desconocida $a$**. Un proceso gaussiano a priori sobre $a(q)$ sigue siendo conjugado, para protocolos de cualquier forma y número de escalones, y cada experimento informa sobre toda la curva $a(q)$, no sobre un punto de un espacio de protocolos. El exponente $p$ se trata por promediado bayesiano sobre una rejilla (`DamageModel`).

**Decisión de Bayes.** Como $D$ es lineal en $a$, $\mathbb E[D(s)]=D(s;\mathbb E[a])$, así que el protocolo que minimiza el daño esperado a posteriori es otra vez un water-filling (de una mezcla de leyes de potencia si $p$ es incierto).

**Proposición 4 (concavidad del valor óptimo).** $V(a)=\min_s D(s;a)$ es cóncava y positivamente homogénea en $a$, por ser un mínimo de funciones lineales. Consecuencias:

1. *Knowledge gradient no negativo.* Tras observar un experimento, la media a posteriori pasa a $\mu+\tilde\sigma z$ con $z\sim N(0,1)$; por Jensen, $\mathrm{KG}=V(\mu)-\mathbb E\,V(\mu+\tilde\sigma z)\ge0$. Se calcula con cuadratura de Gauss–Hermite y un water-filling por nodo (`knowledge_gradient`).
2. *Certificado de regret.* Para el protocolo elegido $\hat s$, $D(\hat s;a)$ es lineal en $a$ (su posterior es gaussiana exacta) y $V(a)$ se muestrea con un water-filling por muestra; así se obtienen $\Pr(\text{regret relativo}\le\varepsilon)$ y una cota inferior creíble del daño mínimo alcanzable (`certify`).
3. *Cota determinista.* Para cualquier $a$, $\Lambda(a)^p/\tau^{p-1}\le V(a)$: ningún protocolo de duración $\tau$ puede dañar menos.

## 4. Límites del modelo (a comprobar, no a suponer)

* **Separabilidad sin memoria.** Se supone que el daño de una celda de SOC depende solo de la corriente en ella. La temperatura y la relajación de concentraciones introducen memoria. El piloto con DFN (`experiments/pybamm_pilot.py`) mide el error de aditividad.
* **Restricción de voltaje.** Se aproxima por un límite $u(q)$ estimado con cargas CC, que es conservador: un protocolo decreciente llega a SOC alto con menos sobrepotencial que una CC.
* **Daño de un ciclo frente a vida útil.** Se optimiza el daño por carga. La vida útil depende además de no linealidades (codo de capacidad), que son la Idea 4.

## 5. Relación con la literatura (actualizada el 15 de diciembre de 2026)

* **Abdollahi *et al.* (J. Power Sources 303, 2016)**: solución cerrada para el modelo OCV-R con coste tiempo + pérdidas. Con $R$ constante es nuestro caso $p=2$, $a$ constante, y el óptimo es CC. No tratan $a(q)$ general, $p\ne2$ ni límites dependientes del SOC.
* **Boyd *et al.*, «Aging-aware battery control via convex optimization» (2025)**: formulación convexa con envejecimiento en ley de potencia, resuelta numéricamente en el tiempo. No usan el cambio al dominio del SOC, ni la forma cerrada, ni la cota de Hölder.
* **Protocolo de «riesgo constante» (Argonne)**: maximiza la corriente dentro de límites de temperatura, C-rate y potencial de ánodo. Es nuestro régimen saturado ($s=m$), sin la fase de iso-daño.
* **Warwick (Marco *et al.* 2019)**: diseño de perfiles con tasa de degradación por ciclo prefijada. Idea emparentada, sin optimalidad demostrada.
* **Attia *et al.* (Nature 2020), Jiang *et al.* (Applied Energy 2022)**: BO sobre protocolos multipaso; el sustituto vive en el espacio de protocolos.
* **Longitud termodinámica** (Salamon–Berry 1983, Sivak–Crooks 2012): no encontré su aplicación a la carga de baterías de ion-litio.
* **Control *bang-ride*** (Park *et al.*, CDC 2020; Drummond *et al.*, arXiv 2301.07461; Shi *et al.*, arXiv 2508.09010; Mannattil y Mahadevan, arXiv 2609.00849): en carga de tiempo mínimo (o máxima carga transferida), el óptimo es corriente máxima hasta que una restricción se activa y después «cabalgarla». Es nuestro límite $\tau\to\sum_k h_k m_k$, en el que todos los tramos quedan saturados.
* **Tasa de *plating* constante** (Zhu *et al.*, Energy 322, 2025, protocolo CQtCV): mantiene constante la tasa de *plating* antes de pasar a CV. El protocolo de «riesgo constante» de Argonne es Song *et al.*, Energy Environ. Sci. 14 (2021) 6564.

**Corolario (tasa de daño constante).** En los tramos no saturados del óptimo, $a_k (I_k^\star)^p=\lambda/(p-1)$: la tasa de daño *por unidad de tiempo* es la misma en todos ellos. Es decir, el water-filling interpola entre el *bang-ride* (tiempo mínimo) y la heurística de tasa de daño constante, y esta última es óptima en los arcos interiores cuando el daño es aditivo con tasa potencial. Hasta donde he podido buscar (buscador web; Google Scholar e IEEE Xplore no eran accesibles), esta caracterización cerrada del compromiso tiempo–daño no está publicada.

Lo que, hasta donde he podido ver, es nuevo: (i) la reformulación convexa en el dominio del SOC con solución cerrada de tipo water-filling para $a(q)$, $p$ y $u(q)$ generales; (ii) la cota de Hölder como frontera certificada tiempo–daño; (iii) la BO sobre la función $a(q)$ con observaciones lineales, KG cóncavo y certificado de regret; (iv) la verificación formal en Lean. Hay que repetir esta búsqueda con Google Scholar e IEEE Xplore antes de cualquier envío.

## 6. Fase 2: el límite de voltaje como restricción de estado

**Caso sin memoria (exacto).** Si el voltaje en bornes depende solo de $(q,I)$ y crece con $I$, por ejemplo $V=U(q)+R(q)\,I$, entonces $V\le V_{\max}$ equivale a $I\le u(q)=(V_{\max}-U(q))/R(q)$, y la Proposición 2 da el óptimo exacto con ese $u$.

**Caso con memoria.** En una celda real, $V=g(q,x,I)$ depende de estados internos $x$ (difusión en sólido y electrolito, capas dobles) con $\dot x=f(x,I)$, y $V\le V_{\max}$ es una restricción mixta estado–control. Con regularidad ($\partial g/\partial I>0$), el principio del mínimo de Pontriaguin divide la trayectoria óptima en:

* **arcos de frontera**, donde $g(q,x,I)=V_{\max}$ fija la corriente: es una fase de voltaje constante (CV);
* **arcos interiores**, donde se minimiza el hamiltoniano. Como el daño $a(q)I^p$ no depende de $x$, si se ignoran los coestados de $x$ (que solo intervienen por anticipar la frontera) se recupera la condición de iso-daño de la Proposición 2.

**Protocolo WF-CV.** Planificar con la corriente de iso-daño $I_k=x\,a_k^{-1/p}$ y, cuando el voltaje toca $V_{\max}$, mantener CV hasta el final de la celda de SOC. Esto aplica la corriente $\approx\min\{I_{\mathrm{plan}}(q),I_{\mathrm{CV}}(t)\}$. Es la proyección miope de la estructura de Pontriaguin: exacta sin memoria, aproximada con ella porque no anticipa el arco de frontera. La escala $x$ se ajusta al tiempo τ midiendo solo tiempos de carga, que cuestan una carga y no un ensayo de vida.

**Características exactas desde la traza.** Si la corriente dentro de una celda no es constante (fase CV), el modelo sigue siendo lineal en $a$:
$$D=\sum_k h_k b_k+\sum_k a_k F_k(p),\qquad F_k(p)=\int_{\{t:\,q(t)\in\text{celda }k\}}|I(t)|^p\,dt,$$
y para corriente constante $F_k=h_k I_k^{p-1}$. El término $\sum h_k b_k$ (daño por unidad de carga que no depende de la corriente) es común a todas las cargas completas y entra como una constante desconocida con prior amplio. La BO de la fase 2b usa estas características (`fase2/dfn.py: cell_features`).

## 7. Lo que mostró la fase 2 y el problema abierto

Resultados completos en [results/fase2/RESULTADOS_FASE2.md](../results/fase2/RESULTADOS_FASE2.md). Con temperatura constante, el modelo separable funciona razonablemente (aditividad con error mediano del 4–5 %) y aprender $a(q)$ con los rasgos de traza y la constante $\beta$ gana a la BO sobre protocolos de 4 tramos en 16 de 16 ejecuciones.

Con autocalentamiento (modelo térmico concentrado, exploratorio) falla: la tasa de daño depende de la temperatura de la celda, que es un estado con memoria. Una carga más rápida calienta más y, en OKane2022, eso reduce el *plating*, así que el daño por unidad de carga deja de crecer con la corriente ($R^2=0{,}39$). La extensión natural es una densidad $a(q,T)$ con una dinámica térmica $\dot T=\alpha I^2 R-\gamma(T-T_\infty)$. El problema deja de ser separable en $q$, pero en el dominio del SOC sigue siendo un problema de control con una sola variable de estado adicional ($T$ como función de $q$) y se puede atacar con el principio de Pontriaguin o con programación dinámica en una malla $(q,T)$. Está sin hacer.
