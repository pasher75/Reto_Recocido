import hashlib
import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from inversion import CARPETA
from recetas import (BASE, CARGA, GRADO, LIBERACION_C, MALLA, PROPIEDADES, campo, estado_metalurgico,
                     fronteras, fronteras_medidas, indice_liberacion, propiedades, respuesta_horno)


def escenarios(calibracion):
    termico = calibracion["termico"]
    centro = np.array(termico["parametros"])
    valores, vectores = np.linalg.eigh(termico["cov"])
    casos = [centro]
    for desplazamiento in (2 * np.sqrt(valores) * vectores).T:
        casos.extend([centro - desplazamiento, centro + desplazamiento])
    return casos


def evaluar(receta, calibracion):
    casos = escenarios(calibracion)
    perfiles = None
    orden, _ = fronteras(receta)
    if calibracion["horno"]:
        fin = receta[0] + receta[2] + receta[3] + 75
        horas = np.linspace(0, fin, fin * 60 + 1)
        comando = orden(horas * 3600)
        respuestas = [respuesta_horno(horas, comando, 25, *calibracion["horno"][canal])
                      for canal in ("pared", "gas")]
        perfiles = fronteras_medidas(horas, *respuestas)
    corridas = [campo(receta, p, malla=MALLA, paso=300, perfiles=perfiles) for p in casos]
    k = max(indice_liberacion(res, receta) for res in corridas)
    nominal = corridas[0]
    horas = nominal["t"][:k+1] / 3600
    indices = np.unique(np.r_[np.arange(0, k, 4), k])
    limites = {p: [None, None] for p in PROPIEDADES}
    incertidumbre = np.asarray(calibracion["sigma_pred"])
    estados = []
    for s, res in enumerate(corridas):
        campo_t = res["T"][:k+1]
        if campo_t[-1].max() > LIBERACION_C:
            raise ValueError("La carga no se puede liberar.")
        estado = estado_metalurgico(campo_t, horas)
        estados.append([float(estado.min()), float(estado.max())])
        pred = propiedades(estado, np.array(calibracion["coef"]))
        for i, nombre in enumerate(PROPIEDADES):
            cov = np.array(calibracion["cov_mecanica"][i])
            var = cov[0, 0] + 2 * cov[0, 1] * estado + cov[1, 1] * estado**2
            banda = 2 * np.sqrt(np.maximum(var, 0) + incertidumbre[i]**2) + calibracion["margen_discretizacion"][i]
            for lado, extremo in enumerate((pred[..., i] - banda, pred[..., i] + banda)):
                indice = extremo.argmin() if lado == 0 else extremo.argmax()
                pos = np.unravel_index(indice, extremo.shape)
                valor = float(extremo[pos])
                previo = limites[nombre][lado]
                if previo and ((lado == 0 and previo["valor"] <= valor) or
                               (lado == 1 and previo["valor"] >= valor)):
                    continue
                rollo, r, z = pos
                limites[nombre][lado] = {
                    "valor": valor, "rollo": int(rollo + 1), "r": float(res["malla"]["r_c"][r]),
                    "z": float(res["malla"]["z_c"][z]), "escenario": s,
                    "acero": campo_t[(indices, *pos)].round(2).tolist()}
    bajo, alto = calibracion["dominio_estado"]
    cubierto = all(bajo <= a and b <= alto for a, b in estados)
    return {"id": "-".join(map(str, receta)), "fases": list(receta), "estado_en_dominio": cubierto,
            "liberacion_h": float(horas[-1]), "propiedades": limites,
            "h": horas[indices].round(5).tolist(), "orden": orden(nominal["t"][indices]).round(2).tolist(),
            "pared": nominal["pared"][indices].round(2).tolist(),
            "gas": nominal["gas"][indices].round(2).tolist(),
            "min_C": nominal["T"][indices].min(axis=(1, 2, 3)).round(2).tolist(),
            "max_C": nominal["T"][indices].max(axis=(1, 2, 3)).round(2).tolist()}


