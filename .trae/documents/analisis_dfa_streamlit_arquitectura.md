# Documento de Arquitectura Técnica - Aplicación Web de Análisis DFA

## 1. Diseño de Arquitectura

```mermaid
graph TD
    A[Usuario - Navegador Web] --> B[Streamlit Frontend]
    B --> C[Módulos de Procesamiento]
    C --> D[Bibliotecas Científicas]
    C --> E[Sistema de Archivos Local]
    
    subgraph "Capa de Presentación"
        B
    end
    
    subgraph "Capa de Lógica de Negocio"
        C
        F[Procesamiento DFA]
        G[Análisis Respiratorio]
        H[Calibración Adaptativa]
        I[Generación de Gráficos]
    end
    
    subgraph "Capa de Datos"
        D
        E
    end
```

## 2. Descripción de Tecnologías

* Frontend: Streamlit\@1.28+ + plotly\@5.17+ + pandas\@2.0+

* Backend: Ninguno (aplicación standalone)

* Procesamiento: numpy\@1.24+ + scipy\@1.11+ + matplotlib\@3.7+

## 3. Definiciones de Rutas

| Ruta         | Propósito                                                            |
| ------------ | -------------------------------------------------------------------- |
| /            | Página principal con carga de archivos y configuración de parámetros |
| /resultados  | Página de visualización de resultados y gráficos interactivos        |
| /exportacion | Página de descarga de datos y reportes                               |

## 4. Definiciones de API

### 4.1 API Principal de Procesamiento

**Función de procesamiento principal**

```python
process_hrv_analysis(rr_file, csv_file=None, params=None)
```

Parámetros de entrada:

| Nombre del Parámetro | Tipo del Parámetro | Es Requerido | Descripción                                    |
| -------------------- | ------------------ | ------------ | ---------------------------------------------- |
| rr\_file             | UploadedFile       | true         | Archivo .txt con intervalos RR en milisegundos |
| csv\_file            | UploadedFile       | false        | Archivo .csv con datos de referencia AlphaHRV  |
| params               | dict               | false        | Parámetros de configuración del análisis       |

Respuesta:

| Nombre del Parámetro | Tipo del Parámetro | Descripción                 |
| -------------------- | ------------------ | --------------------------- |
| success              | boolean            | Estado del procesamiento    |
| data                 | dict               | Datos procesados y métricas |
| plots                | dict               | Objetos de gráficos Plotly  |
| exports              | dict               | Datos para exportación      |

Ejemplo de respuesta:

```json
{
  "success": true,
  "data": {
    "time_hr": [0, 1, 2, ...],
    "hr": [75.2, 76.1, 74.8, ...],
    "dfa_alpha1": [1.2, 1.15, 1.18, ...],
    "respiration": [15.2, 14.8, 15.5, ...]
  },
  "metrics": {
    "dfa_correlation": 0.85,
    "dfa_rmse": 0.12,
    "resp_correlation": 0.78,
    "resp_rmse": 2.3
  }
}
```

**Función de calibración adaptativa**

```python
adaptive_calibration(predicted, target)
```

Parámetros de entrada:

| Nombre del Parámetro | Tipo del Parámetro | Es Requerido | Descripción                  |
| -------------------- | ------------------ | ------------ | ---------------------------- |
| predicted            | numpy.array        | true         | Serie temporal predicha      |
| target               | numpy.array        | true         | Serie temporal de referencia |

Respuesta:

| Nombre del Parámetro | Tipo del Parámetro | Descripción                     |
| -------------------- | ------------------ | ------------------------------- |
| calibrated           | numpy.array        | Serie temporal calibrada        |
| method               | string             | Método de calibración utilizado |
| rmse                 | float              | Error cuadrático medio          |
| correlation          | float              | Coeficiente de correlación      |

**Función de alineamiento temporal**

```python
best_lag_seconds_enhanced(series_a, series_b, max_lag=30)
```

Parámetros de entrada:

