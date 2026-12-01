import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import minimize

from analisis import tiempo_objetivo
from inversion import guardar
from modelo import flujo_superficie
from perfiles import perfil_por_tramos
from recetas import BASE, campo, fronteras


def balance(res):
    m, p, T = res["malla"], res["parametros"], res["T"]
    gas, pared = res["gas"][:, None, None], res["pared"][:, None, None]
    potencia = np.zeros(len(T))
    for cara in (0, -1):
        flujo = flujo_superficie(T[:, :, cara, :], gas, pared, p)
        potencia += flujo.sum(axis=(1, 2)) * m["area_radial"][cara]
    flujo = flujo_superficie(T[:, -1, :, -1], gas[:, 0], pared[:, 0], p)
    potencia += flujo @ m["area_axial"]
    entrada = cumulative_trapezoid(potencia, res["t"], initial=0)
    entalpia = res["calor_columna_J"]
    return float(np.max(np.abs(entrada - entalpia)) / np.max(np.abs(entalpia)))


def verificar():
    # Referencia histórica y convergencia
    pared, gas = fronteras(BASE)
    segundos = np.arange(0, 26 * 3600 + 1, 60)
    for perfil, cima in [(pared, 899), (gas, 635)]:
        historico = perfil_por_tramos([0, 4, 20, 26], [25, cima, cima, 25])
        np.testing.assert_allclose(perfil(segundos), historico(segundos), atol=1e-9)
    corta = (4, 899, 6.1, 3)
    antes = segundos[segundos < 10.1 * 3600]
    for a, b in zip(fronteras(BASE), fronteras(corta)):
        np.testing.assert_allclose(a(antes), b(antes), atol=1e-10)
    filas = []
    for malla, paso in [((8, 9), 300), ((20, 31), 60), ((25, 39), 30)]:
        res = campo(BASE, malla=malla, paso=paso, fin=26)
        minima = res["T"].min(axis=(1, 2, 3))
        llegada = float(tiempo_objetivo(res["t"], minima, 650))
        filas.append({"malla": malla, "paso_s": paso, "llegada_h": llegada,
                      "error_balance_relativo": balance(res)})
        if malla == (25, 39):
            h = res["t"] / 3600
            i = h <= 20
            assert np.all(np.diff(minima[i]) >= -1e-6)
            assert abs(llegada - 9.16073) < 0.02
            del res
    # Barrido en minutos de la historia de calentamiento común
    duraciones = np.arange(961)
    permanencias = np.maximum(0, 4 + duraciones / 60 - llegada)
    primero = int(duraciones[permanencias >= 1][0])
    opt = minimize(lambda x: x[0], [8.], method="SLSQP", bounds=[(0, 16)],
                   constraints=[{"type": "ineq", "fun": lambda x: 4 + x[0] - llegada - 1}])
    assert opt.success and int(np.ceil(60 * opt.x[0] - 1e-7)) == primero
    comprobacion = {}
    for minuto in [366, primero - 1, primero]:
        fin = 4 + minuto / 60
        res = campo((4, 899, minuto / 60, 6), malla=(25, 39), paso=30, fin=fin)
        horas = res["objetivos"][650]["permanencia_maxima_h"][-1]
        comprobacion[str(minuto)] = float(horas * 60)
    assert comprobacion[str(primero-1)] < 60 <= comprobacion[str(primero)]
    assert max(f["error_balance_relativo"] for f in filas) < 0.002
    return {"convergencia": filas, "primer_minuto": primero, "slsqp_h": float(opt.x[0]),
            "permanencia_min": comprobacion, "margen_original_s": 16}


if __name__ == "__main__":
    guardar("verificacion_termica.json", verificar())

