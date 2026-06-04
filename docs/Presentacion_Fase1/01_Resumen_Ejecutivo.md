# DiagData — Resumen Ejecutivo (Fase 1)

**Versión:** 0.1.1  
**Estado:** Base técnica lista para demo interna

---

## ¿Qué es DiagData?

**DiagData** es una herramienta de **diagnóstico responsable de archivos CSV** diseñada específicamente para etapas tempranas de proyectos de datos en entornos corporativos.

Su propósito no es analizar datos ni generar modelos. Su propósito es responder una pregunta mucho más básica y crítica:

> **¿Este archivo es usable? ¿Qué riesgos tiene? ¿Qué tipo de análisis tiene realmente sentido hacer con él?**

---

## El problema que resuelve

En la práctica, una cantidad importante de tiempo en proyectos de datos se pierde en las primeras semanas solo intentando entender:

- Si el archivo tiene calidad mínima para trabajar
- Si contiene datos sensibles que no deberían procesarse sin controles
- Qué tipo de análisis es realista hacer (y qué no)
- Cuáles son las limitaciones reales del dataset

Muchas veces se avanza directamente a visualizaciones o modelos sin haber hecho este diagnóstico básico, lo que genera:

- Sorpresas tardías (datos sensibles, mala calidad, imposibilidad de modelar)
- Expectativas infladas sobre lo que se puede lograr
- Riesgo reputacional y de cumplimiento

DiagData busca resolver esta etapa de forma estructurada, rápida y **defendible**.

---

## Qué entrega actualmente (Fase 1)

La herramienta genera un diagnóstico que incluye:

- **Carga segura** con validación de formato, tamaño, codificación y problemas estructurales.
- **Perfilamiento por columna** (tipo de dato, nulos, cardinalidad, valores constantes, etc.).
- **Detección de datos sensibles** con énfasis en contexto chileno (RUT válido, teléfonos, correos, campos de riesgo como *score*, *ingreso*, *cliente*, *cuenta*).
- **Puntaje de Calidad de Datos** (0-100) con explicaciones de por qué se penaliza.
- **Recomendaciones de análisis** honestas, incluyendo advertencias claras de qué **no** se debería intentar.
- **Reporte HTML autocontenido** descargable, diseñado para ser compartido internamente.

---

## Por qué es seguro para una demo corporativa

DiagData fue diseñado desde el día uno con restricciones defensivas:

- Todo el procesamiento ocurre **en memoria**.
- **No guarda** los archivos que el usuario carga.
- El dataset de demostración se **genera sintéticamente** en tiempo de ejecución.
- Tiene **límites duros** de tamaño, filas y columnas en modo demo.
- El reporte HTML es **autocontenido** (se puede abrir sin conexión).
- Todas las salidas incluyen **advertencias explícitas** sobre las limitaciones del análisis.
- La versión está visible tanto en la interfaz como en los reportes.

No promete modelos, no ejecuta algoritmos predictivos y no genera falsos sentidos de capacidad analítica.

---

## Limitaciones importantes (Fase 1)

- Es una herramienta de **diagnóstico**, no de análisis profundo ni de modelado.
- No realiza limpieza automática de datos.
- No genera visualizaciones interactivas avanzadas (eso viene en Fase 2).
- El ML está explícitamente fuera de alcance en esta versión.
- La detección de datos sensibles es heurística y puede tener falsos positivos/negativos.

---

## Público objetivo

Esta herramienta está pensada para:

- Equipos de datos que necesitan hacer una primera evaluación rápida y responsable de archivos recibidos de clientes o áreas de negocio.
- Presentaciones y demos internas donde se requiere demostrar madurez en el manejo de datos antes de proponer proyectos analíticos más ambiciosos.
- Contextos donde es importante mostrar que se entiende el riesgo de trabajar con datos sensibles o de baja calidad.

---

## Mensaje clave

> **DiagData no dice “esto se puede resolver con IA”.**  
> Dice: “Este es el estado real del archivo, estos son los riesgos que tiene, y estas son las cosas que sí y que no tienen sentido intentar hacer con él.”

Esa diferencia de enfoque es el valor principal de la herramienta.

---

*Documento preparado para uso interno. Versión Fase 1 v0.1.1*