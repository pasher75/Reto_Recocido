import numpy as np


def resumen(resultados):
    temperatura = resultados["T"]
    volumen = resultados["malla"]["volumen"]
    promedio = np.einsum("tnrz,rz->tn", temperatura, volumen) / volumen.sum()
    return temperatura.min(axis=(2, 3)), promedio, temperatura.max(axis=(2, 3))


def intervalos_objetivo(t, temperatura_minima, objetivo):
    tiempos = np.asarray(t, dtype=float)
    temperatura = np.asarray(temperatura_minima)
    cumple = temperatura >= objetivo
    cambios = np.flatnonzero(cumple[1:] != cumple[:-1])
    cruces = tiempos[cambios] + (objetivo - temperatura[cambios]) * (
        tiempos[cambios + 1] - tiempos[cambios]) / (temperatura[cambios + 1] - temperatura[cambios])
    limites = np.concatenate((tiempos[:1] if cumple[0] else [], cruces,
                              tiempos[-1:] if cumple[-1] else []))
    return limites.reshape(-1, 2) / 3600


def tiempo_objetivo(t, T_min, T_obj):
    intervalos = intervalos_objetivo(t, T_min, T_obj)
    return intervalos[0, 0] if len(intervalos) else np.nan


def tiempo_liberacion(t, T_max, desde_h, umbral):
    horas = np.asarray(t) / 3600
    indices = np.flatnonzero((horas >= desde_h) & (np.asarray(T_max) <= umbral))
    if not indices.size:
        raise ValueError("La carga no alcanza la temperatura de liberación.")
    return float(horas[indices[0]])


def indicadores_objetivo(t, minima, objetivos):
    series = [*minima.T, minima.min(axis=1)]
    indicadores = {}
    for objetivo in objetivos:
        intervalos = [intervalos_objetivo(t, serie, objetivo) for serie in series]
        indicadores[objetivo] = {
            "intervalos_h": intervalos,
            "llegada_h": np.array([par[0, 0] if len(par) else np.nan for par in intervalos]),
            "permanencia_maxima_h": np.array([max(fin - inicio, default=0.0)
                                              for inicio, fin in (par.T for par in intervalos)])}
    return indicadores
