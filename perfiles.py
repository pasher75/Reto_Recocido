import numpy as np
from scipy.interpolate import PchipInterpolator


def perfil_por_tramos(tiempos_h, temperaturas):
    segundos = np.asarray(tiempos_h, dtype=float) * 3600
    interpolador = PchipInterpolator(segundos, temperaturas, extrapolate=False)

    def perfil(t):
        return interpolador(np.clip(t, segundos[0], segundos[-1]))

    return perfil


def perfil_por_fases(rampa_h, meseta_h, descenso_h, temperaturas):
    if rampa_h <= 0 or meseta_h < 0 or descenso_h <= 0:
        raise ValueError("Duración de fase inválida.")
    inicial, superior, fin_meseta, final = temperaturas
    if superior != fin_meseta:
        raise ValueError("La meseta debe tener temperatura constante.")

    # Forma de cada rampa fijada por la receta histórica de referencia
    subida = perfil_por_tramos([0, rampa_h, rampa_h + 16], [inicial, superior, superior])
    bajada = perfil_por_tramos([0, 16, 16 + descenso_h], [superior, superior, final])
    cambio = (rampa_h + meseta_h) * 3600

    def perfil(t):
        if np.ndim(t) == 0:
            if t <= rampa_h * 3600:
                return subida(t)
            if t <= cambio:
                return superior
            return bajada(t - cambio + 16 * 3600)
        return np.where(t <= cambio, subida(t), bajada(t - cambio + 16 * 3600))

    return perfil
