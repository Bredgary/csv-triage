"""
Componentes de visualización para Fase 2 MVP.

Este módulo es responsable únicamente de renderizar agregados seguros
usando Plotly + Streamlit. No contiene lógica de cálculo sobre datos crudos.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from typing import Any


def render_null_summary(null_data: dict[str, Any]):
    """Renderiza un resumen simple de valores nulos."""
    if not null_data or not null_data.get("columns"):
        st.info("No hay información de valores nulos disponible.")
        return

    st.markdown("#### Resumen de Valores Nulos")

    cols = null_data["columns"]
    pcts = null_data["null_pct"]

    # Mostrar tabla simple
    data = [{"Columna": c, "Nulos %": p} for c, p in zip(cols, pcts)]
    st.dataframe(data, use_container_width=True, hide_index=True)

    # Gráfico de barras simple
    if len(cols) > 0:
        fig = px.bar(
            x=cols,
            y=pcts,
            labels={"x": "Columna", "y": "Porcentaje de nulos"},
            title="Porcentaje de valores nulos por columna"
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True, key="null_chart")


def render_numeric_distributions(dist_data: dict[str, Any]):
    """Renderiza histogramas y boxplots a partir de agregados."""
    distributions = dist_data.get("distributions", {})
    if not distributions:
        st.info("No hay distribuciones numéricas para mostrar.")
        return

    st.markdown("#### Distribuciones de Variables Numéricas")

    for col, stats in distributions.items():
        with st.expander(f"📊 {col}", expanded=False):
            hist = stats.get("histogram")
            box = stats.get("boxplot")

            if hist and hist.get("counts"):
                fig_hist = px.bar(
                    x=hist["bin_edges"][:-1],
                    y=hist["counts"],
                    labels={"x": col, "y": "Frecuencia"},
                    title=f"Histograma - {col}"
                )
                st.plotly_chart(fig_hist, use_container_width=True, key=f"hist_{col}")

            if box:
                st.markdown(
                    f"**Estadísticas:** "
                    f"Mediana = {box['median']:.2f} | "
                    f"Q1 = {box['q1']:.2f} | Q3 = {box['q3']:.2f} | "
                    f"Outliers ≈ {box['outlier_count']}"
                )


def render_correlation_matrix(corr_data: dict[str, Any]):
    """Renderiza la matriz de correlación a partir de un agregado seguro."""
    excluded = corr_data.get("excluded_risky_columns", []) if corr_data else []

    if excluded:
        excluded_str = ", ".join(excluded)
        st.info(f"Se excluyeron columnas sensibles o de riesgo de la matriz de correlación: {excluded_str}.")

    if not corr_data or not corr_data.get("columns"):
        st.info("No hay suficientes variables numéricas seguras para calcular correlación.")
        return

    st.markdown("#### Matriz de Correlación (solo variables numéricas seguras)")

    columns = corr_data["columns"]
    matrix = corr_data["matrix"]

    fig = go.Figure(data=go.Heatmap(
        z=matrix,
        x=columns,
        y=columns,
        colorscale="RdBu",
        zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in row] for row in matrix],
        texttemplate="%{text}",
    ))
    fig.update_layout(height=600, title="Correlación entre variables numéricas seguras")
    st.plotly_chart(fig, use_container_width=True, key="corr_heatmap")


def render_category_counts(cat_data: dict[str, Any]):
    """Renderiza conteos de las categorías más frecuentes."""
    counts = cat_data.get("category_counts", {})
    if not counts:
        st.info("No hay variables categóricas relevantes para mostrar.")
        return

    st.markdown("#### Conteo de Categorías (Top N)")

    for col, values in counts.items():
        with st.expander(f"🏷️ {col} (Top {len(values)})", expanded=False):
            labels = [v[0] for v in values]
            vals = [v[1] for v in values]

            fig = px.bar(
                x=vals,
                y=labels,
                orientation="h",
                title=f"Top categorías - {col}",
                labels={"x": "Conteo", "y": "Categoría"}
            )
            st.plotly_chart(fig, use_container_width=True, key=f"cat_{col}")


def render_temporal_aggregates(temp_data: dict[str, Any]):
    """Renderiza series temporales agregadas."""
    series = temp_data.get("temporal_series", {})
    if not series:
        return

    st.markdown("#### Evolución Temporal (Agregada)")

    for col, data in series.items():
        with st.expander(f"📈 {col} (mensual)", expanded=False):
            fig = px.line(
                x=data["dates"],
                y=data["values"],
                markers=True,
                title=f"Evolución mensual de {col}",
                labels={"x": "Mes", "y": "Valor promedio"}
            )
            st.plotly_chart(fig, use_container_width=True, key=f"time_{col}")