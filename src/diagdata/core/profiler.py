"""
Perfilamiento automático de columnas.

Genera estadísticas descriptivas, infiere tipos y detecta problemas comunes.
Diseñado para ser útil pero no pretencioso.
"""

from __future__ import annotations
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from .models import ColumnProfile, DataType


def _infer_type(series: pd.Series, col_name: str) -> DataType:
    """Inferencia de tipo de dato (conservadora y pragmática)."""
    s = series.dropna()

    if len(s) == 0:
        return "unknown"

    # Boolean
    if s.dtype == bool:
        return "boolean"
    unique_vals = set(s.astype(str).str.lower().unique())
    if unique_vals.issubset({"true", "false", "0", "1", "si", "no", "yes", "s", "n", "y"}):
        return "boolean"

    # Datetime
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    # Intentar parsear fechas
    if s.dtype == object:
        try:
            parsed = pd.to_datetime(s.head(100), errors="coerce")
            if parsed.notna().mean() > 0.7:
                return "datetime"
        except Exception:
            pass

    # Numeric
    if pd.api.types.is_numeric_dtype(s):
        # Si tiene muy pocos valores únicos → probablemente categórica codificada
        if s.nunique() <= 5 and len(s) > 50:
            return "categorical"
        return "numeric"

    # Texto / categórica
    nunique = s.nunique()
    n = len(s)

    # IDs típicos (alta cardinalidad + nombre sospechoso)
    col_lower = col_name.lower()
    if nunique > (n * 0.95) and any(k in col_lower for k in ["id", "codigo", "key", "uuid", "rut"]):
        return "id"

    # Cardinalidad
    if nunique <= 20 or (nunique / n) < 0.05:
        return "categorical"

    if nunique > (n * 0.6):
        return "text"  # texto libre o identificadores

    return "categorical"


def _compute_numeric_stats(s: pd.Series) -> dict[str, Any]:
    """Estadísticas para variables numéricas."""
    s = pd.to_numeric(s, errors="coerce").dropna()
    if len(s) < 3:
        return {}

    q1 = s.quantile(0.25)
    q3 = s.quantile(0.75)
    iqr = q3 - q1
    outliers = ((s < (q1 - 1.5 * iqr)) | (s > (q3 + 1.5 * iqr))).sum()

    return {
        "min_value": float(s.min()),
        "max_value": float(s.max()),
        "mean": float(s.mean()),
        "median": float(s.median()),
        "std": float(s.std(ddof=0)) if len(s) > 1 else None,
        "q1": float(q1),
        "q3": float(q3),
        "has_outliers": bool(outliers > 0 and outliers / len(s) < 0.15),
    }


def _compute_categorical_stats(s: pd.Series) -> dict[str, Any]:
    """Top valores y cardinalidad."""
    s = s.dropna().astype(str)
    nunique = s.nunique()
    counts = s.value_counts().head(8)
    top_values = [(str(k), int(v)) for k, v in counts.items()]

    return {
        "top_values": top_values,
        "cardinality": nunique,
    }


def profile_column(series: pd.Series, col_name: str) -> ColumnProfile:
    """Genera el perfil completo de una columna."""
    total = len(series)
    null_count = int(series.isna().sum())
    null_pct = null_count / total if total > 0 else 0.0

    unique_count = int(series.nunique(dropna=True))
    unique_pct = unique_count / total if total > 0 else 0.0

    inferred = _infer_type(series, col_name)

    profile = ColumnProfile(
        name=col_name,
        inferred_type=inferred,
        dtype_original=str(series.dtype),
        row_count=total,
        null_count=null_count,
        null_pct=round(null_pct * 100, 2),
        unique_count=unique_count,
        unique_pct=round(unique_pct * 100, 2),
    )

    # Flags comunes
    if unique_count <= 1:
        profile.is_constant = True

    if null_pct > 0.95:
        profile.is_almost_empty = True

    # Alta cardinalidad (más de 50% únicos y > 30 categorías)
    if unique_pct > 0.5 and unique_count > 30:
        profile.is_high_cardinality = True

    if inferred == "id":
        profile.is_likely_id = True

    # Estadísticas según tipo
    if inferred == "numeric":
        stats = _compute_numeric_stats(series)
        for k, v in stats.items():
            setattr(profile, k, v)

        # Outliers ya viene en stats
        if profile.has_outliers is None:
            profile.has_outliers = False

    elif inferred in ("categorical", "text", "boolean"):
        cat_stats = _compute_categorical_stats(series)
        profile.top_values = cat_stats.get("top_values", [])
        profile.cardinality = cat_stats.get("cardinality")

    # Resumen de distribución (texto simple)
    if inferred == "numeric" and profile.mean is not None:
        profile.distribution_summary = (
            f"Media={profile.mean:.2f}, Mediana={profile.median:.2f}, "
            f"Rango=[{profile.min_value:.2f}, {profile.max_value:.2f}]"
        )
    elif inferred in ("categorical", "boolean") and profile.top_values:
        top3 = ", ".join([f"{v} ({c})" for v, c in profile.top_values[:3]])
        profile.distribution_summary = f"Top: {top3}"

    return profile


def profile_dataframe(df: pd.DataFrame) -> list[ColumnProfile]:
    """Perfil completo de todas las columnas de un DataFrame."""
    profiles = []
    for col in df.columns:
        try:
            p = profile_column(df[col], str(col))
            profiles.append(p)
        except Exception as e:
            # Nunca romper el análisis por una columna rara
            profiles.append(
                ColumnProfile(
                    name=str(col),
                    inferred_type="unknown",
                    dtype_original=str(df[col].dtype),
                    row_count=len(df),
                    null_count=df[col].isna().sum(),
                    null_pct=round(df[col].isna().mean() * 100, 1),
                    unique_count=df[col].nunique(dropna=True),
                    unique_pct=0.0,
                )
            )
    return profiles
