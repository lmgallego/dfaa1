# === Exportador de Datos - Análisis HRV ===
# Maneja la exportación de resultados en múltiples formatos

import json
import pandas as pd
import numpy as np
from datetime import datetime
import io
import zipfile
import tempfile
import os
import yaml
from pathlib import Path

class DataExporter:
    """Exportador de datos para resultados de análisis HRV"""
    
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def export_to_csv(self, results, include_comparison=True):
        """Exporta resultados a formato CSV"""
        try:
            # Crear DataFrame principal con series temporales
            time_series = results['time_series']
            
            df_main = pd.DataFrame({
                'tiempo_s': time_series['time_s'],
                'tiempo_min': time_series['time_s'] / 60.0,
                'fc_bpm': time_series['hr_bpm'],
                'dfa_alpha1': time_series['dfa_alpha1'],
                'respiracion_rpm': time_series['respiration_rpm']
            })
            
            # Agregar datos de comparación si existen
            if include_comparison and 'comparison' in results:
                comparison = results['comparison']
                aligned_data = comparison['aligned_data']
                reference_data = comparison['reference_data']
                
                # Crear DataFrame de comparación
                df_comparison = pd.DataFrame({
                    'tiempo_s': time_series['time_s'],
                    'tiempo_min': time_series['time_s'] / 60.0,
                    'fc_calculada': aligned_data['hr_aligned'],
                    'fc_alphahv': reference_data.get('hr_target', [np.nan] * len(time_series['time_s'])),
                    'dfa_calculada': aligned_data['dfa_final'],
                    'dfa_alphahv': reference_data['dfa_target'],
                    'resp_calculada': aligned_data['resp_final'],
                    'resp_alphahv': reference_data['resp_target']
                })
                
                return df_main, df_comparison
            
            return df_main, None
            
        except Exception as e:
            raise Exception(f"Error al exportar a CSV: {str(e)}")
    
    def export_to_json(self, results, include_raw_data=False):
        """Exporta resultados a formato JSON"""
        try:
            # Crear estructura JSON
            export_data = {
                'metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'version': '1.0',
                    'analysis_type': 'hrv_dfa_analysis',
                    **results['metadata']
                },
                'parameters': results['parameters'],
                'summary_statistics': self._calculate_summary_stats(results),
                'time_series_length': len(results['time_series']['time_s'])
            }
            
            # Incluir datos de series temporales si se solicita
            if include_raw_data:
                export_data['time_series'] = {
                    'time_s': results['time_series']['time_s'].tolist(),
                    'hr_bpm': results['time_series']['hr_bpm'].tolist(),
                    'dfa_alpha1': results['time_series']['dfa_alpha1'].tolist(),
                    'respiration_rpm': results['time_series']['respiration_rpm'].tolist()
                }
            
            # Incluir métricas de comparación si existen
            if 'comparison' in results:
                export_data['comparison_metrics'] = results['comparison']['metrics']
                
                if include_raw_data:
                    aligned_data = results['comparison']['aligned_data']
                    reference_data = results['comparison']['reference_data']
                    
                    export_data['comparison_data'] = {
                        'calculated': {
                            'hr_bpm': aligned_data['hr_aligned'].tolist(),
                            'dfa_alpha1': aligned_data['dfa_final'].tolist(),
                            'respiration_rpm': aligned_data['resp_final'].tolist()
                        },
                        'reference_alphahv': {
                            'hr_bpm': reference_data.get('hr_target', []).tolist() if reference_data.get('hr_target') is not None else [],
                            'dfa_alpha1': reference_data['dfa_target'].tolist(),
                            'respiration_rpm': reference_data['resp_target'].tolist()
                        }
                    }
            
            return export_data
            
        except Exception as e:
            raise Exception(f"Error al exportar a JSON: {str(e)}")
    
    def get_summary_statistics(self, results):
        """Obtiene estadísticas resumen de los resultados"""
        return self._calculate_summary_stats(results)
    
    def _calculate_summary_stats(self, results):
        """Calcula estadísticas resumen de los resultados"""
        time_series = results['time_series']
        
        stats = {
            'heart_rate': {
                'mean': float(np.nanmean(time_series['hr_bpm'])),
                'std': float(np.nanstd(time_series['hr_bpm'])),
                'min': float(np.nanmin(time_series['hr_bpm'])),
                'max': float(np.nanmax(time_series['hr_bpm'])),
                'median': float(np.nanmedian(time_series['hr_bpm']))
            },
            'dfa_alpha1': {
                'mean': float(np.nanmean(time_series['dfa_alpha1'])),
                'std': float(np.nanstd(time_series['dfa_alpha1'])),
                'min': float(np.nanmin(time_series['dfa_alpha1'])),
                'max': float(np.nanmax(time_series['dfa_alpha1'])),
                'median': float(np.nanmedian(time_series['dfa_alpha1']))
            },
            'respiration': {
                'mean': float(np.nanmean(time_series['respiration_rpm'])),
                'std': float(np.nanstd(time_series['respiration_rpm'])),
                'min': float(np.nanmin(time_series['respiration_rpm'])),
                'max': float(np.nanmax(time_series['respiration_rpm'])),
                'median': float(np.nanmedian(time_series['respiration_rpm']))
            }
        }
        
        return stats
    
    def create_csv_download(self, df, filename_prefix="hrv_analysis"):
        """Crea archivo CSV para descarga"""
        try:
            # Crear buffer en memoria
            csv_buffer = io.StringIO()
            
            # Escribir CSV con configuración específica
            df.to_csv(csv_buffer, 
                     index=False, 
                     float_format='%.6f',
                     encoding='utf-8',
                     sep=',')
            
            csv_content = csv_buffer.getvalue()
            csv_buffer.close()
            
            # Generar nombre de archivo
            filename = f"{filename_prefix}_{self.timestamp}.csv"
            
            return csv_content, filename
            
        except Exception as e:
            raise Exception(f"Error al crear CSV para descarga: {str(e)}")
    
    def create_json_download(self, data, filename_prefix="hrv_analysis"):
        """Crea archivo JSON para descarga"""
        try:
            # Convertir a JSON con formato legible
            json_content = json.dumps(data, 
                                    indent=2, 
                                    ensure_ascii=False,
                                    default=self._json_serializer)
            
            # Generar nombre de archivo
            filename = f"{filename_prefix}_{self.timestamp}.json"
            
            return json_content, filename
            
        except Exception as e:
            raise Exception(f"Error al crear JSON para descarga: {str(e)}")
    
    def _json_serializer(self, obj):
        """Serializador personalizado para objetos no serializables"""
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, datetime):
            return obj.isoformat()
        else:
            return str(obj)
    
    def create_comprehensive_report(self, results):
        """Crea reporte completo con múltiples formatos"""
        try:
            # Exportar datos principales
            df_main, df_comparison = self.export_to_csv(results)
            json_summary = self.export_to_json(results, include_raw_data=False)
            json_complete = self.export_to_json(results, include_raw_data=True)
            
            # Crear archivos para descarga
            csv_main_content, csv_main_filename = self.create_csv_download(df_main, "hrv_series_temporales")
            json_summary_content, json_summary_filename = self.create_json_download(json_summary, "hrv_resumen")
            json_complete_content, json_complete_filename = self.create_json_download(json_complete, "hrv_completo")
            
            downloads = {
                'csv_main': {
                    'content': csv_main_content,
                    'filename': csv_main_filename,
                    'mime_type': 'text/csv'
                },
                'json_summary': {
                    'content': json_summary_content,
                    'filename': json_summary_filename,
                    'mime_type': 'application/json'
                },
                'json_complete': {
                    'content': json_complete_content,
                    'filename': json_complete_filename,
                    'mime_type': 'application/json'
                }
            }
            
            # Agregar CSV de comparación si existe
            if df_comparison is not None:
                csv_comp_content, csv_comp_filename = self.create_csv_download(df_comparison, "hrv_comparacion")
                downloads['csv_comparison'] = {
                    'content': csv_comp_content,
                    'filename': csv_comp_filename,
                    'mime_type': 'text/csv'
                }
            
            return downloads
            
        except Exception as e:
            raise Exception(f"Error al crear reporte completo: {str(e)}")
    
    def export_parameters_config(self, results):
        """Exporta configuración de parámetros para reutilización"""
        try:
            config_data = {
                'config_version': '1.0',
                'created_timestamp': datetime.now().isoformat(),
                'description': 'Configuración de parámetros para análisis HRV-DFA',
                'parameters': results['parameters']
            }
            
            json_content, filename = self.create_json_download(config_data, "hrv_config")
            
            return {
                'content': json_content,
                'filename': filename,
                'mime_type': 'application/json'
            }
            
        except Exception as e:
            raise Exception(f"Error al exportar configuración: {str(e)}")
    
    def generate_html_report(self, results):
        """Genera reporte HTML con estadísticas y gráficos"""
        try:
            stats = self._calculate_summary_stats(results)
            metadata = results.get('metadata', {})
            parameters = results.get('parameters', {})
            
            html_content = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reporte de Análisis HRV-DFA</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; border-bottom: 2px solid #007acc; padding-bottom: 20px; margin-bottom: 30px; }}
        .section {{ margin-bottom: 30px; }}
        .section h2 {{ color: #007acc; border-left: 4px solid #007acc; padding-left: 10px; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}
        .stat-card {{ background: #f8f9fa; padding: 15px; border-radius: 6px; border-left: 4px solid #28a745; }}
        .stat-title {{ font-weight: bold; color: #495057; margin-bottom: 10px; }}
        .stat-value {{ font-size: 1.1em; color: #007acc; }}
        .metadata-table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        .metadata-table th, .metadata-table td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #dee2e6; }}
        .metadata-table th {{ background-color: #e9ecef; font-weight: bold; }}
        .footer {{ text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #dee2e6; color: #6c757d; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Reporte de Análisis HRV-DFA</h1>
            <p>Generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M:%S')}</p>
        </div>
        
        <div class="section">
            <h2>📈 Estadísticas Resumen</h2>
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-title">💓 Frecuencia Cardíaca (BPM)</div>
                    <div class="stat-value">Media: {stats['heart_rate']['mean']:.2f}</div>
                    <div class="stat-value">Desv. Estándar: {stats['heart_rate']['std']:.2f}</div>
                    <div class="stat-value">Rango: {stats['heart_rate']['min']:.2f} - {stats['heart_rate']['max']:.2f}</div>
                    <div class="stat-value">Mediana: {stats['heart_rate']['median']:.2f}</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-title">🔬 DFA Alpha1</div>
                    <div class="stat-value">Media: {stats['dfa_alpha1']['mean']:.4f}</div>
                    <div class="stat-value">Desv. Estándar: {stats['dfa_alpha1']['std']:.4f}</div>
                    <div class="stat-value">Rango: {stats['dfa_alpha1']['min']:.4f} - {stats['dfa_alpha1']['max']:.4f}</div>
                    <div class="stat-value">Mediana: {stats['dfa_alpha1']['median']:.4f}</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-title">🫁 Respiración (RPM)</div>
                    <div class="stat-value">Media: {stats['respiration']['mean']:.2f}</div>
                    <div class="stat-value">Desv. Estándar: {stats['respiration']['std']:.2f}</div>
                    <div class="stat-value">Rango: {stats['respiration']['min']:.2f} - {stats['respiration']['max']:.2f}</div>
                    <div class="stat-value">Mediana: {stats['respiration']['median']:.2f}</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>⚙️ Parámetros de Análisis</h2>
            <table class="metadata-table">
                <thead>
                    <tr><th>Parámetro</th><th>Valor</th></tr>
                </thead>
                <tbody>"""
            
            # Agregar parámetros a la tabla
            for key, value in parameters.items():
                html_content += f"<tr><td>{key}</td><td>{value}</td></tr>"
            
            html_content += """
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>📋 Información del Análisis</h2>
            <table class="metadata-table">
                <thead>
                    <tr><th>Campo</th><th>Valor</th></tr>
                </thead>
                <tbody>
                    <tr><td>Duración Total</td><td>{} puntos de datos</td></tr>
                    <tr><td>Frecuencia de Muestreo</td><td>{} Hz</td></tr>
                    <tr><td>Archivo Procesado</td><td>{}</td></tr>
                </tbody>
            </table>
        </div>
        
        <div class="footer">
            <p>Reporte generado por Sistema de Análisis HRV-DFA v1.0</p>
        </div>
    </div>
</body>
</html>""".format(
                len(results['time_series']['time_s']),
                parameters.get('sampling_rate', 'N/A'),
                metadata.get('filename', 'N/A')
            )
            
            filename = f"reporte_hrv_{self.timestamp}.html"
            return html_content, filename
            
        except Exception as e:
            raise Exception(f"Error al generar reporte HTML: {str(e)}")
    
    def export_configuration(self, results, format_type='json'):
        """Exporta configuración en JSON/YAML"""
        try:
            config_data = {
                'config_version': '1.0',
                'created_timestamp': datetime.now().isoformat(),
                'description': 'Configuración exportada del análisis HRV-DFA',
                'parameters': results['parameters'],
                'metadata': results.get('metadata', {}),
                'analysis_settings': {
                    'include_comparison': 'comparison' in results,
                    'data_points': len(results['time_series']['time_s']),
                    'variables': ['heart_rate', 'dfa_alpha1', 'respiration']
                }
            }
            
            if format_type.lower() == 'yaml':
                content = yaml.dump(config_data, default_flow_style=False, allow_unicode=True, indent=2)
                filename = f"config_hrv_{self.timestamp}.yaml"
                mime_type = 'application/x-yaml'
            else:
                content = json.dumps(config_data, indent=2, ensure_ascii=False, default=self._json_serializer)
                filename = f"config_hrv_{self.timestamp}.json"
                mime_type = 'application/json'
            
            return {
                'content': content,
                'filename': filename,
                'mime_type': mime_type
            }
            
        except Exception as e:
            raise Exception(f"Error al exportar configuración: {str(e)}")
    
    def create_complete_export_zip(self, results):
        """Crea archivo ZIP con todos los formatos"""
        try:
            # Crear directorio temporal
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Generar todos los archivos
                files_to_zip = []
                
                # 1. CSV de series temporales
                df_main, df_comparison = self.export_to_csv(results)
                csv_content, csv_filename = self.create_csv_download(df_main, "series_temporales")
                csv_path = temp_path / csv_filename
                csv_path.write_text(csv_content, encoding='utf-8')
                files_to_zip.append((csv_path, csv_filename))
                
                # 2. CSV de comparación si existe
                if df_comparison is not None:
                    csv_comp_content, csv_comp_filename = self.create_csv_download(df_comparison, "comparacion")
                    csv_comp_path = temp_path / csv_comp_filename
                    csv_comp_path.write_text(csv_comp_content, encoding='utf-8')
                    files_to_zip.append((csv_comp_path, csv_comp_filename))
                
                # 3. JSON resumen
                json_summary = self.export_to_json(results, include_raw_data=False)
                json_summary_content, json_summary_filename = self.create_json_download(json_summary, "resumen")
                json_summary_path = temp_path / json_summary_filename
                json_summary_path.write_text(json_summary_content, encoding='utf-8')
                files_to_zip.append((json_summary_path, json_summary_filename))
                
                # 4. JSON completo
                json_complete = self.export_to_json(results, include_raw_data=True)
                json_complete_content, json_complete_filename = self.create_json_download(json_complete, "completo")
                json_complete_path = temp_path / json_complete_filename
                json_complete_path.write_text(json_complete_content, encoding='utf-8')
                files_to_zip.append((json_complete_path, json_complete_filename))
                
                # 5. Reporte HTML
                html_content, html_filename = self.generate_html_report(results)
                html_path = temp_path / html_filename
                html_path.write_text(html_content, encoding='utf-8')
                files_to_zip.append((html_path, html_filename))
                
                # 6. Reporte Markdown
                md_content, md_filename = self.generate_markdown_report(results)
                md_path = temp_path / md_filename
                md_path.write_text(md_content, encoding='utf-8')
                files_to_zip.append((md_path, md_filename))
                
                # 7. Configuración JSON
                config_json = self.export_configuration(results, 'json')
                config_json_path = temp_path / config_json['filename']
                config_json_path.write_text(config_json['content'], encoding='utf-8')
                files_to_zip.append((config_json_path, config_json['filename']))
                
                # 8. Configuración YAML
                config_yaml = self.export_configuration(results, 'yaml')
                config_yaml_path = temp_path / config_yaml['filename']
                config_yaml_path.write_text(config_yaml['content'], encoding='utf-8')
                files_to_zip.append((config_yaml_path, config_yaml['filename']))
                
                # Crear archivo ZIP en memoria
                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                    for file_path, archive_name in files_to_zip:
                        zip_file.write(file_path, archive_name)
                
                zip_content = zip_buffer.getvalue()
                zip_filename = f"exportacion_completa_hrv_{self.timestamp}.zip"
                
                return {
                    'content': zip_content,
                    'filename': zip_filename,
                    'mime_type': 'application/zip'
                }
                
        except Exception as e:
            raise Exception(f"Error al crear archivo ZIP completo: {str(e)}")
    
    def generate_clipboard_summary(self, results):
        """Genera resumen de texto para portapapeles"""
        try:
            stats = self._calculate_summary_stats(results)
            metadata = results.get('metadata', {})
            parameters = results.get('parameters', {})
            
            summary_text = f"""=== RESUMEN DE ANÁLISIS HRV-DFA ===
Generado: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
Archivo: {metadata.get('filename', 'N/A')}
Duración: {len(results['time_series']['time_s'])} puntos de datos

--- ESTADÍSTICAS PRINCIPALES ---
💓 FRECUENCIA CARDÍACA (BPM):
   Media: {stats['heart_rate']['mean']:.2f}
   Desviación: {stats['heart_rate']['std']:.2f}
   Rango: {stats['heart_rate']['min']:.2f} - {stats['heart_rate']['max']:.2f}
   Mediana: {stats['heart_rate']['median']:.2f}

🔬 DFA ALPHA1:
   Media: {stats['dfa_alpha1']['mean']:.4f}
   Desviación: {stats['dfa_alpha1']['std']:.4f}
   Rango: {stats['dfa_alpha1']['min']:.4f} - {stats['dfa_alpha1']['max']:.4f}
   Mediana: {stats['dfa_alpha1']['median']:.4f}

🫁 RESPIRACIÓN (RPM):
   Media: {stats['respiration']['mean']:.2f}
   Desviación: {stats['respiration']['std']:.2f}
   Rango: {stats['respiration']['min']:.2f} - {stats['respiration']['max']:.2f}
   Mediana: {stats['respiration']['median']:.2f}

--- PARÁMETROS DE ANÁLISIS ---"""
            
            for key, value in parameters.items():
                summary_text += f"\n{key}: {value}"
            
            if 'comparison' in results:
                metrics = results['comparison']['metrics']
                summary_text += f"""\n\n--- MÉTRICAS DE COMPARACIÓN ---
Correlación FC: {metrics.get('hr_correlation', 'N/A'):.4f}
Correlación DFA: {metrics.get('dfa_correlation', 'N/A'):.4f}
Correlación Respiración: {metrics.get('resp_correlation', 'N/A'):.4f}
RMSE FC: {metrics.get('hr_rmse', 'N/A'):.2f}
RMSE DFA: {metrics.get('dfa_rmse', 'N/A'):.4f}
RMSE Respiración: {metrics.get('resp_rmse', 'N/A'):.2f}"""
            
            summary_text += "\n\n=== FIN DEL RESUMEN ==="
            
            return summary_text
            
        except Exception as e:
            raise Exception(f"Error al generar resumen para portapapeles: {str(e)}")
    
    def generate_markdown_report(self, results):
        """Genera reporte en formato Markdown"""
        try:
            stats = self._calculate_summary_stats(results)
            metadata = results.get('metadata', {})
            parameters = results.get('parameters', {})
            
            md_content = f"""# 📊 Reporte de Análisis HRV-DFA

**Generado:** {datetime.now().strftime('%d/%m/%Y a las %H:%M:%S')}  
**Archivo:** {metadata.get('filename', 'N/A')}  
**Duración:** {len(results['time_series']['time_s'])} puntos de datos  

## 📈 Estadísticas Resumen

### 💓 Frecuencia Cardíaca (BPM)

| Métrica | Valor |
|---------|-------|
| Media | {stats['heart_rate']['mean']:.2f} |
| Desviación Estándar | {stats['heart_rate']['std']:.2f} |
| Mínimo | {stats['heart_rate']['min']:.2f} |
| Máximo | {stats['heart_rate']['max']:.2f} |
| Mediana | {stats['heart_rate']['median']:.2f} |

### 🔬 DFA Alpha1

| Métrica | Valor |
|---------|-------|
| Media | {stats['dfa_alpha1']['mean']:.4f} |
| Desviación Estándar | {stats['dfa_alpha1']['std']:.4f} |
| Mínimo | {stats['dfa_alpha1']['min']:.4f} |
| Máximo | {stats['dfa_alpha1']['max']:.4f} |
| Mediana | {stats['dfa_alpha1']['median']:.4f} |

### 🫁 Respiración (RPM)

| Métrica | Valor |
|---------|-------|
| Media | {stats['respiration']['mean']:.2f} |
| Desviación Estándar | {stats['respiration']['std']:.2f} |
| Mínimo | {stats['respiration']['min']:.2f} |
| Máximo | {stats['respiration']['max']:.2f} |
| Mediana | {stats['respiration']['median']:.2f} |

## ⚙️ Parámetros de Análisis

| Parámetro | Valor |
|-----------|-------|"""
            
            for key, value in parameters.items():
                md_content += f"\n| {key} | {value} |"
            
            if 'comparison' in results:
                metrics = results['comparison']['metrics']
                md_content += f"""\n\n## 📊 Métricas de Comparación

| Métrica | Valor |
|---------|-------|
| Correlación FC | {metrics.get('hr_correlation', 'N/A'):.4f} |
| Correlación DFA | {metrics.get('dfa_correlation', 'N/A'):.4f} |
| Correlación Respiración | {metrics.get('resp_correlation', 'N/A'):.4f} |
| RMSE FC | {metrics.get('hr_rmse', 'N/A'):.2f} |
| RMSE DFA | {metrics.get('dfa_rmse', 'N/A'):.4f} |
| RMSE Respiración | {metrics.get('resp_rmse', 'N/A'):.2f} |"""
            
            md_content += f"""\n\n## 📋 Información Técnica

- **Versión del Sistema:** 1.0
- **Timestamp de Generación:** {datetime.now().isoformat()}
- **Formato de Exportación:** Markdown
- **Variables Analizadas:** Frecuencia Cardíaca, DFA Alpha1, Respiración

---

*Reporte generado automáticamente por el Sistema de Análisis HRV-DFA*"""
            
            filename = f"reporte_hrv_{self.timestamp}.md"
            return md_content, filename
            
        except Exception as e:
            raise Exception(f"Error al generar reporte Markdown: {str(e)}")