# === Generador de Gráficos Interactivos - Análisis HRV ===
# Utiliza Plotly para crear visualizaciones profesionales

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np
import pandas as pd

class PlotGenerator:
    """Generador de gráficos interactivos para análisis HRV"""
    
    def __init__(self):
        # Colores profesionales según especificación
        self.colors = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e', 
            'success': '#2ca02c',
            'warning': '#ff7f0e',
            'error': '#d62728',
            'text': '#2f2f2f',
            'background': '#ffffff',
            'grid': '#e0e0e0'
        }
        
        # Configuración base para gráficos
        self.base_layout = {
            'font': {'family': 'Arial, sans-serif', 'size': 12, 'color': self.colors['text']},
            'plot_bgcolor': self.colors['background'],
            'paper_bgcolor': self.colors['background'],
            'showlegend': True,
            'legend': {'orientation': 'h', 'yanchor': 'bottom', 'y': 1.02, 'xanchor': 'right', 'x': 1},
            'margin': {'l': 60, 'r': 30, 't': 80, 'b': 60},
            'hovermode': 'x unified'
        }
    
    def create_time_series_plot(self, time_data, series_data, title, y_label, 
                               reference_data=None, reference_label=None):
        """Crea gráfico de serie temporal individual"""
        fig = go.Figure()
        
        # Serie principal
        fig.add_trace(go.Scatter(
            x=time_data / 60.0,  # Convertir a minutos
            y=series_data,
            mode='lines',
            name='Calculado',
            line=dict(color=self.colors['primary'], width=2),
            hovertemplate='<b>Tiempo:</b> %{x:.1f} min<br><b>' + y_label + ':</b> %{y:.2f}<extra></extra>'
        ))
        
        # Serie de referencia si existe
        if reference_data is not None:
            fig.add_trace(go.Scatter(
                x=time_data / 60.0,
                y=reference_data,
                mode='lines',
                name=reference_label or 'Referencia',
                line=dict(color=self.colors['secondary'], width=2, dash='dash'),
                hovertemplate='<b>Tiempo:</b> %{x:.1f} min<br><b>' + y_label + ':</b> %{y:.2f}<extra></extra>'
            ))
        
        # Configurar layout
        fig.update_layout(
            **self.base_layout,
            title=dict(text=title, x=0.5, font=dict(size=16, color=self.colors['text'])),
            xaxis=dict(
                title='Tiempo (minutos)',
                gridcolor=self.colors['grid'],
                showgrid=True,
                zeroline=False
            ),
            yaxis=dict(
                title=y_label,
                gridcolor=self.colors['grid'],
                showgrid=True,
                zeroline=False
            ),
            height=400
        )
        
        return fig
    
    def create_comparison_plot(self, results):
        """Crea gráfico de comparación con múltiples series"""
        if 'comparison' not in results:
            return None
        
        time_data = results['time_series']['time_s']
        comparison = results['comparison']
        
        # Crear subplots
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=('Frecuencia Cardíaca', 'DFA α1', 'Respiración'),
            vertical_spacing=0.08,
            shared_xaxes=True
        )
        
        time_min = time_data / 60.0
        
        # Frecuencia Cardíaca
        if comparison['reference_data']['hr_target'] is not None:
            fig.add_trace(go.Scatter(
                x=time_min,
                y=comparison['reference_data']['hr_target'],
                mode='lines',
                name='AlphaHRV',
                line=dict(color=self.colors['primary'], width=2),
                showlegend=True
            ), row=1, col=1)
        
        fig.add_trace(go.Scatter(
            x=time_min,
            y=comparison['aligned_data']['hr_aligned'],
            mode='lines',
            name='Calculado',
            line=dict(color=self.colors['secondary'], width=2),
            showlegend=True
        ), row=1, col=1)
        
        # DFA α1
        fig.add_trace(go.Scatter(
            x=time_min,
            y=comparison['reference_data']['dfa_target'],
            mode='lines',
            name='AlphaHRV',
            line=dict(color=self.colors['primary'], width=2),
            showlegend=False
        ), row=2, col=1)
        
        fig.add_trace(go.Scatter(
            x=time_min,
            y=comparison['aligned_data']['dfa_final'],
            mode='lines',
            name='Calculado',
            line=dict(color=self.colors['secondary'], width=2),
            showlegend=False
        ), row=2, col=1)
        
        # Respiración
        fig.add_trace(go.Scatter(
            x=time_min,
            y=comparison['reference_data']['resp_target'],
            mode='lines',
            name='AlphaHRV',
            line=dict(color=self.colors['primary'], width=2),
            showlegend=False
        ), row=3, col=1)
        
        fig.add_trace(go.Scatter(
            x=time_min,
            y=comparison['aligned_data']['resp_final'],
            mode='lines',
            name='Calculado',
            line=dict(color=self.colors['secondary'], width=2),
            showlegend=False
        ), row=3, col=1)
        
        # Configurar layout
        fig.update_layout(
            **self.base_layout,
            title=dict(
                text='Comparación con AlphaHRV - Análisis Optimizado',
                x=0.5,
                font=dict(size=18, color=self.colors['text'])
            ),
            height=800
        )
        
        # Configurar ejes
        fig.update_xaxes(title_text='Tiempo (minutos)', row=3, col=1)
        fig.update_yaxes(title_text='FC (bpm)', row=1, col=1)
        fig.update_yaxes(title_text='DFA α1', row=2, col=1)
        fig.update_yaxes(title_text='Resp/min', row=3, col=1)
        
        # Agregar anotaciones con métricas
        metrics = comparison['metrics']
        fig.add_annotation(
            text=f"DFA r={metrics['dfa_correlation']:.3f}, RMSE={metrics['dfa_rmse']:.3f}",
            xref="paper", yref="paper",
            x=0.02, y=0.65,
            showarrow=False,
            font=dict(size=10, color=self.colors['text']),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor=self.colors['grid']
        )
        
        fig.add_annotation(
            text=f"Resp r={metrics['resp_correlation']:.3f}, RMSE={metrics['resp_rmse']:.3f}",
            xref="paper", yref="paper",
            x=0.02, y=0.32,
            showarrow=False,
            font=dict(size=10, color=self.colors['text']),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor=self.colors['grid']
        )
        
        return fig
    
    def create_metrics_plot(self, results):
        """Crea gráfico de métricas de rendimiento"""
        if 'comparison' not in results:
            return None
        
        metrics = results['comparison']['metrics']
        
        # Datos para el gráfico de barras
        categories = ['DFA α1', 'Respiración']
        correlations = [metrics['dfa_correlation'], metrics['resp_correlation']]
        rmse_values = [metrics['dfa_rmse'], metrics['resp_rmse']]
        
        # Crear subplots
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Correlación', 'RMSE'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Gráfico de correlación
        fig.add_trace(go.Bar(
            x=categories,
            y=correlations,
            name='Correlación',
            marker_color=[self.colors['success'] if r > 0.7 else self.colors['warning'] if r > 0.5 else self.colors['error'] for r in correlations],
            text=[f'{r:.3f}' for r in correlations],
            textposition='auto',
            showlegend=False
        ), row=1, col=1)
        
        # Gráfico de RMSE
        fig.add_trace(go.Bar(
            x=categories,
            y=rmse_values,
            name='RMSE',
            marker_color=[self.colors['primary'], self.colors['secondary']],
            text=[f'{r:.3f}' for r in rmse_values],
            textposition='auto',
            showlegend=False
        ), row=1, col=2)
        
        # Configurar layout
        fig.update_layout(
            **self.base_layout,
            title=dict(
                text='Métricas de Rendimiento',
                x=0.5,
                font=dict(size=16, color=self.colors['text'])
            ),
            height=400
        )
        
        # Configurar ejes
        fig.update_yaxes(title_text='Correlación', range=[0, 1], row=1, col=1)
        fig.update_yaxes(title_text='RMSE', row=1, col=2)
        
        return fig
    
    def create_parameter_summary_plot(self, results):
        """Crea visualización de parámetros utilizados"""
        params = results['parameters']
        
        # Crear tabla de parámetros
        param_data = []
        
        # Parámetros DFA
        for key, value in params['dfa'].items():
            param_data.append(['DFA', key, str(value)])
        
        # Parámetros Respiración
        for key, value in params['respiration'].items():
            param_data.append(['Respiración', key, str(value)])
        
        # Parámetros Preprocesado
        for key, value in params['preprocessing'].items():
            param_data.append(['Preprocesado', key, str(value)])
        
        df_params = pd.DataFrame(param_data, columns=['Módulo', 'Parámetro', 'Valor'])
        
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=['<b>Módulo</b>', '<b>Parámetro</b>', '<b>Valor</b>'],
                fill_color=self.colors['primary'],
                font=dict(color='white', size=12),
                align='left'
            ),
            cells=dict(
                values=[df_params['Módulo'], df_params['Parámetro'], df_params['Valor']],
                fill_color=[['white', '#f0f0f0'] * len(df_params)],
                font=dict(color=self.colors['text'], size=11),
                align='left'
            )
        )])
        
        fig.update_layout(
            title=dict(
                text='Parámetros de Configuración',
                x=0.5,
                font=dict(size=16, color=self.colors['text'])
            ),
            height=400,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig
    
    def create_rr_intervals_plot(self, rr_data, time_data):
        """Crea gráfico de intervalos RR originales"""
        # Calcular tiempo acumulativo para intervalos RR
        rr_time = np.cumsum(rr_data / 1000.0)  # Convertir a segundos
        rr_time = np.insert(rr_time, 0, 0.0)[:-1]  # Insertar 0 al inicio
        
        fig = go.Figure()
        
        # Gráfico de intervalos RR
        fig.add_trace(go.Scatter(
            x=rr_time / 60.0,  # Convertir a minutos
            y=rr_data,
            mode='lines+markers',
            name='Intervalos RR',
            line=dict(color=self.colors['primary'], width=1),
            marker=dict(size=3, color=self.colors['primary']),
            hovertemplate='<b>Tiempo:</b> %{x:.1f} min<br><b>RR:</b> %{y:.0f} ms<extra></extra>'
        ))
        
        # Configurar layout
        fig.update_layout(
            **self.base_layout,
            title=dict(
                text='Intervalos RR Procesados',
                x=0.5,
                font=dict(size=16, color=self.colors['text'])
            ),
            xaxis=dict(
                title='Tiempo (minutos)',
                gridcolor=self.colors['grid'],
                showgrid=True,
                zeroline=False
            ),
            yaxis=dict(
                title='Intervalo RR (ms)',
                gridcolor=self.colors['grid'],
                showgrid=True,
                zeroline=False
            ),
            height=400
        )
        
        return fig
    
    def create_statistics_summary(self, results):
        """Crea resumen estadístico de los resultados"""
        time_series = results['time_series']
        metadata = results['metadata']
        
        # Calcular estadísticas básicas
        stats_data = [
            ['Duración Total', f"{metadata['total_duration_min']:.1f} min"],
            ['Intervalos RR', f"{metadata['rr_intervals_count']:,}"],
            ['FC Promedio', f"{np.nanmean(time_series['hr_bpm']):.1f} bpm"],
            ['FC Desv. Std', f"{np.nanstd(time_series['hr_bpm']):.1f} bpm"],
            ['DFA α1 Promedio', f"{np.nanmean(time_series['dfa_alpha1']):.3f}"],
            ['DFA α1 Desv. Std', f"{np.nanstd(time_series['dfa_alpha1']):.3f}"],
            ['Resp Promedio', f"{np.nanmean(time_series['respiration_rpm']):.1f} rpm"],
            ['Resp Desv. Std', f"{np.nanstd(time_series['respiration_rpm']):.1f} rpm"]
        ]
        
        # Agregar estadísticas de comparación si existen
        if 'comparison' in results:
            metrics = results['comparison']['metrics']
            stats_data.extend([
                ['', ''],  # Separador
                ['DFA Correlación', f"{metrics['dfa_correlation']:.3f}"],
                ['DFA RMSE', f"{metrics['dfa_rmse']:.3f}"],
                ['Resp Correlación', f"{metrics['resp_correlation']:.3f}"],
                ['Resp RMSE', f"{metrics['resp_rmse']:.3f}"]
            ])
        
        df_stats = pd.DataFrame(stats_data, columns=['Métrica', 'Valor'])
        
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=['<b>Métrica</b>', '<b>Valor</b>'],
                fill_color=self.colors['primary'],
                font=dict(color='white', size=12),
                align='left'
            ),
            cells=dict(
                values=[df_stats['Métrica'], df_stats['Valor']],
                fill_color=[['white', '#f0f0f0'] * len(df_stats)],
                font=dict(color=self.colors['text'], size=11),
                align='left'
            )
        )])
        
        fig.update_layout(
            title=dict(
                text='Resumen Estadístico',
                x=0.5,
                font=dict(size=16, color=self.colors['text'])
            ),
            height=400,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig