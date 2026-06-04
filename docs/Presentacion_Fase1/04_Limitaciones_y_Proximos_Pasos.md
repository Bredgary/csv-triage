# Limitaciones Conocidas y Próximos Pasos Recomendados

**Fase 1 — v0.1.1**

---

## Limitaciones Actuales (Honestas)

### 1. Alcance funcional
- DiagData **no realiza limpieza** de datos. Solo diagnostica.
- No genera transformaciones recomendadas automáticamente.
- No produce visualizaciones exploratorias avanzadas (eso se abordará en Fase 2).
- **No incluye machine learning** de ningún tipo (ni baseline). Esto es intencional en esta versión.

### 2. Detección de datos sensibles
- Es un detector **heurístico** basado en patrones y nombres de columna.
- Puede generar falsos positivos (especialmente en columnas de identificadores internos que siguen formato similar a RUT).
- Puede generar falsos negativos si los datos sensibles están ofuscados, codificados o en columnas con nombres muy genéricos.
- No realiza anonimización ni pseudonimización.

### 3. Perfilamiento y calidad
- La inferencia de tipos es pragmática pero no infalible (especialmente con fechas en formatos mixtos).
- El Data Quality Score es una heurística útil para demo, pero **no es un estándar de medición de calidad de datos**.
- No detecta inconsistencias semánticas complejas (ej: edades negativas, montos incoherentes entre columnas, etc.).

### 4. Volumen y performance
- En modo demo existen límites duros de tamaño. Archivos muy grandes requieren trabajar fuera del modo demo o con muestreo previo.
- El análisis de archivos muy anchos (> 60 columnas) puede volverse menos útil visualmente.

### 5. Naturaleza del análisis
- Todo el output es **exploratorio**.
- No tiene validez como auditoría, informe pericial ni insumo regulatorio.
- Las recomendaciones de análisis son de alto nivel y no reemplazan el juicio de un data scientist o analista experimentado.

### 6. Aspectos técnicos
- La herramienta depende de que el usuario ejecute la aplicación localmente o en un entorno controlado.
- Actualmente no existe versión web multiusuario ni integración con sistemas corporativos (y no está en el roadmap inmediato).

---

## Qué DiagData **NO** es (importante para posicionamiento)

- No es una herramienta de **Data Profiling** industrial (como Great Expectations, YData, etc.).
- No es un **AutoML** ni un asistente de modelado.
- No es un sistema de **gobierno de datos**.
- No es una solución de **anonimización**.
- No es un reemplazo de procesos de **calidad de datos** establecidos por el área de TI o Data Governance.

---

## Próximos Pasos Recomendados (Roadmap tentativo)

### Fase 2 — Análisis Exploratorio Visual (Próxima)
**Objetivo:** Agregar valor visual sin salir del enfoque responsable.

Incluir:
- Distribuciones de variables numéricas (histogramas + boxplots)
- Conteo de categorías (barras)
- Mapa de valores nulos (heatmap)
- Matriz de correlación (solo numéricas)
- Análisis temporal básico (si existen columnas de fecha)
- Relaciones entre variables (scatter plots controlados)

**Regla de oro de Fase 2:** Ningún gráfico debe sugerir que se está haciendo modelado predictivo.

### Fase 3 — ML Baseline con Humildad (Posterior)
Solo si se decide avanzar:
- Clasificación y regresión simples con métricas honestas.
- Comparación explícita contra modelos dummy / baseline triviales.
- Muchas más advertencias de riesgo de fuga, desbalance, dimensionalidad, etc.
- Clustering básico (K-Means + PCA) con interpretación cautelosa.

### Mejoras horizontales deseables (sin orden específico)
- Mejor soporte para formatos de fecha latinos.
- Capacidad de exportar también a PDF (además de HTML).
- Posibilidad de definir reglas de negocio personalizadas para detección de sensibles.
- Logging estructurado de ejecuciones (sin exponer datos).
- Versión empaquetada (PyInstaller o similar) para facilitar demos sin entorno Python.

---

## Recomendación de Priorización

1. **Primero consolidar Fase 1** (lo que acabamos de hacer).
2. **Luego Fase 2 visual** (alto impacto perceptual con bajo riesgo de sobrepromesa).
3. **Evaluar si realmente se necesita Fase 3 (ML)** o si con un buen diagnóstico + visualizaciones responsables ya se logra el objetivo de diferenciación.

En muchos contextos corporativos (especialmente banca, seguros, retail grande), una herramienta que **evita** que se hagan análisis irresponsables genera más valor que una que facilita hacerlos más rápido.

---

## Mensaje final recomendado

> "DiagData no busca ser la herramienta más poderosa. Busca ser una de las pocas que dice la verdad sobre el estado de los datos antes de que se invierta tiempo y reputación en analizarlos."

---

*Documento para uso interno. Sujeto a actualización según feedback de demos.*