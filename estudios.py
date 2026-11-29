import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np

from modelo import simular
from perfiles import perfil_por_tramos


def caso_base():
    return {
        "fisicas": {"r_in": 0.508 / 2, "r_out": 1.829 / 2, "altura": 1.32,
                    "diametro_campana": 2.451, "altura_campana": 5.250,
                    "grosor_lamina": 0.00349, "espacio_gas": 0.000005, "k_gas": 0.05,
                    "e_placa": 0.02, "k_placa": 0.2, "rho": 7850.0, "emisividad": 0.8,
                    "h_conv": 15.0, "T_inicial": 25.0},
        "decision": {"acero": "SAE 1010", "n_rollos": 3, "rampa_h": 4.0, "meseta_h": 16.0,
                     "enfriamiento_h": 6.0, "horno_C": [25, 899, 899, 25],
                     "gas_C": [25, 635, 635, 25]},
        "numericos": {"N_r": 20, "N_z": 31, "paso_temporal": 60.0,
                      "paso_maximo": 300.0, "rtol": 1e-6, "atol": 1e-6},
    }


def evaluar_ciclo(caso, objetivo=700.0, contar_enfriamiento=True, serie=False, carpeta=None):
    fisicas, decision = caso["fisicas"], caso["decision"]
    fin_meseta = decision["rampa_h"] + decision["meseta_h"]
    fin = fin_meseta + decision["enfriamiento_h"]
    tiempos = [0, decision["rampa_h"], fin_meseta, fin]
    horno, gas = decision["horno_C"], decision["gas_C"]
    if decision["meseta_h"] == 0:
        tiempos = [0, fin_meseta, fin]
        horno, gas = [horno[i] for i in (0, 1, 3)], [gas[i] for i in (0, 1, 3)]
    if carpeta is not None:
        archivos = ["estudios", "modelo", "malla", "materiales", "analisis", "perfiles"]
        firma = {nombre: hashlib.sha256(Path(__file__).with_name(nombre + ".py").read_bytes()).hexdigest()
                 for nombre in archivos}
        configuracion = {"caso": caso, "objetivo": objetivo, "contar_enfriamiento": contar_enfriamiento,
                         "serie": serie, "codigo": firma, "python": platform.python_version(),
                         "numpy": version("numpy"), "scipy": version("scipy")}
        clave = hashlib.sha256(json.dumps(configuracion, sort_keys=True).encode()).hexdigest()
        archivo = Path(carpeta) / "ciclos" / (clave + ".json")
        if archivo.exists():
            return json.loads(archivo.read_text(encoding="utf8"))["resultado"]
    inicio = perf_counter()
    parametros = {**fisicas, **caso["numericos"], "k_gas": lambda T: fisicas["k_gas"],
                  "acero": decision["acero"], "n_rollos": decision["n_rollos"],
                  "t_total_h": fin, "objetivos": [objetivo]}
    res = simular(parametros, perfil_por_tramos(tiempos, horno), perfil_por_tramos(tiempos, gas))
    campo = res["T"]
    fronteras = [fisicas["T_inicial"], *horno, *gas]
    if (not np.isfinite(campo).all() or campo.min() < min(fronteras) - 0.1
            or campo.max() > max(fronteras) + 0.1):
        raise ValueError("Campo térmico no finito o fuera de las temperaturas físicas del ciclo.")
    horas = res["t"] / 3600
    minima = campo.min(axis=(1, 2, 3))
    intervalos = res["objetivos"][objetivo]["intervalos_h"][-1]
    limite = fin if contar_enfriamiento else fin_meseta
    validos = [[float(a), float(min(b, limite))] for a, b in intervalos if a <= limite]
    resultado = {"frio_fin_meseta_C": float(np.interp(fin_meseta, horas, minima)),
                 "llegada_h": validos[0][0] if validos else None, "intervalos_h": validos,
                 "permanencia_h": max((b - a for a, b in validos), default=0.0),
                 "duracion_h": fin, "segundos": perf_counter() - inicio}
    if serie:
        resultado.update(horas=horas.tolist(), punto_frio_C=minima.tolist())
    if carpeta is not None:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = archivo.with_suffix(".tmp")
        temporal.write_text(json.dumps({"configuracion": configuracion, "resultado": resultado}), encoding="utf8")
        temporal.replace(archivo)
    return resultado
