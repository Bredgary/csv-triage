"""
Recomendador de análisis.

No promete modelos mágicos. Solo dice con honestidad qué tipo de análisis
tiene sentido hacer con los datos que se tienen, y qué no se debería hacer.
"""

from __future__ import annotations
import pandas as pd

from .models import (
    ColumnProfile,
    DataQualityReport,
    AnalysisRecommendation,
)


def _has_datetime(profiles: list[ColumnProfile]) -> bool:
    return any(p.inferred_type == "datetime" for p in profiles)


def _has_potential_target_categorical(profiles: list[ColumnProfile]) -> list[ColumnProfile]:
    return [
        p for p in profiles
        if p.inferred_type in ("categorical", "boolean")
        and p.unique_count >= 2
        and p.unique_count <= 12
        and p.null_pct < 15
    ]


def _has_potential_target_numeric(profiles: list[ColumnProfile]) -> list[ColumnProfile]:
    return [
        p for p in profiles
        if p.inferred_type == "numeric"
        and p.null_pct < 10
        and not p.is_constant
        and p.unique_count > 10
    ]


def _likely_id_columns(profiles: list[ColumnProfile]) -> list[str]:
    return [p.name for p in profiles if p.is_likely_id or p.inferred_type == "id"]


def generate_recommendations(
    df: pd.DataFrame,
    column_profiles: list[ColumnProfile],
    quality: DataQualityReport,
) -> list[AnalysisRecommendation]:
    recs: list[AnalysisRecommendation] = []

    n_rows = len(df)
    n_cols = len(df.columns)

    # ------------------------------------------------------------------
    # 1. Análisis descriptivo (siempre posible)
    # ------------------------------------------------------------------
    recs.append(
        AnalysisRecommendation(
            analysis_type="Análisis Descriptivo",
            feasible=True,
            reason="Siempre es el primer paso válido con cualquier dataset.",
            caveats=[
                "Útil para entender distribución, nulos y valores atípicos.",
                "No genera predicciones ni causalidad.",
            ],
        )
    )

    # ------------------------------------------------------------------
    # 2. Análisis temporal
    # ------------------------------------------------------------------
    if _has_datetime(column_profiles):
        recs.append(
            AnalysisRecommendation(
                analysis_type="Análisis de Tendencias Temporales",
                feasible=True,
                reason="Se detectó al menos una columna de fecha.",
                suggested_columns=[p.name for p in column_profiles if p.inferred_type == "datetime"],
                caveats=[
                    "Requiere que las fechas estén ordenadas y completas.",
                    "Si hay huecos grandes en el tiempo, las conclusiones pueden ser engañosas.",
                ],
            )
        )
    else:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Análisis de Tendencias Temporales",
                feasible=False,
                reason="No se detectó ninguna columna interpretable como fecha.",
            )
        )

    # ------------------------------------------------------------------
    # 3. Clasificación
    # ------------------------------------------------------------------
    cat_targets = _has_potential_target_categorical(column_profiles)
    if cat_targets and n_rows >= 300:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Clasificación (modelo baseline)",
                feasible=True,
                reason=f"Existe(n) variable(s) categórica(s) con baja cardinalidad: {', '.join([t.name for t in cat_targets[:2]])}.",
                suggested_columns=[t.name for t in cat_targets[:2]],
                caveats=[
                    "Solo como línea base exploratoria.",
                    "Requiere validación cruzada y evaluación honesta (no solo accuracy).",
                    "Si las clases están muy desbalanceadas (>10:1), el modelo será engañoso sin técnicas de balanceo.",
                ],
            )
        )
    elif cat_targets and n_rows < 300:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Clasificación",
                feasible=False,
                reason=f"Hay variable objetivo categórica pero solo {n_rows} filas. Insuficiente para un modelo confiable.",
            )
        )

    # ------------------------------------------------------------------
    # 4. Regresión
    # ------------------------------------------------------------------
    num_targets = _has_potential_target_numeric(column_profiles)
    if num_targets and n_rows >= 400:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Regresión (modelo baseline)",
                feasible=True,
                reason=f"Existe(n) variable(s) numérica(s) con suficiente variabilidad: {', '.join([t.name for t in num_targets[:2]])}.",
                suggested_columns=[t.name for t in num_targets[:2]],
                caveats=[
                    "Modelos lineales simples suelen ser más honestos que modelos complejos con pocos datos.",
                    "R² alto no significa que el modelo sea útil en producción.",
                ],
            )
        )

    # ------------------------------------------------------------------
    # 5. Clustering
    # ------------------------------------------------------------------
    if n_rows >= 200 and n_cols >= 4:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Clustering (agrupamiento no supervisado)",
                feasible=True,
                reason="No se requiere variable objetivo. Útil para descubrir segmentos.",
                caveats=[
                    "K-Means es muy sensible a escala. Siempre estandarizar variables numéricas.",
                    "El número de clusters (k) es una decisión arbitraria. Probar varios valores.",
                    "Clustering en datos de alta dimensionalidad suele requerir reducción (PCA).",
                ],
            )
        )

    # ------------------------------------------------------------------
    # ADVERTENCIAS FUERTES (las más importantes)
    # ------------------------------------------------------------------

    id_cols = _likely_id_columns(column_profiles)
    if id_cols:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Uso de columnas ID como predictores",
                feasible=False,
                reason=f"Las siguientes columnas parecen ser identificadores: {', '.join(id_cols[:4])}.",
                caveats=[
                    "NUNCA usar columnas de tipo ID como variables predictoras.",
                    "Pueden generar fuga de información (data leakage) o sobreajuste extremo.",
                ],
            )
        )

    if n_rows < 150:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Cualquier modelo de ML",
                feasible=False,
                reason=f"Solo {n_rows} filas. La mayoría de técnicas de modelado serán inestables o sobreajustadas.",
            )
        )

    if quality.score < 55:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Modelado predictivo",
                feasible=False,
                reason=f"Data Quality Score muy bajo ({quality.score}/100). Los modelos aprenderán ruido y problemas estructurales.",
                caveats=["Se recomienda limpieza y tratamiento de nulos/duplicados primero."],
            )
        )

    if n_cols > 35 and n_rows < 5000:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Modelado con muchas variables",
                feasible=False,
                reason="Alta dimensionalidad + pocas filas = altísimo riesgo de sobreajuste.",
                caveats=["Considera selección de variables o técnicas de regularización fuerte."],
            )
        )

    # Nuevas advertencias de endurecimiento Fase 1
    high_null_targets = [
        p for p in column_profiles
        if p.null_pct > 25 and (p.inferred_type in ("categorical", "numeric", "boolean"))
    ]
    if high_null_targets:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Uso de variables con muchos nulos como objetivo",
                feasible=False,
                reason=f"Las siguientes columnas objetivo tienen >25% de nulos: {', '.join([t.name for t in high_null_targets[:3]])}.",
                caveats=[
                    "Imputar el target suele introducir sesgo grave.",
                    "En la mayoría de casos reales, es mejor descartar esas filas o redefinir el problema.",
                ],
            )
        )

    # Advertencia sobre posible fuga temporal (columnas que parecen "futuro")
    future_keywords = ["proximo", "siguiente", "futuro", "next", "posterior", "despues", "after"]
    future_like = [p.name for p in column_profiles if any(kw in p.name.lower() for kw in future_keywords)]
    if future_like:
        recs.append(
            AnalysisRecommendation(
                analysis_type="Riesgo de fuga de información temporal",
                feasible=False,
                reason=f"Columnas que parecen contener información del 'futuro': {', '.join(future_like[:3])}.",
                caveats=[
                    "Usar estas columnas como predictores generará resultados irreales en producción.",
                    "Este es uno de los errores más comunes y caros en proyectos de datos.",
                ],
            )
        )

    return recs
