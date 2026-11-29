import numpy as np
from scipy.interpolate import PchipInterpolator


def perfil_por_tramos(tiempos_h, temperaturas):
    segundos = np.asarray(tiempos_h, dtype=float) * 3600
    interpolador = PchipInterpolator(segundos, temperaturas, extrapolate=False)

    def perfil(t):
        return interpolador(np.clip(t, segundos[0], segundos[-1]))

    return perfil
