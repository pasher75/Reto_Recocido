import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import brentq, minimize

from analisis import tiempo_liberacion, tiempo_objetivo
from inversion import guardar
from modelo import flujo_superficie
from perfiles import perfil_por_tramos
from recetas import BASE, LIBERACION_C, MALLA, campo, fronteras


def balance(res):
    m, p, T = res["malla"], res["parametros"], res["T"]
    gas, pared = res["gas"][:, None, None], res["pared"][:, None, None]
    potencia = np.zeros(len(T))
    for cara in (0, -1):
        factor = p.get("f_rad_interior", 1.0) if cara == 0 else 1.0
        flujo = flujo_superficie(T[:, :, cara, :], gas, pared, p, factor)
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
    ajustes = []
    tolerancia_min = 15
    for malla in [(20, 31), (25, 39), (32, 49), (40, 61)]:
        res = campo(BASE, malla=malla, paso=30, fin=12)
        minima = res["T"].min(axis=(1, 2, 3))
        llegada = float(tiempo_objetivo(res["t"], minima, 650))
        assert np.all(np.diff(minima) >= -1e-6)
        filas.append({"malla": malla, "paso_s": 30, "llegada_h": llegada,
                      "error_balance_relativo": balance(res)})
        del res
        if len(filas) < 3:
            continue
        trio = filas[-3:]
        a, b, c = [f["llegada_h"] for f in trio]
        h = [1 / np.sqrt(np.prod(f["malla"])) for f in trio]
        r32, r21 = h[0] / h[1], h[1] / h[2]
        razon = (b - a) / (c - b)
        p = brentq(lambda p: (r32**p - 1) / (1 - r21**(-p)) - razon, 0.01, 10)
        extrapolada = c + (c - b) / (r21**p - 1)
        gci21 = 1.25 * abs(extrapolada - c)
        gci32 = 1.25 * abs(b - a) / (r32**p - 1)
        cociente = (gci32 / b) / (r21**p * gci21 / c)
        # Contraste adicional con el orden uno de la frontera aplicada al centro de celda
        asintotico = abs(cociente - 1) <= 0.1 and abs(p - 1) <= 0.1
        ajustes.append({"mallas": [f["malla"] for f in trio], "p": p, "richardson_h": extrapolada,
                        "razones_malla": [r32, r21], "gci_fina_min": 60*gci21, "gci_media_min": 60*gci32,
                        "cociente_asintotico": cociente, "asintotico": bool(asintotico)})
        if asintotico:
            break
    assert asintotico and abs(c - b) < gci21
    for f in filas:
        f["distancia_richardson_min"] = abs(f["llegada_h"] - extrapolada) * 60
    elegida = next(f for f in filas if f["distancia_richardson_min"] <= tolerancia_min)
    assert tuple(elegida["malla"]) == MALLA
    llegada = elegida["llegada_h"]
    margen_min = 1.25 * elegida["distancia_richardson_min"]
    # Barrido en minutos de la historia de calentamiento común
    duraciones = np.arange(961)
    permanencias = np.maximum(0, 4 + duraciones / 60 - llegada)
    primero = int(duraciones[permanencias >= 1][0])
    opt = minimize(lambda x: x[0], [8.], method="SLSQP", bounds=[(0, 16)],
                   constraints=[{"type": "ineq", "fun": lambda x: 4 + x[0] - llegada - 1}])
    assert opt.success and int(np.ceil(60 * opt.x[0] - 1e-7)) == primero
    comprobacion = {}
    protegido = primero + int(np.ceil(margen_min))
    for minuto in [primero - 1, primero, protegido]:
        fin = 4 + minuto / 60
        res = campo((4, 899, minuto / 60, 6), malla=MALLA, paso=30, fin=fin)
        llegada_corta = res["objetivos"][650]["llegada_h"][-1]
        np.testing.assert_allclose(llegada_corta, llegada, rtol=0, atol=1e-5)
        comprobacion[str(minuto)] = float(res["objetivos"][650]["permanencia_maxima_h"][-1] * 60)
    assert comprobacion[str(primero-1)] < 60 <= comprobacion[str(primero)]
    assert comprobacion[str(protegido)] >= 60 + margen_min
    assert max(f["error_balance_relativo"] for f in filas) < 0.002
    # Sensibilidad estructural para la misma receta protegida
    receta = (4, 899, protegido / 60, 6)
    interior = []
    for factor in [1., 0.5, 0.]:
        res = campo(receta, malla=MALLA, paso=60, f_rad_interior=factor)
        maximas = res["T"].max(axis=(1, 2, 3))
        cruce = res["objetivos"][650]["llegada_h"][-1]
        interior.append({"factor": factor, "llegada_650_h": float(cruce) if np.isfinite(cruce) else None,
                         "liberacion_h": tiempo_liberacion(res["t"], maximas, 4 + receta[2], LIBERACION_C),
                         "error_balance_relativo": balance(res)})
        if factor == 1:
            umbrales = {str(u): tiempo_liberacion(res["t"], maximas, 4 + receta[2], u) for u in (150,200,250,300)}
        del res
    assert max(f["error_balance_relativo"] for f in interior) < 0.002
    return {"convergencia": filas, "ajustes_gci": ajustes, "tolerancia_min": tolerancia_min,
            "malla": MALLA, "gci_malla_min": margen_min, "primer_minuto": primero, "meseta_protegida_min": protegido,
            "slsqp_h": float(opt.x[0]), "permanencia_min": comprobacion, "sensibilidad_interior": interior,
            "liberacion_por_umbral_h": umbrales, "liberacion_C": LIBERACION_C}



if __name__ == "__main__":
    guardar("verificacion_termica.json", verificar())

