"""
DiagData - Aplicación Streamlit (Interfaz)

Esta es SOLO la capa de presentación.
Toda la lógica de análisis vive en src/diagdata/core/

Filosofía:
- Transparencia total
- Advertencias visibles y repetidas
- Ningún resultado se presenta como "verdad absoluta"
- Modo demo seguro por defecto
"""

import sys
from pathlib import Path
from io import BytesIO
import uuid
import streamlit as st

# =============================================================================
# Path setup robusto para ejecución con: streamlit run app/main.py
# =============================================================================
ROOT = Path(__file__).parent.parent.resolve()
SRC_DIR = ROOT / "src"
APP_DIR = Path(__file__).parent.resolve()

# Orden recomendado (más específico primero):
# 1. app/ → para import local de visual_components
# 2. src/ → para poder hacer "from diagdata import ..."
# 3. root del proyecto → fallback general
for path in [str(APP_DIR), str(SRC_DIR), str(ROOT)]:
    if path not in sys.path:
        sys.path.insert(0, path)

from diagdata import __version__
from diagdata.core.analyze import analyze_csv
from diagdata.core.report import generate_html_report
from diagdata.core.models import DEMO_MAX_SIZE_MB
from diagdata.core import visual_data

# Import de visual_components (ahora debería funcionar de forma confiable
# gracias al ajuste de sys.path al inicio del archivo)
import visual_components

# =============================================================================
# Manejo de estado persistente del análisis (para que el reporte funcione
# de forma confiable tanto con archivos subidos como con demo generado en memoria)
# =============================================================================

def _store_analysis(result, filename: str):
    """Guarda una versión segura del análisis + un nuevo analysis_id en session_state."""
    analysis_id = str(uuid.uuid4())
    st.session_state["current_analysis_id"] = analysis_id
    st.session_state["current_analysis"] = {
        "result": result,
        "filename": filename,
        "rows": getattr(result, "rows", 0),
        "columns": getattr(result, "columns", 0),
        "encoding": getattr(result, "encoding", "unknown"),
        "separator": getattr(result, "separator", ","),
        "version": __version__,
    }
    # Al iniciar un nuevo análisis, limpiamos cualquier reporte anterior
    # para evitar que botones de descarga de análisis viejo queden visibles.
    for key in ["report_html", "report_filename", "report_analysis_id"]:
        st.session_state.pop(key, None)


def _get_current_analysis():
    """Recupera el análisis persistido si existe."""
    return st.session_state.get("current_analysis")


def _get_current_analysis_id():
    """Devuelve el ID del análisis actual."""
    return st.session_state.get("current_analysis_id")


def _clear_analysis():
    """Limpia el análisis persistido y cualquier reporte asociado."""
    for key in [
        "current_analysis", "current_analysis_id",
        "report_html", "report_filename", "report_analysis_id",
        "demo_loaded"
    ]:
        st.session_state.pop(key, None)


# Inicializamos la key del file_uploader de forma dinámica.
# Esto permite resetear completamente el uploader al limpiar sesión.
if "file_uploader_key" not in st.session_state:
    st.session_state["file_uploader_key"] = str(uuid.uuid4())


st.set_page_config(
    page_title="DiagData • Diagnóstico Responsable de Datos",
    page_icon="🔍",
    layout="wide",
)

# =============================================================================
# ESTILOS Y MENSAJES CONSTANTES
# =============================================================================

DEMO_NOTICE = """
**MODO DEMO CORPORATIVO**  
Esta herramienta está diseñada para demostraciones controladas.  

- Los datasets de demostración se generan 100% en memoria (sintéticos).
- No guarda archivos cargados del usuario.
- No se conecta a internet ni a sistemas del cliente.
- Todo el procesamiento ocurre en memoria.
- Los resultados son **exploratorios** y deben interpretarse con cautela.
"""

WARNING_BANNER = """
⚠️ **ADVERTENCIA IMPORTANTE**  
Este es un análisis diagnóstico exploratorio.  
**No constituye una auditoría, ni debe usarse como única fuente de decisión.**  
Los modelos y recomendaciones que se deriven de este análisis requieren validación humana y conocimiento del contexto de negocio.
"""


def show_header():
    st.title("DiagData")
    st.markdown("### Diagnóstico Responsable de Archivos CSV")
    st.caption(f"Herramienta para evaluación inicial de calidad, riesgos y viabilidad analítica — Fase 1 Demo Ready  |  v{__version__}")


def show_demo_notice():
    with st.expander("ℹ️ Modo Demo Corporativo — Leer antes de usar", expanded=True):
        st.markdown(DEMO_NOTICE)
        st.info("Tamaño máximo recomendado en demo: 80 MB / 150.000 filas")


