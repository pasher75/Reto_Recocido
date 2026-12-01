import json
from pathlib import Path

import numpy as np

from biblioteca import seleccionar
from inversion import ajustar_horno
from recetas import BASE, PROPIEDADES, campo, respuesta_horno


def leer_biblioteca():
    ruta = Path(__file__).resolve().parent / "interfaz" / "biblioteca.js"
    return json.loads(ruta.read_text(encoding="utf8").removeprefix("const biblioteca = ").strip()[:-1])


def evaluar_validacion(calibracion, limites):
    filas = []
    for muestra in calibracion["validacion"]:
        previsto = True
        observado = True
        for (nombre, lado), valor in limites.items():
            i = PROPIEDADES.index(nombre)
            signo = 1 if lado == 0 else -1
            previsto &= signo * (muestra["pred"][i] - valor) >= 0
            observado &= signo * (muestra["medido"][i] - valor) >= 0
        filas.append({"muestra": muestra["muestra"], "predice_cumple": bool(previsto),
                      "cumple_ensayo": bool(observado), "falso_aprobado": bool(previsto and not observado)})
    return filas


def comprobar(b):
    casos = {"alcanzable": {("elongacion", 0): 15},
             "mas_estricto": {("elongacion", 0): 28},
             "incompatible": {("elongacion", 0): 30, ("cedencia", 0): 350}}
    resultados = {k: seleccionar(b, v) for k, v in casos.items()}
    simple, estricto, conflicto = resultados.values()
    assert simple[1] and estricto[1] and simple[0] != estricto[0] and not conflicto[1]
    for limites in [{}, {("elongacion", 0): 95}, {("cedencia", 0): 350, ("cedencia", 1): 340}]:
        try:
            seleccionar(b, limites)
        except ValueError:
            pass
        else:
            raise AssertionError("Se esperaba un error para los límites indicados.")
    recetas = {r["id"]: r for r in b["recetas"]}
    assert b["base"] in recetas and len(recetas) == len(b["recetas"])
    for r in recetas.values():
        assert r["max_C"][-1] <= b["liberacion_C"] and r["liberacion_h"] >= r["h"][-1] - 1e-5
        for valores in r["propiedades"].values():
            assert valores[0]["valor"] <= valores[1]["valor"]
            assert all(len(v["acero"]) == len(r["h"]) for v in valores)
        assert len(r["h"]) == len(r["orden"]) == len(r["pared"]) == len(r["gas"])
    a, c = (recetas["4-899-8-" + str(d)] for d in (3, 6))
    diferencia = c["propiedades"]["elongacion"][0]["valor"] - a["propiedades"]["elongacion"][0]["valor"]
    assert abs(diferencia) > 0.1
    return {"busquedas": resultados, "efecto_descenso_alargamiento_pct": diferencia}


def comprobar_fases_y_horno():
    referencia = campo(BASE, malla=(5, 6), fin=12)
    candidato = campo((4, 899, 6, 3), malla=(5, 6), fin=12)
    comun = referencia["t"] < 10 * 3600
    np.testing.assert_allclose(referencia["T"][comun], candidato["T"][comun], atol=0.002)
    horas = np.linspace(0, 10, 61)
    consigna = np.interp(horas, [0, 3, 6, 10], [25, 820, 820, 25])
    lote = {"horas": horas, "consigna": consigna, "sigma_gas": 2, "sigma_pared": 2}
    for canal, par in [("pared", (0.95, 0.4)), ("gas", (0.7, 1.2))]:
        lote[canal] = respuesta_horno(horas, consigna, 25., *par)
    ajuste = ajustar_horno([lote])
    np.testing.assert_allclose(ajuste["pared"], [0.95, 0.4], atol=1e-5)
    np.testing.assert_allclose(ajuste["gas"], [0.7, 1.2], atol=1e-5)


if __name__ == "__main__":
    comprobar_fases_y_horno()
    print(json.dumps(comprobar(leer_biblioteca()), ensure_ascii=False, indent=2))

