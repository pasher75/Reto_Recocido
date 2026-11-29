import numpy as np
import matplotlib.pyplot as plt

# Series de tiempo: punto frío de cada rollo, máxima de la columna, horno y gas
def graficar_series(resultados, T_horno, T_gas, T_objetivo):
    cantidad_aceros = len(resultados)
    fig, ejes = plt.subplots(1, cantidad_aceros, figsize=(6 * cantidad_aceros, 5), sharey=True,
                             squeeze=False, constrained_layout=True)
    for eje, (nombre, resultado) in zip(ejes[0], resultados.items()):
        tiempo_h = resultado["t"] / 3600
        minimas = resultado["T"].min(axis=(2, 3))
        maximas = resultado["T"].max(axis=(2, 3))
        eje.plot(tiempo_h, T_horno(resultado["t"]), color="black", linestyle="--", label="Horno")
        eje.plot(tiempo_h, T_gas(resultado["t"]), color="gray", linestyle="-.", label="Gas")
        eje.plot(tiempo_h, maximas.max(axis=1), color="red", label="Máxima de la columna")
        for indice in range(minimas.shape[1]):
            eje.plot(tiempo_h, minimas[:, indice], label=f"Punto frío rollo {indice + 1}")
        for T_obj in T_objetivo:
            eje.axhline(T_obj, color="gray", linestyle=":", linewidth=1)
        eje.set_title(f"Acero de {nombre.lower()}")
        eje.set_xlabel("Tiempo (h)")
        eje.grid(True, linestyle=":", alpha=0.5)
    ejes[0, 0].set_ylabel("Temperatura (°C)")
    ejes[0, 0].legend()
    fig.suptitle("Evolución de la temperatura de la columna de rollos", weight="bold")
    plt.show()

# Plano frontal por el eje de la columna completa (las placas aparecen como huecos)
def graficar_frontal(resultados, horas, vmin, vmax):
    filas = len(resultados)
    fig, ejes = plt.subplots(filas, len(horas), figsize=(4 * len(horas), 5.5 * filas),
                             squeeze=False, constrained_layout=True)
    for fila, (nombre, resultado) in zip(ejes, resultados.items()):
        geometria = resultado["malla"]
        parametros = resultado["parametros"]
        radio_campana = parametros["diametro_campana"] / 2
        for eje, hora in zip(fila, horas):
            indice = np.argmin(np.abs(resultado["t"] - hora * 3600))
            for indice_rollo in range(parametros["n_rollos"]):
                corte = resultado["T"][indice, indice_rollo]
                alturas = geometria["z_f"] + geometria["z_base"][indice_rollo]
                malla = eje.pcolormesh(geometria["r_f"], alturas, corte.T, cmap="inferno", vmin=vmin, vmax=vmax)
                eje.pcolormesh(-geometria["r_f"][::-1], alturas, corte[::-1, :].T, cmap="inferno", vmin=vmin, vmax=vmax)
            eje.hlines(parametros["altura_campana"], -radio_campana, radio_campana, color="gray", linestyle="--")
            eje.axvline(radio_campana, color="gray", linestyle="--")
            eje.axvline(-radio_campana, color="gray", linestyle="--")
            eje.set_aspect("equal")
            eje.set_xlabel("x (m)")
            eje.set_ylabel(f"{nombre}\nz (m)" if eje is fila[0] else "z (m)")
    for eje, hora in zip(ejes[0], horas):
        eje.set_title(f"t = {hora:.1f} h")
    fig.colorbar(malla, ax=ejes.ravel().tolist(), label="Temperatura (°C)")
    fig.suptitle("Plano frontal por el eje de la columna", weight="bold")
    plt.show()

# Plano transversal a media altura de un rollo de la columna
def graficar_transversal(resultados, horas, rollo, vmin, vmax):
    filas = len(resultados)
    fig, ejes = plt.subplots(filas, len(horas), figsize=(4 * len(horas), 3.5 * filas),
                             squeeze=False, constrained_layout=True)
    angulo = np.linspace(0, 2 * np.pi, 101)
    for fila, (nombre, resultado) in zip(ejes, resultados.items()):
        geometria = resultado["malla"]
        parametros = resultado["parametros"]
        radio_campana = parametros["diametro_campana"] / 2
        radios, angulos = np.meshgrid(geometria["r_f"], angulo)
        for eje, hora in zip(fila, horas):
            indice = np.argmin(np.abs(resultado["t"] - hora * 3600))
            perfil = resultado["T"][indice, rollo, :, parametros["N_z"] // 2]
            temperaturas = np.tile(perfil, (len(angulo) - 1, 1))
            malla = eje.pcolormesh(radios * np.cos(angulos), radios * np.sin(angulos), temperaturas, cmap="inferno", vmin=vmin, vmax=vmax)
            eje.plot(radio_campana * np.cos(angulo), radio_campana * np.sin(angulo), color="gray", linestyle="--")
            eje.set_aspect("equal")
            eje.set_xlabel("x (m)")
            eje.set_ylabel(f"{nombre}\ny (m)" if eje is fila[0] else "y (m)")
    for eje, hora in zip(ejes[0], horas):
        eje.set_title(f"t = {hora:.1f} h")
    fig.colorbar(malla, ax=ejes.ravel().tolist(), label="Temperatura (°C)")
    fig.suptitle(f"Plano transversal a media altura del rollo {rollo + 1}", weight="bold")
    plt.show()
