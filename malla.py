import numpy as np


def construir_malla(parametros):
    radio_interior = parametros["r_in"]
    radio_exterior = parametros["r_out"]
    altura = parametros["altura"]
    espesor_placa = parametros["e_placa"]
    rollos = parametros["n_rollos"]
    radiales = parametros["N_r"]
    axiales = parametros["N_z"]
    if any(not isinstance(n, (int, np.integer)) or n < 1 for n in (rollos, radiales, axiales)):
        raise ValueError("El número de rollos y los tamaños de malla deben ser enteros positivos.")
    if not 0 < radio_interior < radio_exterior < parametros["diametro_campana"] / 2:
        raise ValueError("Los radios deben ser positivos, crecientes y caber en la campana.")
    if altura <= 0 or espesor_placa < 0 or parametros["k_placa"] <= 0:
        raise ValueError("Revise la altura del rollo y las propiedades de la placa.")
    altura_columna = rollos * altura + (rollos - 1) * espesor_placa
    if altura_columna > parametros["altura_campana"]:
        raise ValueError("La columna de rollos y placas supera la altura de la campana.")
    lamina = parametros["grosor_lamina"]
    hueco = parametros["espacio_gas"]
    if lamina <= 0 or hueco < 0:
        raise ValueError("El espesor de lámina debe ser positivo y el hueco no negativo.")

    caras_r = np.linspace(radio_interior, radio_exterior, radiales + 1)
    centros_r = (caras_r[1:] + caras_r[:-1]) / 2
    caras_z = np.linspace(0, altura, axiales + 1)
    dr = (radio_exterior - radio_interior) / radiales
    dz = altura / axiales
    area_axial = 2 * np.pi * centros_r * dr
    volumen = np.broadcast_to(area_axial[:, None] * dz, (radiales, axiales))
    vueltas = (radio_exterior - radio_interior) / (lamina + hueco)
    return {"r_f": caras_r, "r_c": centros_r, "z_f": caras_z, "z_c": (caras_z[1:] + caras_z[:-1]) / 2,
            "dr": dr, "dz": dz, "z_base": np.arange(rollos) * (altura + espesor_placa),
            "area_axial": area_axial, "area_radial": 2 * np.pi * caras_r * dz,
            "volumen": volumen, "volumen_acero": volumen * lamina / (lamina + hueco),
            "n_vueltas": vueltas, "vueltas_por_celda": vueltas / radiales}