| Nombre del Parámetro | Tipo del Parámetro | Es Requerido | Descripción                |
| -------------------- | ------------------ | ------------ | -------------------------- |
| series\_a            | numpy.array        | true         | Primera serie temporal     |
| series\_b            | numpy.array        | true         | Segunda serie temporal     |
| max\_lag             | int                | false        | Máximo desfase en segundos |

Respuesta:

| Nombre del Parámetro | Tipo del Parámetro | Descripción                          |
| -------------------- | ------------------ | ------------------------------------ |
| best\_lag            | int                | Mejor desfase encontrado en segundos |
| correlation          | float              | Correlación máxima obtenida          |

## 5. Modelo de Datos

### 5.1 Definición del Modelo de Datos

```mermaid
erDiagram
    RR_DATA {
        float timestamp
        float rr_interval_ms
        float hr_bpm
    }
    
    DFA_ANALYSIS {
        float timestamp
        float alpha1_value
        float r_squared
        string window_params
    }
    
    RESPIRATION_ANALYSIS {
        float timestamp
        float resp_rate_rpm
        float spectral_power
        string method_params
    }
    
    REFERENCE_DATA {
        float timestamp
        float dfa_target
        float resp_target
        float hr_target
    }
    
    CALIBRATION_MODEL {
        string parameter_name
        float scale_factor
        float offset
        string method_used
        float correlation
        float rmse
    }
    
    RR_DATA ||--o{ DFA_ANALYSIS : generates
    RR_DATA ||--o{ RESPIRATION_ANALYSIS : generates
    REFERENCE_DATA ||--o{ CALIBRATION_MODEL : calibrates
```

### 5.2 Estructuras de Datos

**Estructura de configuración de parámetros**

```python
# Parámetros de configuración
config_params = {
    "dfa": {
        "win_sec": 60.0,
        "step_sec": 2.0,
        "nmin": 4,
        "nmax": 16,
        "r2_min": 0.90,
        "smooth_med": 5,
        "smooth_mean": 2
    },
    "respiration": {
        "win_sec": 30.0,
        "step_sec": 2.0,
        "band_hz": [0.15, 0.4],
        "smooth_med": 3,
        "smooth_mean": 2,
        "clamp_rpm": [12.0, 60.0]
    },
    "preprocessing": {
        "artifact_threshold": 0.15,
        "min_rr_ms": 250.0,
        "max_rr_ms": 2500.0,
        "median_filter_size": 5
    }
}
```

**Estructura de resultados de análisis**

```python
# Resultados del análisis
analysis_results = {
    "metadata": {
        "version": "optimized_for_alphahrv",
        "processing_time": 12.5,
        "total_duration_min": 45.2,
        "rr_intervals_count": 2847
    },
    "time_series": {
        "time_s": np.array([...]),
        "hr_bpm": np.array([...]),
        "dfa_alpha1": np.array([...]),
        "respiration_rpm": np.array([...])
    },
    "alignment": {
        "main_lag_s": -5,
        "dfa_microlag_s": 2,
        "resp_microlag_s": -1,
        "reference_method": "HR"
    },
    "calibration": {
        "dfa_method": "quantile",
        "resp_method": "linear",
        "dfa_correlation": 0.85,
        "dfa_rmse": 0.12,
        "resp_correlation": 0.78,
        "resp_rmse": 2.3
    }
}
```

**Estructura de exportación**

```python
# Datos para exportación CSV
export_csv = pd.DataFrame({
    "time_s": time_series,
    "hr_bpm": hr_data,
    "dfa_alpha1": dfa_data,
    "respiration_rpm": resp_data,
    "hr_target": hr_reference,
    "dfa_target": dfa_reference,
    "resp_target": resp_reference
})

# Modelo JSON para exportación
export_model = {
    "version": "streamlit_hrv_analyzer_v1.0",
    "timestamp": "2024-01-15T10:30:00Z",
    "parameters": config_params,
    "results": analysis_results,
    "performance_metrics": {
        "dfa_alpha1": {"correlation": 0.85, "rmse": 0.12},
        "respiration": {"correlation": 0.78, "rmse": 2.3}
    }
}
```

