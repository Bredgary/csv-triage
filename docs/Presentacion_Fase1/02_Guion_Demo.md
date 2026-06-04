# Guion de Demo — DiagData Fase 1 (3 a 5 minutos)

**Duración objetivo:** 4 minutos  
**Dataset:** Siempre usar el botón de generación sintética en memoria  
**Público objetivo:** Interno (gerencia, compliance, áreas de datos, posible cliente en etapa muy temprana)

---

## Estructura recomendada

| Tiempo | Sección | Objetivo principal |
|--------|--------|---------------------|
| 0:00 – 0:30 | Introducción + contexto | Posicionar la herramienta |
| 0:30 – 1:10 | Carga del dataset sintético | Demostrar que todo es controlado y sintético |
| 1:10 – 2:20 | Calidad de datos + perfilamiento | Mostrar valor práctico + humildad |
| 2:20 – 3:10 | Detección de datos sensibles | El punto más importante para contexto corporativo |
| 3:10 – 4:00 | Recomendaciones + Limitaciones | Diferenciador clave (responsabilidad) |
| 4:00 – 4:30 | Preguntas / Cierre | Dejar claro qué es y qué no es |

---

## Guion detallado (versión hablada sugerida)

### 0:00 – 0:30 | Apertura

**Qué decir:**

"Lo que vamos a ver hoy no es una herramienta de análisis de datos ni de machine learning. Es una herramienta de **diagnóstico previo**.

En muchos proyectos, especialmente cuando recibimos archivos de áreas de negocio o de clientes, perdemos las primeras semanas solo tratando de entender si el archivo sirve, qué riesgos tiene y qué es razonable intentar hacer con él.

DiagData busca hacer esa etapa de forma estructurada, rápida y, sobre todo, responsable."

---

### 0:30 – 1:10 | Carga del dataset de demostración

**Acción:**
- Hacer clic en **"Generar y cargar dataset demo Chile (clientes)"**

**Qué decir:**

"Para esta demostración vamos a usar un dataset que se genera completamente en memoria. No estamos leyendo ningún archivo con datos reales ni guardándolo en ningún lado.

Este dataset simula información de clientes con algunos problemas intencionales que son muy comunes en la realidad: RUTs, nulos, duplicados, columnas de riesgo, etc."

**Punto clave a enfatizar:**
"Todo lo que vean a continuación ocurre en memoria. Al cerrar la sesión o presionar 'Limpiar sesión', no queda rastro."

---

### 1:10 – 2:20 | Calidad de Datos y Perfilamiento

**Acciones:**
- Ir a la pestaña **"Calidad de Datos"**
- Mostrar el puntaje (normalmente bajo-media por diseño)
- Revisar 2-3 deducciones (duplicados, nulos, sensibles, columnas constantes)

**Qué decir:**

"Acá pueden ver el Data Quality Score. No es un número mágico. Es la suma de problemas concretos que la herramienta encontró.

Por ejemplo: detectó duplicados exactos, columnas con muchos nulos, y una columna que es completamente constante. Todo esto resta puntos de forma explicada.

El objetivo no es que el puntaje sea alto. El objetivo es que quede claro por qué el archivo tiene problemas antes de que alguien intente usarlo para algo serio."

**Recomendación de tono:** Ser honesto y casi autocrítico. Esto genera mucha credibilidad.

---

### 2:20 – 3:10 | Detección de Datos Sensibles (momento más importante)

**Acciones:**
- Ir a la pestaña **"Datos Sensibles"**
- Mostrar los hallazgos (RUT, teléfono, email, score_riesgo, etc.)

**Qué decir:**

"Este es probablemente el punto más relevante en un contexto como el nuestro.

La herramienta busca patrones de datos sensibles. En este caso detectó RUTs válidos (con dígito verificador correcto), teléfonos chilenos, correos y columnas cuyo nombre o contenido sugieren información de riesgo o ingreso.

El mensaje que entrega es deliberadamente cauteloso:
'Para demo se recomienda anonimizar antes de procesar.'

No bloquea el uso, pero obliga a que la persona que está presentando tenga que explicar qué va a hacer con esa información."

**Punto de énfasis:**
"Esto es mucho más útil que una herramienta que 'encuentra todo' y luego uno queda expuesto porque no advirtió los riesgos."

---

### 3:10 – 4:00 | Recomendaciones y Limitaciones (el diferenciador)

**Acciones:**
- Ir a la pestaña **"Recomendaciones"**
- Mostrar tanto las recomendaciones positivas como las negativas (las más importantes)

**Qué decir:**

"Aquí es donde la herramienta se diferencia de la mayoría de soluciones de 'análisis automático'.

No solo dice qué se puede hacer. También dice qué **no** se recomienda hacer y por qué.

Por ejemplo:
- Señala que hay columnas que parecen identificadores y que nunca deberían usarse como variables predictoras.
- Indica que el volumen de filas es insuficiente para ciertos tipos de modelado.
- Advierte sobre riesgo de fuga de información si se usan variables que parecen provenir del 'futuro'.

Y al final del análisis siempre aparecen las limitaciones generales:
- Esto es exploratorio.
- No reemplaza validación humana.
- No debe usarse como única fuente de decisión.

Esto último es lo que más valoran los equipos de compliance y riesgo cuando ven la herramienta."

---

### 4:00 – 4:30 | Cierre

**Qué decir:**

"Resumiendo: DiagData no promete resolver el problema de datos. Lo que hace es decirte, de forma estructurada y defendible, cuál es el estado real del archivo y qué riesgos y limitaciones tiene antes de que inviertas tiempo y recursos en analizarlo."

**Opcional (muy efectivo):**
"Si quieren, podemos generar el reporte HTML ahora mismo. Es autocontenido y se puede abrir sin internet. Es lo que normalmente uno dejaría como evidencia de este diagnóstico."

---

## Preguntas difíciles que pueden aparecer y respuestas recomendadas

| Pregunta | Respuesta sugerida |
|---------|---------------------|
| ¿Esto reemplaza a un data scientist? | No. Es una herramienta de apoyo en la etapa de entendimiento inicial. El juicio humano sigue siendo necesario. |
| ¿Puedo usarlo con datos reales de clientes? | Técnicamente sí, pero la recomendación fuerte es anonimizar primero si el archivo contiene datos sensibles. |
| ¿Por qué el puntaje de calidad es tan bajo en el demo? | Porque el dataset fue diseñado intencionalmente con problemas comunes para que se vea el valor de la herramienta. |
| ¿Tienen planeado agregar machine learning? | Sí, pero como línea base y con las mismas restricciones de humildad que ven aquí. No es el foco actual. |
| ¿Esto sirve para auditoría? | No. Es un diagnóstico exploratorio. No tiene validez regulatoria ni de auditoría formal. |

---

**Consejo final de tono:**
La mayor fuerza de esta demo no está en mostrar lo que la herramienta encuentra, sino en mostrar **lo que decide no prometer**. Esa madurez suele ser lo que más impacto genera.

---

*Guion preparado para uso interno. Versión Fase 1 v0.1.1*