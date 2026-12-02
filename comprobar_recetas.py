import json
from pathlib import Path

import numpy as np

from biblioteca import PROBETAS, diagnosticar, seleccionar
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
    captura = {("cedencia", 0): 172, ("cedencia", 1): 205, ("traccion", 0): 359.94,
               ("traccion", 1): 564.75, ("elongacion", 0): 29, ("elongacion", 1): 45}
    frontera = min(r["propiedades"]["cedencia"][1]["valor"] for r in b["recetas"] if r["estado_en_dominio"])
    casos = {"alcanzable": {("elongacion", 0): 15},
             "mas_estricto": {("elongacion", 0): 28},
             "incompatible": {("elongacion", 0): 30, ("cedencia", 0): 350},
             "captura": captura, "solo_cedencia": {("cedencia", 0): 172, ("cedencia", 1): 205},
             "extrapolacion": {("cedencia", 1): np.nextafter(frontera, -np.inf)},
             "fuera": {("elongacion", 0): 95}, "techo": {("elongacion", 1): 45},
             "iguales": {("cedencia", 0): 205, ("cedencia", 1): 205},
             "frontera": {("cedencia", 1): frontera},
             "apenas_fuera": {("cedencia", 1): np.nextafter(frontera, -np.inf)}}
    resultados = {k: seleccionar(b, v) for k, v in casos.items()}
    simple, estricto = resultados["alcanzable"], resultados["mas_estricto"]
    assert simple[1] and estricto[1] and simple[0] != estricto[0]
    assert all(resultados[k][1] for k in ("techo", "frontera"))
    assert all(not resultados[k][1] for k in ("incompatible", "iguales", "fuera", "apenas_fuera"))
    detalle = diagnosticar(b, captura)
    assert detalle["propiedades_fuera"] == ["cedencia"] and not detalle["cumple"]
    assert diagnosticar(b, casos["solo_cedencia"])["fuera_de_rango"]
    assert not diagnosticar(b, casos["incompatible"])["fuera_de_rango"]
    assert not diagnosticar(b, {("cedencia", 1): b["alcance_ley"][0][0]})["fuera_de_rango"]
    faltas = [(d["propiedad"], d["lado"], d["rollo"], round(-d["margen"], 2))
              for d in detalle["limites"] if d["margen"] < 0]
    assert detalle["id"] == "4-899-16-6" and not detalle["en_dominio"]
    assert faltas == [("cedencia", 1, 3, 39.25), ("traccion", 0, 2, 6.14)]
    extrapolada = diagnosticar(b, casos["extrapolacion"])
    assert not extrapolada["en_dominio"] and not extrapolada["cumple"] and extrapolada["limites"][0]["margen"] > 0
    assert b["referencia_publicada"] == json.loads(PROBETAS.read_text(encoding="utf8"))
    assert len(b["referencia_publicada"]["probetas"]) == 7
    assert [600, 174, 311, 34] in b["referencia_publicada"]["probetas"]
    for limites in [{}, {("cedencia", 0): np.nan}, {("elongacion", 1): np.inf},
                    {("cedencia", 0): 350, ("cedencia", 1): 340}]:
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
        for i, nombre in enumerate(PROPIEDADES):
            valores = r["propiedades"][nombre]
            assert b["alcance_ley"][i][0] <= valores[0]["valor"] <= valores[1]["valor"] <= b["alcance_ley"][i][1]
            assert valores[0]["valor"] <= valores[1]["valor"]
            assert all(len(v["acero"]) == len(r["h"]) for v in valores)
        assert len(r["h"]) == len(r["orden"]) == len(r["pared"]) == len(r["gas"])
    a, c = (recetas["4-899-8-" + str(d)] for d in (3, 6))
    diferencia = c["propiedades"]["elongacion"][0]["valor"] - a["propiedades"]["elongacion"][0]["valor"]
    assert abs(diferencia) > 0.1
    entradas = {k: {p + str(lado): valor for (p, lado), valor in limites.items()} for k, limites in casos.items()}
    return {"busquedas": resultados, "entradas": entradas, "captura": detalle, "dominio": b["dominio"],
            "fuera_de_rango": {k: diagnosticar(b, v)["fuera_de_rango"] for k, v in casos.items()},
            "efecto_descenso_alargamiento_pct": diferencia}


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

