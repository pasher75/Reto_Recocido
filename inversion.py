import json
import hashlib
from pathlib import Path
from importlib.metadata import version

import numpy as np
from scipy.optimize import least_squares

from recetas import (BASE, CARGA, ESCALA, MALLA, PROPIEDADES, REFERENCIA, SIGMA_ENSAYO, campo, indice_liberacion,
                     estado_metalurgico, fronteras, fronteras_medidas, muestra, propiedades,
                     respuesta_horno)


# Diseño sintético de termopares y ensayos
SENSORES = [(1, 0.58, 0.60), (2, 0.88, 0.80), (3, 0.48, 1.27)]
POSICIONES = [*SENSORES, (1, 0.29, 0.35), (2, 0.65, 0.22), (3, 0.84, 1.04)]
TRATAMIENTOS = [(4, 820, 3, 3), (3, 899, 4, 6), (4, 840, 10, 6),
                (4, 899, 16, 6), (3, 850, 6, 3), (4, 875, 8, 6)]
VERDAD = [3.55, 4.25, 0.86]
COEF_SINTETICOS = np.array([[475., -255.], [575., -215.], [7., 30.]])
CARPETA = Path(__file__).resolve().parent / "resultados_recetas"


def guardar(nombre, datos):
    CARPETA.mkdir(exist_ok=True)
    (CARPETA / nombre).write_text(json.dumps(datos, ensure_ascii=False, allow_nan=False,
                                           indent=2), encoding="utf8")


def observaciones_demo(f_rad_interior=1.0):
    azar = np.random.default_rng(1010)
    lotes = []
    for i, receta in enumerate(TRATAMIENTOS):
        fin = receta[0] + receta[2] + receta[3] + 28
        horas = np.arange(0, fin + 0.01, 0.25)
        pared, gas = fronteras(receta)
        registro = {"lote": f"S{i + 1}", "grado": "SAE 1010", "uso": "validación" if i >= 4 else "ajuste",
                    "receta": receta, "horas": horas.tolist(), "carga": CARGA,
                    "pared": pared(horas * 3600).tolist(), "gas": gas(horas * 3600).tolist(),
                    "termopares": [], "probetas": []}
        perfiles = fronteras_medidas(horas, registro["pared"], registro["gas"])
        malla_fina = tuple(round(1.25 * n) for n in MALLA)
        res = campo(receta, VERDAD, malla_fina, 150, fin, perfiles, f_rad_interior)
        tiempos = np.arange(1, fin, 1.5)
        for posicion in SENSORES:
            valores = muestra(res, *posicion, tiempos) + azar.normal(0, 2, len(tiempos))
            registro["termopares"].append({"pos": posicion, "h": tiempos.tolist(),
                                           "T": valores.tolist(), "sigma": 2.})
        for posicion in POSICIONES:
            historia = muestra(res, *posicion, horas)
            pred = propiedades(estado_metalurgico(historia, horas), COEF_SINTETICOS)
            registro["probetas"].append({"pos": posicion,
                                         "y": (pred + azar.normal(0, SIGMA_ENSAYO)).tolist()})
        lotes.append(registro)
    return lotes


def reproducir(lote, transporte, fin=None, malla=MALLA):
    horas = lote["horas"]
    perfiles = fronteras_medidas(horas, lote["pared"], lote["gas"])
    return campo(lote["receta"], transporte, malla, 300,
                 horas[-1] if fin is None else fin, perfiles)


def ajustar_transporte(lotes):
    # Inversión regularizada y sensibilidad de las observaciones
    def residuos(x):
        ruido = []
        for lote in lotes:
            fin = max(max(sensor["h"]) for sensor in lote["termopares"])
            res = reproducir(lote, REFERENCIA + ESCALA * x, fin)
            for sensor in lote["termopares"]:
                calculo = muestra(res, *sensor["pos"], sensor["h"])
                ruido.extend((calculo - sensor["T"]) / sensor["sigma"])
        return np.r_[ruido, x]

    def jacobiano(x):
        base = residuos(x)
        return np.column_stack([(residuos(x + d) - base) / 0.025
                                for d in 0.025 * np.eye(3)])

    ajuste = least_squares(residuos, np.zeros(3), jac=jacobiano, bounds=(-1.8, 1.8),
                           ftol=1e-4, xtol=1e-3)
    if not ajuste.success:
        raise RuntimeError(ajuste.message)
    j = ajuste.jac[:-3]
    cov = np.linalg.inv(ajuste.jac.T @ ajuste.jac)
    sd = np.sqrt(np.diag(cov))
    return {"parametros": (REFERENCIA + ESCALA * ajuste.x).tolist(),
            "cov": (cov * np.outer(ESCALA, ESCALA)).tolist(),
            "correlacion": (cov / np.outer(sd, sd)).tolist(),
            "valores_singulares": np.linalg.svd(j, compute_uv=False).tolist(),
            "residuos_normalizados": ajuste.fun[:-3].tolist(),
            "sigma_solo_fronteras": ESCALA.tolist(), "sigma_con_termopares": (sd * ESCALA).tolist()}


