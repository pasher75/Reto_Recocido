# Especificaciones para notebooks de análisis de sensibilidad y optimización

## Objetivo general

Desarrollar tres notebooks de Jupyter para el análisis de sensibilidad y la optimización del proceso de recocido del acero, reutilizando el modelo térmico existente en el repositorio.

## Instrucciones generales para Codex

- Inspeccionar primero el repositorio e identificar cómo configurar, ejecutar y extraer resultados del simulador térmico.
- Crear tres notebooks independientes: `01_morris.ipynb`, `02_sobol.ipynb` y `03_slsqp.ipynb`.
- Reutilizar el simulador existente sin duplicar ni modificar su implementación. Evitar requerir algún cambio, pero justificarlo antes de realizarlo.
- Utilizar SALib para Morris y Sobol, y SciPy para SLSQP.
- Mantener el código sencillo, evitando clases, abstracciones y funciones auxiliares innecesarias.
- Separar las celdas por etapas metodológicas y centralizar los parámetros configurables al inicio de cada notebook en el mismo estilo de las celdas markdown colapsables que en Reto_Recocido_Transitorio.ipynb.
- Fijar semillas aleatorias cuando corresponda y documentar las configuraciones para garantizar la reproducibilidad.
- Evitar simulaciones redundantes y almacenar resultados intermedios junto con sus configuraciones.
- Generar únicamente gráficas con valor interpretativo.
- Verificar la convergencia numérica, identificar resultados no físicos y gestionar explícitamente las simulaciones fallidas.
- No inventar rangos, distribuciones, restricciones ni propiedades físicas. Identificar los datos faltantes antes de ejecutar los análisis correspondientes.
- Distinguir entre parámetros de incertidumbre (análisis de sensibilidad) y variables de decisión controlables (optimización).

## 1. Análisis de sensibilidad: Morris

**Objetivo:** identificar los parámetros con mayor influencia sobre las respuestas del modelo térmico.

Contenido del notebook:

1. Tabla de parámetros, rangos y unidades.
2. Definición de las variables de respuesta del modelo.
3. Configuración y generación del muestreo de Morris.
4. Evaluación del simulador para cada muestra.
5. Cálculo de los índices μ* (magnitud de influencia) y σ (no linealidad o interacciones).
6. Gráficas de dispersión μ* vs. σ para cada respuesta analizada.
7. Ranking de importancia de los parámetros e interpretación breve de los resultados.

## 2. Análisis de sensibilidad: Sobol

**Objetivo:** cuantificar la contribución de cada parámetro a la varianza de las respuestas del modelo térmico.

Contenido del notebook:

1. Definición de parámetros, rangos, distribuciones y variables de respuesta.
2. Verificación del supuesto de independencia de los parámetros para el análisis clásico de Sobol.
3. Configuración y generación del muestreo de Sobol.
4. Evaluación del simulador para cada muestra.
5. Cálculo de los índices de primer orden (S1) y de efecto total (ST), con sus intervalos de confianza.
6. Gráficas de barras comparativas para cada respuesta analizada.
7. Verificación de la convergencia de los índices respecto al tamaño de muestra.
8. Interpretación breve de los resultados.

Morris debe servir como exploración preliminar y Sobol como análisis cuantitativo posterior. Si se excluyen parámetros a partir de Morris, documentar cuáles se fijaron, sus valores y que los índices de Sobol están condicionados a dicha selección.

## 3. Optimización: SLSQP

**Objetivo:** minimizar el tiempo de recocido respetando las restricciones físicas y operativas del proceso.

Contenido del notebook:

1. Definición de las variables de decisión y sus unidades.
2. Definición de la función objetivo, los límites y las restricciones.
3. Configuración de las condiciones iniciales y tolerancias de optimización.
4. Ejecución de SLSQP desde múltiples puntos iniciales.
5. Registro y visualización del historial de convergencia.
6. Tabla comparativa entre el escenario original y el optimizado.
7. Gráficas comparativas de la evolución térmica.
8. Verificación del cumplimiento de restricciones y del estado de convergencia del optimizador.
9. Interpretación breve de los resultados.

SLSQP es un optimizador local y requiere funciones suficientemente suaves. Verificar especialmente la suavidad de la función objetivo y de las restricciones si el tiempo de recocido se determina mediante el cruce de un umbral de temperatura. No asumir que el resultado es un óptimo global.
