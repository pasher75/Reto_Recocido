# Traspaso del proyecto de recocido

Estado comprobado el 28 de noviembre de 2026. El objetivo actual es predecir la distribución transitoria de temperatura de una columna de rollos para un programa de calentamiento prescrito. La segunda modelación se puede ejecutar desde un kernel nuevo, comenzando en su celda de importaciones. La primera modelación se conserva íntegra como documentación histórica.

## Caso vigente y discrepancia pendiente

La entrada ejecutable del notebook es `espacio_gas = 0.000005` m (**0.005 mm**). El texto de «Supuestos del modelo» todavía dice **0.05 mm**, diez veces más. Al actualizar esa sección, tomar como referencia el valor ejecutable y confirmar cualquier cambio de caso base. El espesor representa un hueco efectivo pendiente de calibración. Con `k_gas = 0.05` W/(m·K), el caso vigente reproduce la resistencia entre espiras de la versión anterior, de 0.0001 m²·K/W.

Una ejecución nueva con el acero «Alta difusividad» dio temperaturas mínimas de **859.34, 859.36 y 864.97 °C** a las 20 h, desde la base hacia arriba. La columna completa alcanzó 700 °C a las **10.30 h**, en acuerdo con la salida guardada. La gráfica anterior con mínimos de aproximadamente **523, 524 y 618 °C** a las 20 h corresponde al hueco de **0.05 mm** con PCHIP. Estas cifras permiten comprobar qué caso se ejecutó. La validación física sigue pendiente de temperaturas internas medidas y de perfiles de gas y pared del mismo ciclo.

## Archivos y ejecución

| Archivo | Responsabilidad |
|---|---|
| `Reto_Recocido_Transitorio.ipynb` | Historial, requisitos, supuestos, entradas ejecutables, explicación del método y resultados por acero. «Cambios a la segunda modelación» contiene los requisitos de esta iteración. |
| `modelo.py` | Conductividad radial, flujos de frontera, balance por celda, RHS, patrón disperso del jacobiano, integración BDF y calor neto. Expone `simular(parametros, T_horno, T_gas)`. |
| `materiales.py` | Diccionario `aceros` con funciones simplificadas de conductividad y calor específico para «Alta difusividad», «Baja difusividad» y «Weee». |
| `perfiles.py` | `perfil_por_tramos` construye un interpolador PCHIP a partir de horas y °C. La función devuelta recibe segundos y mantiene el valor del extremo fuera del intervalo. |
| `malla.py` | Construye áreas y volúmenes anulares en unidades físicas, calcula la fracción de acero y verifica las dimensiones de la carga. |
| `analisis.py` | Mínima, promedio volumétrico y máxima por rollo. Calcula cruces, intervalos y permanencia por objetivo. |
| `graficas.py` | Series temporales y mapas frontal y transversal. El notebook llama estas funciones después de simular. |

Usar Python con NumPy y SciPy para el modelo, y Jupyter y Matplotlib para el cuaderno completo. Ejecutar desde la carpeta del proyecto. Si Jupyter muestra `cannot import name 'indicadores_objetivo' from 'analisis'`, reiniciar el kernel y ejecutar desde las importaciones de la segunda modelación. La función existe en el archivo actual y se verificó su importación en un proceso nuevo.

## Entradas y decisiones físicas

- **Físicas.** Rollos idénticos de un solo acero por corrida, con radios de 0.254 y 0.9145 m, altura de 1.32 m y lámina de 3.49 mm. La campana mide 2.451 m de diámetro y 5.250 m de altura. Se cuenta una placa de 0.02 m entre cada par de rollos. Con esta geometría caben tres rollos.
- **Transferencia de calor.** Acero y gas conducen en serie radialmente, con `k_r = (d_s + d_g) / (d_s/k_s + d_g/k_g)`. Axialmente se usa la conductividad del acero. Solo la fracción de acero almacena calor. Las placas conducen sin masa térmica y la base inferior es adiabática. El diámetro interior, el exterior y la tapa superior libre intercambian calor por convección con el gas y radiación con la pared. El factor radiativo del ojo multiplica solo la radiación interior. El nominal es 1 y los escenarios 0.5 y 0 requieren contraste con termopares.
- **De decisión.** La carga predeterminada es de tres rollos. Los controles a [0, 4, 20, 26] h fijan la pared en [25, 899, 899, 25] °C y el gas en [25, 635, 635, 25] °C. Cada acero se simula por separado con ambos perfiles.
- **Numéricas.** Volúmenes finitos axisimétricos, 20 celdas radiales por 31 axiales en cada rollo. BDF usa un jacobiano aproximado por diferencias finitas con patrón disperso, tolerancias de 1e-6, paso interno máximo de 300 s y reportes cada 60 s. Para el buscador y la inversión se usa la constante `MALLA` de 32 × 49; la generación sintética usa 40 × 61. La verificación informa extrapolación, GCI de llegada y sensibilidad de la descarga. La liberación académica se comprueba a 200 °C con factor interior nominal 1.

## Contrato de resultados

La llamada devuelve un diccionario por corrida. `t` está en segundos y `T` en °C, con ejes de tiempo, rollo desde la base, radio y altura. El caso predeterminado produce una matriz de forma `(1561, 3, 20, 31)`. Se incluyen `malla`, `parametros` y `evaluaciones_rhs`.

`calor_rollos_J` y `calor_columna_J` contienen el cambio neto de entalpía sensible desde el inicio, en joules. La regla del punto medio usada en `calor_neto` integra exactamente las funciones lineales actuales de calor específico. Revisarla si se adoptan propiedades no lineales.

`objetivos` contiene entradas para 500, 600 y 700 °C en el caso base. Cada una devuelve `llegada_h`, `intervalos_h` y `permanencia_maxima_h` para cada rollo y, en la última posición, la columna. El punto frío es el mínimo espacial en cada instante y puede cambiar de celda durante el enfriamiento. Los cruces se interpolan entre reportes. Una excursión completa dentro de un paso de reporte puede pasar inadvertida.

## Restricciones para continuar

- Preservar la primera modelación, incluidas sus salidas. Conservar en la segunda las secciones Markdown plegables que explican la malla, el balance, la RHS, el jacobiano y BDF.
- Mantener la API de simulación independiente del notebook, sin impresiones ni gráficas durante la corrida. Conservar la separación entre entradas físicas, de decisión y numéricas.
- Usar nombres legibles y código directo. Escribir los comentarios y el texto de las gráficas en español. Reservar los comentarios para títulos que indiquen el propósito de una sección y evitar separadores decorativos en el código. Documentar los supuestos al cambiarlos.
- Morris, Sobol, SLSQP, optimización bayesiana, modelado inverso, visualización HTML/3D y notebooks de optimización o sensibilidad quedan fuera de esta iteración. Mantener el módulo reutilizable para esas tareas futuras.