def ajustar_horno(lotes):
    # Respuesta de pared y gas a la consigna registrada
    ajuste = {}
    registros = [lote for lote in lotes if "consigna" in lote]
    for lote in registros:
        if (len(lote["consigna"]) != len(lote["horas"]) or lote["sigma_pared"] <= 0
                or lote["sigma_gas"] <= 0 or not np.isfinite(lote["consigna"]).all()):
            raise ValueError("Revise las consignas sincronizadas y sus incertidumbres.")
    for canal in ("pared", "gas"):
        def errores(p):
            diferencias = []
            for lote in registros:
                real = np.asarray(lote[canal])
                curva = respuesta_horno(lote["horas"], lote["consigna"], real[0], *p)
                diferencias.extend((curva - real) / lote["sigma_" + canal])
            return diferencias
        if registros:
            fit = least_squares(errores, [0.9, 0.5], bounds=([0.01, 0.01], [2, 12]))
            ajuste[canal] = fit.x.tolist()
    return ajuste


def ajustar(lotes, evidencia="Datos sintéticos"):
    entrenamiento = [l for l in lotes if l["uso"] == "ajuste"]
    if not entrenamiento or not any(l["uso"] == "validación" for l in lotes):
        raise ValueError("Separe lotes completos de ajuste y validación.")
    if len({l["lote"] for l in lotes}) != len(lotes):
        raise ValueError("Cada lote debe tener un identificador único.")
    for lote in lotes:
        carga = lote["carga"]
        fija = {k: v for k, v in CARGA.items() if k not in ("carbono_pct", "reduccion")}
        if (lote["uso"] not in ("ajuste", "validación") or lote.get("grado", "SAE 1010") != "SAE 1010"
                or any(carga.get(k) != v for k, v in fija.items())):
            raise ValueError("Uso o carga fuera del caso académico documentado.")
        if not (0 < carga["reduccion"] < 1 and 0 < carga["carbono_pct"] < 1):
            raise ValueError("Revise la fracción de reducción y el carbono en porcentaje másico.")
        if any(s["sigma"] <= 0 for s in lote["termopares"]):
            raise ValueError("La incertidumbre de cada termopar debe ser positiva.")
    termico = ajustar_transporte(entrenamiento)
    x, y, validos, ubicaciones, errores_tc, errores_tiempo = [], [], [], [], [], []
    for lote in lotes:
        res = reproducir(lote, termico["parametros"])
        for sensor in lote["termopares"]:
            if lote["uso"] == "validación":
                calculo = muestra(res, *sensor["pos"], sensor["h"])
                errores_tc.extend(calculo - sensor["T"])
                def llegada(serie):
                    indices = np.flatnonzero(np.asarray(serie) >= 650)
                    if indices.size and indices[0] > 0:
                        k = indices[0]
                        return np.interp(650, serie[k-1:k+1], sensor["h"][k-1:k+1])
                a, b = llegada(calculo), llegada(sensor["T"])
                if a is not None and b is not None:
                    errores_tiempo.append(float(a - b))
        for probeta in lote["probetas"]:
            historia = muestra(res, *probeta["pos"], lote["horas"])
            x.append(estado_metalurgico(historia, lote["horas"], lote["carga"]))
            y.append(probeta["y"])
            validos.append(lote["uso"] == "validación")
            ubicaciones.append([lote["lote"], *probeta["pos"]])
    prueba = np.array(validos)
    diseno = np.column_stack((np.ones(len(x)), x))
    y = np.asarray(y)
    coef, covarianzas = [], []
    for i, sentido in enumerate([-1, -1, 1]):
        prior = ([460, -230], [560, -190], [9, 25])[i]
        escala = np.array([70, 90]) if i < 2 else np.array([8, 12])
        def residuos(p):
            datos = (diseno[~prueba] @ p - y[~prueba, i]) / SIGMA_ENSAYO[i]
            return np.r_[datos, (p - prior) / escala]
        limites = ([0, -600], [900, 0]) if sentido < 0 else ([0, 0], [40, 80])
        ajuste = least_squares(residuos, prior, bounds=limites)
        coef.append(ajuste.x)
        covarianzas.append(np.linalg.inv(ajuste.jac.T @ ajuste.jac).tolist())
    pred = diseno @ np.asarray(coef).T
    error = pred[prueba] - y[prueba]
    firma = hashlib.sha256(json.dumps(lotes, sort_keys=True).encode()).hexdigest()
    programas = np.array([l["receta"] for l in entrenamiento])
    # Diferencia de extremos locales de la receta base entre las dos mallas finales
    extremos = []
    mallas = [MALLA, tuple(round(1.25 * n) for n in MALLA)]
    horno = ajustar_horno(entrenamiento)
    perfiles = None
    if horno:
        fin = BASE[0] + BASE[2] + BASE[3] + 75
        h = np.linspace(0, fin, fin * 60 + 1)
        orden = fronteras(BASE)[0](h * 3600)
        perfiles = fronteras_medidas(h, *[respuesta_horno(h, orden, 25, *horno[k]) for k in ("pared", "gas")])
    for malla in mallas:
        res = campo(BASE, termico["parametros"], malla=malla, perfiles=perfiles)
        fin = indice_liberacion(res, BASE) + 1
        estado = estado_metalurgico(res["T"][:fin], res["t"][:fin] / 3600)
        extremos.append(propiedades(np.array([estado.min(), estado.max()]), np.array(coef)))
    return {"version": 2, "evidencia": evidencia, "observaciones_sha256": firma,
            "mallas_discretizacion": mallas, "margen_discretizacion": np.abs(extremos[1] - extremos[0]).max(axis=0).tolist(),
            "versiones": {p: version(p) for p in ("numpy", "scipy")},
            "ambito": {"grado": "SAE 1010", "carga": CARGA,
                       "reduccion": [min(l["carga"]["reduccion"] for l in entrenamiento),
                                     max(l["carga"]["reduccion"] for l in entrenamiento)],
                       "carbono_pct": [min(l["carga"]["carbono_pct"] for l in entrenamiento),
                                       max(l["carga"]["carbono_pct"] for l in entrenamiento)],
                       "rangos_fases": np.stack([programas.min(axis=0), programas.max(axis=0)], axis=1).tolist()},
            "horno": horno,
            "fuente_transporte": [l["lote"] for l in entrenamiento],
            "termico": termico, "coef": np.asarray(coef).tolist(), "cov_mecanica": covarianzas,
            "residuos_ajuste": (pred[~prueba] - y[~prueba]).tolist(),
            "propiedades": PROPIEDADES, "dominio_estado": [min(np.array(x)[~prueba]), max(np.array(x)[~prueba])],
            "dominio_observado": np.stack([y[~prueba].min(axis=0), y[~prueba].max(axis=0)], axis=1).tolist(),
            "sigma_pred": np.maximum(SIGMA_ENSAYO, np.sqrt(np.mean((pred[~prueba] - y[~prueba])**2, axis=0))).tolist(),
            "rmse_validacion": np.sqrt(np.mean(error ** 2, axis=0)).tolist(),
            "rmse_termopares_C": float(np.sqrt(np.mean(np.square(errores_tc)))),
            "errores_llegada_650_h": errores_tiempo,
            "validacion": [{"muestra": sitio, "pred": p.tolist(), "medido": m.tolist()}
                           for sitio, p, m, v in zip(ubicaciones, pred, y, validos) if v],
            "lotes_ajuste": [l["lote"] for l in entrenamiento],
            "lotes_reservados": [l["lote"] for l in lotes if l["uso"] == "validación"]}


if __name__ == "__main__":
    registros = observaciones_demo()
    guardar("observaciones.json", registros)
    guardar("calibracion.json", ajustar(registros))
    # Contraste de inversión con una frontera interior distinta en el generador
    contraste = ajustar(observaciones_demo(f_rad_interior=0.5))
    guardar("contraste_interior.json", {"factor_generador": 0.5, "factor_inversion": 1.0,
            "parametros_generadores": VERDAD, "parametros_recuperados": contraste["termico"]["parametros"],
            "lotes_reservados": contraste["lotes_reservados"], "rmse_propiedades": contraste["rmse_validacion"],
            "rmse_termopares_C": contraste["rmse_termopares_C"]})

