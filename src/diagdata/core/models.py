"""
Modelos de datos (contratos) del motor de diagnóstico.

Todo lo que el motor devuelve está definido aquí. 
La interfaz (Streamlit) solo consume estos objetos.
Esto garantiza separación clara y facilita testing + reportes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
from datetime import datetime


# =============================================================================
# TIPOS BÁSICOS
# =============================================================================

DataType = Literal[
    "numeric",      # int, float
    "categorical",  # bajo número de valores únicos
    "text",         # strings de alta cardinalidad o largos
    "datetime",     # fechas
    "boolean",      # true/false, 0/1, si/no
    "id",           # parece identificador único
    "unknown"
]

SensitiveCategory = Literal[
    "rut",
    "email",
    "phone",
    "name",
    "address",
    "financial_account",
    "credit_card",
    "customer_id",
    "income_salary",
    "risk_score",
    "other"
]


# =============================================================================
# PERFIL DE COLUMNA
# =============================================================================

@dataclass
class ColumnProfile:
    """Perfil completo de una columna."""
    name: str
    inferred_type: DataType
    dtype_original: str

    # Estadísticas básicas
    row_count: int
    null_count: int
    null_pct: float
    unique_count: int
    unique_pct: float

    # Para numéricas
    min_value: float | None = None
    max_value: float | None = None
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    q1: float | None = None
    q3: float | None = None

    # Para categóricas / texto
    top_values: list[tuple[Any, int]] = field(default_factory=list)  # [(valor, conteo), ...]
    cardinality: int | None = None

    # Flags de problemas
    is_constant: bool = False
    is_almost_empty: bool = False          # >95% nulos
    is_high_cardinality: bool = False      # muchas categorías únicas
    is_likely_id: bool = False
    has_outliers: bool = False

    # Distribución (simplificada para reporte)
    distribution_summary: str | None = None


# =============================================================================
# HALLAZGO DE DATO SENSIBLE
# =============================================================================

@dataclass
class SensitiveFinding:
    """Un hallazgo de posible dato sensible."""
    column: str
    category: SensitiveCategory
    confidence: Literal["low", "medium", "high"]
    example_values: list[str] = field(default_factory=list)
    count_detected: int = 0
    explanation: str = ""


# =============================================================================
# CALIDAD DE DATOS
# =============================================================================

@dataclass
class QualityIssue:
    """Problema específico que afecta el puntaje."""
    code: str
    description: str
    severity: Literal["low", "medium", "high"]
    points_deducted: int
    affected_columns: list[str] = field(default_factory=list)


@dataclass
class DataQualityReport:
    """Reporte de calidad de datos."""
    score: int  # 0-100
    grade: Literal["Excelente", "Bueno", "Regular", "Bajo", "Crítico"]
    total_rows: int
    total_columns: int
    issues: list[QualityIssue] = field(default_factory=list)
    summary: str = ""


# =============================================================================
# RECOMENDACIÓN DE ANÁLISIS
# =============================================================================

@dataclass
class AnalysisRecommendation:
    """Recomendación de qué tipo de análisis tiene sentido."""
    analysis_type: str  # "descriptivo", "temporal", "clasificacion", "regresion", "clustering", etc.
    feasible: bool
    reason: str
    caveats: list[str] = field(default_factory=list)
    suggested_columns: list[str] = field(default_factory=list)


# =============================================================================
# RESULTADO PRINCIPAL DEL ANÁLISIS
# =============================================================================

@dataclass
class CSVAnalysisResult:
    """
    Resultado completo del análisis de un CSV.
    Este es el contrato principal que devuelve el motor.
    """
    # Metadatos del archivo
    filename: str
    file_size_bytes: int
    file_size_human: str
    encoding: str
    separator: str
    rows: int
    columns: int
    load_time_seconds: float
    load_warnings: list[str] = field(default_factory=list)

    # Perfil por columna
    column_profiles: list[ColumnProfile] = field(default_factory=list)

    # Detección de datos sensibles
    sensitive_findings: list[SensitiveFinding] = field(default_factory=list)
    has_sensitive_risk: bool = False
    sensitive_risk_message: str = ""

    # Calidad de datos
    quality: DataQualityReport | None = None

    # Recomendaciones
    recommendations: list[AnalysisRecommendation] = field(default_factory=list)

    # Advertencias generales (lo más importante para una demo responsable)
    general_warnings: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)

    # Timestamps
    analyzed_at: datetime = field(default_factory=datetime.now)

    def get_column_profile(self, name: str) -> ColumnProfile | None:
        for p in self.column_profiles:
            if p.name == name:
                return p
        return None


# =============================================================================
# CONSTANTES DE NEGOCIO
# =============================================================================

DEMO_MAX_ROWS = 150_000
DEMO_MAX_COLUMNS = 60
DEMO_MAX_SIZE_MB = 80

SENSITIVE_RISK_THRESHOLD = 1  # Con 1 hallazgo de alta confianza ya hay alerta
