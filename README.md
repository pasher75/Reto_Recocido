# Recetas de recocido para SAE 1010

Abrir [el buscador de recetas](interfaz/index.html) directamente desde disco. Al copiarlo a otro equipo, conservar juntos los tres archivos de `interfaz/`. Introducir uno o más límites de cedencia, resistencia a la tracción y alargamiento. Para la demostración, comparar un mínimo de alargamiento de 15 % con uno de 28 %. Agregar un mínimo de cedencia de 350 MPa al de alargamiento de 30 % muestra un conflicto.

**Evidencia sintética.** Las propiedades calculadas, observaciones de termopar, controles permitidos y temperatura de liberación corresponden a un ejercicio académico. Las predicciones se refieren a tres rollos idénticos y a la condición posterior al ciclo modelado. La especificación y el estado de acabado de un pedido real deben establecerse con Calidad.

## Interpretar una consulta

El buscador acepta límites inclusivos y los compara antes de redondear. En **Origen de los valores** se pueden consultar los extremos de las probetas de ajuste y las siete probetas publicadas. Cada fila publicada conserva las tres propiedades de un mismo ensayo. Las bandas de cada receta abarcan los extremos de todas las ubicaciones y escenarios de la carga.

| Propiedad | Objetivo de ejemplo | Banda de la comparación más cercana | Resultado |
|---|---:|---:|---|
| Cedencia (MPa) | 172–205 | 217.76–244.25 | Supera el máximo por 39.25 MPa en el rollo 3. |
| Tracción (MPa) | 359.94–564.75 | 353.80–381.42 | Queda 6.14 MPa por debajo del mínimo en el rollo 2. |
| Alargamiento (%) | 29–45 | 33.90–37.59 | Cumple ambos límites. |

El intervalo de tracción de la captura, **359.94–564.75 MPa**, proviene del ajuste sintético anterior. En la calibración actual los cuatro lotes de ajuste abarcan 359.45–566.17 MPa. El objetivo de cedencia queda por debajo del alcance de la ley incluso con incertidumbre (210.52–485.06 MPa). Ninguna de las 24 recetas respalda el conjunto de objetivos. La comparación más cercana, `4-899-16-6`, requiere extrapolar parte de la carga. Determinar si el material real puede alcanzar las tres propiedades juntas requiere ensayos. El buscador muestra el ahorro hasta la liberación a 200 °C, con factor interior 1, únicamente para recetas respaldadas.