def show_general_warnings(result):
    if result.general_warnings or result.load_warnings:
        st.warning("**Problemas detectados durante la carga y el análisis:**")
        for w in result.general_warnings + result.load_warnings:
            st.markdown(f"- {w}")


def show_sensitive_alert(result):
    if result.has_sensitive_risk:
        st.error(
            f"**🚨 RIESGO DE DATOS SENSIBLES DETECTADO**\n\n"
            f"{result.sensitive_risk_message}\n\n"
            f"**Recomendación:** Anonimizar o pseudonimizar los datos antes de cualquier procesamiento adicional.",
            icon="🔴"
        )


def render_quality_section(result):
    q = result.quality
    st.subheader("Puntaje de Calidad de Datos")

    col1, col2 = st.columns([1, 3])
    with col1:
        st.metric("Data Quality Score", f"{q.score} / 100", delta=q.grade)

    with col2:
        st.markdown(f"**{q.summary}**")

    if q.issues:
        st.markdown("#### Deducciones aplicadas")
        for issue in q.issues:
            st.markdown(
                f"- **{issue.code}** (−{issue.points_deducted} pts) — "
                f"{issue.description}  \n"
                f"<span style='color:#64748b; font-size:0.85rem'>{', '.join(issue.affected_columns) if issue.affected_columns else ''}</span>",
                unsafe_allow_html=True
            )


def _mask_sensitive_example(value: str, category: str) -> str:
    """Enmascara valores sensibles para mostrar en UI (seguridad visual en demo)."""
    if not value:
        return value

    val = str(value).strip()

    if category == "rut":
        # 12.345.678-9 → XX.XXX.XXX-X
        if len(val) >= 6:
            return "XX.XXX.XXX-" + val[-1]
        return "XX.XXX.XXX-X"

    if category == "email":
        # juan.perez@mail.cl → j***@m***.cl
        if "@" in val:
            local, domain = val.split("@", 1)
            local_masked = local[0] + "***" if len(local) > 1 else "***"
            dom_parts = domain.split(".")
            dom_masked = dom_parts[0][0] + "***" if dom_parts else "***"
            return f"{local_masked}@{dom_masked}." + ".".join(dom_parts[1:]) if len(dom_parts) > 1 else f"{local_masked}@{dom_masked}"
        return val[0] + "***"

    if category == "phone":
        # +56912345678 → +569****5678
        if len(val) > 6:
            return val[:4] + "****" + val[-4:]
        return val[:3] + "****"

    if category == "name":
        # Juan Pérez → J*** P***
        parts = val.split()
        masked = []
        for p in parts:
            if len(p) > 1:
                masked.append(p[0] + "***")
            else:
                masked.append(p)
        return " ".join(masked)

    # Default: enmascarar genérico
    if len(val) > 4:
        return val[:2] + "****" + val[-2:]
    return "****"


def render_sensitive_section(result):
    if not result.sensitive_findings:
        st.success("No se detectaron patrones claros de datos sensibles de alto riesgo.")
        return

    st.subheader("Detección de Datos Sensibles")
    for f in result.sensitive_findings:
        st.markdown(
            f"**{f.column}** — *{f.category}* (confianza: {f.confidence})  \n"
            f"{f.explanation}"
        )
        if f.example_values:
            masked_examples = [_mask_sensitive_example(v, f.category) for v in f.example_values]
            st.caption("Ejemplos (enmascarados por seguridad):")
            st.code(" | ".join(masked_examples), language=None)


def render_recommendations(result):
    st.subheader("Recomendaciones de Análisis")

    for rec in result.recommendations:
        if rec.feasible:
            st.success(f"**{rec.analysis_type}** — {rec.reason}")
        else:
            st.error(f"**{rec.analysis_type}** — {rec.reason}")

        if rec.caveats:
            with st.expander("Limitaciones y consideraciones", expanded=False):
                for c in rec.caveats:
                    st.markdown(f"- {c}")


def render_limitations(result):
    st.subheader("Limitaciones del Análisis")
    for lim in result.limitations:
        st.markdown(f"- {lim}")


