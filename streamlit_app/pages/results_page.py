# === Página de Resultados - Análisis HRV ===
# Visualización de resultados con gráficos interactivos

import streamlit as st
import numpy as np
import pandas as pd
from pathlib import Path
import sys

# Agregar el directorio utils al path
sys.path.append(str(Path(__file__).parent.parent / 'utils'))

from plot_generator import PlotGenerator

def show_results_page():
    """Muestra la página de resultados con gráficos interactivos"""
    
    st.title("📊 Resultados del Análisis HRV")
    st.markdown("---")
    
    # Verificar si hay resultados disponibles
    if 'results' not in st.session_state or not st.session_state.get('processing_completed', False):
        st.warning("⚠️ No hay resultados disponibles")
        st.info("💡 Ve a la página 'Principal' para cargar archivos y procesar el análisis")
        return
    
    results = st.session_state['results']
    plot_generator = PlotGenerator()
    
    # Información general del análisis
    st.header("📋 Información General")
    
    metadata = results['metadata']
    time_series = results['time_series']
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Duración Total",
            f"{metadata['total_duration_min']:.1f} min",
            help="Duración total del registro analizado"
        )
    
    with col2:
        st.metric(
            "Intervalos RR",
            f"{metadata['rr_intervals_count']:,}",
            help="Número total de intervalos RR procesados"
        )
    
    with col3:
        st.metric(
            "FC Promedio",
            f"{np.nanmean(time_series['hr_bpm']):.1f} bpm",
            f"{np.nanstd(time_series['hr_bpm']):.1f} SD",
            help="Frecuencia cardíaca promedio ± desviación estándar"
        )
    
    with col4:
        st.metric(
            "DFA α1 Promedio",
            f"{np.nanmean(time_series['dfa_alpha1']):.3f}",
            f"{np.nanstd(time_series['dfa_alpha1']):.3f} SD",
            help="DFA α1 promedio ± desviación estándar"
        )
    
    with col5:
        st.metric(
            "Resp Promedio",
            f"{np.nanmean(time_series['respiration_rpm']):.1f} rpm",
            f"{np.nanstd(time_series['respiration_rpm']):.1f} SD",
            help="Respiración promedio ± desviación estándar"
        )
    
    st.markdown("---")
    
    # Tabs para organizar visualizaciones
    if 'comparison' in results:
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "📈 Series Temporales", 
            "🔄 Comparación", 
            "📊 Métricas", 
            "💓 Intervalos RR", 
            "📋 Estadísticas", 
            "⚙️ Parámetros"
        ])
    else:
        tab1, tab3, tab4, tab5, tab6 = st.tabs([
            "📈 Series Temporales", 
            "📊 Métricas", 
            "💓 Intervalos RR", 
            "📋 Estadísticas", 
            "⚙️ Parámetros"
        ])
    
    with tab1:
        st.subheader("Series Temporales Calculadas")
        
        # Gráfico de Frecuencia Cardíaca
        st.markdown("#### Frecuencia Cardíaca")
        fig_hr = plot_generator.create_time_series_plot(
            time_data=time_series['time_s'],
            series_data=time_series['hr_bpm'],
            title="Frecuencia Cardíaca vs Tiempo",
            y_label="FC (bpm)"
        )
        st.plotly_chart(fig_hr, use_container_width=True)
        
        # Gráfico de DFA α1
        st.markdown("#### DFA α1")
        fig_dfa = plot_generator.create_time_series_plot(
            time_data=time_series['time_s'],
            series_data=time_series['dfa_alpha1'],
            title="DFA α1 vs Tiempo",
            y_label="DFA α1"
        )
        st.plotly_chart(fig_dfa, use_container_width=True)
        
        # Gráfico de Respiración
        st.markdown("#### Frecuencia Respiratoria")
        fig_resp = plot_generator.create_time_series_plot(
            time_data=time_series['time_s'],
            series_data=time_series['respiration_rpm'],
            title="Frecuencia Respiratoria vs Tiempo",
            y_label="Respiración (rpm)"
        )
        st.plotly_chart(fig_resp, use_container_width=True)
    
    # Tab de comparación (solo si hay datos de referencia)
    if 'comparison' in results:
        with tab2:
            st.subheader("Comparación con AlphaHRV")
            
            # Gráfico de comparación completo
            fig_comparison = plot_generator.create_comparison_plot(results)
            if fig_comparison:
                st.plotly_chart(fig_comparison, use_container_width=True)
            
            # Mostrar métricas de comparación
            st.markdown("#### Métricas de Comparación")
            metrics = results['comparison']['metrics']
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                correlation_color = "normal"
                if metrics['dfa_correlation'] > 0.8:
                    correlation_color = "normal"
                elif metrics['dfa_correlation'] > 0.6:
                    correlation_color = "normal"
                else:
                    correlation_color = "inverse"
                
                st.metric(
                    "DFA Correlación",
                    f"{metrics['dfa_correlation']:.3f}",
                    delta_color=correlation_color,
                    help="Correlación entre DFA calculado y AlphaHRV"
                )
            
            with col2:
                st.metric(
                    "DFA RMSE",
                    f"{metrics['dfa_rmse']:.3f}",
                    help="Error cuadrático medio para DFA"
                )
            
            with col3:
                resp_correlation_color = "normal"
                if metrics['resp_correlation'] > 0.7:
                    resp_correlation_color = "normal"
                elif metrics['resp_correlation'] > 0.5:
                    resp_correlation_color = "normal"
                else:
                    resp_correlation_color = "inverse"
                
                st.metric(
                    "Resp Correlación",
                    f"{metrics['resp_correlation']:.3f}",
                    delta_color=resp_correlation_color,
                    help="Correlación entre respiración calculada y AlphaHRV"
                )
            
            with col4:
                st.metric(
                    "Resp RMSE",
                    f"{metrics['resp_rmse']:.3f}",
                    help="Error cuadrático medio para respiración"
                )
            
            # Interpretación de resultados
            st.markdown("#### Interpretación de Resultados")
            
            dfa_quality = "Excelente" if metrics['dfa_correlation'] > 0.8 else "Buena" if metrics['dfa_correlation'] > 0.6 else "Regular" if metrics['dfa_correlation'] > 0.4 else "Baja"
            resp_quality = "Excelente" if metrics['resp_correlation'] > 0.7 else "Buena" if metrics['resp_correlation'] > 0.5 else "Regular" if metrics['resp_correlation'] > 0.3 else "Baja"
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.info(f"**Calidad DFA α1**: {dfa_quality} (r={metrics['dfa_correlation']:.3f})")
                if metrics['dfa_correlation'] > 0.8:
                    st.success("✅ Excelente concordancia con AlphaHRV")
                elif metrics['dfa_correlation'] > 0.6:
                    st.warning("⚠️ Buena concordancia, revisar parámetros")
                else:
                    st.error("❌ Baja concordancia, ajustar configuración")
            
            with col2:
                st.info(f"**Calidad Respiración**: {resp_quality} (r={metrics['resp_correlation']:.3f})")
                if metrics['resp_correlation'] > 0.7:
                    st.success("✅ Excelente concordancia con AlphaHRV")
                elif metrics['resp_correlation'] > 0.5:
                    st.warning("⚠️ Buena concordancia, revisar parámetros")
                else:
                    st.error("❌ Baja concordancia, ajustar configuración")
    
    with (tab3 if 'comparison' in results else tab2):
        st.subheader("Métricas de Rendimiento")
        
        if 'comparison' in results:
            # Gráfico de métricas
            fig_metrics = plot_generator.create_metrics_plot(results)
            if fig_metrics:
                st.plotly_chart(fig_metrics, use_container_width=True)
        
        # Análisis de calidad de datos
        st.markdown("#### Análisis de Calidad de Datos")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Estadísticas de completitud
            hr_valid = np.sum(~np.isnan(time_series['hr_bpm']))
            dfa_valid = np.sum(~np.isnan(time_series['dfa_alpha1']))
            resp_valid = np.sum(~np.isnan(time_series['respiration_rpm']))
            total_points = len(time_series['time_s'])
            
            st.metric(
                "Completitud FC",
                f"{(hr_valid/total_points)*100:.1f}%",
                help="Porcentaje de puntos válidos en frecuencia cardíaca"
            )
            
            st.metric(
                "Completitud DFA",
                f"{(dfa_valid/total_points)*100:.1f}%",
                help="Porcentaje de puntos válidos en DFA α1"
            )
            
            st.metric(
                "Completitud Resp",
                f"{(resp_valid/total_points)*100:.1f}%",
                help="Porcentaje de puntos válidos en respiración"
            )
        
        with col2:
            # Rangos de valores
            hr_range = np.nanmax(time_series['hr_bpm']) - np.nanmin(time_series['hr_bpm'])
            dfa_range = np.nanmax(time_series['dfa_alpha1']) - np.nanmin(time_series['dfa_alpha1'])
            resp_range = np.nanmax(time_series['respiration_rpm']) - np.nanmin(time_series['respiration_rpm'])
            
            st.metric(
                "Rango FC",
                f"{hr_range:.1f} bpm",
                help="Rango de variación en frecuencia cardíaca"
            )
            
            st.metric(
                "Rango DFA",
                f"{dfa_range:.3f}",
                help="Rango de variación en DFA α1"
            )
            
            st.metric(
                "Rango Resp",
                f"{resp_range:.1f} rpm",
                help="Rango de variación en respiración"
            )
    
    with (tab4 if 'comparison' in results else tab3):
        st.subheader("Intervalos RR Originales")
        
        # Verificar si hay datos RR disponibles
        if 'rr_intervals' in results:
            rr_data = results['rr_intervals']
            
            # Gráfico de intervalos RR
            fig_rr = plot_generator.create_rr_intervals_plot(
                rr_data=rr_data,
                time_data=time_series['time_s']
            )
            st.plotly_chart(fig_rr, use_container_width=True)
            
            # Estadísticas de intervalos RR
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "RR Promedio",
                    f"{np.mean(rr_data):.1f} ms",
                    help="Intervalo RR promedio"
                )
            
            with col2:
                st.metric(
                    "RR Desv. Std",
                    f"{np.std(rr_data):.1f} ms",
                    help="Desviación estándar de intervalos RR"
                )
            
            with col3:
                st.metric(
                    "RR Mínimo",
                    f"{np.min(rr_data):.1f} ms",
                    help="Intervalo RR mínimo"
                )
            
            with col4:
                st.metric(
                    "RR Máximo",
                    f"{np.max(rr_data):.1f} ms",
                    help="Intervalo RR máximo"
                )
        else:
            st.warning("⚠️ Datos de intervalos RR no disponibles")
    
    with (tab5 if 'comparison' in results else tab4):
        st.subheader("Resumen Estadístico")
        
        # Gráfico de estadísticas
        fig_stats = plot_generator.create_statistics_summary(results)
        st.plotly_chart(fig_stats, use_container_width=True)
        
        # Tabla detallada de estadísticas
        st.markdown("#### Estadísticas Detalladas")
        
        stats_data = []
        
        # Estadísticas de FC
        hr_stats = {
            'Variable': 'Frecuencia Cardíaca (bpm)',
            'Media': f"{np.nanmean(time_series['hr_bpm']):.2f}",
            'Mediana': f"{np.nanmedian(time_series['hr_bpm']):.2f}",
            'Desv. Std': f"{np.nanstd(time_series['hr_bpm']):.2f}",
            'Mínimo': f"{np.nanmin(time_series['hr_bpm']):.2f}",
            'Máximo': f"{np.nanmax(time_series['hr_bpm']):.2f}"
        }
        stats_data.append(hr_stats)
        
        # Estadísticas de DFA
        dfa_stats = {
            'Variable': 'DFA α1',
            'Media': f"{np.nanmean(time_series['dfa_alpha1']):.4f}",
            'Mediana': f"{np.nanmedian(time_series['dfa_alpha1']):.4f}",
            'Desv. Std': f"{np.nanstd(time_series['dfa_alpha1']):.4f}",
            'Mínimo': f"{np.nanmin(time_series['dfa_alpha1']):.4f}",
            'Máximo': f"{np.nanmax(time_series['dfa_alpha1']):.4f}"
        }
        stats_data.append(dfa_stats)
        
        # Estadísticas de Respiración
        resp_stats = {
            'Variable': 'Respiración (rpm)',
            'Media': f"{np.nanmean(time_series['respiration_rpm']):.2f}",
            'Mediana': f"{np.nanmedian(time_series['respiration_rpm']):.2f}",
            'Desv. Std': f"{np.nanstd(time_series['respiration_rpm']):.2f}",
            'Mínimo': f"{np.nanmin(time_series['respiration_rpm']):.2f}",
            'Máximo': f"{np.nanmax(time_series['respiration_rpm']):.2f}"
        }
        stats_data.append(resp_stats)
        
        df_stats = pd.DataFrame(stats_data)
        st.dataframe(df_stats, use_container_width=True, hide_index=True)
    
    with (tab6 if 'comparison' in results else tab5):
        st.subheader("Configuración de Parámetros")
        
        # Gráfico de parámetros
        fig_params = plot_generator.create_parameter_summary_plot(results)
        st.plotly_chart(fig_params, use_container_width=True)
        
        # Mostrar parámetros utilizados
        st.markdown("#### Parámetros Utilizados en el Análisis")
        
        params = results['parameters']
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Parámetros DFA:**")
            st.json(params['dfa'])
            
            st.markdown("**Parámetros Respiración:**")
            st.json(params['respiration'])
        
        with col2:
            st.markdown("**Parámetros Preprocesado:**")
            st.json(params['preprocessing'])
            
            st.markdown("**Configuración Avanzada:**")
            # Verificar si existe la clave 'advanced' para evitar KeyError
            if 'advanced' in params:
                st.json(params['advanced'])
            else:
                st.json({"mensaje": "Configuración avanzada no disponible"})
    
    st.markdown("---")
    
    # Botones de acción
    st.header("🎯 Acciones")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Procesar Nuevamente", use_container_width=True):
            # Limpiar resultados y volver a la página principal
            if 'results' in st.session_state:
                del st.session_state['results']
            if 'processing_completed' in st.session_state:
                del st.session_state['processing_completed']
            st.rerun()
    
    with col2:
        if st.button("📥 Ir a Exportar", use_container_width=True):
            st.info("💡 Ve a la página 'Exportar' para descargar los resultados")
    
    with col3:
        if st.button("📋 Copiar Parámetros", use_container_width=True):
            # Copiar parámetros al portapapeles (simulado)
            st.success("✅ Parámetros copiados (ve a la página 'Exportar' para descargar configuración)")

if __name__ == "__main__":
    show_results_page()