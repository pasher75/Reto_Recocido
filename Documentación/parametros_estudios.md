# Recocido académico de tres rollos SAE 1010

Los tres cuadernos representan la misma columna, con lámina de 3.49 mm y superficies expuestas preoxidadas. Los supuestos combinan un ensayo metalúrgico de probetas con referencias de transporte de calor. Las temperaturas prescritas de pared y gas proceden del proyecto. La reducción real en frío, el estado superficial y los registros de esta carga siguen pendientes de medición.

## Entradas y trazabilidad

| Entrada | Valor usado | Procedencia y conversión |
|---|---|---|
| Hueco efectivo | 1.63–4.89 µm, nominal 3.26 µm | **Estimación derivada.** Sweatman, Barry y McGuinness, tabla 1 y §3, ec. 2, estiman que a 1000 K el centro de la anchura conduce radialmente entre 0.50 y 0.75 veces lo que conduce el acero macizo. Para lámina de espesor `ds`, invertir la ley de resistencias da `dg = ds (1 − kr/ks) / (kr/kg − 1)`. Con 726.85 °C, el SAE 1010 del proyecto da `ks = 35.771 W/(m·K)`; con `kg = 0.05 W/(m·K)` y `ds = 0.00349 m`, los extremos calculados son 4.892 y 1.629 µm. El punto medio es una elección académica. |
| Convección | 3–5 W/(m²·K), nominal 4 | **Estimación por correlaciones.** McGuinness et al., §3, pp. 9–11 del manuscrito, aplican correlaciones a las caras curvas con Reynolds de aproximadamente 27 000 y Prandtl de 0.7. El estudio considera circulación de gas de 800 m³/min. Adoptamos el punto medio y el mismo coeficiente en las tres superficies expuestas. |
| Emisividad total hemisférica | 0.80–0.95, nominal 0.875 | **Supuesto académico apoyado en mediciones.** La figura 14 de Wade muestra emisividades altas en acero dulce C1020 con óxido estable; las figuras 11–13 describen la oxidación en aire, 30 min a 1500 °F (816 °C), y las mediciones entre 600 y 1500 °F (316–816 °C). Tomamos una banda redondeada para explorar una emisividad gris constante durante el ciclo. El acabado corresponde a un análogo preoxidado. La composición 1010, las temperaturas fuera de ese intervalo y la persistencia del óxido en atmósfera protectora añaden incertidumbre. |
| Factor radiativo interior | 1 nominal; escenarios 0.5 y 0 | **Supuesto sin medición.** Multiplica la radiación en el ojo. La convección y las otras caras conservan sus condiciones. Medir la temperatura del ojo y el flujo de gas. |
| Temperatura de liberación | 200 °C nominal | **Entrada pendiente de planta.** Se prueba también 150, 250 y 300 °C con la historia de la celda más caliente. |
| Criterio térmico | Punto frío ≥650 °C durante 1 h continua antes del enfriamiento | **Condición experimental publicada; transferencia a la carga como supuesto académico.** Alzreedy, §II.A–B, tablas 1–2, ensayó 1010 con reducción en frío del 50 %, espesor final de 1.5 mm, 0.103 % C y 0.350 % Mn. Tras sostener a 650 °C por 1 h y enfriar en horno observó recristalización y 35 % de alargamiento. El simulador solo evalúa duración y temperatura. El ciclo variable puede superar 650 °C y generar una microestructura distinta. |
| Programa y objetivos de análisis | Rampa 4 h, meseta original 16 h, enfriamiento 6 h. Pared 899 °C y gas 635 °C en meseta | **Supuestos del proyecto.** SLSQP explora 0–16 h de meseta. En sensibilidad se conserva el umbral comparativo de 700 °C y se cuenta todo el ciclo. Para SLSQP se corta el intervalo térmico al inicio del enfriamiento, después de 4 h + meseta. |

