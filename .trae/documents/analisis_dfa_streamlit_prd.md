# Documento de Requerimientos del Producto - Aplicación Web de Análisis DFA

## 1. Descripción General del Producto

Aplicación web profesional desarrollada en Streamlit para análisis avanzado de variabilidad de frecuencia cardíaca (HRV) mediante DFA α1 y análisis de respiración. La aplicación convierte un script de Google Colab existente en una interfaz web intuitiva que permite procesar intervalos RR y compararlos con datos de referencia de AlphaHRV.

El producto está dirigido a investigadores, profesionales de la salud y analistas de datos biomédicos que requieren herramientas precisas para el análisis de HRV sin necesidad de conocimientos de programación.

## 2. Características Principales

### 2.1 Roles de Usuario

| Rol | Método de Registro | Permisos Principales |
|-----|-------------------|---------------------|
| Usuario | Acceso directo sin registro | Puede subir archivos, ejecutar análisis, visualizar resultados y descargar datos |

### 2.2 Módulos de Funcionalidad

La aplicación de análisis DFA consta de las siguientes páginas principales:

1. **Página Principal**: carga de archivos, configuración de parámetros, panel de control de análisis
2. **Página de Resultados**: visualización de gráficos interactivos, métricas de rendimiento, comparaciones
3. **Página de Exportación**: descarga de resultados en CSV y JSON, reportes de análisis

### 2.3 Detalles de Páginas

| Nombre de Página | Nombre del Módulo | Descripción de Funcionalidad |
|------------------|-------------------|------------------------------|
| Página Principal | Carga de Archivos | Subir archivos .txt (intervalos RR) y .csv (datos AlphaHRV) con validación de formato |
| Página Principal | Configuración de Parámetros | Ajustar parámetros de análisis DFA y respiración con valores predeterminados optimizados |
| Página Principal | Panel de Control | Ejecutar análisis, mostrar progreso, validar datos de entrada |
| Página de Resultados | Visualización de Gráficos | Mostrar gráficos interactivos de FC, DFA α1 y respiración con zoom, pan y hover |
| Página de Resultados | Métricas de Rendimiento | Calcular y mostrar correlaciones, RMSE, estadísticas de alineamiento temporal |
| Página de Resultados | Panel de Comparación | Comparar resultados calculados vs datos de referencia AlphaHRV |
| Página de Exportación | Descarga de Datos | Exportar series temporales procesadas en formato CSV |
| Página de Exportación | Descarga de Modelo | Exportar parámetros de calibración y métricas en formato JSON |
| Página de Exportación | Reporte de Análisis | Generar reporte técnico con gráficos y estadísticas |

## 3. Proceso Principal

El flujo principal de usuario incluye:

1. **Carga de Datos**: El usuario sube un archivo .txt con intervalos RR (obligatorio) y opcionalmente un archivo .csv con datos de referencia de AlphaHRV
2. **Configuración**: Ajusta parámetros de análisis o utiliza valores predeterminados optimizados
3. **Procesamiento**: La aplicación ejecuta preprocesado de artefactos, cálculo DFA α1, análisis espectral de respiración y alineamiento temporal
4. **Visualización**: Se muestran gráficos interactivos de frecuencia cardíaca, DFA α1 y respiración
5. **Comparación**: Si hay datos de referencia, se realiza calibración adaptativa y se calculan métricas de rendimiento
6. **Exportación**: El usuario puede descargar resultados procesados y reportes de análisis

```mermaid
graph TD
    A[Página Principal] --> B[Carga de Archivos]
    B --> C[Configuración de Parámetros]
    C --> D[Procesamiento de Datos]
    D --> E[Página de Resultados]
    E --> F[Página de Exportación]
    F --> G[Descarga de Archivos]
```

## 4. Diseño de Interfaz de Usuario

### 4.1 Estilo de Diseño

- **Colores Primarios**: Azul profesional (#1f77b4) para elementos principales, gris oscuro (#2f2f2f) para texto
- **Colores Secundarios**: Verde (#2ca02c) para éxito, naranja (#ff7f0e) para advertencias, rojo (#d62728) para errores
- **Estilo de Botones**: Botones rectangulares con bordes redondeados, efectos hover sutiles
- **Tipografía**: Fuente sans-serif, tamaños 14px para texto normal, 18px para títulos, 12px para etiquetas
- **Estilo de Layout**: Diseño de columnas con sidebar para controles, área principal para contenido
- **Iconos**: Iconos minimalistas sin emojis, estilo outline para consistencia visual

### 4.2 Descripción General del Diseño de Páginas

| Nombre de Página | Nombre del Módulo | Elementos de UI |
|------------------|-------------------|----------------|
| Página Principal | Carga de Archivos | Drag & drop areas con validación visual, indicadores de progreso, mensajes de estado |
| Página Principal | Configuración de Parámetros | Sliders numéricos, selectores desplegables, campos de entrada con validación |
| Página Principal | Panel de Control | Botón principal de análisis, barra de progreso, log de procesamiento |
| Página de Resultados | Visualización de Gráficos | Gráficos Plotly interactivos con controles de zoom, leyendas dinámicas, tooltips informativos |
| Página de Resultados | Métricas de Rendimiento | Tarjetas de métricas con valores destacados, tablas de estadísticas, indicadores visuales |
| Página de Exportación | Descarga de Datos | Botones de descarga con iconos, previsualizaciones de archivos, opciones de formato |

### 4.3 Responsividad

La aplicación está optimizada para escritorio con adaptabilidad a tablets. Se considera optimización táctil para controles interactivos y navegación en dispositivos móviles grandes.