def construir(calibracion, procesos=1):
    if tuple(calibracion.get("mallas_discretizacion", [[]])[0]) != MALLA:
        raise ValueError("Recalibre el modelo en la malla de trabajo con inversion.py.")
    recetas = list(itertools.product([3, 4], [820, 899], [3, 8, 16], [3, 6]))
    limites = calibracion["ambito"]["rangos_fases"]
    for nombre in ("carbono_pct", "reduccion"):
        minimo, maximo = calibracion["ambito"][nombre]
        if not minimo <= CARGA[nombre] <= maximo:
            raise ValueError("Carga fuera del intervalo calibrado de " + nombre)
    recetas = [r for r in recetas if all(a <= v <= b for v, (a, b) in zip(r, limites))]
    if BASE not in recetas:
        raise ValueError("Se requiere una referencia dentro del dominio térmico de ajuste.")
    if procesos == 1:
        resultados = [evaluar(r, calibracion) for r in recetas]
    else:
        with ProcessPoolExecutor(procesos) as pool:
            resultados = list(pool.map(evaluar, recetas, itertools.repeat(calibracion)))
    if calibracion["evidencia"] != "Datos sintéticos":
        resultados = [r for r in resultados if r["estado_en_dominio"]]
        if not any(tuple(r["fases"]) == BASE for r in resultados):
            raise ValueError("Faltan ensayos que cubran el estado local de la receta de referencia.")
    # Envolvente de la ley puntual con incertidumbre en ambos extremos del estado
    extremos = propiedades(np.array([0., 1.]), np.array(calibracion["coef"]))
    cov = np.asarray(calibracion["cov_mecanica"])
    var = np.stack([cov[:, 0, 0], cov.sum(axis=(1, 2))])
    banda = 2 * np.sqrt(np.maximum(var, 0) + np.square(calibracion["sigma_pred"])) + calibracion["margen_discretizacion"]
    alcance = np.column_stack(((extremos - banda).min(axis=0), (extremos + banda).max(axis=0)))
    return {"version": version_biblioteca(calibracion), "grado": GRADO, "carga": CARGA,
            "alcance_ley": alcance.tolist(), "malla": MALLA, "f_rad_interior": 1.0,
            "referencia_publicada": json.loads(PROBETAS.read_text(encoding="utf8")),
            "evidencia": calibracion["evidencia"], "liberacion_C": LIBERACION_C,
            "base": "-".join(map(str, BASE)), "propiedades": PROPIEDADES,
            "fronteras": "Respuesta calibrada" if calibracion["horno"] else "Pared y gas prescritos",
            "sigma": calibracion["sigma_pred"],
            "dominio": calibracion["dominio_observado"], "escenarios": np.asarray(escenarios(calibracion)).tolist(),
            "recetas": resultados}


PROBETAS = Path(__file__).resolve().parent / "Documentación" / "probetas_1010.json"


def version_biblioteca(calibracion):
    firma = hashlib.sha256(json.dumps(calibracion, sort_keys=True).encode())
    firma.update(PROBETAS.read_text(encoding="utf8").encode())
    for nombre in ("modelo", "recetas", "perfiles", "malla", "materiales", "biblioteca",
                   "estudios", "inversion", "analisis"):
        fuente = Path(__file__).with_name(nombre + ".py").read_text(encoding="utf8")
        firma.update(fuente.encode())
    return firma.hexdigest()[:12]


def diagnosticar(biblioteca, limites):
    if not limites:
        raise ValueError("Introduzca al menos un límite.")
    for (nombre, lado), objetivo in limites.items():
        if nombre not in PROPIEDADES or lado not in (0, 1) or not np.isfinite(objetivo):
            raise ValueError("Revise la propiedad, el lado y el valor finito de cada límite.")
    fuera = []
    for i, nombre in enumerate(PROPIEDADES):
        bajo = limites.get((nombre, 0), -np.inf)
        alto = limites.get((nombre, 1), np.inf)
        if bajo > alto:
            raise ValueError("El mínimo supera al máximo.")
        minimo, maximo = biblioteca["alcance_ley"][i]
        if alto < minimo or bajo > maximo:
            fuera.append(nombre)
    mejor = None
    mejor_clave = None
    for receta in biblioteca["recetas"]:
        detalles = []
        for (nombre, lado), objetivo in limites.items():
            i = PROPIEDADES.index(nombre)
            extremo = receta["propiedades"][nombre][lado]
            margen = (1 if lado == 0 else -1) * (extremo["valor"] - objetivo)
            detalles.append({"propiedad": nombre, "lado": lado, "objetivo": objetivo,
                             "margen": margen, "normalizado": margen / biblioteca["sigma"][i],
                             **{k: extremo[k] for k in ("valor", "rollo", "r", "z", "escenario")}})
        peor = min(d["normalizado"] for d in detalles)
        cumple = not fuera and receta["estado_en_dominio"] and peor >= 0
        tiempo = receta["liberacion_h"]
        clave = (0, tiempo, -peor, receta["id"]) if cumple else (1, -peor, tiempo, receta["id"])
        if mejor_clave is None or clave < mejor_clave:
            mejor_clave = clave
            mejor = {"id": receta["id"], "cumple": cumple, "en_dominio": receta["estado_en_dominio"],
                     "limites": detalles, "fuera_de_rango": bool(fuera), "propiedades_fuera": fuera}
    if mejor is None:
        raise ValueError("La biblioteca no contiene recetas evaluadas.")
    return mejor


def seleccionar(biblioteca, limites):
    resultado = diagnosticar(biblioteca, limites)
    return resultado["id"], resultado["cumple"]


def exportar(biblioteca):
    ruta = Path(__file__).resolve().parent / "interfaz" / "biblioteca.js"
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("const biblioteca = " + json.dumps(biblioteca, ensure_ascii=False,
                    separators=(",", ":"), allow_nan=False) + ";\n", encoding="utf8")


if __name__ == "__main__":
    calibracion = json.loads((CARPETA / "calibracion.json").read_text(encoding="utf8"))
    exportar(construir(calibracion, procesos=4))

