"""
Detector de datos sensibles con enfoque en contexto chileno.

Incluye:
- RUT chileno (con validación de dígito verificador)
- Correos electrónicos
- Teléfonos chilenos (+569, 9 12345678, etc.)
- Nombres de persona (heurística)
- Direcciones
- Cuentas bancarias / RUT de empresas
- Tarjetas de crédito
- Campos semánticos de riesgo (salary, income, debt, risk, score, monto, cliente, cuenta)
- Identificadores de cliente

Importante: Es un detector de *riesgo*, no un clasificador perfecto.
Nunca debe usarse como única medida de anonimización.
"""

from __future__ import annotations
import re
from typing import Any

import pandas as pd

from .models import SensitiveFinding, SensitiveCategory


# =============================================================================
# PATRONES
# =============================================================================

EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE
)

# Teléfonos chilenos (celular y fijo)
PHONE_PATTERNS = [
    re.compile(r"\+?569\s?\d{4}\s?\d{4}"),           # +569 1234 5678
    re.compile(r"09\s?\d{4}\s?\d{4}"),               # 09 1234 5678
    re.compile(r"9\s?\d{4}\s?\d{4}"),                # 9 1234 5678
    re.compile(r"\b(2|3[2-9]|4[1-9]|5[1-9]|6[1-9]|7[1-9]|8[1-9])\d{7}\b"),  # fijos
]

# RUT chileno: soporta 12.345.678-9, 1.234.567-8, 12345678-9, 12.345.678-K
RUT_PATTERN = re.compile(
    r"\b(\d{1,2}(?:\.\d{3}){2}-[\dkK]|\d{7,8}-[\dkK])\b",
    re.IGNORECASE
)

# Tarjetas de crédito (patrones simples)
CREDIT_CARD_PATTERN = re.compile(
    r"\b(?:\d[ -]*?){13,16}\b"
)

# Palabras clave de alto riesgo (campos semánticos)
RISK_KEYWORDS = {
    "income_salary": [
        "sueldo", "salario", "ingreso", "renta", "remuneracion", "remuneración",
        "income", "salary", "sueldos", "ingresos", "renta_imponible"
    ],
    "risk_score": [
        "score", "riesgo", "risk", "probabilidad", "pd", "lgd", "ead",
        "rating", "clasificacion_riesgo", "nivel_riesgo"
    ],
    "financial_account": [
        "cuenta", "cta", "account", "nro_cuenta", "numero_cuenta",
        "cuentacorriente", "cuenta_corriente", "caja_ahorro"
    ],
    "customer_id": [
        # Más estricto: evitamos que "nombre_cliente" active customer_id solo por "cliente"
        "id_cliente", "rut_cliente", "codigo_cliente", "nro_cliente",
        "num_cliente", "customer_id", "client_id", "id_customer"
    ],
    "other": [
        "monto", "valor", "deuda", "debt", "morosidad", "atraso",
        "direccion", "address", "domicilio"
    ]
}


def _is_valid_rut(rut_str: str) -> bool:
    """Valida RUT chileno usando algoritmo módulo 11."""
    # Limpiar
    rut = rut_str.replace(".", "").replace("-", "").upper()
    if not rut or len(rut) < 8:
        return False

    body = rut[:-1]
    dv = rut[-1]

    if not body.isdigit():
        return False

    # Algoritmo módulo 11
    sum_ = 0
    multiplier = 2
    for digit in reversed(body):
        sum_ += int(digit) * multiplier
        multiplier += 1
        if multiplier > 7:
            multiplier = 2

    calculated_dv = 11 - (sum_ % 11)
    if calculated_dv == 11:
        calculated_dv = 0
    elif calculated_dv == 10:
        calculated_dv = "K"

    return str(calculated_dv) == dv


def _count_matches(series: pd.Series, pattern: re.Pattern, max_sample: int = 5000) -> tuple[int, list[str]]:
    """Cuenta cuántos valores coinciden con el patrón (muestrea para velocidad)."""
    sample = series.dropna().astype(str).head(max_sample)
    matches = []
    count = 0
    for val in sample:
        if pattern.search(val):
            count += 1
            if len(matches) < 3:
                matches.append(val[:80])
    return count, matches


def _detect_rut_column(series: pd.Series, col_name: str) -> SensitiveFinding | None:
    """Detección específica de RUT con validación."""
    sample = series.dropna().astype(str).head(3000)
    valid_ruts = 0
    examples = []

    for val in sample:
        clean = val.strip()
        match = RUT_PATTERN.search(clean)
        if match:
            candidate = match.group(1)
            if _is_valid_rut(candidate):
                valid_ruts += 1
                if len(examples) < 3:
                    examples.append(candidate)

    if valid_ruts >= 3:  # Umbral conservador
        confidence = "high" if valid_ruts > 10 else "medium"
        return SensitiveFinding(
            column=col_name,
            category="rut",
            confidence=confidence,
            example_values=examples,
            count_detected=valid_ruts,
            explanation="Se detectaron RUTs válidos (con dígito verificador correcto)."
        )
    return None


