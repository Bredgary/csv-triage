# Propuesta Técnica - Fase 2: Análisis Exploratorio Visual (MVP)

**Versión:** 0.2.0 (ajustada)  
**Nombre interno:** Fase 2 - Visual EDA MVP  
**Estado:** Ajustada según feedback - Lista para implementación MVP  
**Fecha de última revisión:** [Insertar fecha]

**Nota importante:** Esta es la versión final ajustada según feedback de seguridad. Con estos cambios, se aprueba el paso a implementación del MVP de Fase 2.

---

## 1. Objetivo de Fase 2

Entregar capacidades de **análisis exploratorio visual** que permitan al usuario entender mejor la distribución, relaciones y problemas de un dataset, manteniendo en todo momento el enfoque responsable y defensivo de DiagData.

El objetivo no es "impresionar con muchos gráficos", sino **generar insights útiles y seguros** que complementen el diagnóstico de Fase 1.

---

## 2. Alcance y No-Alcance

### Dentro del alcance (MVP visual)

- Visualizaciones descriptivas puras (sin modelado).
- Gráficos que ayuden a identificar problemas de calidad, distribuciones y relaciones.
- Integración con el flujo actual de análisis.
- Posibilidad de incluir algunos gráficos en el reporte HTML.

### Fuera del alcance (explícitamente)

- Cualquier forma de Machine Learning, clustering o predicción.
- Generación automática de insights en lenguaje natural.
- Transformaciones o limpieza de datos.
- Comparaciones entre múltiples archivos.
- Exportación de imágenes individuales (solo a través del reporte completo por ahora).

---

## 3. Arquitectura y Separación de Responsabilidades

### Principio fundamental

Mantener estrictamente la separación actual:

- **`src/diagdata/core/`** → Lógica pura, sin dependencias de Streamlit ni de UI.
- **`app/`** → Solo presentación y orquestación de componentes.

### Módulos nuevos propuestos (ajustados)

Se crearán los siguientes módulos, respetando estrictamente la separación y la regla de **no persistir DataFrames**:

- `src/diagdata/core/visual_data.py` (nuevo)
  - Responsable de generar **agregados seguros y testeables**.
  - Funciones como: `compute_histogram_bins()`, `compute_boxplot_stats()`, `compute_null_summary()`, `compute_correlation_matrix()`, `compute_top_category_counts()`, `compute_temporal_aggregates()`, etc.
  - **Nunca** retorna DataFrames crudos ni los almacena.
  - Recibe `CSVAnalysisResult` + DataFrame efímero solo durante la ejecución de la función.
  - Convierte inmediatamente los datos en agregados (bins, conteos, estadísticas, matrices, etc.).

- `app/visual_components.py` (nuevo)
  - Recibe los agregados producidos por `core/visual_data.py`.
  - Renderiza las visualizaciones usando Plotly + Streamlit.
  - Maneja toggles de visualización y presentación.

**Regla obligatoria de Fase 2:**
- **No se permite** almacenar DataFrames (ni completos ni muestreados) en `st.session_state` ni dentro de `CSVAnalysisResult`.
- Cualquier DataFrame necesario para cálculos visuales debe ser efímero y descartado inmediatamente después de generar los agregados.

### Flujo propuesto (ajustado)

1. `app/main.py` obtiene el análisis actual desde `st.session_state["current_analysis"]` (solo metadatos + `CSVAnalysisResult`).
2. Si es necesario, carga el DataFrame de forma **efímera** (solo en memoria durante esa ejecución).
3. Llama a funciones de `core/visual_data.py` pasando el DataFrame efímero + el `CSVAnalysisResult`.
4. `core/visual_data.py` genera agregados seguros y descarta el DataFrame inmediatamente.
5. Los agregados se pasan a `app/visual_components.py`, que renderiza con `st.plotly_chart()`.
6. El DataFrame efímero nunca se guarda en session_state ni se asocia al análisis persistido.

---

## 4. Gráficos Aprobados para MVP de Fase 2