def main():
    show_header()
    show_demo_notice()

    st.divider()

    # -------------------------------------------------------------------------
    # CARGA DE ARCHIVO
    # -------------------------------------------------------------------------
    st.subheader("Cargar archivo CSV")

    col_upload, col_demo = st.columns([2, 1])

    with col_upload:
        uploaded = st.file_uploader(
            "Selecciona un archivo CSV",
            type=["csv"],
            help=f"Máximo recomendado en demo: {DEMO_MAX_SIZE_MB} MB. El dataset de demostración se genera sintéticamente en memoria.",
            key=st.session_state["file_uploader_key"]
        )

    with col_demo:
        st.markdown("**O usa un dataset de demostración sintético**")
        if st.button("Generar y cargar dataset demo Chile (clientes)", use_container_width=True):
            try:
                # Generación 100% en memoria de datos sintéticos.
                # El bootstrap de paths al inicio del archivo ya asegura que demo_data sea importable.
                from demo_data.generate_synthetic import generar_dataset_demo
                from io import BytesIO as _BytesIO

                df_demo = generar_dataset_demo(n_rows=3200, seed=42)
                buffer = _BytesIO()
                df_demo.to_csv(buffer, index=False, encoding="utf-8")
                buffer.seek(0)
                uploaded = buffer
                uploaded.name = "demo_clientes_chile_sintetico.csv"
                st.session_state["demo_loaded"] = True
                st.toast("Dataset sintético generado en memoria (3.200 filas)", icon="✅")
            except Exception as e:
                st.error(f"No se pudo generar el dataset de demostración: {e}")

    analysis = _get_current_analysis()

    # Permitimos continuar si hay un archivo en esta ejecución O si ya tenemos un análisis persistido
    # (necesario para que el botón de reporte funcione después de generar el demo en memoria).
    if not uploaded and not analysis:
        st.info("Sube un CSV o carga el dataset de demostración para comenzar el análisis.")
        st.stop()

    # filename puede venir del upload actual o del análisis persistido
    if uploaded is not None:
        filename = getattr(uploaded, "name", "archivo.csv")
    else:
        persisted = _get_current_analysis()
        filename = persisted.get("filename", "dataset_demo.csv") if persisted else "archivo.csv"

    # -------------------------------------------------------------------------
    # ANÁLISIS (solo se ejecuta si hay un archivo en esta interacción)
    # -------------------------------------------------------------------------
    if uploaded is not None:
        with st.spinner("Analizando archivo... (esto puede tomar unos segundos)"):
            try:
                result = analyze_csv(
                    source=uploaded,
                    filename=filename,
                    demo_mode=True,
                )
            except Exception as e:
                st.error(f"Error al procesar el archivo: {str(e)}")
                st.stop()

        st.success(f"Análisis completado en {result.load_time_seconds}s")

        # Guardamos el resultado del análisis de forma persistente
        _store_analysis(result, filename)

    # Si en este rerun no tenemos 'uploaded' (caso típico después de usar el demo),
    # pero sí tenemos análisis persistido, usamos ese resultado para renderizar.
    if "result" not in locals() or result is None:
        persisted = _get_current_analysis()
        if persisted and "result" in persisted:
            result = persisted["result"]
            filename = persisted.get("filename", "dataset_demo.csv")
            # Aseguramos que el analysis_id también esté disponible para el reporte
            if "current_analysis_id" not in st.session_state:
                # Esto no debería pasar normalmente, pero es defensivo
                st.session_state["current_analysis_id"] = str(uuid.uuid4())

    # -------------------------------------------------------------------------
    # RESULTADOS
    # -------------------------------------------------------------------------
    st.divider()

    # Banner de advertencia general
    st.warning(WARNING_BANNER, icon="⚠️")

    show_general_warnings(result)
    show_sensitive_alert(result)

    # Tabs principales
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Calidad de Datos",
        "Datos Sensibles",
        "Recomendaciones",
        "Perfil de Columnas",
        "Análisis Visual"
    ])

    with tab1:
        render_quality_section(result)

    with tab2:
        render_sensitive_section(result)

    with tab3:
        render_recommendations(result)

    with tab4:
        st.dataframe(
            [
                {
                    "Columna": p.name,
                    "Tipo": p.inferred_type,
                    "Nulos %": p.null_pct,
                    "Únicos %": p.unique_pct,
                    "Notas": " | ".join(filter(None, [
                        "Constante" if p.is_constant else "",
                        "Casi vacía" if p.is_almost_empty else "",
                        "Posible ID" if p.is_likely_id else "",
                        "Alta cardinalidad" if p.is_high_cardinality else "",
                    ]))
                }
                for p in result.column_profiles
            ],
            use_container_width=True,
            hide_index=True
        )

    # ------------------------------------------------------------------
    # TAB 5: ANÁLISIS VISUAL (Fase 2 MVP - solo histogramas + boxplots por ahora)
    # ------------------------------------------------------------------
    with tab5:
        st.markdown("### Análisis Exploratorio Visual (MVP)")

        st.caption(
            "Esta sección está en desarrollo. Actualmente muestra: Histogramas + estadísticas de distribución + Matriz de correlación "
            "(solo columnas numéricas no sensibles, máximo 25). Todo construido desde agregados seguros."
        )

        current_id = _get_current_analysis_id()
        if not current_id:
            st.info("Carga o genera un dataset para ver visualizaciones.")
        else:
            st.caption("Visualizaciones construidas exclusivamente desde agregados seguros. No se exponen valores sensibles reales.")

            # --- Manejo efímero del DataFrame solo para esta pestaña ---
            df_for_visuals = None

            if st.session_state.get("demo_loaded"):
                # Para el demo: regeneramos el DataFrame de forma efímera solo aquí
                try:
                    from demo_data.generate_synthetic import generar_dataset_demo
                    df_for_visuals = generar_dataset_demo(n_rows=3200, seed=42)
                except Exception as e:
                    st.error(f"No se pudo regenerar el dataset demo para visualizaciones: {e}")

            if df_for_visuals is not None:
                # Generamos agregados de forma segura (solo en esta ejecución)
                numeric_dist = visual_data.compute_numeric_distributions(df_for_visuals, result)
                visual_components.render_numeric_distributions(numeric_dist)

                # Correlación (nuevo bloque autorizado)
                corr_data = visual_data.compute_correlation_matrix(df_for_visuals, result, max_cols=25)
                visual_components.render_correlation_matrix(corr_data)

                # Limpiamos explícitamente la referencia al DataFrame (nunca se persiste)
                del df_for_visuals
            else:
                # Para archivos subidos manualmente en esta etapa del MVP
                st.info(
                    "Para visualizaciones numéricas detalladas (histogramas y boxplots) con archivos subidos, "
                    "por favor genera el dataset demo o recarga el archivo mientras se completa esta sección del MVP."
                )

                # Mostramos al menos un resumen básico de nulos desde los perfiles (ya seguro)
                null_summary = {
                    "columns": [p.name for p in result.column_profiles],
                    "null_pct": [p.null_pct for p in result.column_profiles],
                }
                visual_components.render_null_summary(null_summary)

    # Limitaciones (siempre visibles)
    st.divider()
    render_limitations(result)

    # -------------------------------------------------------------------------
    # REPORTE EXPORTABLE
    # -------------------------------------------------------------------------
    st.divider()
    st.subheader("Reporte Exportable")

    analysis = _get_current_analysis()
    current_id = _get_current_analysis_id()

    # Usamos siempre el análisis persistido (funciona tanto para upload como para demo en memoria)
    if analysis and "result" in analysis and current_id:
        # Botón de generación
        if st.button("Generar Reporte HTML descargable", use_container_width=True, key="btn_generate_report"):
            with st.spinner("Generando reporte..."):
                html = generate_html_report(analysis["result"])
                st.session_state["report_html"] = html
                st.session_state["report_filename"] = (
                    f"diagdata_{analysis['filename'].replace('.csv','')}_{analysis['result'].analyzed_at.strftime('%Y%m%d_%H%M')}.html"
                )
                st.session_state["report_analysis_id"] = current_id
                st.toast("Reporte listo para descargar.", icon="✅")

        # Download button solo se muestra si el reporte fue generado para el análisis actual
        report_id = st.session_state.get("report_analysis_id")
        if (
            "report_html" in st.session_state
            and st.session_state.get("report_html")
            and report_id is not None
            and report_id == current_id
        ):
            st.download_button(
                label="⬇️ Descargar Reporte HTML",
                data=st.session_state["report_html"],
                file_name=st.session_state.get("report_filename", "diagdata_reporte.html"),
                mime="text/html",
                use_container_width=True,
                key="download_report_stable"
            )
            st.caption("El reporte es autocontenido. Puedes abrirlo sin conexión.")
    else:
        st.info("Genera o carga un dataset para habilitar la exportación del reporte.")

    # Limpiar sesión (importante para demo corporativa)
    if st.button("Limpiar sesión y reiniciar", type="secondary", key="btn_clear_session"):
        # Forzamos un nuevo key para el file_uploader
        st.session_state["file_uploader_key"] = str(uuid.uuid4())

        # Limpiamos todo el estado de análisis, reportes y visualizaciones
        _clear_analysis()

        for key in ["demo_loaded", "current_analysis", "current_analysis_id",
                    "report_html", "report_filename", "report_analysis_id"]:
            st.session_state.pop(key, None)

        st.rerun()


if __name__ == "__main__":
    main()
