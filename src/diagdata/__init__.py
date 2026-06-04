"""
DiagData - Motor de diagnóstico responsable de archivos CSV.

Diseñado para demos corporativas donde la transparencia y las advertencias
son más importantes que las promesas de "IA mágica".

Fase 1: Diagnóstico, Perfilamiento, Calidad y Detección de Sensibles.
"""

from .core.models import CSVAnalysisResult

__version__ = "0.1.2"  # Fase 1 Demo Ready
__all__ = ["CSVAnalysisResult", "__version__"]
