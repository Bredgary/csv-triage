# DiagData — Diagnóstico Responsable de Datos

**Fase 1** — Herramienta de diagnóstico exploratorio de archivos CSV pensada para demostraciones corporativas.

## Filosofía

Esta herramienta nace con un principio claro:

> **Es mejor decir “no sé” o “esto tiene problemas serios” que prometer resultados que no se pueden sostener.**

Por eso:
- Todas las salidas incluyen advertencias explícitas
- El detector de datos sensibles es conservador pero útil
- El recomendador de análisis es más valioso cuando dice **qué NO hacer**
- El Data Quality Score es explicable (no una caja negra)
- El modo demo es seguro por diseño (sin persistencia, sin conexiones externas)

## Estructura del proyecto

```
D:\GrokProy/
├── src/diagdata/core/          # Motor puro (sin Streamlit)
│   ├── analyze.py              # Orquestador principal
│   ├── loader.py               # Carga segura y defensiva
│   ├── profiler.py             # Perfilamiento por columna
│   ├── sensitive.py            # Detección de datos sensibles (Chile-first)
│   ├── quality.py              # Data Quality Score
│   ├── recommender.py          # Recomendaciones honestas
│   ├── report.py               # Generador de HTML
│   └── models.py               # Contratos de datos (dataclasses)
├── app/
│   └── main.py                 # Aplicación Streamlit
├── demo_data/
│   └── generate_synthetic.py # Generador de datos 100% sintéticos (se ejecuta en memoria)
├── reports/templates/
│   └── diagnostic_report.html  # Plantilla del reporte
└── pyproject.toml
```

## Cómo ejecutar (Fase 1 - Endurecida)

1. Instala Python 3.11 o superior.
2. Crea y activa un entorno virtual.
3. `pip install -r requirements.txt`
4. `streamlit run app/main.py`

**Importante:** El dataset de demostración se genera 100% en memoria (sintético) al hacer clic en el botón. No se guardan archivos del usuario ni se commitean grandes volúmenes de datos falsos.

## Documentación de Presentación (Fase 1)

Existe un paquete preparado para demos y presentaciones internas en:

`docs/Presentacion_Fase1/`

Incluye:
- Resumen ejecutivo no técnico
- Guion de demo de 3-5 minutos
- Checklist de seguridad y demo safety
- Limitaciones conocidas y próximos pasos

## Estado actual

**Fase 1:** v0.1.2 — Demo Ready (cerrada)

**Próxima fase:** Propuesta técnica disponible en:
`docs/Fase2_Propuesta_Tecnica_Visual.md`

## Estado actual (Fase 1 Demo Ready - v0.1.2)

- ✅ Carga segura + límites claros de demo
- ✅ Perfilamiento automático por columna
- ✅ Detector de datos sensibles mejorado (RUT chileno robusto, menos dependencia de nombre de columna)
- ✅ Data Quality Score con deducciones explicadas
- ✅ Recomendador con advertencias fuertes contra fuga de información
- ✅ Reporte HTML autocontenido y versionado
- ✅ **Sin almacenamiento de datos del usuario** (todo en memoria)
- ✅ Dataset demo 100% generado en runtime
- ✅ `_sampled_df` eliminado del objeto de resultado
- ✅ Versionado visible en UI y reportes
- ✅ Recomendador de análisis con humildad
- ✅ Advertencias y limitaciones en todos los resultados
- ✅ Reporte HTML autocontenido y descargable
- ✅ Modo demo con dataset sintético chileno
- ✅ Separación clara entre motor (`core`) e interfaz (`app`)

## Próximas fases (plan)

- Fase 2: Análisis exploratorio visual (distribuciones, correlaciones, mapa de nulos)
- Fase 3: ML baseline responsable (clasificación / regresión / clustering) + muchas más advertencias
- Fase 4: Pulido de reporte (PDF + HTML premium) y endurecimiento del modo demo corporativo

## Licencia y uso

Uso libre para fines de demostración y aprendizaje.  
No está diseñado ni certificado para uso en entornos productivos ni regulatorios.

---

**DiagData** — Diagnóstico antes de prometer.
