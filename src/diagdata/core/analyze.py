"""
Punto de entrada principal del motor de diagnóstico.

Uso recomendado:
    from diagdata.core.analyze import analyze_csv

    result = analyze_csv(
        file_path="datos.csv",
        sample_rows=100_000,
        demo_mode=True
    )
"""

from __future__ import annotations
import time
from pathlib import Path
from typing import BinaryIO

import pandas as pd
import polars as pl

from .models import CSVAnalysisResult, DEMO_MAX_ROWS, DEMO_MAX_COLUMNS, DEMO_MAX_SIZE_MB
from . import loader, profiler, sensitive, quality, recommender


def analyze_csv(
    source: str | Path | BinaryIO,
    filename: str | None = None,
    sample_rows: int | None = None,
    demo_mode: bool = True,
    max_size_mb: int | None = None,
) -> CSVAnalysisResult:
    """
    Analiza un archivo CSV y devuelve un diagnóstico completo y responsable.

    Args:
        source: Ruta al archivo, Path, o archivo-like (BytesIO, etc.)
        filename: Nombre del archivo (requerido si source es file-like)
        sample_rows: Límite de filas a cargar para análisis (None = todo)
        demo_mode: Si True, aplica límites conservadores de tamaño
        max_size_mb: Límite máximo de tamaño (sobrescribe el de demo)

    Returns:
        CSVAnalysisResult con todo el diagnóstico + advertencias
    """
    start_time = time.time()

    # ------------------------------------------------------------------
    # 1. CARGA SEGURA
    # ------------------------------------------------------------------
    if demo_mode:
        max_mb = max_size_mb or DEMO_MAX_SIZE_MB
        max_rows = sample_rows or DEMO_MAX_ROWS
        max_cols = DEMO_MAX_COLUMNS
    else:
        max_mb = max_size_mb
        max_rows = sample_rows
        max_cols = None

    load_result = loader.safe_load_csv(
        source=source,
        filename=filename,
        max_size_mb=max_mb,
        max_rows=max_rows,
        max_columns=max_cols,
    )

    df = load_result["df"]
    meta = load_result["metadata"]

    load_warnings = meta.get("warnings", [])
    load_time = time.time() - start_time

    # ------------------------------------------------------------------
    # 2. PERFILAMIENTO
    # ------------------------------------------------------------------
    column_profiles = profiler.profile_dataframe(df)

    # ------------------------------------------------------------------
    # 3. DETECCIÓN DE DATOS SENSIBLES (Chile-first)
    # ------------------------------------------------------------------
    sensitive_findings = sensitive.detect_sensitive_columns(df)
    has_sensitive = len(sensitive_findings) > 0
    sensitive_message = ""
    if has_sensitive:
        high_conf = [f for f in sensitive_findings if f.confidence == "high"]
        if high_conf:
            cats = ", ".join(sorted({f.category for f in high_conf}))
            sensitive_message = (
                f"Este archivo parece contener datos sensibles ({cats}). "
                "Para demo se recomienda anonimizar antes de procesar."
            )
        else:
            sensitive_message = (
                "Se detectaron posibles campos con información sensible. "
                "Revisar con cuidado antes de compartir."
            )

    # ------------------------------------------------------------------
    # 4. CALIDAD DE DATOS
    # ------------------------------------------------------------------
    quality_report = quality.compute_quality_score(
        df=df,
        column_profiles=column_profiles,
        sensitive_findings=sensitive_findings,
    )

    # ------------------------------------------------------------------
    # 5. RECOMENDACIONES DE ANÁLISIS
    # ------------------------------------------------------------------
    recommendations = recommender.generate_recommendations(
        df=df,
        column_profiles=column_profiles,
        quality=quality_report,
    )

    # ------------------------------------------------------------------
    # 6. ADVERTENCIAS GENERALES Y LIMITACIONES (la parte más importante)
    # ------------------------------------------------------------------
    general_warnings: list[str] = []
    limitations: list[str] = [
        "Este es un análisis exploratorio y diagnóstico.",
        "No constituye una auditoría de datos ni validación formal.",
        "Los resultados dependen fuertemente de la calidad y representatividad del archivo cargado.",
        "Nunca usar como única fuente de decisión en entornos productivos.",
    ]

    if meta.get("is_sampled"):
        general_warnings.append(
            f"Se analizó una muestra de {len(df):,} filas. "
            "Los resultados pueden diferir del archivo completo."
        )

    if quality_report.score < 65:
        general_warnings.append(
            "El puntaje de calidad es bajo. Se recomienda revisar los problemas detectados antes de cualquier análisis posterior."
        )

    if len(df) < 500:
        general_warnings.append(
            "El dataset tiene muy pocas filas. La mayoría de análisis estadísticos y de ML serán poco confiables."
        )

    if len(df.columns) > 40:
        general_warnings.append(
            "Alta dimensionalidad. Muchas columnas pueden introducir ruido o diluir señales reales."
        )

    # ------------------------------------------------------------------
    # 7. ENSAMBLAR RESULTADO
    # ------------------------------------------------------------------
    result = CSVAnalysisResult(
        filename=meta["filename"],
        file_size_bytes=meta["file_size_bytes"],
        file_size_human=meta["file_size_human"],
        encoding=meta["encoding"],
        separator=meta["separator"],
        rows=meta["total_rows"],
        columns=meta["total_columns"],
        load_time_seconds=round(load_time, 2),
        load_warnings=load_warnings,
        column_profiles=column_profiles,
        sensitive_findings=sensitive_findings,
        has_sensitive_risk=has_sensitive,
        sensitive_risk_message=sensitive_message,
        quality=quality_report,
        recommendations=recommendations,
        general_warnings=general_warnings,
        limitations=limitations,
        analyzed_at=meta.get("analyzed_at"),
    )

    return result
