import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import coo_matrix

from analisis import indicadores_objetivo
from malla import construir_malla
from materiales import aceros


def conductividad_radial(temperatura, k_acero, parametros):
    lamina = parametros["grosor_lamina"]
    hueco = parametros["espacio_gas"]
    if hueco == 0:
        return k_acero
    k_gas = parametros["k_gas"](temperatura)
    if np.any(np.asarray(k_gas) <= 0):
        raise ValueError("La conductividad del gas debe ser positiva.")
    return (lamina + hueco) / (lamina / k_acero + hueco / k_gas)


def flujo_superficie(superficie, gas, horno, parametros, fraccion_radiacion=1.0):
    conveccion = parametros["h_conv"] * (gas - superficie)
    radiacion = parametros["emisividad"] * 5.670374e-8 * ((horno + 273.15)**4 - (superficie + 273.15)**4)
    return conveccion + fraccion_radiacion * radiacion


def balance_energia(temperatura, gas, horno, parametros, malla, k_acero):
    k_radial = conductividad_radial(temperatura, k_acero, parametros)
    potencia = np.zeros_like(temperatura)

    # Conducción entre celdas radiales y axiales
    resistencia = 0.5 * malla["dr"] * (1 / k_radial[:, :-1] + 1 / k_radial[:, 1:])
    flujo = (temperatura[:, :-1] - temperatura[:, 1:]) * malla["area_radial"][1:-1, None] / resistencia
    potencia[:, :-1] -= flujo
    potencia[:, 1:] += flujo
    area_axial = malla["area_axial"]
    resistencia = 0.5 * malla["dz"] * (1 / k_acero[:, :, :-1] + 1 / k_acero[:, :, 1:])
    flujo = (temperatura[:, :, :-1] - temperatura[:, :, 1:]) * area_axial[:, None] / resistencia
    potencia[:, :, :-1] -= flujo
    potencia[:, :, 1:] += flujo

    # Conducción entre rollos a través de las placas
    resistencia = (0.5 * malla["dz"] * (1 / k_acero[:-1, :, -1] + 1 / k_acero[1:, :, 0])
                   + parametros["e_placa"] / parametros["k_placa"])
    flujo = (temperatura[:-1, :, -1] - temperatura[1:, :, 0]) * area_axial / resistencia
    potencia[:-1, :, -1] -= flujo
    potencia[1:, :, 0] += flujo

    # Convección y radiación sobre las superficies expuestas
    for cara in (0, -1):
        factor = parametros.get("f_rad_interior", 1.0) if cara == 0 else 1.0
        potencia[:, cara] += flujo_superficie(temperatura[:, cara], gas, horno, parametros, factor) * malla["area_radial"][cara]
    potencia[-1, :, -1] += flujo_superficie(temperatura[-1, :, -1], gas, horno, parametros) * area_axial
    return potencia


def rhs(t, estado, parametros, malla, conductividad, calor_especifico, T_horno, T_gas):
    temperatura = estado.reshape(parametros["n_rollos"], parametros["N_r"], parametros["N_z"])
    potencia = balance_energia(temperatura, T_gas(t), T_horno(t), parametros, malla, conductividad(temperatura))
    capacidad = parametros["rho"] * malla["volumen_acero"] * calor_especifico(temperatura)
    return (potencia / capacidad).ravel()


def patron_jacobiano(n_rollos, N_r, N_z):
    indices = np.arange(n_rollos * N_r * N_z).reshape(n_rollos, N_r, N_z)
    origen = np.concatenate((indices[:, :-1].ravel(), indices[:, :, :-1].ravel(), indices[:-1, :, -1].ravel()))
    vecino = np.concatenate((indices[:, 1:].ravel(), indices[:, :, 1:].ravel(), indices[1:, :, 0].ravel()))
    filas = np.concatenate((indices.ravel(), origen, vecino))
    columnas = np.concatenate((indices.ravel(), vecino, origen))
    return coo_matrix((np.ones(filas.size, dtype=bool), (filas, columnas)),
                      shape=(indices.size, indices.size)).tocsc()


def calor_neto(temperatura, inicial, masa, calor_especifico):
    calor = np.empty(temperatura.shape[:2])
    primitiva = calor_especifico.antiderivative() if hasattr(calor_especifico, "antiderivative") else None
    for rollo in range(temperatura.shape[1]):
        temperatura_rollo = temperatura[:, rollo]
        if primitiva is None:
            cambio = temperatura_rollo - inicial
            entalpia = cambio * calor_especifico(inicial + cambio / 2)
        else:
            entalpia = primitiva(temperatura_rollo) - primitiva(inicial)
        calor[:, rollo] = np.einsum("trz,rz->t", entalpia, masa)
    return calor


def simular(parametros, T_horno, T_gas):
    malla = construir_malla(parametros)
    conductividad, calor_especifico = aceros[parametros["acero"]]
    forma = (parametros["n_rollos"], parametros["N_r"], parametros["N_z"])
    final = parametros["t_total_h"] * 3600
    paso = parametros["paso_temporal"]
    if final <= 0 or paso <= 0:
        raise ValueError("La duración y el paso de salida deben ser positivos.")
    tiempos = np.append(np.arange(0, final, paso), final)
    inicial = parametros["T_inicial"]
    solucion = solve_ivp(rhs, (0, final), np.full(np.prod(forma), inicial), method="BDF",
                         t_eval=tiempos, args=(parametros, malla, conductividad, calor_especifico, T_horno, T_gas),
                         jac_sparsity=patron_jacobiano(*forma), rtol=parametros["rtol"],
                         atol=parametros["atol"], max_step=parametros["paso_maximo"])
    if not solucion.success:
        raise RuntimeError(solucion.message)
    temperatura = solucion.y.T.reshape(-1, *forma)
    calor = calor_neto(temperatura, inicial, parametros["rho"] * malla["volumen_acero"], calor_especifico)
    return {"t": solucion.t, "T": temperatura, "parametros": parametros, "malla": malla,
            "calor_rollos_J": calor, "calor_columna_J": calor.sum(axis=1),
            "objetivos": indicadores_objetivo(solucion.t, temperatura.min(axis=(2, 3)), parametros["objetivos"]),
            "evaluaciones_rhs": solucion.nfev}
