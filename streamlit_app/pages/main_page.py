# === Página Principal - Análisis HRV ===
# Interfaz para carga de archivos y configuración de parámetros

import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Agregar el directorio utils al path
sys.path.append(str(Path(__file__).parent.parent / 'utils'))

from dfa_processor import DFAProcessor

def show_main_page():
    """Muestra la página principal de la aplicación"""
    
    st.title("Análisis HRV - DFA α1 y Respiración")
    st.markdown("---")
    
    # Información de la aplicación
    with st.expander("ℹ️ Información de la Aplicación", expanded=False):
        st.markdown("""
        Esta aplicación realiza análisis avanzado de variabilidad de frecuencia cardíaca (HRV) 
        utilizando el método DFA (Detrended Fluctuation Analysis) optimizado para AlphaHRV.
        
        **Características principales:**
        - Procesamiento de intervalos RR con eliminación de artefactos
        - Cálculo de DFA α1 con parámetros optimizados
        - Análisis de frecuencia respiratoria mediante espectrograma
        - Comparación con datos de referencia AlphaHRV
        - Calibración adaptativa y alineación temporal
        """)
    
    # Sección de carga de archivos
    st.header("📁 Carga de Archivos")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Archivo RR (Requerido)")
        rr_file = st.file_uploader(
            "Selecciona archivo de intervalos RR",
            type=['txt'],
            help="Archivo de texto con intervalos RR en milisegundos, un valor por línea"
        )
        
        if rr_file is not None:
            st.success(f"✅ Archivo RR cargado: {rr_file.name}")
            
            # Mostrar preview del archivo RR
            with st.expander("Vista previa del archivo RR"):
                try:
                    rr_content = rr_file.read().decode('utf-8')
                    rr_lines = rr_content.strip().split('\n')
                    rr_values = [float(line.strip()) for line in rr_lines[:10]]
                    
                    st.write(f"Total de intervalos: {len(rr_lines):,}")
                    st.write(f"Primeros 10 valores: {rr_values}")
                    st.write(f"Rango: {min([float(line.strip()) for line in rr_lines]):.1f} - {max([float(line.strip()) for line in rr_lines]):.1f} ms")
                    
                    # Resetear el puntero del archivo
                    rr_file.seek(0)
                    
                except Exception as e:
                    st.error(f"Error al leer archivo RR: {str(e)}")
    
    with col2:
        st.subheader("Archivo AlphaHRV (Opcional)")
        alpha_file = st.file_uploader(
            "Selecciona archivo de referencia AlphaHRV",
            type=['csv'],
            help="Archivo CSV con datos de referencia de AlphaHRV para comparación"
        )
        
        if alpha_file is not None:
            st.success(f"✅ Archivo AlphaHRV cargado: {alpha_file.name}")
            
            # Mostrar preview del archivo AlphaHRV
            with st.expander("Vista previa del archivo AlphaHRV"):
                try:
                    df_alpha = pd.read_csv(alpha_file)
                    st.write(f"Dimensiones: {df_alpha.shape[0]} filas, {df_alpha.shape[1]} columnas")
                    st.write("Columnas disponibles:")
                    st.write(list(df_alpha.columns))
                    st.dataframe(df_alpha.head(), use_container_width=True)
                    
                    # Resetear el puntero del archivo
                    alpha_file.seek(0)
                    
                except Exception as e:
                    st.error(f"Error al leer archivo AlphaHRV: {str(e)}")
    
    st.markdown("---")
    
    # Configuración de parámetros
    st.header("⚙️ Configuración de Parámetros")
    
    # Crear tabs para organizar parámetros
    tab1, tab2, tab3, tab4 = st.tabs(["DFA", "Respiración", "Preprocesado", "Avanzado"])
    
    with tab1:
        st.subheader("Parámetros DFA α1")
        
        col1, col2 = st.columns(2)
        with col1:
            dfa_window_size = st.number_input(
                "Tamaño de ventana (segundos)",
                min_value=30,
                max_value=300,
                value=120,
                step=10,
                help="Tamaño de la ventana deslizante para cálculo DFA"
            )
            
            dfa_overlap = st.slider(
                "Solapamiento (%)",
                min_value=0,
                max_value=90,
                value=75,
                step=5,
                help="Porcentaje de solapamiento entre ventanas"
            )
        
        with col2:
            dfa_n_min = st.number_input(
                "n mínimo",
                min_value=4,
                max_value=20,
                value=4,
                help="Valor mínimo de n para el cálculo DFA"
            )
            
            dfa_n_max = st.number_input(
                "n máximo",
                min_value=16,
                max_value=100,
                value=64,
                help="Valor máximo de n para el cálculo DFA"
            )
    
    with tab2:
        st.subheader("Parámetros de Respiración")
        
        col1, col2 = st.columns(2)
        with col1:
            resp_window_size = st.number_input(
                "Tamaño de ventana respiración (segundos)",
                min_value=30,
                max_value=300,
                value=60,
                step=10,
                help="Tamaño de ventana para análisis respiratorio"
            )
            
            resp_overlap = st.slider(
                "Solapamiento respiración (%)",
                min_value=0,
                max_value=90,
                value=50,
                step=5,
                help="Solapamiento entre ventanas respiratorias"
            )
        
        with col2:
            resp_freq_min = st.number_input(
                "Frecuencia mínima (Hz)",
                min_value=0.1,
                max_value=0.5,
                value=0.15,
                step=0.01,
                format="%.2f",
                help="Frecuencia respiratoria mínima esperada"
            )
            
            resp_freq_max = st.number_input(
                "Frecuencia máxima (Hz)",
                min_value=0.3,
                max_value=1.0,
                value=0.5,
                step=0.01,
                format="%.2f",
                help="Frecuencia respiratoria máxima esperada"
            )
    
    with tab3:
        st.subheader("Parámetros de Preprocesado")
        
        col1, col2 = st.columns(2)
        with col1:
            artifact_threshold = st.slider(
                "Umbral de artefactos (%)",
                min_value=10,
                max_value=50,
                value=20,
                step=1,
                help="Porcentaje de cambio para detectar artefactos"
            )
            
            filter_aggressive = st.checkbox(
                "Filtrado agresivo",
                value=False,
                help="Aplicar filtrado más estricto para eliminar artefactos"
            )
        
        with col2:
            interpolation_method = st.selectbox(
                "Método de interpolación",
                options=['linear', 'cubic', 'nearest'],
                index=0,
                help="Método para interpolar valores faltantes"
            )
            
            min_rr_interval = st.number_input(
                "Intervalo RR mínimo (ms)",
                min_value=300,
                max_value=800,
                value=400,
                step=10,
                help="Valor mínimo aceptable para intervalos RR"
            )
    
    with tab4:
        st.subheader("Configuración Avanzada")
        
        col1, col2 = st.columns(2)
        with col1:
            calibration_method = st.selectbox(
                "Método de calibración",
                options=['adaptive', 'fixed', 'none'],
                index=0,
                help="Método de calibración para alineación con AlphaHRV"
            )
            
            temporal_alignment = st.checkbox(
                "Alineación temporal",
                value=True,
                help="Aplicar alineación temporal con datos de referencia"
            )
        
        with col2:
            output_sampling_rate = st.number_input(
                "Frecuencia de muestreo salida (Hz)",
                min_value=0.5,
                max_value=10.0,
                value=1.0,
                step=0.1,
                format="%.1f",
                help="Frecuencia de muestreo para series temporales de salida"
            )
            
            enable_debug = st.checkbox(
                "Modo debug",
                value=False,
                help="Mostrar información detallada de procesamiento"
            )
    
    st.markdown("---")
    
    # Botón de procesamiento
    st.header("🚀 Procesamiento")
    
    if rr_file is not None:
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            if st.button("🔄 Procesar Análisis HRV", type="primary", use_container_width=True):
                # Guardar archivos y parámetros en session_state
                st.session_state['rr_file'] = rr_file
                st.session_state['alpha_file'] = alpha_file
                
                # Guardar parámetros
                st.session_state['parameters'] = {
                    'dfa': {
                        'window_size_s': dfa_window_size,
                        'overlap_pct': dfa_overlap / 100.0,
                        'n_min': dfa_n_min,
                        'n_max': dfa_n_max
                    },
                    'respiration': {
                        'window_size_s': resp_window_size,
                        'overlap_pct': resp_overlap / 100.0,
                        'freq_min_hz': resp_freq_min,
                        'freq_max_hz': resp_freq_max
                    },
                    'preprocessing': {
                        'artifact_threshold_pct': artifact_threshold / 100.0,
                        'filter_aggressive': filter_aggressive,
                        'interpolation_method': interpolation_method,
                        'min_rr_ms': min_rr_interval
                    },
                    'advanced': {
                        'calibration_method': calibration_method,
                        'temporal_alignment': temporal_alignment,
                        'output_sampling_rate_hz': output_sampling_rate,
                        'debug_mode': enable_debug
                    }
                }
                
                # Procesar datos
                with st.spinner("Procesando análisis HRV..."):
                    try:
                        processor = DFAProcessor()
                        
                        # Leer archivo RR
                        rr_content = rr_file.read().decode('utf-8')
                        rr_intervals = processor.read_rr_ms_from_text(rr_content)
                        
                        # Leer archivo AlphaHRV si existe
                        alpha_data = None
                        if alpha_file is not None:
                            alpha_data = pd.read_csv(alpha_file)
                        
                        # Procesar análisis completo
                        results = processor.process_hrv_analysis(
                            rr_content,
                            alpha_data,
                            st.session_state['parameters']
                        )
                        
                        # Guardar resultados
                        st.session_state['results'] = results
                        st.session_state['processing_completed'] = True
                        
                        st.success("✅ Análisis completado exitosamente")
                        st.info("📊 Ve a la página 'Resultados' para visualizar los gráficos")
                        
                        # Mostrar resumen rápido
                        with st.expander("📋 Resumen Rápido", expanded=True):
                            metadata = results['metadata']
                            time_series = results['time_series']
                            
                            col1, col2, col3, col4 = st.columns(4)
                            
                            with col1:
                                st.metric(
                                    "Duración Total",
                                    f"{metadata['total_duration_min']:.1f} min"
                                )
                            
                            with col2:
                                st.metric(
                                    "FC Promedio",
                                    f"{np.nanmean(time_series['hr_bpm']):.1f} bpm"
                                )
                            
                            with col3:
                                st.metric(
                                    "DFA α1 Promedio",
                                    f"{np.nanmean(time_series['dfa_alpha1']):.3f}"
                                )
                            
                            with col4:
                                st.metric(
                                    "Resp Promedio",
                                    f"{np.nanmean(time_series['respiration_rpm']):.1f} rpm"
                                )
                        
                    except Exception as e:
                        st.error(f"❌ Error durante el procesamiento: {str(e)}")
                        if enable_debug:
                            st.exception(e)
    
    else:
        st.warning("⚠️ Por favor, carga un archivo de intervalos RR para continuar")
    
    # Información adicional
    st.markdown("---")
    with st.expander("📖 Guía de Uso", expanded=False):
        st.markdown("""
        ### Pasos para usar la aplicación:
        
        1. **Cargar archivo RR**: Archivo de texto con intervalos RR (un valor por línea en ms)
        2. **Cargar archivo AlphaHRV** (opcional): CSV con datos de referencia para comparación
        3. **Configurar parámetros**: Ajustar según tus necesidades de análisis
        4. **Procesar**: Hacer clic en "Procesar Análisis HRV"
        5. **Ver resultados**: Ir a la página "Resultados" para gráficos interactivos
        6. **Exportar**: Descargar resultados en la página "Exportar"
        
        ### Formatos de archivo soportados:
        
        - **RR intervals**: Archivo .txt con un valor por línea (en milisegundos)
        - **AlphaHRV**: Archivo .csv con columnas estándar de AlphaHRV
        
        ### Parámetros recomendados:
        
        - **DFA ventana**: 120s para análisis estándar
        - **Respiración ventana**: 60s para buena resolución
        - **Solapamiento**: 75% para suavizado temporal
        """)

if __name__ == "__main__":
    show_main_page()