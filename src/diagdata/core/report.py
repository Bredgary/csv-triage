"""
Generador de Reporte HTML.

Produce un reporte autocontenido (HTML + CSS inline) que puede
descargarse y abrirse sin conexión.
Diseño: profesional, sobrio y explícitamente cauteloso.
"""

from __future__ import annotations
from datetime import datetime
from pathlib import Path
import importlib.resources

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .models import CSVAnalysisResult, SensitiveFinding
from diagdata import __version__ as DIAGDATA_VERSION


def _mask_for_report(value: str, category: str) -> str:
    """Versión ligera de enmascarado para reportes exportados."""
    if not value:
        return value
    val = str(value)
    if category == "rut":
        return "XX.XXX.XXX-" + val[-1] if len(val) > 1 else "XX.XXX.XXX-X"
    if category == "email" and "@" in val:
        local, domain = val.split("@", 1)
        return f"{local[0]}***@***.{domain.split('.')[-1] if '.' in domain else '***'}"
    if category == "phone" and len(val) > 5:
        return val[:4] + "****" + val[-3:]
    if category == "name":
        return " ".join(p[0] + "***" for p in val.split() if p)
    return val[:2] + "****" if len(val) > 3 else "****"


def _get_template_env() -> Environment:
    """
    Carga las plantillas de forma robusta.

    Intenta usar importlib.resources (recomendado para paquetes instalados).
    Si falla, cae a ruta relativa con advertencia.
    """
    try:
        # Python 3.9+
        template_path = importlib.resources.files("diagdata") / ".." / "reports" / "templates"
        # Mejor: empaquetar los templates dentro del paquete en el futuro.
        # Por ahora usamos ruta relativa controlada.
    except Exception:
        pass

    # Ruta relativa robusta desde este archivo
    base = Path(__file__).resolve().parent
    # src/diagdata/core/report.py → reports/templates
    template_dir = base.parent.parent.parent / "reports" / "templates"

    if not template_dir.exists():
        # Último intento: dos niveles arriba (instalación editable)
        template_dir = base.parent.parent.parent.parent / "reports" / "templates"

    if not template_dir.exists():
        raise RuntimeError(
            "No se pudo localizar la plantilla del reporte HTML. "
            "Asegúrate de ejecutar desde la raíz del proyecto o instala el paquete correctamente."
        )

    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "htm"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def generate_html_report(result: CSVAnalysisResult) -> str:
    """
    Genera el reporte HTML completo como string.
    Los ejemplos de datos sensibles se entregan enmascarados por seguridad.
    """
    env = _get_template_env()
    template = env.get_template("diagnostic_report.html")

    # Enmascaramos los ejemplos sensibles antes de renderizar (seguridad en reportes exportados)
    masked_findings = []
    for f in result.sensitive_findings:
        masked_examples = [_mask_for_report(v, f.category) for v in f.example_values]
        masked_findings.append(
            SensitiveFinding(
                column=f.column,
                category=f.category,
                confidence=f.confidence,
                example_values=masked_examples,
                count_detected=f.count_detected,
                explanation=f.explanation,
            )
        )

    context = {
        "result": result,
        "masked_sensitive_findings": masked_findings,
        "generated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "has_sensitive": len(masked_findings) > 0,
        "diagdata_version": DIAGDATA_VERSION,
    }

    return template.render(**context)


def save_html_report(result: CSVAnalysisResult, output_path: str | Path) -> Path:
    """
    Guarda el reporte en disco.

    ADVERTENCIA: Esta función escribe a disco. En entornos corporativos
    o de demo, se recomienda usar exclusivamente generate_html_report()
    + st.download_button (que nunca escribe en el servidor).
    """
    html = generate_html_report(result)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path
