# Recetas de recocido para SAE 1010

Abrir [el buscador de recetas](interfaz/index.html) directamente desde disco. Al copiarlo a otro equipo, conservar juntos los tres archivos de `interfaz/`. Introducir uno o más límites de cedencia, resistencia a la tracción y alargamiento. Para la demostración, comparar un mínimo de alargamiento de 15 % con uno de 28 %. Agregar un mínimo de cedencia de 350 MPa al de alargamiento de 30 % muestra un conflicto.

**Evidencia sintética.** Las propiedades calculadas, observaciones de termopar, controles permitidos y temperatura de liberación corresponden a un ejercicio académico. Las predicciones se refieren a tres rollos idénticos y a la condición posterior al ciclo modelado. La especificación y el estado de acabado de un pedido real deben establecerse con Calidad.

## Interpretar una consulta

El buscador acepta límites inclusivos y los compara antes de redondear. En **Origen de los valores** se pueden consultar los extremos de las probetas de ajuste y las siete probetas publicadas. Cada fila publicada conserva las tres propiedades de un mismo ensayo. Las bandas de cada receta abarcan los extremos de todas las ubicaciones y escenarios de la carga.

| Propiedad | Objetivo de ejemplo | Banda de la comparación más cercana | Resultado |
|---|---:|---:|---|
| Cedencia (MPa) | 172–205 | 218.29–245.07 | Supera el máximo por 40.07 MPa en el rollo 3. |
| Tracción (MPa) | 359.94–564.75 | 354.86–381.59 | Queda 5.08 MPa por debajo del mínimo en el rollo 2. |
| Alargamiento (%) | 29–45 | 33.84–37.48 | Cumple ambos límites. |

Los **359.94–564.75 MPa** son los extremos redondeados de tracción de los cuatro lotes sintéticos de ajuste. Ninguna de las 24 recetas respalda el conjunto de objetivos. La comparación más cercana, `4-899-16-6`, requiere extrapolar parte de la carga. El buscador reserva el ahorro modelado para las recetas que cumplen todos los límites dentro del intervalo de estados calibrados.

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
| Transferencia | Malla axisimétrica, resistencia radial entre espiras, conducción axial, placas entre rollos, base adiabática y fronteras de radiación y convección. La estimación ajusta hueco equivalente en µm, convección en W/(m²·K) y emisividad. El hueco dividido por la conductividad del gas da la resistencia adicional por vuelta. [Fuentes y supuestos del modelo](Documentación/parametros_estudios.md) y [curvas de material](Documentación/propiedades_sae.txt). |
| Equipo académico | Rampas de 3 y 4 h, máximos de pared de 820 y 899 °C, mesetas de 3, 8 y 16 h y descensos programados de 3 y 6 h hasta 25 °C. El ejemplo prescribe la respuesta del gas y de la pared. La carga sigue enfriándose hasta que el punto más caliente de cada escenario alcanza 200 °C. La liberación se informa en el primer instante común verificado en la malla temporal de 5 min. |
| Propiedades | La ley ilustrativa combina recuperación, recristalización y exposición durante el enfriamiento entre 450 y 650 °C. Cuatro lotes sintéticos sirven para el ajuste mecánico y dos lotes independientes para validarlo. Otros grados, composiciones, estados iniciales, regímenes de transformación y operaciones de acabado requieren ensayos específicos. |
| Incertidumbre | Se evalúan el ajuste térmico central y seis perturbaciones a dos desviaciones locales a lo largo de los ejes de covarianza. En cada celda se incluyen covarianza del ajuste mecánico y dispersión del ensayo. Las bandas cubren los escenarios calculados. El error estructural, de malla y de extrapolación requiere evaluación independiente. |
| Objetivo | Minimizar el tiempo hasta la liberación de todo el lote. En caso de empate se favorece el mayor margen mínimo en unidades de incertidumbre de la propiedad. Para una solicitud inviable, la alternativa más cercana minimiza el mayor déficit normalizado. |

Los estudios históricos de Morris, Sobol y SLSQP conservan sus resultados archivados. Las ejecuciones nuevas de los estudios usan las fases independientes y nuevas claves de caché. El histórico de 26.0 frente a 16.1 h terminó al final del programa prescrito y utilizó una condición de permanencia. La comparación del buscador incluye la espera de liberación en ambas recetas.

En la [verificación térmica](resultados_recetas/verificacion_termica.json), la malla de 25 × 39 cruza 650 °C a las 9.161 h. Las mesetas corregidas de 366, 369 y 370 minutos dan 56.36, 59.36 y 60.36 minutos de permanencia. El [ajuste inverso](resultados_recetas/calibracion.json) conserva los residuos, la correlación y los resultados por probeta de los lotes S5 y S6 reservados. La incertidumbre linealizada del ajuste puede ser menor que el sesgo entre mallas observado en la recuperación sintética.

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
