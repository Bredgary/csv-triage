"""
Módulo de carga segura de CSV.

Responsabilidades:
- Validar que el archivo sea razonable antes de procesar mucho
- Detectar encoding de forma robusta
- Detectar separador
- Aplicar límites de demo (tamaño, filas, columnas)
- Reportar problemas de forma clara (no solo exceptions)
- Nunca confiar ciegamente en el archivo del usuario
"""

from __future__ import annotations
import io
from pathlib import Path
from typing import BinaryIO, Any
from datetime import datetime

import pandas as pd
import polars as pl
from charset_normalizer import from_bytes

from .models import DEMO_MAX_SIZE_MB, DEMO_MAX_ROWS, DEMO_MAX_COLUMNS


def _human_size(num_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def _detect_encoding(raw: bytes) -> tuple[str, float]:
    """
    Detecta encoding de forma defensiva usando charset-normalizer.

    Compatible con diferentes versiones de la librería.
    En versiones recientes, 'confidence' fue reemplazado por 'coherence'.
    """
    try:
        result = from_bytes(raw).best()
        if result is None:
            return "utf-8", 0.0

        encoding = str(getattr(result, "encoding", "utf-8"))

        # charset-normalizer moderno usa 'coherence' en vez de 'confidence'
        confidence = 0.0

        if hasattr(result, "coherence"):
            coherence = getattr(result, "coherence", None)
            if coherence is not None:
                confidence = float(coherence)

        elif hasattr(result, "confidence"):
            # Compatibilidad con versiones antiguas
            conf = getattr(result, "confidence", None)
            if conf is not None:
                confidence = float(conf)

        else:
            # Último fallback usando 'chaos' (menor caos = mejor detección)
            chaos = getattr(result, "chaos", None)
            if chaos is not None:
                try:
                    confidence = max(0.0, 1.0 - float(chaos))
                except (ValueError, TypeError):
                    confidence = 0.5

        return encoding, confidence

    except Exception:
        # Fallo total de detección → valor seguro
        return "utf-8", 0.0


def _detect_separator(sample: str) -> str:
    """Detecta el separador más probable."""
    candidates = [",", ";", "\t", "|"]
    counts = {sep: sample.count(sep) for sep in candidates}
    best = max(counts, key=counts.get)
    # Si no hay ninguno con frecuencia razonable, asumimos coma
    if counts[best] < 3:
        return ","
    return best


def _read_with_polars(
    source: str | Path | BinaryIO,
    encoding: str,
    separator: str,
    nrows: int | None,
) -> pl.DataFrame:
    """Intenta leer con Polars (rápido)."""
    try:
        if isinstance(source, (str, Path)):
            return pl.read_csv(
                source,
                encoding=encoding if encoding.lower() != "utf-8" else None,
                separator=separator,
                n_rows=nrows,
                try_parse_dates=True,
                infer_schema_length=5000,
            )
        else:
            # file-like
            source.seek(0)
            content = source.read()
            return pl.read_csv(
                io.BytesIO(content),
                encoding=encoding if encoding.lower() != "utf-8" else None,
                separator=separator,
                n_rows=nrows,
                try_parse_dates=True,
            )
    except Exception:
        return None  # type: ignore


def safe_load_csv(
    source: str | Path | BinaryIO,
    filename: str | None = None,
    max_size_mb: int | None = None,
    max_rows: int | None = None,
    max_columns: int | None = None,
) -> dict[str, Any]:
    """
    Carga un CSV de forma segura y defensiva.

    Devuelve un diccionario con:
        - df: pandas.DataFrame (siempre)
        - metadata: dict con toda la información de carga
    """
    warnings: list[str] = []
    meta: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # 1. Determinar origen y tamaño
    # ------------------------------------------------------------------
    if isinstance(source, (str, Path)):
        path = Path(source)
        filename = filename or path.name
        file_size = path.stat().st_size
        with open(path, "rb") as f:
            raw_sample = f.read(200_000)  # 200KB para detección
    else:
        # BytesIO o UploadedFile de Streamlit
        filename = filename or "archivo_subido.csv"
        source.seek(0)
        raw_sample = source.read(200_000)
        source.seek(0)
        # Calcular tamaño real
        source.seek(0, 2)
        file_size = source.tell()
        source.seek(0)

    meta["filename"] = filename
    meta["file_size_bytes"] = file_size
    meta["file_size_human"] = _human_size(file_size)

    # Límite de tamaño
    max_bytes = (max_size_mb or DEMO_MAX_SIZE_MB) * 1024 * 1024
    if file_size > max_bytes:
        raise ValueError(
            f"El archivo es demasiado grande ({_human_size(file_size)}). "
            f"Máximo permitido en modo demo: {_human_size(max_bytes)}."
        )

    # ------------------------------------------------------------------
    # 2. Encoding
    # ------------------------------------------------------------------
    encoding, confidence = _detect_encoding(raw_sample)
    # Advertencia muy conservadora para evitar ruido en datos sintéticos generados en memoria.
    # La mayoría de CSVs generados en Python (incluido el demo) son UTF-8 limpio.
    enc_lower = encoding.lower()
    is_utf8_like = enc_lower in ("utf-8", "utf8", "ascii")

    # Solo advertimos en casos realmente problemáticos
    if (not is_utf8_like and confidence < 0.6) or confidence < 0.2:
        warnings.append(
            f"Confianza baja en detección de codificación ({confidence:.0%}). "
            f"Se usará {encoding}. Si hay caracteres raros, intenta con otra codificación."
        )
    meta["encoding"] = encoding

    # ------------------------------------------------------------------
    # 3. Separador
    # ------------------------------------------------------------------
    sample_text = raw_sample.decode(encoding, errors="replace")
    separator = _detect_separator(sample_text)
    meta["separator"] = separator

    # ------------------------------------------------------------------
    # 4. Carga con Polars (preferido) o fallback pandas
    # ------------------------------------------------------------------
    nrows_limit = max_rows or DEMO_MAX_ROWS

    df_pl = _read_with_polars(source, encoding, separator, nrows_limit)

    if df_pl is not None and len(df_pl) > 0:
        df = df_pl.to_pandas()
        used_polars = True
    else:
        # Fallback a pandas
        try:
            if isinstance(source, (str, Path)):
                df = pd.read_csv(
                    source,
                    sep=separator,
                    encoding=encoding,
                    nrows=nrows_limit,
                    on_bad_lines="skip",
                    low_memory=False,
                )
            else:
                source.seek(0)
                df = pd.read_csv(
                    source,
                    sep=separator,
                    encoding=encoding,
                    nrows=nrows_limit,
                    on_bad_lines="skip",
                    low_memory=False,
                )
            used_polars = False
        except Exception as e:
            raise ValueError(f"No se pudo leer el CSV: {str(e)}") from e

    # ------------------------------------------------------------------
    # 5. Validaciones post-carga
    # ------------------------------------------------------------------
    total_rows = len(df)
    total_cols = len(df.columns)

    meta["total_rows"] = total_rows
    meta["total_columns"] = total_cols
    meta["used_polars"] = used_polars
    meta["is_sampled"] = (max_rows is not None) and (total_rows >= max_rows)
    meta["analyzed_at"] = datetime.now()
    meta["warnings"] = warnings

    # Advertencias por forma del archivo
    max_cols_limit = max_columns or DEMO_MAX_COLUMNS
    if total_cols > max_cols_limit:
        raise ValueError(
            f"El archivo tiene {total_cols} columnas (límite en modo demo: {max_cols_limit}). "
            "Reduce el número de columnas o trabaja fuera del modo demo."
        )

    if total_rows < 20:
        warnings.append("El archivo tiene muy pocas filas (< 20). El análisis será limitado.")

    if total_rows > 100_000 and not meta.get("is_sampled"):
        warnings.append(
            f"Archivo grande ({total_rows:,} filas). "
            "Se recomienda trabajar con muestras para velocidad."
        )

    # Detectar columnas completamente vacías
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    if empty_cols:
        warnings.append(f"Columnas completamente vacías detectadas: {', '.join(empty_cols[:5])}")
        df = df.drop(columns=empty_cols, errors="ignore")
        meta["total_columns"] = len(df.columns)

    # Duplicados de filas exactos
    dup_count = df.duplicated().sum()
    if dup_count > 0:
        dup_pct = (dup_count / len(df)) * 100
        warnings.append(
            f"Se detectaron {dup_count:,} filas duplicadas exactas ({dup_pct:.1f}%). "
            "Considera eliminarlas antes de cualquier análisis."
        )

    # Errores de parseo comunes
    if df.empty:
        raise ValueError("El archivo quedó vacío después de la carga.")

    # Renombrar columnas problemáticas
    df.columns = [str(c).strip() for c in df.columns]

    return {
        "df": df,
        "metadata": meta,
    }
