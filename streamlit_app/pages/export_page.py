# === Página de Exportación - Análisis HRV ===
# Exportación de resultados en múltiples formatos

import streamlit as st
import json
import pandas as pd
from datetime import datetime
from pathlib import Path
import sys
import io

# Agregar el directorio utils al path
sys.path.append(str(Path(__file__).parent.parent / 'utils'))

from data_exporter import DataExporter

def show_export_page():
    """Muestra la página de exportación de resultados"""
    
    st.title("📥 Exportar Resultados")
    st.markdown("---")
    
    # Verificar si hay resultados disponibles
    if 'results' not in st.session_state or not st.session_state.get('processing_completed', False):
        st.warning("⚠️ No hay resultados disponibles para exportar")
        st.info("💡 Ve a la página 'Principal' para cargar archivos y procesar el análisis")
        return
    
    results = st.session_state['results']
    exporter = DataExporter()
    
    # Información del análisis
    st.header("📋 Información del Análisis")
    
    metadata = results['metadata']
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info(f"**Archivo RR**: {metadata.get('rr_filename', 'N/A')}")
        st.info(f"**Duración**: {metadata['total_duration_min']:.1f} minutos")
    
    with col2:
        st.info(f"**Intervalos RR**: {metadata['rr_intervals_count']:,}")
        st.info(f"**Fecha Análisis**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    with col3:
        if 'comparison' in results:
            st.info(f"**Archivo AlphaHRV**: {metadata.get('alpha_filename', 'N/A')}")
            st.info(f"**Modo**: Comparación con referencia")
        else:
            st.info(f"**Modo**: Análisis independiente")
    
    st.markdown("---")
    
    # Opciones de exportación
    st.header("🎯 Opciones de Exportación")
    
    # Tabs para diferentes tipos de exportación
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Datos Principales", 
        "📈 Series Temporales", 
        "⚙️ Configuración", 
        "📋 Reporte Completo"
    ])
    
    with tab1:
        st.subheader("Exportar Datos Principales")
        st.markdown("Exporta las métricas principales y estadísticas del análisis.")
        
        # Opciones de formato
        col1, col2 = st.columns(2)
        
        with col1:
            export_format_main = st.selectbox(
                "Formato de exportación:",
                ["CSV", "JSON", "Excel"],
                key="main_format"
            )
        
        with col2:
            include_metadata = st.checkbox(
                "Incluir metadatos",
                value=True,
                help="Incluir información del archivo y parámetros de análisis"
            )
        
        # Botón de descarga
        if st.button("📥 Descargar Datos Principales", use_container_width=True):
            try:
                if export_format_main == "CSV":
                    csv_data = exporter.export_to_csv(results, include_metadata=include_metadata)
                    st.download_button(
                        label="💾 Descargar CSV",
                        data=csv_data,
                        file_name=f"hrv_analysis_main_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                
                elif export_format_main == "JSON":
                    json_data = exporter.export_to_json(results, include_metadata=include_metadata)
                    st.download_button(
                        label="💾 Descargar JSON",
                        data=json_data,
                        file_name=f"hrv_analysis_main_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                
                elif export_format_main == "Excel":
                    excel_data = exporter.export_to_excel(results, include_metadata=include_metadata)
                    st.download_button(
                        label="💾 Descargar Excel",
                        data=excel_data,
                        file_name=f"hrv_analysis_main_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                
                st.success("✅ Archivo preparado para descarga")
                
            except Exception as e:
                st.error(f"❌ Error al preparar la descarga: {str(e)}")
    
    with tab2:
        st.subheader("Exportar Series Temporales")
        st.markdown("Exporta todas las series temporales calculadas (FC, DFA α1, Respiración).")
        
        # Opciones de series a exportar
        st.markdown("**Seleccionar series a exportar:**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            export_hr = st.checkbox("Frecuencia Cardíaca", value=True, key="export_hr")
        with col2:
            export_dfa = st.checkbox("DFA α1", value=True, key="export_dfa")
        with col3:
            export_resp = st.checkbox("Respiración", value=True, key="export_resp")
        
        # Opciones adicionales
        col1, col2 = st.columns(2)
        
        with col1:
            export_format_series = st.selectbox(
                "Formato de exportación:",
                ["CSV", "JSON"],
                key="series_format"
            )
        
        with col2:
            include_timestamps = st.checkbox(
                "Incluir timestamps",
                value=True,
                help="Incluir columna de tiempo en segundos"
            )
        
        # Botón de descarga
        if st.button("📥 Descargar Series Temporales", use_container_width=True):
            try:
                series_selection = {
                    'hr': export_hr,
                    'dfa': export_dfa,
                    'respiration': export_resp
                }
                
                if export_format_series == "CSV":
                    csv_data = exporter.export_time_series_to_csv(
                        results, 
                        series_selection=series_selection,
                        include_timestamps=include_timestamps
                    )
                    st.download_button(
                        label="💾 Descargar Series CSV",
                        data=csv_data,
                        file_name=f"hrv_time_series_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                
                elif export_format_series == "JSON":
                    json_data = exporter.export_time_series_to_json(
                        results,
                        series_selection=series_selection,
                        include_timestamps=include_timestamps
                    )
                    st.download_button(
                        label="💾 Descargar Series JSON",
                        data=json_data,
                        file_name=f"hrv_time_series_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                
                st.success("✅ Series temporales preparadas para descarga")
                
            except Exception as e:
                st.error(f"❌ Error al preparar las series temporales: {str(e)}")
    
    with tab3:
        st.subheader("Exportar Configuración")
        st.markdown("Exporta los parámetros utilizados en el análisis para reproducir los resultados.")
        
        # Mostrar preview de la configuración
        st.markdown("**Preview de la configuración:**")
        
        config_preview = {
            "analysis_info": {
                "timestamp": datetime.now().isoformat(),
                "version": "1.0.0",
                "mode": "comparison" if 'comparison' in results else "independent"
            },
            "parameters": results['parameters'],
            "metadata": results['metadata']
        }
        
        st.json(config_preview, expanded=False)
        
        # Opciones de exportación
        col1, col2 = st.columns(2)
        
        with col1:
            config_format = st.selectbox(
                "Formato de configuración:",
                ["JSON", "YAML"],
                key="config_format"
            )
        
        with col2:
            include_results_summary = st.checkbox(
                "Incluir resumen de resultados",
                value=False,
                help="Incluir estadísticas básicas de los resultados"
            )
        
        # Botón de descarga
        if st.button("📥 Descargar Configuración", use_container_width=True):
            try:
                if config_format == "JSON":
                    config_data = exporter.export_configuration(
                        results,
                        format="json",
                        include_summary=include_results_summary
                    )
                    st.download_button(
                        label="💾 Descargar Configuración JSON",
                        data=config_data,
                        file_name=f"hrv_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                
                elif config_format == "YAML":
                    config_data = exporter.export_configuration(
                        results,
                        format="yaml",
                        include_summary=include_results_summary
                    )
                    st.download_button(
                        label="💾 Descargar Configuración YAML",
                        data=config_data,
                        file_name=f"hrv_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml",
                        mime="text/yaml",
                        use_container_width=True
                    )
                
                st.success("✅ Configuración preparada para descarga")
                
            except Exception as e:
                st.error(f"❌ Error al preparar la configuración: {str(e)}")
    
    with tab4:
        st.subheader("Reporte Completo")
        st.markdown("Genera un reporte completo con todos los datos, gráficos y análisis.")
        
        # Opciones del reporte
        st.markdown("**Contenido del reporte:**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            include_plots = st.checkbox("Incluir gráficos", value=True, key="report_plots")
            include_statistics = st.checkbox("Incluir estadísticas", value=True, key="report_stats")
            include_raw_data = st.checkbox("Incluir datos brutos", value=False, key="report_raw")
        
        with col2:
            include_comparison = st.checkbox(
                "Incluir comparación", 
                value='comparison' in results, 
                disabled='comparison' not in results,
                key="report_comparison"
            )
            include_parameters = st.checkbox("Incluir parámetros", value=True, key="report_params")
            include_quality = st.checkbox("Incluir análisis de calidad", value=True, key="report_quality")
        
        # Formato del reporte
        report_format = st.selectbox(
            "Formato del reporte:",
            ["HTML", "PDF", "Markdown"],
            key="report_format"
        )
        
        # Botón de generación
        if st.button("📋 Generar Reporte Completo", use_container_width=True):
            try:
                report_options = {
                    'include_plots': include_plots,
                    'include_statistics': include_statistics,
                    'include_raw_data': include_raw_data,
                    'include_comparison': include_comparison,
                    'include_parameters': include_parameters,
                    'include_quality': include_quality
                }
                
                if report_format == "HTML":
                    report_data = exporter.generate_html_report(results, report_options)
                    st.download_button(
                        label="💾 Descargar Reporte HTML",
                        data=report_data,
                        file_name=f"hrv_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                        mime="text/html",
                        use_container_width=True
                    )
                
                elif report_format == "Markdown":
                    report_data = exporter.generate_markdown_report(results, report_options)
                    st.download_button(
                        label="💾 Descargar Reporte Markdown",
                        data=report_data,
                        file_name=f"hrv_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        mime="text/markdown",
                        use_container_width=True
                    )
                
                else:  # PDF
                    st.warning("⚠️ Generación de PDF no implementada en esta versión")
                    st.info("💡 Usa HTML y convierte a PDF con tu navegador")
                
                st.success("✅ Reporte generado exitosamente")
                
            except Exception as e:
                st.error(f"❌ Error al generar el reporte: {str(e)}")
    
    st.markdown("---")
    
    # Sección de utilidades adicionales
    st.header("🔧 Utilidades Adicionales")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("📊 Vista Previa de Datos")
        if st.button("👁️ Ver Resumen", use_container_width=True):
            # Mostrar resumen de datos
            summary = exporter.get_summary_statistics(results)
            
            # Convertir el diccionario de estadísticas a DataFrame para mejor visualización
            import pandas as pd
            
            # Crear lista de datos para el DataFrame
            data_rows = []
            for variable, stats in summary.items():
                if isinstance(stats, dict):
                    data_rows.append({
                        'Variable': variable,
                        'Media': stats.get('mean', 'N/A'),
                        'Desviación Estándar': stats.get('std', 'N/A'),
                        'Mínimo': stats.get('min', 'N/A'),
                        'Máximo': stats.get('max', 'N/A'),
                        'Mediana': stats.get('median', 'N/A')
                    })
            
            if data_rows:
                df_stats = pd.DataFrame(data_rows)
                st.subheader("📊 Estadísticas Resumen")
                st.dataframe(df_stats, use_container_width=True)
            else:
                st.warning("No se encontraron estadísticas para mostrar.")
    
    with col2:
        st.subheader("🔄 Exportación Rápida")
        if st.button("⚡ Exportar Todo (ZIP)", use_container_width=True):
            try:
                # Generar archivo ZIP con todos los formatos
                zip_data = exporter.create_complete_export_zip(results)
                st.download_button(
                    label="💾 Descargar ZIP Completo",
                    data=zip_data,
                    file_name=f"hrv_complete_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                    mime="application/zip",
                    use_container_width=True
                )
                st.success("✅ Exportación completa preparada")
            except Exception as e:
                st.error(f"❌ Error en exportación completa: {str(e)}")
    
    with col3:
        st.subheader("📋 Copiar al Portapapeles")
        if st.button("📄 Copiar Resumen", use_container_width=True):
            # Generar resumen para portapapeles
            summary_text = exporter.generate_clipboard_summary(results)
            st.text_area(
                "Resumen (copiar manualmente):",
                value=summary_text,
                height=150,
                key="clipboard_summary"
            )
            st.info("💡 Selecciona el texto y copia con Ctrl+C")
    
    st.markdown("---")
    
    # Información adicional
    st.header("ℹ️ Información de Exportación")
    
    with st.expander("📖 Guía de Formatos de Exportación"):
        st.markdown("""
        **CSV**: Ideal para análisis en Excel, R, Python pandas
        - Formato tabular simple
        - Compatible con la mayoría de herramientas
        - Recomendado para datos numéricos
        
        **JSON**: Perfecto para aplicaciones web y APIs
        - Estructura jerárquica preservada
        - Fácil de leer programáticamente
        - Incluye metadatos completos
        
        **Excel**: Mejor para presentaciones y reportes
        - Múltiples hojas organizadas
        - Formato profesional
        - Fácil de compartir
        
        **HTML**: Reporte visual completo
        - Incluye gráficos embebidos
        - Fácil de visualizar en navegador
        - Ideal para presentaciones
        """)
    
    with st.expander("🔧 Solución de Problemas"):
        st.markdown("""
        **Si la descarga no funciona:**
        1. Verifica que tu navegador permita descargas
        2. Intenta con un formato diferente
        3. Reduce el tamaño de los datos seleccionados
        
        **Para archivos grandes:**
        - Usa formato CSV para mejor rendimiento
        - Exporta series temporales por separado
        - Considera exportar solo datos esenciales
        
        **Compatibilidad:**
        - CSV: Compatible con Excel, LibreOffice, Google Sheets
        - JSON: Compatible con Python, R, JavaScript
        - HTML: Compatible con todos los navegadores
        """)

if __name__ == "__main__":
    show_export_page()