# Checklist de Seguridad y Demo Safety — DiagData Fase 1

**Versión:** 0.1.1  
**Fecha de última revisión:** Durante QA final de Fase 1

---

## Propósito de este documento

Este checklist tiene dos objetivos:

1. Servir como evidencia interna de que la herramienta fue diseñada con restricciones defensivas desde el origen.
2. Ser una referencia rápida antes de cualquier demo o presentación a áreas de cumplimiento, riesgo operativo o clientes.

---

## Checklist de Seguridad y Responsabilidad

| # | Requisito | Estado | Cómo se logra | Evidencia / Comentario |
|---|-----------|--------|---------------|------------------------|
| 1 | **No persistencia de archivos del usuario** | ✅ | Todo el procesamiento se realiza en memoria. Los archivos subidos por `st.file_uploader` se pasan directamente como objetos en memoria al motor. | No existen llamadas a `to_csv`, `write`, `save` ni creación de archivos temporales con datos del usuario en `app/main.py` ni en `src/diagdata/core/`. |
| 2 | **Procesamiento 100% en memoria** | ✅ | El motor (`analyze_csv`) trabaja exclusivamente con DataFrames en RAM. | El único uso de disco es la lectura del generador sintético y la escritura del reporte HTML cuando el usuario lo descarga explícitamente. |
| 3 | **Límites duros de tamaño** | ✅ | En modo demo se aplican límites de tamaño de archivo, filas y columnas. | Definidos en `models.py` (`DEMO_MAX_SIZE_MB`, `DEMO_MAX_ROWS`, `DEMO_MAX_COLUMNS`). Aplicados en `loader.py` y `analyze.py`. |
| 4 | **Límite de columnas es bloqueante** | ✅ | Se agregó durante QA final. | Si se excede el límite de columnas en modo demo, se levanta excepción clara antes de procesar. |
| 5 | **Dataset de demostración es sintético** | ✅ | Se genera completamente en tiempo de ejecución mediante `generar_dataset_demo()`. | No se leen archivos grandes con datos "falsos" desde disco durante la demo. |
| 6 | **Generación del demo no deja rastro** | ✅ | El dataset se crea en un `BytesIO` y se descarta al limpiar sesión o cerrar la aplicación. | No se escribe ningún archivo CSV de demostración en disco durante el uso normal. |
| 7 | **Reporte HTML es autocontenido** | ✅ | Corregido durante QA. | Se eliminó la importación de Google Fonts. El HTML puede abrirse sin conexión a internet. |
| 8 | **El reporte no expone datos sensibles crudos** | ✅ | Solo muestra hasta 3 ejemplos por hallazgo de datos sensibles. No vuelca columnas completas ni filas de datos. | Implementado en el detector y en la plantilla del reporte. |
| 9 | **No hay logs que impriman datos del usuario** | ✅ | No existen `print(df)`, `st.dataframe` de datos crudos, ni logging de contenido sensible. | Revisado exhaustivamente en QA. |
| 10 | **Botón de limpieza de sesión explícito** | ✅ | Existe botón "Limpiar sesión y reiniciar". | Llama a `st.session_state.clear()` + `st.rerun()`. |
| 11 | **Versión visible** | ✅ | La versión (`v0.1.1`) aparece en el header de la aplicación y dentro del reporte HTML generado. | Definida en `src/diagdata/__init__.py`. |
| 12 | **Advertencias y limitaciones presentes** | ✅ | Aparecen en múltiples lugares: banner general, pestaña de recomendaciones, reporte HTML y mensajes específicos. | Texto deliberadamente cauteloso ("exploratorio", "no debe usarse como única fuente de decisión", etc.). |
| 13 | **No se ejecuta código de ML en Fase 1** | ✅ | No hay importaciones ni llamadas a `scikit-learn`, modelos ni pipelines predictivos. | Confirmado. |
| 14 | **Separación clara entre motor e interfaz** | ✅ | Todo el análisis vive en `src/diagdata/core/`, que no tiene dependencias de Streamlit. | La interfaz solo consume el objeto `CSVAnalysisResult`. |

---

## Aspectos de Cumplimiento / Riesgo Operativo

| Aspecto | Comentario |
|--------|----------|
| **Datos sensibles** | La herramienta detecta y advierte, pero **no anonimiza**. La responsabilidad de anonimización sigue siendo del usuario. |
| **Validez regulatoria** | DiagData **no** es una herramienta de auditoría ni tiene validez ante reguladores. Es un instrumento de diagnóstico interno. |
| **Uso con datos reales** | Técnicamente posible, pero se recomienda fuertemente anonimizar o trabajar en entornos controlados antes de cargar información sensible. |
| **Almacenamiento de reportes** | Los reportes HTML que se descargan quedan bajo responsabilidad de quien los descarga. La aplicación no los almacena. |

---

## Comportamiento ante intentos de abuso (Demo Safety)

- Si el usuario intenta cargar un archivo muy grande → se rechaza con mensaje claro.
- Si intenta cargar un archivo con demasiadas columnas → se rechaza (límite duro).
- Si intenta usar la herramienta como si fuera un modelador predictivo → las recomendaciones le indican explícitamente que no corresponde.
- Si cierra la aplicación o limpia la sesión → no queda rastro de los datos cargados.

---

## Conclusión

**DiagData Fase 1 v0.1.1** cumple con los requisitos mínimos de seguridad y responsabilidad para ser utilizado en:

- Demos internas
- Presentaciones a áreas de cumplimiento y riesgo
- Evaluaciones tempranas con clientes (bajo supervisión)

No es una herramienta de "análisis automático" ni pretende reemplazar procesos de gobierno de datos establecidos.

---

*Este checklist debe revisarse antes de cada demo relevante a terceros o áreas de control.*