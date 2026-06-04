"""
Módulo de Calidad de Datos.

Calcula un Data Quality Score (0-100) con deducciones explicadas.
El objetivo no es ser "justo" en sentido académico, sino útil para una demo:
que el usuario entienda rápidamente por qué su archivo es bueno o problemático.
"""

from __future__ import annotations
import pandas as pd

from .models import (
    ColumnProfile,
    DataQualityReport,
    QualityIssue,
    SensitiveFinding,
)


def _deduct_for_nulls(profiles: list[ColumnProfile]) -> list[QualityIssue]:
    issues = []
    high_null_cols = [p for p in profiles if p.null_pct > 40]
    if high_null_cols:
        points = min(15, len(high_null_cols) * 3)
        issues.append(
            QualityIssue(
                code="HIGH_NULLS",
                description=f"{len(high_null_cols)} columna(s) con >40% de valores nulos",
                severity="high" if points >= 10 else "medium",
                points_deducted=points,
                affected_columns=[p.name for p in high_null_cols[:6]],
            )
        )
    return issues


def _deduct_for_duplicates(df: pd.DataFrame) -> list[QualityIssue]:
    issues = []
    dup = df.duplicated().sum()
    if dup > 0:
        pct = (dup / len(df)) * 100
        points = min(12, int(pct / 5) + 3)
        issues.append(
            QualityIssue(
                code="DUPLICATES",
                description=f"{dup:,} filas duplicadas exactas ({pct:.1f}%)",
                severity="high" if pct > 10 else "medium",
                points_deducted=points,
            )
        )
    return issues


def _deduct_for_constants(profiles: list[ColumnProfile]) -> list[QualityIssue]:
    issues = []
    constants = [p for p in profiles if p.is_constant]
    if constants:
        points = min(10, len(constants) * 2)
        issues.append(
            QualityIssue(
                code="CONSTANT_COLUMNS",
                description=f"{len(constants)} columna(s) constante(s) (sin variabilidad)",
                severity="medium",
                points_deducted=points,
                affected_columns=[p.name for p in constants[:5]],
            )
        )
    return issues


def _deduct_for_almost_empty(profiles: list[ColumnProfile]) -> list[QualityIssue]:
    issues = []
    almost = [p for p in profiles if p.is_almost_empty]
    if almost:
        points = min(8, len(almost) * 3)
        issues.append(
            QualityIssue(
                code="ALMOST_EMPTY",
                description=f"{len(almost)} columna(s) casi vacías (>95% nulos)",
                severity="high",
                points_deducted=points,
                affected_columns=[p.name for p in almost],
            )
        )
    return issues


def _deduct_for_high_cardinality_categorical(profiles: list[ColumnProfile]) -> list[QualityIssue]:
    issues = []
    problematic = [
        p for p in profiles
        if p.inferred_type == "categorical" and p.is_high_cardinality
    ]
    if problematic:
        points = min(10, len(problematic) * 3)
        issues.append(
            QualityIssue(
                code="HIGH_CARDINALITY_CATEGORICAL",
                description=f"{len(problematic)} variable(s) categórica(s) con demasiadas categorías únicas",
                severity="medium",
                points_deducted=points,
                affected_columns=[p.name for p in problematic[:5]],
            )
        )
    return issues


def _deduct_for_sensitive(sensitive_findings: list[SensitiveFinding]) -> list[QualityIssue]:
    issues = []
    if not sensitive_findings:
        return issues

    high = [f for f in sensitive_findings if f.confidence == "high"]
    if high:
        points = min(18, len(high) * 6)
        issues.append(
            QualityIssue(
                code="SENSITIVE_DATA",
                description=f"Datos sensibles detectados ({len(high)} hallazgo(s) de alta confianza)",
                severity="high",
                points_deducted=points,
                affected_columns=[f.column for f in high],
            )
        )
    return issues


def compute_quality_score(
    df: pd.DataFrame,
    column_profiles: list[ColumnProfile],
    sensitive_findings: list[SensitiveFinding],
) -> DataQualityReport:
    """Calcula el puntaje final de calidad."""
    issues: list[QualityIssue] = []

    issues.extend(_deduct_for_nulls(column_profiles))
    issues.extend(_deduct_for_duplicates(df))
    issues.extend(_deduct_for_constants(column_profiles))
    issues.extend(_deduct_for_almost_empty(column_profiles))
    issues.extend(_deduct_for_high_cardinality_categorical(column_profiles))
    issues.extend(_deduct_for_sensitive(sensitive_findings))

    # Penalización base por tamaño muy pequeño
    if len(df) < 200:
        issues.append(
            QualityIssue(
                code="VERY_SMALL_DATASET",
                description="Menos de 200 filas: la mayoría de análisis serán poco confiables",
                severity="high",
                points_deducted=12,
            )
        )

    total_deducted = sum(i.points_deducted for i in issues)
    score = max(0, 100 - total_deducted)

    # Grado cualitativo
    if score >= 90:
        grade = "Excelente"
    elif score >= 78:
        grade = "Bueno"
    elif score >= 60:
        grade = "Regular"
    elif score >= 40:
        grade = "Bajo"
    else:
        grade = "Crítico"

    # Resumen en lenguaje natural
    if score >= 85:
        summary = "El archivo está en buenas condiciones para análisis exploratorio."
    elif score >= 65:
        summary = "El archivo tiene problemas moderados. Revisar las deducciones antes de análisis profundos."
    else:
        summary = "El archivo presenta varios problemas serios de calidad. Se recomienda limpieza antes de cualquier uso."

    return DataQualityReport(
        score=score,
        grade=grade,
        total_rows=len(df),
        total_columns=len(df.columns),
        issues=issues,
        summary=summary,
    )
