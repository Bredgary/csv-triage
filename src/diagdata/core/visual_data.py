"""
Módulo de generación de agregados visuales seguros (Fase 2 MVP).

Este módulo es el único lugar donde se realiza procesamiento sobre datos fila a fila
para visualizaciones. Todo se convierte inmediatamente en agregados.

Reglas estrictas:
- Nunca retorna DataFrames ni Series.
- Nunca persiste datos.
- Respeta columnas sensibles (solo agregados o enmascarado).
- Funciones puras y testeables.
"""

from __future__ import annotations
from typing import Any

import pandas as pd
import numpy as np


def _get_sensitive_columns(result: Any) -> set[str]:
    """Extrae nombres de columnas marcadas como sensibles."""
    if not hasattr(result, "sensitive_findings"):
        return set()
    return {f.column for f in getattr(result, "sensitive_findings", [])}


def _get_risky_columns_for_correlation(result: Any) -> set[str]:
    """
    Devuelve columnas que deben excluirse de la correlación por ser sensibles
    o pertenecer a categorías de riesgo (income, riesgo, cuentas, clientes, etc.).
    """
    if not hasattr(result, "sensitive_findings"):
        return set()

    risky_categories = {
        "income_salary", "risk_score", "financial_account",
        "customer_id", "other"
    }

    risky_cols = set()
    for f in getattr(result, "sensitive_findings", []):
        if f.category in risky_categories:
            risky_cols.add(f.column)
        # Siempre excluimos cualquier cosa que ya esté marcada como sensible
        risky_cols.add(f.column)

    return risky_cols


def compute_null_summary(df: pd.DataFrame, result: Any) -> dict[str, Any]:
    """Genera un resumen de valores nulos por columna."""
    if df is None or df.empty:
        return {"columns": [], "null_counts": [], "null_pct": []}

    sensitive_cols = _get_sensitive_columns(result)
    columns = []
    null_counts = []
    null_pcts = []

    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / len(df)) * 100, 2) if len(df) > 0 else 0

        columns.append(col)
        null_counts.append(null_count)
        null_pcts.append(null_pct)

    return {
        "columns": columns,
        "null_counts": null_counts,
        "null_pct": null_pcts,
        "total_rows": len(df),
    }


def compute_numeric_distributions(df: pd.DataFrame, result: Any, max_cols: int = 12) -> dict[str, Any]:
    """
    Genera bins de histograma y estadísticas de boxplot para variables numéricas.
    Retorna solo agregados, nunca datos crudos.
    """
    sensitive_cols = _get_sensitive_columns(result)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_cols = [c for c in numeric_cols if c not in sensitive_cols][:max_cols]

    distributions = {}

    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 5:
            continue

        # Histograma (bins)
        try:
            hist, bin_edges = np.histogram(series, bins=30)
            histogram = {
                "bin_edges": bin_edges.tolist(),
                "counts": hist.tolist(),
            }
        except Exception:
            histogram = None

        # Boxplot stats
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        boxplot = {
            "min": float(series.min()),
            "q1": q1,
            "median": float(series.median()),
            "q3": q3,
            "max": float(series.max()),
            "lower_whisker": float(max(series.min(), lower)),
            "upper_whisker": float(min(series.max(), upper)),
            "outlier_count": int(((series < lower) | (series > upper)).sum()),
        }

        distributions[col] = {
            "histogram": histogram,
            "boxplot": boxplot,
            "count": int(len(series)),
        }

    return {"distributions": distributions}


def compute_correlation_matrix(df: pd.DataFrame, result: Any, max_cols: int = 25) -> dict[str, Any]:
    """
    Calcula matriz de correlación solo sobre variables numéricas seguras.
    Excluye columnas sensibles y de categorías de riesgo (income, riesgo, cuentas, clientes, etc.).
    Retorna también la lista de columnas excluidas por riesgo para mostrar en UI.
    """
    risky_cols = _get_risky_columns_for_correlation(result)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    safe_numeric_cols = [c for c in numeric_cols if c not in risky_cols]

    # Limitar a máximo 25 columnas
    if len(safe_numeric_cols) > max_cols:
        safe_numeric_cols = safe_numeric_cols[:max_cols]

    if len(safe_numeric_cols) < 2:
        return {
            "columns": [],
            "matrix": [],
            "excluded_risky_columns": sorted(risky_cols),
        }

    try:
        numeric_df = df[safe_numeric_cols]
        corr = numeric_df.corr(numeric_only=True).round(3)
        return {
            "columns": corr.columns.tolist(),
            "matrix": corr.values.tolist(),
            "excluded_risky_columns": sorted(risky_cols),
        }
    except Exception:
        return {
            "columns": [],
            "matrix": [],
            "excluded_risky_columns": sorted(risky_cols),
        }


def compute_top_category_counts(df: pd.DataFrame, result: Any, max_categories: int = 15) -> dict[str, Any]:
    """Genera conteos de las categorías más frecuentes por columna categórica."""
    sensitive_cols = _get_sensitive_columns(result)
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    cat_cols = [c for c in cat_cols if c not in sensitive_cols]

    counts: dict[str, list[tuple[str, int]]] = {}

    for col in cat_cols[:12]:  # límite razonable
        vc = df[col].dropna().value_counts().head(max_categories)
        counts[col] = [(str(k), int(v)) for k, v in vc.items()]

    return {"category_counts": counts}


def compute_temporal_aggregates(df: pd.DataFrame, result: Any) -> dict[str, Any]:
    """
    Genera agregados temporales simples si existen columnas de fecha.
    Retorna solo series agregadas.
    """
    date_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()
    if not date_cols:
        return {"temporal_series": {}}

    # Por ahora tomamos la primera columna de fecha detectada
    date_col = date_cols[0]
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_cols = [c for c in numeric_cols if c not in _get_sensitive_columns(result)][:3]

    series_data = {}
    try:
        temp_df = df[[date_col] + numeric_cols].dropna(subset=[date_col])
        temp_df = temp_df.set_index(date_col).sort_index()

        for col in numeric_cols:
            # Agregación mensual simple
            monthly = temp_df[col].resample("M").mean().dropna()
            series_data[col] = {
                "dates": [d.strftime("%Y-%m") for d in monthly.index],
                "values": [round(float(v), 2) for v in monthly.values],
            }
    except Exception:
        pass

    return {"temporal_series": series_data}