El modelo radial de referencia considera lámina de 0.4–3 mm, corona transversal y gas de conductividad 0.06 W/(m·K). El centro de la anchura tiene mejor contacto que los bordes. La inversión usa las propiedades del proyecto y extiende una resistencia uniforme a todo el rollo. La presión real de bobinado no se midió. En un ensayo de laboratorio con 46 capas de acero eléctrico E3412 de 0.3 mm, factor de llenado 0.86 y contacto del 2.9 %, Kryuchkov et al. identificaron la conductividad equivalente a partir del calentamiento; su geometría y grado limitan su transferencia a nuestra carga. [Modelo de capas, tabla 1 y ec. 2](https://homepages.ecs.vuw.ac.nz/~markm/preprints/SweatmanBarryMcGuinness_heat_transfer_steel_coils.pdf) · [Ensayo de bobina, resumen experimental](https://www.rudmet.net/journal/2103/article/35117/)

La referencia de 3–5 W/(m²·K) corresponde a un horno UAS de plataforma ventilada, habitualmente con nueve bobinas en un solo piso y gas de 93 % N₂ y 7 % H₂ en volumen (§2). Un horno de campana de hidrógeno distribuye el flujo entre el anillo exterior, el ojo y los canales de las placas. El modelo del proyecto utiliza placas aislantes e intercambio axial a través de ellas. A igual temperatura, sus flujos pueden diferir. Fang y Wu colocaron termopares en cargas industriales de 3–4 bobinas para relacionar temperatura y meseta. Kawasaki también utilizó el punto frío para decidir cuándo terminar el calentamiento. [McGuinness et al., §3](https://homepages.ecs.vuw.ac.nz/~markm/preprints/MISG2008_HotCoils.pdf) · [Fang y Wu, figs. 1–3](https://www.csc.com.tw/csc_c/ts/ena/pdf/no28/03.PDF) · [Kawasaki, informe técnico 7](https://www.jfe-steel.co.jp/archives/en/ksc_giho/no.07/e7-068-074.pdf)

El valor histórico de emisividad 0.8 es compatible con el orden de magnitud de una cara oxidada. El valor 0.08554 procede de la lista de símbolos de otro modelo en hidrógeno y fue adoptado por sus autores. En una corrida de contraste, cambiar únicamente 0.875 por 0.08554 redujo la temperatura mínima a las 20 h de 856.39 a 441.28 °C. La llegada a 700 °C desapareció durante el ciclo. Los índices de sensibilidad descritos aquí corresponden a la banda preoxidada. [Wade, NACA TN 4206, fig. 14](https://ntrs.nasa.gov/api/citations/19930085083/downloads/19930085083.pdf) · [Horno de hidrógeno con termopares, símbolos y modelo de convección](https://pmc.ncbi.nlm.nih.gov/articles/PMC12006298/)

La pareja térmica se tomó de un solo ensayo del grado 1010. Otro estudio en acero bajo en carbono encontró que la reducción previa modifica el tiempo de recristalización a temperatura constante. La receta de la colada y la comprobación de propiedades mecánicas siguen siendo necesarias. [Alzreedy, ensayo de 1010, pp. 12–16](https://doi.org/10.65540/jar.v22i.469) · [Influencia de la reducción en frío](https://doi.org/10.1016/S1006-706X(17)30012-2)

## Alcance mecánico de las probetas y de la biblioteca

Las [siete filas de la tabla de referencia](probetas_1010.json) conservan las propiedades por probeta, desde el material laminado en frío hasta el recocido a 650 °C. El estudio empleó una probeta por condición, lámina de 1.5 mm y reducción del 50 %. Sus seis tratamientos tuvieron una hora de permanencia y enfriamiento en horno. La orientación, la longitud de galga, la definición de cedencia y la historia térmica local cuantitativa quedan sin documentar. [Alzreedy, procedimiento y tabla 2](https://www.lam.edu.ly/ar/images/acadj/issue22/03Effect_of_Process_Annealing.pdf#page=2)

La calibración representa tres rollos SAE 1010 con lámina de 3.49 mm, 50 % de reducción y 0.10 % de carbono. Los lotes sintéticos de ajuste cubren rampas de 3–4 h, consignas máximas de pared de 820–899 °C, mesetas de 3–16 h y descensos de 3–6 h. El estado metalúrgico local cubierto por las probetas abarca de 0.0649 a 0.9714 (valores redondeados).

La menor cedencia medida en los cuatro lotes sintéticos es 225.07 MPa. En todo el intervalo matemático de estado de 0 a 1, la media de cedencia puede bajar hasta 220.02 MPa. Con las bandas, el alcance de la ley es 210.52–485.06 MPa de cedencia, 347.54–589.40 MPa de tracción y 5.27–38.45 % de alargamiento. Los extremos por propiedad pueden corresponder a estados distintos. Cada semiancho suma linealmente al término de dos desviaciones un margen de discretización de 0.150 MPa, 0.129 MPa y 0.018 puntos porcentuales, respectivamente. La probeta publicada de 600 °C alcanzó 174 MPa, 311 MPa y 34 %.

Al generar observaciones con factor radiativo interior 0.5 e invertir con factor 1, el hueco estimado pasó de los 3.55 µm del generador a 4.736 µm, la convección de 4.25 a 3.868 W/(m²·K) y la emisividad de 0.86 a 0.803. En los lotes sintéticos reservados S5 y S6, el RMSE pasó de 3.43 a 15.91 MPa en cedencia, de 4.34 a 12.58 MPa en tracción y de 0.79 a 1.80 puntos porcentuales en alargamiento. Una medición en el ojo ayudaría a distinguir un error de frontera de un cambio real de transporte. [Contraste reproducible](../resultados_recetas/contraste_interior.json)

En la consulta de ejemplo, 172–205 MPa de cedencia queda fuera del alcance de la ley. La tracción solicitada de 359.94–564.75 MPa procede de los extremos redondeados del ajuste sintético anterior. La comparación más cercana, `4-899-16-6`, supera el máximo de cedencia en 39.25 MPa en el rollo 3 y queda corta en tracción por 6.14 MPa en el rollo 2. Su alargamiento de 33.90–37.59 % cumple el objetivo de 29–45 %. Parte de esa carga sale del intervalo de estados calibrados. Un conflicto entre objetivos individualmente alcanzables recibe un diagnóstico diferente.

Para recalibrar la carga de 3.49 mm, vincular material y condición entrante comparables con temperaturas locales hasta terminar el enfriamiento y ensayos de la misma posición. Registrar norma, criterio de cedencia, galga, orientación y etapa de acabado. Reservar lotes completos independientes para comprobar las tres propiedades y los casos de falsa aceptación.

## Reproducción y cambio del caso nominal

Ejecutar los cuadernos en orden numérico desde la carpeta del proyecto. Cada uno registra sus entradas y versiones en `resultados_estudios`. Morris usa 8 trayectorias de 4 niveles; Sobol usa tamaños base de 32, 64 y 128, con semilla 42 y sin índices de segundo orden. Las tres entradas se conservaron para evaluar también los efectos pequeños. Para Sobol se eligieron distribuciones uniformes independientes como diseño académico condicionado al mismo gas y acabado. Se varían el contacto interno, el coeficiente de la película de gas y la emisividad de las superficies expuestas. En una planta, gas, circulación, reducción de óxidos y contacto podrían covariar. Los intervalos de confianza cuantifican la incertidumbre de muestreo dentro del diseño.

| Cambios acumulados respecto al proyecto | Llegada de toda la columna a 700 °C (h) | Punto frío a las 20 h (°C) |
|---|---:|---:|
| Referencia original, 5 µm, convección 15, emisividad 0.8 | 11.7521 | 827.55 |
| Hueco de 3.26 µm | 10.7525 | 844.22 |
| Convección de 4 W/(m²·K) | 10.7529 | 851.40 |
| Emisividad de 0.875, caso académico | 10.4058 | 856.39 |

Las diferencias entre filas son efectos sucesivos en este orden. Durante el ciclo el gas puede calentar o enfriar localmente según la temperatura de la superficie, mientras la pared sigue aportando radiación.


## Resultados de Morris

El ranking histórico se refiere por separado a la temperatura al final de meseta y la permanencia sobre 700 °C durante el programa. Magnitud media absoluta μ* ± semiancho del intervalo bootstrap del 95 %. Cada columna conserva las unidades de su respuesta. Las ocho trayectorias comprenden 32 filas. Los CSV incluyen también σ.

| Entrada | Punto frío al terminar la meseta (°C) | Permanencia máxima sobre 700 °C (h) |
|---|---:|---:|
| Hueco efectivo | 29.365 ± 1.186 | 1.872 ± 0.004 |
| Emisividad de las superficies expuestas | 8.628 ± 0.661 | 0.542 ± 0.034 |
| Convección | 1.240 ± 0.042 | 0.022 ± 0.002 |

Dentro de estos intervalos el contacto entre espiras ocupa el primer lugar para ambas respuestas. La influencia pequeña de la convección corresponde al intervalo de 3–5 W/(m²·K). Para un ventilador o gas distinto habría que reconstruir el diseño.

## Resultados de Sobol

Para las dos respuestas térmicas indicadas se conservan los índices históricos. La liberación queda fuera de este ranking. [Interpretación por respuesta](https://arxiv.org/abs/1711.11359). Con 640 evaluaciones completas se analizaron los primeros 32, 64 y 128 bloques del mismo diseño. La tabla muestra la estimación central y el semiancho del intervalo bootstrap del 95 % para N = 128. S1 mide el efecto de la entrada individual y ST incluye su participación en interacciones.

| Entrada | S1, temperatura final de meseta | ST, temperatura final de meseta | S1, permanencia sobre 700 °C | ST, permanencia sobre 700 °C |
|---|---:|---:|---:|---:|
| Hueco efectivo | 0.9149 ± 0.1675 | 0.9166 ± 0.1534 | 0.9237 ± 0.1683 | 0.9240 ± 0.1532 |
| Emisividad de las superficies expuestas | 0.0826 ± 0.0687 | 0.0870 ± 0.0197 | 0.0737 ± 0.0644 | 0.0783 ± 0.0181 |
| Convección | 0.0017 ± 0.0098 | 0.0017 ± 0.0004 | 0.00020 ± 0.00274 | 0.00014 ± 0.00003 |

El orden de los efectos totales coincide con Morris y se conserva en los tres tamaños. El mayor cambio entre índices de temperatura fue 0.0180 de 32 a 64 y 0.0122 de 64 a 128. Para permanencia fue 0.0160 y 0.0018. Los semianchos del hueco todavía superan la tolerancia de 0.05. La contribución dominante está identificada dentro de los intervalos académicos, pero precisar su porcentaje o resolver interacciones pequeñas requiere más bloques.

## Meseta calculada con SLSQP

La llegada del punto frío a 650 °C se comprobó con reportes y paso máximo de 30 s. Las mallas de 20 × 31, 25 × 39, 32 × 49 y 40 × 61 dieron 9.096, 9.161, 9.217 y 9.259 h. El último trío dio orden observado 0.987, extrapolación de Richardson 9.432 h y cociente asintótico 1.005. La malla de trabajo 32 × 49 dista 12.85 min de la extrapolación. Cumple la tolerancia académica de 15 min; el objetivo de 1 min queda pendiente. Su GCI de llegada es 16.06 min. Se verificaron 374 min como primera meseta entera factible y se añadieron 17 min hasta la meseta protegida de 391 min. [Resultados de la verificación](../resultados_recetas/verificacion_termica.json) · [Método de Richardson y GCI](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

| Ciclo | Meseta (min) | Programa (h) | Llegada a 650 °C (h) | Permanencia (min) | Liberación a 200 °C (h) |
|---|---:|---:|---:|---:|---:|
| Original | 960 | 26.000 | 9.2173 | 646.96 | 54.250 |
| Optimizado | 391 | 16.517 | 9.2173 | 77.96 | 43.325 |

Ambas filas usan la malla 32 × 49, factor radiativo interior 1 y liberación a 200 °C. El programa se acorta 9.483 h. El ahorro hasta liberación a 200 °C es 10.925 h (20.1 %). La solución cerrada suma llegada y permanencia requerida y resta la rampa. Las simulaciones con distintas mesetas comprueban que la llegada anterior al enfriamiento coincide.

## Sensibilidad del umbral y de la radiación interior

Misma receta protegida de 391 min. Primera tabla calculada de una misma historia del acero con reportes cada minuto.

| Factor interior | Umbral de liberación (°C) | Liberación (h) |
|---:|---:|---:|
| 1 | 150 | 52.417 |
| 1 | 200 | 43.333 |
| 1 | 250 | 37.167 |
| 1 | 300 | 32.667 |

| Factor interior | Llegada a 650 °C (h) | Liberación a 200 °C (h) |
|---:|---:|---:|
| 1.0 | 9.217 | 43.333 |
| 0.5 | 10.472 | 46.400 |
| 0.0 | Sin cruce | 50.550 |

El ensayo con termopar en el ojo y la especificación de descarga permitirían fijar ambos parámetros. La circulación por el canal interior justifica contrastar la estructura de frontera. [Modelo de campana y termopares enterrados](https://pmc.ncbi.nlm.nih.gov/articles/PMC12006298/) · [Fang y Wu](https://www.csc.com.tw/csc/ts/ena/pdf/no28/03.PDF).

## Costo medido y datos para planta

Morris tardó 83.3 s para las 32 filas del piloto y Sobol tardó 189.9 s para las 640 filas con cinco procesos de precálculo y lectura posterior de resultados en el orden del diseño. El costo de la ejecución SLSQP vigente se registra junto a su configuración. Los tiempos corresponden al equipo y a la concurrencia de estas corridas.

1. Obtener la receta de calidad para SAE 1010, la reducción en frío de cada lote y el criterio de aceptación medido en producto. Esto permite reemplazar el requisito académico de 650 °C durante 60 min.
2. Registrar una curva de termopar interior con rollo, radio y altura conocidos, sincronizada con las temperaturas de pared y gas. Documentar espesor, tensión de bobinado y geometría de carga para contrastar el hueco equivalente.
3. Medir composición, caudal y circulación de la atmósfera, y registrar el acabado y la oxidación de las caras expuestas. Estos datos permiten revisar los intervalos de convección y emisividad.
4. Confirmar los límites de meseta, la resolución del control y el margen térmico exigido antes de trasladar el ahorro a planta.
