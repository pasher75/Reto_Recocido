import numpy as np
from scipy.interpolate import RegularGridInterpolator

from estudios import caso_base
from analisis import tiempo_liberacion
from modelo import simular
from perfiles import perfil_por_fases


# Condiciones académicas de la carga y del equipo
GRADO = "SAE 1010"
CARGA = {"rollos": 3, "radio_interior_m": 0.254, "radio_exterior_m": 0.9145,
         "altura_m": 1.32, "lamina_mm": 3.49, "inicial_C": 25, "reduccion": 0.50,
         "carbono_pct": 0.10, "manganeso_pct": 0.45, "estado": "laminado en frío",
         "superficie": "preoxidada supuesta", "orden": "tres rollos idénticos desde la base"}
BASE = (4, 899, 16, 6)
MALLA = (32, 49)
LIBERACION_C = 200
PROPIEDADES = ("cedencia", "traccion", "elongacion")
SIGMA_ENSAYO = np.array([4., 5., 0.65])
REFERENCIA = np.array([3.26, 4., 0.875])
ESCALA = np.array([0.82, 0.65, 0.04])


def fronteras(receta):
    rampa, cima, meseta, descenso = receta
    gas = 25 + (cima - 25) * (635 - 25) / (899 - 25)
    return (perfil_por_fases(rampa, meseta, descenso, [25, cima, cima, 25]),
            perfil_por_fases(rampa, meseta, descenso, [25, gas, gas, 25]))


def fronteras_medidas(horas, pared, gas):
    h, p, g = [np.asarray(v, dtype=float) for v in (horas, pared, gas)]
    if (h.ndim != 1 or len(h) < 2 or p.shape != h.shape or g.shape != h.shape
            or h[0] != 0 or np.any(np.diff(h) <= 0) or not np.isfinite([h, p, g]).all()):
        raise ValueError("Se requieren tres series finitas sincronizadas desde cero.")
    return lambda t: np.interp(t / 3600, h, p), lambda t: np.interp(t / 3600, h, g)


def respuesta_horno(horas, consigna, inicial, ganancia, retardo_h):
    orden = inicial + ganancia * (np.asarray(consigna) - consigna[0])
    real = np.empty(len(horas))
    real[0] = inicial
    for i, dt in enumerate(np.diff(horas), 1):
        pendiente = (orden[i] - orden[i-1]) / dt
        fraccion = -np.expm1(-dt / retardo_h)
        real[i] = real[i-1] + fraccion * (orden[i-1] - real[i-1]) + pendiente * (dt - retardo_h * fraccion)
    return real


def campo(receta, transporte=REFERENCIA, malla=(8, 9), paso=300, fin=None, perfiles=None, f_rad_interior=1.0):
    caso = caso_base()
    hueco, h, emisividad = transporte
    rampa, _, meseta, descenso = receta
    if fin is None:
        fin = rampa + meseta + descenso + 75
    p = {**caso["fisicas"], **caso["numericos"], "acero": GRADO, "n_rollos": 3,
         "espacio_gas": hueco * 1e-6, "h_conv": h, "emisividad": emisividad,
         "k_gas": lambda t: 0.05, "N_r": malla[0], "N_z": malla[1],
         "paso_temporal": paso, "paso_maximo": min(paso, 600), "t_total_h": fin,
         "objetivos": [650], "f_rad_interior": f_rad_interior}
    pared, gas = fronteras(receta) if perfiles is None else perfiles
    res = simular(p, pared, gas)
    res.update(pared=pared(res["t"]), gas=gas(res["t"]))
    return res


def muestra(res, rollo, radio, altura, horas):
    m = res["malla"]
    if not (1 <= rollo <= 3 and m["r_f"][0] <= radio <= m["r_f"][-1]
            and 0 <= altura <= m["z_f"][-1]):
        raise ValueError("Posición de muestra fuera de la carga.")
    t = np.atleast_1d(horas)
    puntos = np.column_stack((t, np.full(t.size, np.clip(radio, *m["r_c"][[0, -1]])),
                             np.full(t.size, np.clip(altura, *m["z_c"][[0, -1]]))))
    interpolar = RegularGridInterpolator((res["t"] / 3600, m["r_c"], m["z_c"]),
                                         res["T"][:, rollo - 1])
    return interpolar(puntos)


def indice_liberacion(res, receta):
    horas = res["t"] / 3600
    maximas = res["T"].max(axis=(1, 2, 3))
    llegada = tiempo_liberacion(res["t"], maximas, receta[0] + receta[2], LIBERACION_C)
    return int(np.searchsorted(horas, llegada))


def estado_metalurgico(temperatura, horas, carga=CARGA):
    if carga["estado"] != "laminado en frío":
        raise ValueError("Estado entrante fuera del modelo SAE 1010.")
    forma = (len(horas) - 1,) + (1,) * (temperatura.ndim - 1)
    dt = np.diff(horas).reshape(forma)
    media = (temperatura[1:] + temperatura[:-1]) / 2
    # Cinética ilustrativa de recuperación y recristalización
    activacion = 14200 * (1 + carga["carbono_pct"] - 0.10)
    tasa = np.exp(activacion * (1 / 973.15 - 1 / (media + 273.15)))
    dosis = np.sum(tasa * dt, axis=0) * (carga["reduccion"] / 0.50) ** 1.5
    recuperada = -np.expm1(-dosis / 3)
    recristalizada = -np.expm1(-(dosis / 14) ** 1.15)
    # Exposición local durante el enfriamiento
    bajando = (temperatura[1:] < temperatura[:-1]) & (media > 450) & (media < 650)
    lenta = -np.expm1(-np.sum(bajando * dt, axis=0) / 8)
    return 0.20 * recuperada + 0.72 * recristalizada + 0.08 * lenta


def propiedades(estado, coeficientes):
    return coeficientes[:, 0] + np.asarray(estado)[..., None] * coeficientes[:, 1]

