"""
OPERACIONES MATEMÁTICAS - DFA Alpha 1 y Ventilación
====================================================

Este archivo contiene las fórmulas matemáticas esenciales para calcular:
1. DFA Alpha 1 (Detrended Fluctuation Analysis)
2. Ventilación/Respiración por análisis espectral

Solo incluye la lógica de los cálculos, sin el pipeline completo.
"""

import numpy as np
from numpy.polynomial.polynomial import polyfit
from scipy.signal import butter, filtfilt, welch, detrend


# ==============================================================================
# 1. CÁLCULO DE DFA ALPHA 1
# ==============================================================================

def calcular_dfa_alpha1(rr_intervals, nmin=4, nmax=16):
    """
    Calcula el exponente alpha 1 del DFA para una serie de intervalos RR.

    Parámetros:
    -----------
    rr_intervals : array
        Intervalos RR en milisegundos
    nmin : int
        Factor de escala mínimo (default: 4)
    nmax : int
        Factor de escala máximo (default: 16)

    Retorna:
    --------
    alpha1 : float
        Exponente de escala DFA alpha 1
    r2 : float
        Coeficiente de determinación del ajuste

    Fórmula del DFA:
    ----------------
    1. y(k) = Σ[RR(i) - mean(RR)] para i=1 hasta k (perfil integrado)
    2. Para cada tamaño de ventana n:
       - Dividir y(k) en segmentos de tamaño n
       - Ajustar línea recta en cada segmento
       - F(n) = sqrt(mean(residuos²))
    3. alpha1 = pendiente de log(F) vs log(n)
    """
    N = len(rr_intervals)
    if N < nmax * 3:
        return np.nan, np.nan

    # Paso 1: Crear perfil integrado
    # y(k) = suma acumulada de (RR - media)
    y = np.cumsum(rr_intervals - np.mean(rr_intervals))

    # Paso 2: Calcular F(n) para cada tamaño de ventana n
    ns = np.arange(nmin, nmax + 1, dtype=int)
    F = []

    for n in ns:
        # Número de segmentos completos
        Ns = N // n
        if Ns < 2:
            F.append(np.nan)
            continue

        # Dividir en segmentos de tamaño n
        Y = y[:Ns * n].reshape(Ns, n)

        # Ajuste lineal en cada segmento: y = c0 + c1*t
        t = np.arange(n, dtype=float)
        A = np.vstack([np.ones(n), t]).T  # Matriz de diseño [1, t]
        ATA_inv = np.linalg.inv(A.T @ A)   # (A^T A)^-1

        # Calcular residuos para todos los segmentos
        residuos_cuadrados = []
        for segmento in Y:
            # Coeficientes: c = (A^T A)^-1 A^T y
            coefs = ATA_inv @ (A.T @ segmento)

            # Predicción: y_pred = A @ c
            prediccion = A @ coefs

            # Residuos: y - y_pred
            residuos = segmento - prediccion
            residuos_cuadrados.append(residuos ** 2)

        # F(n) = raíz de la media de los residuos cuadrados
        F.append(np.sqrt(np.mean(np.concatenate(residuos_cuadrados))))

    # Paso 3: Ajuste log-log para obtener alpha
    F = np.array(F, float)
    validos = np.isfinite(F) & (F > 0)

    if validos.sum() < 5:
        return np.nan, np.nan

    # Regresión lineal en escala log-log
    # log(F) = a0 + alpha1 * log(n)
    log_n = np.log10(ns[validos])
    log_F = np.log10(F[validos])

    a0, alpha1 = polyfit(log_n, log_F, 1)

    # Calcular R² del ajuste
    y_pred = a0 + alpha1 * log_n
    ss_res = np.sum((log_F - y_pred) ** 2)
    ss_tot = np.sum((log_F - np.mean(log_F)) ** 2)
    r2 = 1 - (ss_res / (ss_tot + 1e-12))

    return float(alpha1), float(r2)


# ==============================================================================
# 2. CÁLCULO DE VENTILACIÓN/RESPIRACIÓN
# ==============================================================================