Se aprueba el siguiente conjunto mínimo viable, priorizando seguridad y agregación:

### Gráficos incluidos en el MVP

- **Histogramas + Boxplots** (variables numéricas)
- **Resumen / Mapa de valores nulos**
- **Matriz de correlación** (variables numéricas)
- **Conteo de categorías Top N** (variables categóricas)
- **Serie temporal agregada** (si existen columnas de fecha)

### Gráficos y funcionalidades explícitamente excluidas del MVP de Fase 2

- Scatter plots, Pairplots y Violin plots
- Cualquier forma de Machine Learning, clustering o predicciones
- Exportación de gráficos como imágenes (Kaleido)

Estos elementos quedan fuera del alcance de esta iteración.

**Razón de exclusión:** Estos gráficos tienen alto riesgo de exponer puntos individuales o combinaciones de valores sensibles. Se evaluarán en una iteración posterior (Fase 2.1 o superior) bajo controles más estrictos.

**Enfoque general:** Todos los gráficos del MVP deben construirse a partir de **agregados seguros** (histogram_bins, boxplot_stats, null_summary, correlation_matrix, category_counts, temporal_aggregates), nunca a partir de datos fila a fila.

---

## 5. Estrategia de Protección de Datos Sensibles (Reforzada)

Esta es una regla **no negociable** de Fase 2:

### Regla obligatoria

**Una columna detectada como sensible (según `result.sensitive_findings`) NO puede aparecer con valores reales en:**

- Ejes de gráficos
- Tooltips
- Títulos
- Leyendas
- Categorías
- Cualquier etiqueta visible

**Solo se permiten:**
- Agregados (conteos, porcentajes, bins, estadísticas)
- Valores completamente enmascarados (ej: `XX.XXX.XXX-X`, `j***@***.cl`)

Esta regla aplica tanto a la interfaz de Streamlit como a cualquier contenido que se incorpore al reporte HTML.

**Implementación recomendada:**
- `core/visual_data.py` debe consultar `sensitive_findings` antes de generar cualquier agregado.
- Si una columna es sensible, las funciones deben forzar agregación o enmascarado automáticamente (sin opción de bypass en el MVP).

---

## 6. Límites de Performance y Sampling

Se definirán límites claros para evitar que la herramienta se vuelva lenta o peligrosa con datasets grandes:

- **Sampling por defecto**:
  - Para histogramas y boxplots: máximo 15.000–20.000 puntos.
  - Para series temporales: muestreo inteligente o agregación temporal.
  - Para matriz de correlación: sin límite (es barata).

- **Límite de columnas**:
  - Matriz de correlación: máximo 25 columnas numéricas (se tomarán las más relevantes).

- **Advertencias automáticas**:
  - Si el dataset tiene > 100.000 filas → mostrar advertencia de que se está trabajando con muestra.
  - Si hay > 40 columnas numéricas → sugerir selección manual.

- **Implementación**:
  - El sampling (cuando sea necesario) debe ocurrir preferentemente dentro de `core/visual_data.py` al generar agregados, no en la capa de Streamlit.

---

## 7. Integración con el Reporte HTML (MVP)

**Para el MVP de Fase 2:**

- El reporte HTML **no incluirá imágenes de gráficos** ni dependerá de Kaleido.
- Solo se permitirán **resúmenes agregados textuales** generados por `core/visual_data.py`.
- Ejemplo de lo que sí puede ir: “Se detectaron 3 columnas con >40% de nulos”, “La variable X presenta distribución sesgada con 12% de outliers”, etc.
- La inclusión de imágenes de gráficos se evaluará (si corresponde) en una iteración posterior (Fase 2.1+).

---

## 8. Estructura de Módulos Aprobada

Se adopta la siguiente división (según feedback):

```
src/diagdata/
├── core/
│   ├── visual_data.py            # ← Nuevo (generación de agregados seguros)
│   ├── models.py
│   ├── analyze.py
│   └── ...
├── app/
│   ├── main.py
│   ├── visual_components.py      # ← Nuevo (renderizado con Plotly/Streamlit)
│   └── components/
└── ...
```