def _detect_by_keywords(col_name: str, series: pd.Series) -> list[SensitiveFinding]:
    """Detecta por nombre de columna + contenido."""
    findings: list[SensitiveFinding] = []
    col_lower = col_name.lower().strip()

    for category, keywords in RISK_KEYWORDS.items():
        if any(kw in col_lower for kw in keywords):
            # Verificar que realmente tenga datos
            non_null = series.dropna()
            if len(non_null) > 5:
                examples = [str(x)[:60] for x in non_null.head(3).tolist()]
                findings.append(
                    SensitiveFinding(
                        column=col_name,
                        category=category,  # type: ignore
                        confidence="medium",
                        example_values=examples,
                        count_detected=len(non_null),
                        explanation=f"Nombre de columna coincide con patrón de riesgo: {category}."
                    )
                )
    return findings


def detect_sensitive_columns(df: pd.DataFrame) -> list[SensitiveFinding]:
    """
    Escanea todas las columnas buscando posibles datos sensibles.
    Enfoque fuerte en contexto chileno (RUT es prioritario).
    """
    findings: list[SensitiveFinding] = []
    seen_columns: set[str] = set()

    # Column names that strongly suggest personal or customer identifiers
    rut_name_triggers = (
        "rut", "run", "documento", "identificacion", "identificación",
        "cedula", "cédula", "id_persona", "id_cliente", "rut_cliente",
        "rut_titular", "rut_empresa", "identificador", "doc_identidad"
    )

    for col in df.columns:
        series = df[col]
        col_lower = str(col).lower().strip()

        # =====================================================================
        # 1. RUT - MEJORADO: No depende exclusivamente del nombre de columna
        # =====================================================================
        is_rut_name = any(trigger in col_lower for trigger in rut_name_triggers)

        # Siempre intentamos detectar RUTs válidos si la columna parece textual
        if is_rut_name or series.dtype == object:
            rut_finding = _detect_rut_column(series, col)
            if rut_finding:
                # Si el nombre no sugería RUT pero igual encontramos muchos, bajamos un poco la confianza
                if not is_rut_name and rut_finding.confidence == "high":
                    rut_finding.confidence = "medium"
                    rut_finding.explanation = (
                        "Se detectaron múltiples RUTs válidos en esta columna, "
                        "aunque el nombre no lo sugería explícitamente."
                    )
                findings.append(rut_finding)
                seen_columns.add(col)
                # Si ya lo marcamos como RUT por contenido, no seguimos con otras detecciones en esta columna
                if is_rut_name:
                    continue

        # 2. Email
        count, examples = _count_matches(series, EMAIL_PATTERN)
        if count >= 3:
            findings.append(
                SensitiveFinding(
                    column=col,
                    category="email",
                    confidence="high" if count > 20 else "medium",
                    example_values=examples,
                    count_detected=count,
                    explanation="Se encontraron direcciones de correo electrónico."
                )
            )
            seen_columns.add(col)

        # 3. Teléfonos
        phone_count = 0
        phone_examples: list[str] = []
        for pat in PHONE_PATTERNS:
            c, ex = _count_matches(series, pat)
            phone_count += c
            phone_examples.extend(ex)
        if phone_count >= 3:
            findings.append(
                SensitiveFinding(
                    column=col,
                    category="phone",
                    confidence="high" if phone_count > 15 else "medium",
                    example_values=phone_examples[:3],
                    count_detected=phone_count,
                    explanation="Patrones de teléfono chileno detectados."
                )
            )
            seen_columns.add(col)

        # 4. Tarjetas de crédito (cuidado)
        cc_count, cc_ex = _count_matches(series, CREDIT_CARD_PATTERN)
        if cc_count >= 2:
            findings.append(
                SensitiveFinding(
                    column=col,
                    category="credit_card",
                    confidence="high",
                    example_values=cc_ex,
                    count_detected=cc_count,
                    explanation="Patrón de número de tarjeta de crédito."
                )
            )
            seen_columns.add(col)

        # 5. Detección por nombre de columna (semántica)
        keyword_findings = _detect_by_keywords(col, series)
        for f in keyword_findings:
            if col not in seen_columns:
                findings.append(f)
                seen_columns.add(col)

        # 6. Posibles nombres de persona (heurística simple) - prioridad sobre customer_id genérico
        name_triggers = ["nombre", "apellido", "name", "full_name", "nombre_cliente", "nombre_completo"]
        if any(k in col_lower for k in name_triggers):
            non_null = series.dropna().astype(str)
            # Si la mayoría de valores tienen 2 o más palabras y son cortos
            avg_words = non_null.str.split().str.len().mean() if len(non_null) > 0 else 0
            if avg_words >= 1.8 and len(non_null) > 10:
                examples = [str(x)[:50] for x in non_null.head(3)]
                findings.append(
                    SensitiveFinding(
                        column=col,
                        category="name",
                        confidence="low",  # Difícil de afirmar con certeza
                        example_values=examples,
                        count_detected=len(non_null),
                        explanation="Columna parece contener nombres de personas."
                    )
                )

    return findings