En una probeta de 1.5 mm con reducción del 50 %, una hora a 600 °C y enfriamiento en horno, Alzreedy midió 174 MPa de cedencia, 311 MPa de tracción y 34 % de alargamiento. Cumple cedencia y alargamiento del ejemplo y queda 48.94 MPa por debajo del mínimo de tracción. El cuaderno contrasta las siete probetas con el alcance de la ley mecánica; el ajuste de rollos de 3.49 mm usa los lotes sintéticos. [Datos transcritos](Documentación/probetas_1010.json) · [Alzreedy, tablas 1 y 2](https://www.lam.edu.ly/ar/images/acadj/issue22/03Effect_of_Process_Annealing.pdf#page=2)

## Reproducción

Abrir [el cuaderno de inversión y diseño](04_inversion_recetas.ipynb) desde la raíz del repositorio. Las secciones son plegables. El modo inicial lee los resultados incluidos. Activar `recalcular` en la primera sección para repetir el flujo completo. También puede ejecutarse por etapas desde la raíz con Python 3.11 o posterior y las [dependencias del proyecto](requirements.txt).

```text
python verificacion_termica.py
python inversion.py
python experimento.py
python biblioteca.py
python comprobar_recetas.py
```

La comprobación de navegador usa Node, Playwright y Chromium o Edge: `node comprobar_interfaz.cjs`. Admite dos argumentos opcionales en orden, el ejecutable de Python y el del navegador. Ejecuta la página desde disco con la red desactivada y contrasta sus selecciones con Python.

## Casos y límites

| Magnitud | Uso en este proyecto |
|---|---|
| Carga | Tres rollos SAE 1010 idénticos desde la base. Radios 0.254 y 0.9145 m, ancho 1.32 m, lámina 3.49 mm, inicio a 25 °C. El ejemplo supone 0.10 % C, 0.45 % Mn, reducción en frío de 50 % y superficie preoxidada. |
| Transferencia | Malla axisimétrica, resistencia radial entre espiras, conducción axial, placas entre rollos, base adiabática y fronteras de radiación y convección. En el ojo se multiplica únicamente el flujo radiativo por un factor académico de 1. La convección permanece activa. La estimación ajusta hueco equivalente en µm, convección en W/(m²·K) y emisividad. El hueco dividido por la conductividad del gas da la resistencia adicional por vuelta. [Fuentes y supuestos del modelo](Documentación/parametros_estudios.md) y [curvas de material](Documentación/propiedades_sae.txt). |
| Equipo académico | Rampas de 3 y 4 h, máximos de pared de 820 y 899 °C, mesetas de 3, 8 y 16 h y descensos programados de 3 y 6 h hasta 25 °C. El ejemplo prescribe la respuesta del gas y de la pared. La carga sigue enfriándose hasta que el punto más caliente de cada escenario alcanza 200 °C. La liberación se informa en el primer instante común verificado en la malla temporal de 5 min. |
| Propiedades | La ley ilustrativa combina recuperación, recristalización y exposición durante el enfriamiento entre 450 y 650 °C. Cuatro lotes sintéticos sirven para el ajuste mecánico y dos lotes independientes para validarlo. Otros grados, composiciones, estados iniciales, regímenes de transformación y operaciones de acabado requieren ensayos específicos. |
| Incertidumbre | Se evalúan el ajuste térmico central y seis perturbaciones a dos desviaciones locales a lo largo de los ejes de covarianza. En cada celda se incluyen covarianza del ajuste mecánico y dispersión del ensayo. Las bandas cubren los escenarios calculados. A cada semiancho se suma linealmente la mayor diferencia entre los extremos de su propiedad en la receta base sobre las dos últimas mallas. El contraste de la frontera interior y los lotes reservados informan otras fuentes de error. |
| Objetivo | Minimizar el tiempo hasta la liberación de todo el lote. En caso de empate se favorece el mayor margen mínimo en unidades de incertidumbre de la propiedad. Para una solicitud inviable, la alternativa más cercana minimiza el mayor déficit normalizado. |

### Verificación del ciclo térmico

La llegada del punto frío a 650 °C se comprobó con reportes y paso máximo de 30 s. Las mallas de 20 × 31, 25 × 39, 32 × 49 y 40 × 61 dieron 9.096, 9.161, 9.217 y 9.259 h. El último trío dio orden observado 0.987, extrapolación de Richardson 9.432 h y cociente asintótico 1.005. La malla de trabajo 32 × 49 dista 12.85 min de la extrapolación. Cumple la tolerancia académica de 15 min; el objetivo de 1 min queda pendiente. Su GCI de llegada es 16.06 min. Se verificaron 374 min como primera meseta entera factible y se añadieron 17 min hasta la meseta protegida de 391 min. [Resultados de la verificación](resultados_recetas/verificacion_termica.json) · [Método de Richardson y GCI](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

| Ciclo | Meseta (min) | Programa (h) | Llegada a 650 °C (h) | Permanencia (min) | Liberación a 200 °C (h) |
|---|---:|---:|---:|---:|---:|
| Original | 960 | 26.000 | 9.2173 | 646.96 | 54.250 |
| Optimizado | 391 | 16.517 | 9.2173 | 77.96 | 43.325 |

Ambas filas usan la malla 32 × 49, factor radiativo interior 1 y liberación a 200 °C. El programa se acorta 9.483 h. El ahorro hasta liberación a 200 °C es 10.925 h (20.1 %). [Comparación reproducida](resultados_estudios/slsqp/476ce7e67fce80b2/comparacion.csv). La carpeta SLSQP con identificador `d5e08f1123186e5b` contiene el resultado legado.

Los rankings históricos de Morris y Sobol corresponden a temperatura al final de meseta y permanencia sobre 700 °C durante el programa. El tiempo hasta liberación requiere un análisis de sensibilidad propio. Los umbrales y el factor de radiación interior se comparan en [los escenarios térmicos](Documentación/parametros_estudios.md#sensibilidad-del-umbral-y-de-la-radiación-interior).

## Datos para Ternium

Solicitar un lote SAE 1010 anonimizado con la especificación aplicable. Unir las fuentes por horno, base, lote, rollo y fecha/hora. El fichero [de observaciones sintéticas](resultados_recetas/observaciones.json) ilustra los arrays sincronizados, las coordenadas y la separación por lote que consume la inversión.

| Área | Información y uso |
|---|---|
| Metalurgia y Calidad | Especificación de pedido, límites térmicos y mecánicos, definición de cedencia, norma de tracción, longitud de galga, orientación, ubicación y etapa de acabado de cada probeta. Registrar defectos, rechazos y repetibilidad. La [ficha de producto de Ternium](https://mx.ternium.com/media/ofdjhivu/ficha-tecnica-rolado-frio.pdf) describe el alcance de las especificaciones de cliente. |
| Laminación y laboratorio | ID de colada y rollo, composición, microestructura y propiedades iniciales, reducción, dimensiones, masa, tensión de bobinado y superficie. Vincular los ensayos finales con la historia de cada posición. Si las recetas históricas son similares, variar rampa, meseta y enfriamiento en una campaña de probetas con réplicas. |
| Hornos e instrumentación | Configuración de campana, base, separadores y carga; composición, caudal y circulación de gas; sensores con posición, unidades, reloj e incertidumbre; consignas y mediciones reales hasta liberación, alarmas y cambios de fase. Confirmar límites y resolución del controlador. El [estudio de Fang y Wu](https://www.csc.com.tw/csc/ts/ena/pdf/no28/03.PDF) documenta la comparación con termopares industriales. |
| Operaciones y finanzas | Ocupación de campana y base, cuello de botella, tiempos de manejo, toneladas aceptadas, lotes elegibles, consumo medido de combustible y electricidad, tarifas, reproceso y costos de instrumentación y prueba. Medir ahorro por tonelada aceptada y valorar capacidad sólo cuando se aproveche. |

Para reproducir observaciones externas de la misma carga, usar `reproducir(lote, transporte)`. Los canales de pared y gas se expresan en °C, el tiempo en horas desde el inicio y las posiciones en (rollo desde 1, radio en m, altura local en m). Los puntos en la superficie se aproximan en el centro de la celda más próxima. Para ajustar varios lotes usar `ajustar(lotes, evidencia="Datos de laboratorio")` con lotes completos de ajuste y validación; para la respuesta del equipo añadir a cada registro de ajuste `consigna` en °C y las incertidumbres positivas `sigma_pared` y `sigma_gas`. [Método de inversión regularizada](https://doi.org/10.1016/J.CAGEO.2015.09.015).

Antes de evaluar lotes reservados, acordar tolerancias de temperatura, tiempo de cruce, errores de las tres propiedades y margen operativo. Enumerar los casos de cumplimiento predicho y ensayo fallido. A continuación, comparar la recomendación con la operación aprobada y acordar con el operador una prueba supervisada, ensayos de liberación y criterios para volver a la receta aprobada.
