import itertools

import numpy as np

from inversion import reproducir
from recetas import (ESCALA, MALLA, campo, estado_metalurgico, indice_liberacion, muestra, propiedades)


def comparar_mediciones(calibracion, lotes, minimo_pct=25):
    # Incertidumbre de la receta bajo dos diseños de medición
    coef = np.asarray(calibracion["coef"])
    sigma = calibracion["sigma_pred"][2]
    cov_mecanica = np.asarray(calibracion["cov_mecanica"])[2]
    centro = np.array(calibracion["termico"]["parametros"])
    lote = next(l for l in lotes if l["uso"] == "ajuste")
    horas = np.arange(1, lote["horas"][-1], 1.5)
    posiciones = [(1, 0.58, 0.60), (2, 0.9145, 0.80)]
    base = reproducir(lote, centro)
    columnas = []
    for paso in np.eye(3) * ESCALA * 0.05:
        variado = reproducir(lote, centro + paso)
        columnas.append([(muestra(variado, *p, horas) - muestra(base, *p, horas)) / (0.05 * 2)
                         for p in posiciones])
    interior, superficie = np.asarray(columnas).transpose(1, 2, 0)
    resultados = []
    fracciones = {}
    for nombre, j in [("Sólo pared y gas", np.zeros((0, 3))), ("Termopar interior", interior),
                      ("Termopar superficial", superficie), ("Interior y superficie", np.vstack([interior, superficie]))]:
        cov = np.linalg.inv(np.eye(3) + j.T @ j)
        sigma_hueco = ESCALA[0] * np.sqrt(cov[0, 0])
        predicciones = []
        for horas_meseta, descenso in itertools.product((6, 8, 10, 12), (3, 6)):
            receta = (4, 899, horas_meseta, descenso)
            por_escenario = []
            for signo in (-1, 0, 1):
                transporte = centro.copy()
                transporte[0] += signo * sigma_hueco
                clave = (receta, transporte[0])
                if clave not in fracciones:
                    res = campo(receta, transporte, malla=MALLA)
                    fin = indice_liberacion(res, receta) + 1
                    estado = estado_metalurgico(res["T"][:fin], res["t"][:fin] / 3600)
                    fracciones[clave] = float(estado.min())
                fraccion = fracciones[clave]
                diseno = np.array([1, fraccion])
                media = propiedades(fraccion, coef)[2]
                error = np.sqrt(sigma**2 + diseno @ cov_mecanica @ diseno)
                banda = 2 * error + calibracion["margen_discretizacion"][2]
                por_escenario.append([float(media - banda), float(media + banda)])
            predicciones.append({"meseta_h": horas_meseta, "descenso_h": descenso,
                                 "bajo": min(p[0] for p in por_escenario),
                                 "alto": max(p[1] for p in por_escenario)})
        inciertas = sum(p["bajo"] < minimo_pct <= p["alto"] for p in predicciones)
        ancho = np.mean([p["alto"] - p["bajo"] for p in predicciones])
        resultados.append({"medicion": nombre, "sigma_hueco_um": float(sigma_hueco), "recetas_ambiguas": inciertas,
                           "amplitud_media_pct": float(ancho), "recetas": predicciones})
    return sorted(resultados, key=lambda f: (f["recetas_ambiguas"], f["amplitud_media_pct"]))


if __name__ == "__main__":
    import json
    from inversion import CARPETA, guardar

    ajuste = json.loads((CARPETA / "calibracion.json").read_text(encoding="utf8"))
    lotes = json.loads((CARPETA / "observaciones.json").read_text(encoding="utf8"))
    guardar("mediciones.json", comparar_mediciones(ajuste, lotes))