**Responsabilidades:**

- `core/visual_data.py`:
  - Genera agregados seguros (`histogram_bins`, `boxplot_stats`, `null_summary`, `correlation_matrix`, `top_category_counts`, `temporal_aggregates`, etc.).
  - Es testeable de forma unitaria.
  - Nunca persiste ni retorna datos fila a fila.

- `app/visual_components.py`:
  - Recibe agregados desde `core/visual_data.py`.
  - Renderiza visualizaciones usando Plotly + Streamlit.
  - Maneja controles de visualización.

- `report.py` (existente):
  - Podrá incorporar resúmenes agregados textuales generados por `visual_data.py`.
  - No se agregarán imágenes de gráficos en el MVP de Fase 2.

---

## 9. Criterios de Cierre de Fase 2 (Reforzados)

Para dar por cerrada Fase 2, se deben cumplir **obligatoriamente** los siguientes criterios:

- **Ningún gráfico expone valores reales de columnas sensibles** (ni en ejes, tooltips, leyendas ni categorías).
- Cambiar de análisis (demo o archivo nuevo) **limpia completamente** las visualizaciones anteriores.
- No queda ningún gráfico ni reporte visual asociado a un análisis anterior después de cargar uno nuevo.
- Todos los gráficos se construyen exclusivamente a partir de agregados seguros generados por `core/visual_data.py`.
- El DataFrame (cuando se usa) es siempre efímero y nunca se persiste en session_state.
- El código mantiene estricta separación entre `core/` y `app/`.

---

## 10. Riesgos Identificados y Decisiones Técnicas

| Riesgo | Probabilidad | Impacto | Mitigación propuesta |
|--------|--------------|---------|----------------------|
| Gráficos lentos con datasets grandes | Alta | Media | Sampling agresivo + advertencias |
| Exposición accidental de datos sensibles | Media | Alta | Revisión obligatoria de tooltips y ejes + tests visuales |
| Complejidad excesiva de la UI | Media | Media | Mantener interfaz simple (pestañas o secciones claras) |
| Dependencia fuerte de Plotly | Baja | Media | Plotly queda aislado en `app/visual_components.py`. `core/visual_data.py` solo genera agregados seguros (sin Plotly). |
| Reporte HTML muy pesado si se agregan muchas imágenes | Baja (en MVP) | Baja | En MVP de Fase 2 no se incluirán imágenes de gráficos en el reporte. Solo resúmenes textuales agregados. |

---

## 11. Preguntas Abiertas para Revisión (Fase 2.1 y posteriores)

1. ¿Incluimos scatter plots, pairplots o violin plots en una iteración futura bajo controles más estrictos?
2. ¿Evaluamos exportación de gráficos como imágenes al reporte HTML en Fase 2.1?
3. ¿Permitimos al usuario controlar el nivel de muestreo?
5. ¿Qué nivel de interactividad queremos ofrecer (zoom, selección de puntos, etc.)?

---

## 12. Próximos Pasos Sugeridos

1. Revisión de esta propuesta (mañana).
2. Ajustes según feedback.
3. Definición del alcance mínimo viable de Fase 2 (MVP visual).
4. Inicio de implementación (solo después de aprobación de la propuesta).

---

**Documento limpio y aprobado.**

Todos los puntos de inconsistencia solicitados han sido corregidos:
- Referencias a scatter/pairplot eliminadas de performance.
- `core/visual_data.py` usado consistentemente para agregados.
- Plotly correctamente ubicado en `app/visual_components.py`.
- Reporte HTML MVP limitado a resúmenes textuales agregados (sin imágenes/Kaleido).
- MVP de gráficos claramente definido y reafirmado.
- Exclusiones (scatter, pairplot, violin, ML, clustering, predicciones) explícitas.

**Estado:** Lista para comenzar implementación del MVP de Fase 2 Visual.