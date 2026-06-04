"""
Motor de análisis (Core).

Este paquete NO debe tener dependencias de Streamlit, ni de UI.
Solo lógica pura + pandas/polars.
"""

from .models import (
    CSVAnalysisResult,
    ColumnProfile,
    SensitiveFinding,
    DataQualityReport,
    QualityIssue,
    AnalysisRecommendation,
)

__all__ = [
    "CSVAnalysisResult",
    "ColumnProfile",
    "SensitiveFinding",
    "DataQualityReport",
    "QualityIssue",
    "AnalysisRecommendation",
]
