# === Aplicación Principal Streamlit - Análisis HRV ===
# Análisis de Variabilidad de Frecuencia Cardíaca con DFA α1

import streamlit as st
import sys
from pathlib import Path

# Configuración de la página
st.set_page_config(
    page_title="Análisis HRV - DFA α1",
    page_icon="💓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Agregar directorios al path
app_dir = Path(__file__).parent
sys.path.append(str(app_dir / 'pages'))
sys.path.append(str(app_dir / 'utils'))

# Importar páginas
from main_page import show_main_page
from results_page import show_results_page
from export_page import show_export_page

def main():
    """Función principal de la aplicación Streamlit"""
    
    # CSS personalizado para mejorar la apariencia
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        padding: 1rem;
        background: linear-gradient(90deg, #f0f8ff, #e6f3ff);
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    
    .sidebar-info {
        background-color: #f0f8ff;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    
    .metric-container {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
    
    .status-success {
        background-color: #d4edda;
        color: #155724;
        padding: 0.75rem;
        border-radius: 5px;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    
    .status-warning {
        background-color: #fff3cd;
        color: #856404;
        padding: 0.75rem;
        border-radius: 5px;
        border-left: 4px solid #ffc107;
        margin: 1rem 0;
    }
    
    .status-error {
        background-color: #f8d7da;
        color: #721c24;
        padding: 0.75rem;
        border-radius: 5px;
        border-left: 4px solid #dc3545;
        margin: 1rem 0;
    }
    
    /* Mejorar apariencia de botones */
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        border: none;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Mejorar sidebar */
    .css-1d391kg {
        background-color: #f8f9fa;
    }
    
    /* Ocultar elementos innecesarios */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)
    
    # Header principal
    st.markdown("""
    <div class="main-header">
        💓 Análisis de Variabilidad de Frecuencia Cardíaca
        <br><small>Detrended Fluctuation Analysis (DFA α1)</small>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar para navegación
    with st.sidebar:
        st.markdown("""
        <div class="sidebar-info">
            <h3>🧭 Navegación</h3>
            <p>Selecciona una página para comenzar el análisis</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Selector de página
        page = st.selectbox(
            "Seleccionar página:",
            ["Principal", "Resultados", "Exportar"],
            index=0,
            help="Navega entre las diferentes secciones de la aplicación"
        )
        
        st.markdown("---")
        
        # Estado del análisis
        st.markdown("### 📊 Estado del Análisis")
        
        # Verificar estado de los datos
        rr_loaded = st.session_state.get('rr_data') is not None
        alpha_loaded = st.session_state.get('alpha_data') is not None
        processing_completed = st.session_state.get('processing_completed', False)
        
        # Indicadores de estado
        if rr_loaded:
            st.markdown('<div class="status-success">✅ Datos RR cargados</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-warning">⏳ Datos RR pendientes</div>', unsafe_allow_html=True)
        
        if alpha_loaded:
            st.markdown('<div class="status-success">✅ Datos AlphaHRV cargados</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-warning">⏳ Datos AlphaHRV opcionales</div>', unsafe_allow_html=True)
        
        if processing_completed:
            st.markdown('<div class="status-success">✅ Análisis completado</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-warning">⏳ Análisis pendiente</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Información de la aplicación
        st.markdown("### ℹ️ Información")
        
        with st.expander("📖 Acerca de esta aplicación"):
            st.markdown("""
            **Análisis HRV con DFA α1**
            
            Esta aplicación implementa el análisis de 
            Detrended Fluctuation Analysis (DFA) para 
            evaluar la variabilidad de la frecuencia 
            cardíaca a partir de intervalos RR.
            
            **Características principales:**
            - Cálculo de DFA α1
            - Análisis de frecuencia respiratoria
            - Comparación con AlphaHRV
            - Visualizaciones interactivas
            - Exportación de resultados
            
            **Versión:** 1.0.0
            **Basado en:** Script dfa.py original
            """)
        
        with st.expander("🔧 Guía de uso"):
            st.markdown("""
            **Pasos para el análisis:**
            
            1. **Principal**: Carga archivos RR (.txt) 
               y opcionalmente AlphaHRV (.csv)
            
            2. **Configurar**: Ajusta parámetros de 
               análisis según tus necesidades
            
            3. **Procesar**: Ejecuta el análisis DFA
            
            4. **Resultados**: Visualiza gráficos 
               y métricas calculadas
            
            5. **Exportar**: Descarga resultados en 
               múltiples formatos
            """)
        
        with st.expander("📊 Formatos soportados"):
            st.markdown("""
            **Archivos de entrada:**
            - **RR intervals**: .txt (un valor por línea)
            - **AlphaHRV**: .csv (formato AlphaHRV)
            
            **Archivos de salida:**
            - CSV (datos tabulares)
            - JSON (datos estructurados)
            - Excel (reportes profesionales)
            - HTML (reportes visuales)
            """)
        
        st.markdown("---")
        
        # Botones de acción rápida
        st.markdown("### ⚡ Acciones Rápidas")
        
        if st.button("🔄 Reiniciar Sesión", use_container_width=True):
            # Limpiar todos los datos de la sesión
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        
        if processing_completed:
            if st.button("📥 Ir a Exportar", use_container_width=True):
                st.session_state['page_selection'] = "Exportar"
                st.rerun()
        
        # Información del sistema
        st.markdown("---")
        st.markdown("### 🖥️ Sistema")
        st.caption(f"Streamlit v{st.__version__}")
        st.caption("Desarrollado con Python")
    
    # Contenido principal basado en la página seleccionada
    if page == "Principal":
        show_main_page()
    
    elif page == "Resultados":
        show_results_page()
    
    elif page == "Exportar":
        show_export_page()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        <small>
        💓 Análisis HRV - DFA α1 | 
        Desarrollado para investigación en variabilidad de frecuencia cardíaca |
        <strong>Versión 1.0.0</strong>
        </small>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()