def calcular_frecuencia_respiratoria(rr_intervals, fs=4.0, band=(0.15, 0.4)):
    """
    Calcula la frecuencia respiratoria a partir de intervalos RR usando análisis espectral.

    Parámetros:
    -----------
    rr_intervals : array
        Intervalos RR en milisegundos
    fs : float
        Frecuencia de muestreo para interpolación (default: 4 Hz)
    band : tuple
        Banda de frecuencias respiratorias en Hz (default: 0.15-0.4 Hz)

    Retorna:
    --------
    frecuencia_resp : float
        Frecuencia respiratoria en respiraciones por minuto (rpm)

    Fórmula:
    --------
    1. Convertir RR(ms) a serie temporal de FC(bpm) a frecuencia fija
    2. Filtrar señal en banda respiratoria (0.15-0.4 Hz)
    3. Calcular densidad espectral de potencia (PSD) usando Welch
    4. Encontrar pico dominante en banda respiratoria
    5. Convertir frecuencia (Hz) a respiraciones/minuto
    """

    # Paso 1: Convertir RR a serie temporal uniformemente muestreada
    rr_s = rr_intervals / 1000.0  # ms -> segundos
    tiempo_beats = np.cumsum(rr_s)
    tiempo_beats = np.insert(tiempo_beats, 0, 0.0)[:-1]

    # Crear eje temporal uniforme a fs Hz
    tiempo_uniforme = np.arange(0.0, tiempo_beats[-1] + 1e-9, 1.0 / fs)
    rr_uniforme = np.interp(tiempo_uniforme, tiempo_beats, rr_s)

    # Convertir RR a Frecuencia Cardíaca
    # FC (bpm) = 60 / RR(segundos)
    señal_hr = 60.0 / rr_uniforme

    # Paso 2: Filtrado pasa-banda (banda respiratoria)
    lo, hi = band
    nyquist = fs / 2.0

    # Diseñar filtro Butterworth orden 2
    b, a = butter(2, [lo / nyquist, hi / nyquist], btype='band')

    # Aplicar filtro (detrend primero)
    señal_filtrada = filtfilt(b, a, detrend(señal_hr, type='linear'))

    # Paso 3: Densidad Espectral de Potencia (método de Welch)
    # Welch divide la señal en segmentos, calcula FFT en cada uno y promedia
    frecuencias, potencia = welch(
        señal_filtrada,
        fs=fs,
        nperseg=min(len(señal_filtrada), 256),  # Tamaño de segmento
        noverlap=64,                             # Solapamiento
        window='hann',                           # Ventana Hann
        detrend='constant'
    )

    # Paso 4: Encontrar pico dominante en banda respiratoria
    mascara_banda = (frecuencias >= lo) & (frecuencias <= hi)

    if not np.any(mascara_banda):
        return np.nan

    # Frecuencia del pico de mayor potencia
    idx_pico = np.argmax(potencia[mascara_banda])
    frecuencia_pico = frecuencias[mascara_banda][idx_pico]

    # Paso 5: Convertir Hz a respiraciones por minuto
    # 1 Hz = 60 ciclos/minuto
    respiraciones_por_minuto = frecuencia_pico * 60.0

    return respiraciones_por_minuto


# ==============================================================================
# RESUMEN DE FÓRMULAS CLAVE
# ==============================================================================

"""
DFA ALPHA 1:
-----------
1. Perfil integrado: y(k) = Σ[RR(i) - μ]
2. Fluctuación: F(n) = √(⟨[y - y_fit]²⟩)
3. Exponente de escala: α₁ = d(log F) / d(log n)

Interpretación:
- α₁ < 0.5: correlación anti-persistente
- α₁ ≈ 0.5: ruido blanco (sin correlación)
- α₁ > 0.5: correlación persistente
- α₁ ≈ 1.0: ruido 1/f (correlación a largo plazo)
- α₁ > 1.0: correlación no estacionaria

Valores típicos en HRV:
- Saludable: 0.8 - 1.2
- Enfermo: < 0.8 o > 1.2


VENTILACIÓN/RESPIRACIÓN:
------------------------
1. Conversión: HR(t) = 60 / RR(t)
2. Filtrado: HR_filt = BandPass(HR, 0.15-0.4 Hz)
3. PSD: P(f) = Welch(HR_filt)
4. Respiración: f_resp = argmax(P) en banda, RPM = f_resp × 60

Interpretación:
- Banda 0.15-0.4 Hz corresponde a 9-24 respiraciones/minuto
- Pico espectral indica frecuencia respiratoria dominante
- La variabilidad HR refleja modulación respiratoria (RSA)

Valores típicos:
- Reposo: 12-20 rpm
- Ejercicio: 20-60 rpm
"""


# ==============================================================================
# PARÁMETROS POR DEFECTO (según optimización AlphaHRV)
# ==============================================================================

PARAMETROS_DFA = {
    'ventana_segundos': 60.0,     # Ventana deslizante
    'paso_segundos': 2.0,          # Paso de la ventana
    'nmin': 4,                     # Escala mínima
    'nmax': 16,                    # Escala máxima
    'r2_minimo': 0.90,             # Umbral de calidad
    'suavizado_mediana': 5,        # Ventana de suavizado mediana
    'suavizado_media': 2           # Ventana de suavizado media
}

PARAMETROS_RESPIRACION = {
    'ventana_segundos': 30.0,      # Ventana deslizante
    'paso_segundos': 2.0,           # Paso de la ventana
    'banda_hz': (0.15, 0.4),        # Banda respiratoria
    'frecuencia_muestreo': 4.0,     # Hz para interpolación
    'suavizado_mediana': 3,         # Ventana de suavizado mediana
    'suavizado_media': 2,           # Ventana de suavizado media
    'rango_rpm': (12.0, 60.0)       # Límites de respiración válida
}
