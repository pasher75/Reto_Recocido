import numpy as np
from scipy.interpolate import make_interp_spline

# Acero de alta difusividad
def k_alta(T):
    return 45.0 - 0.015 * T

def cp_alta(T):
    return 450.0 + 0.25 * T

# Acero de baja difusividad
def k_baja(T):
    return 15.0 - 0.005 * T

def cp_baja(T):
    return 470.0 + 0.25 * T

# Acero de comparación
def k_wee(T):
    return 30.0 - 0.005 * T

def cp_wee(T):
    return 700.0 + 0.25 * T

# Conductividad del acero macizo según el carbono y el manganeso en porcentaje másico
def conductividad_sae(T, carbono, manganeso):
    valores = [68.15 - 15.90 * carbono - 12.50 * manganeso,
               57.56 - 9.98 * carbono - 6.65 * manganeso,
               47.70 - 7.70 * carbono - 3.37 * manganeso,
               28.12 - 1.60 * carbono - 0.55 * manganeso]
    return np.interp(T, [25, 200, 400, 1000], valores)

def k_sae1006(T):
    return conductividad_sae(T, 0.06, 0.35)

def k_sae1010(T):
    return conductividad_sae(T, 0.10, 0.45)

# Calor específico aparente en J/(kg·K) para temperaturas en °C
temperaturas_cp = np.array([323, 473, 573, 623, 723, 823, 973, 1023, 1073, 1123]) - 273.15
cp_sae = make_interp_spline(
    [25, *temperaturas_cp, 900],
    [450, 450, 520, 565, 590, 650, 730, 825, 1100, 875, 846, 846], k=1)

# Propiedades térmicas por acero
aceros = {
    "Alta difusividad": (k_alta, cp_alta),
    "Baja difusividad": (k_baja, cp_baja),
    # "Weee": (k_wee, cp_wee),
    "SAE 1006": (k_sae1006, cp_sae),
    "SAE 1010": (k_sae1010, cp_sae)
}
