Kiro, Aiden comparó el ifrs9.py con el legacy y me pasó estas observaciones. Te las comparto con las posibles causas y las soluciones que plantea, para conocer tu opinión.

Son diferencias identificadas por lectura del código y ejemplos numéricos. Todavía no está medido cuántas filas reales explica cada una.

1. Disponible estatal de KEEST/KEESU en stage 3

En calculo_prov_cae, las ramas que asignan PROV_DISP_ESTADO_CFWL y PROV_DISP_ESTADO_SFWL para KEEST/KEESU no restringen el stage.

Según los procedimientos p_Calcula_Prov_CAE_Brasil_CFWL y p_Calcula_Prov_CAE_Brasil_SFWL, ese componente se asigna para esos modelos solamente en stages 1 y 2. En stage 3 permanece NULL desde p_clasificador y aporta cero al total mediante ISNULL.

En Python puede calcularse un valor positivo y sumarse a la provisión disponible.

Como ejemplo sintético:
- Modelo KEEST, stage 3.
- PCAM=0.1, PDES=0.1, PEGR=0.8.
- DISP_ESTADO=1000000.
- CCF_DISPONIBLE=0.0239.
- PD_LFT_IND=0.0054.
- LGD_IND=0.3316.

Python calcula 42.796296 y, después del truncamiento, deja 42. El legacy deja el componente NULL, que aporta cero.

La solución que plantea Aiden sería restringir esas dos ramas a stages 1 y 2, conservando el valor previo cuando la asignación SQL no corresponde.

Esto podría contribuir a diferencias en PROV_DISP_CFWL y PROV_DISP_SFWL. No está demostrado que sea la explicación del caso de 169 pesos del resumen.

2. Decimales que reaparecen en el ajuste de individuales

En ajuste_individuales se copian PROV, PROV_DISP y PROV_GASTO a las seis columnas calculadas de provisión, tanto CFWL como SFWL, mediante coalesce pero sin conversión explícita a entero.

En el legacy, esas seis columnas destino son BIGINT desde p_clasificador. El UPDATE de p_Ajuste_Individuales convierte el importe al almacenarlo.

En Python las fuentes son double y las asignaciones pueden conservar sus fracciones. Para un cliente que califica, un PROV de 100.99 termina en 100 en el legacy y puede quedar en 100.99 en Python.

El truncamiento de componentes CAE no alcanza a corregirlo porque ajuste_individuales se ejecuta después de calculo_prov_cae.

La propuesta sería reproducir la conversión al tipo destino en esas seis asignaciones, con truncamiento hacia cero. También importa el tipo que termina teniendo la expresión when/otherwise: una columna inicialmente long puede pasar a double al recibir una expresión de ese tipo.

Esto podría contribuir a diferencias fraccionarias de IND o NY cuando se active ese ajuste. No está demostrado que explique todas las diferencias de esas carteras.

3. Orden de EAD, LGD y LGD_SEM_CENARIO en el reporte RB

En reporte_generacion_tabla_rb_brazil, Aiden encontró dos diferencias relacionadas.

La primera es que Python calcula LGD_SEM_CENARIO con el EAD inicial, mientras que el SQL corrige previamente EAD y LGD para determinados CAE stage 3.

La segunda está en el bloque cae_lgd_alta. Python cambia LGD y después reutiliza una condición que depende de esa misma LGD para actualizar LGD_SEM_CENARIO. Si la nueva LGD baja a 1 o menos, la condición puede dejar de cumplirse y la segunda actualización se omite.

El UPDATE final del SQL asigna ambas LGD sobre el conjunto de filas seleccionado antes de esas asignaciones.

Ejemplo sintético:
- CAE, stage 3.
- EAD inicial=100.
- DISPONIBLE=300.
- PROV_RB=150.
- PROV_RB_SFWL=60.

Siguiendo el legacy:
- EAD=300.
- LGD=0.5.
- LGD_SEM_CENARIO=0.2.

Siguiendo el orden actual del Python puede quedar:
- EAD=300.
- LGD=0.5.
- LGD_SEM_CENARIO=0.6.

La solución propuesta sería reproducir la secuencia completa de p_Generacion_Tabla_RB_Brazil, incluida la corrección temprana de EAD. Para el UPDATE que modifica ambas LGD, la condición tendría que conservar el estado previo que utiliza el SQL.

Aiden considera que congelar solamente el predicado al final podría ser insuficiente si antes ya se calculó la LGD sin escenario con otro EAD.

Este punto podría explicar diferencias de LGD_SEM_CENARIO y de las provisiones posteriores que dependen de ella.

4. PD_BLENDED de CAE stage 3 con provisión cero

Python inicializa PD_BLENDED_RB=1 para todos los stage 3. Después recalcula la PD de CAE solamente cuando PD_BLENDED_RB es NULL, por lo que esos stage 3 quedan fuera.

En el SQL existe un UPDATE para CAE con:

CASE WHEN PD_BLENDED IS NULL THEN ... END

Como no tiene ELSE, ese UPDATE puede dejar NULL un valor que antes era 1. Luego otro UPDATE vuelve a calcularlo y puede activar el ajuste de PD cero.

Ejemplo sintético:
- CAE, stage 3.
- EAD=0.
- PROV_RB=0.
- PROV_CFWL=0.
- PD_FWL=1.
- Pesos BAS=0.5, OPT=0.25 y PES=0.25.

Siguiendo toda la secuencia legacy, PD_BLENDED termina en 0.375.
En el Python actual queda en 1.

La solución que plantea Aiden sería reproducir la secuencia de asignaciones de PD_BLENDED para CAE, incluidos los casos con provisión cero.

Hay una particularidad importante: PD_BAS, PD_OPT y PD_PES sí terminan en 1 para stage 3 en el SQL. La diferencia señalada corresponde al blended, no implica cambiar automáticamente las tres PD por escenario.

Esto podría propagarse a RATING y a cálculos que utilicen PD_BLENDED, aunque todavía no se ha relacionado con las filas concretas del diagnóstico.

5. Propagación de NULL en componentes CAE

En los auxiliares de calculo_prov_cae se aplica coalesce a cero de forma general a entradas como:
- SALDO_DEUDOR y DISP_DEUDOR.
- PDES, PCAM y PEGR.
- PD_FWL y PD_SFWL.

El legacy aplica ISNULL en algunas expresiones específicas, pero no en todas.

Por ejemplo, si PCAM es NULL en una suma de productos, la expresión SQL puede quedar NULL. Python sustituye ese PCAM por cero y puede conservar una suma positiva proveniente de los otros términos.

La propuesta sería reproducir el tratamiento de NULL de cada expresión y componente, según modelo y stage, en vez de resolver todos los nulos a cero desde los auxiliares.

Parte del impacto podría ser solamente NULL frente a cero, pero en otras expresiones podría cambiar el importe. También depende de si nuestras entradas reales contienen esos nulos.

6. Diferencias millonarias de IND

Aiden sí encontró implementada la regla de cliente grande en el bloque cliente_grande de reporte_generacion_tabla_rb_brazil:

- Agregación IND por RUT.
- Saldo superior a 1000000000.
- MAX(CLASIF) entre C1 y C6.
- PROV_RB y PROV_RB_SFWL a partir de PROV + PROV_DISP.
- Reestimación de ambas LGD.
- Aplicación exterior por RUT.

Por eso no plantea agregar nuevamente esa regla.

Para los casos del RUT 61704000, operaciones 60592579 y 60606982, todavía no tiene una causa demostrada de las diferencias grandes.

Su hipótesis de trabajo es que la primera divergencia podría estar en los importes de origen, la activación efectiva de la regla, la LGD resultante o el cruce posterior con Delta.

Los campos relevantes serían SALDOPUNTA, DISPONIBLE, GASTO, ULTXCO, PROV, PROV_DISP, saldo agregado del cliente, clasificación máxima, PROV_RB, EAD, LGD, PD, deuda y SECUENCIA.

La relación aproximada de los importes del resumen no alcanza por sí sola para identificar la causa.

7. Posibles pérdidas de datos en PRM600

load_prm600 conserva MEF600 y MCO600 sin normalizarlos, y _boletas_c1446e les aplica cast directo a double antes del filtro >0.

Si esas columnas llegan con coma decimal, el cast no interpreta correctamente el importe y puede dejar registros fuera del filtro.

La solución posible sería aplicar a esas dos medidas el tratamiento decimal es-CL que ya usamos, conservando el valor original para detectar pérdidas de conversión.

El mecanismo está en el código, pero su incidencia depende del formato real de los archivos actuales. Podría afectar las boletas C1446E y sus ajustes posteriores en MMC.

8. Llaves de PRT801 que pueden quedar NULL

leer_csv_s3 aplica _bigint_o_nulo a RUT801, y load_prt801 lo aplica a NGA801.

Ese parser acepta enteros escritos como dígitos, pero rechaza representaciones como "426512.0" y notación científica. Una normalización posterior no recupera una llave que ya se convirtió en NULL.

La solución posible sería conservar el texto original y normalizar las representaciones enteras exactas antes del parser, sin pasar los identificadores por double.

Para valores científicos también importa si el archivo original conserva todos los dígitos; una precisión perdida durante el export no puede reconstruirse.

Esto podría afectar los cruces de garantías y la asignación de pisos mínimos. Todavía falta relacionarlo con los valores reales de los insumos.

9. Diferencias de representación en las claves de cruce

Aiden vio que algunos cruces de standby, LC, COMEX y NY usan _llave_texto, que conserva ceros iniciales, mientras Delta utiliza _llave_contrato para normalizar identificadores enteros.

Si el join SQL hacía una comparación numérica, "000123" y "123" podían coincidir allí y no hacerlo en una comparación textual.

La solución posible sería utilizar una llave auxiliar numérica exacta en los cruces donde esa sea la semántica del SQL, manteniendo el identificador publicado.

No es una causa demostrada de las 60 marcas standby, las 4 LC ni los 8 casos COMEX del resumen; depende de los tipos SQL y de las claves reales.

10. Las tres filas con SECUENCIA ambigua

El Python detecta múltiples coincidencias y puede conservar NULL. El UPDATE FROM del legacy, cuando tiene varias coincidencias fuente, no define una selección estable.

Por eso, aunque ambas implementaciones reciban los mismos candidatos, pueden terminar con resultados distintos.

Aiden no propone resolverlo con MAX, MIN o FIRST arbitrariamente, porque eso podría esconder la diferencia sin reproducir la elección de Nelson.

Parece un punto cuya solución depende de conocer los candidatos, la salida concreta de Nelson o una regla de selección explícita.

Cosas que Aiden considera bien encaminadas

El truncamiento de cada componente CAE antes de recomponer los totales está implementado y no propone revertirlo.

También encontró presentes o alineados:
- La regla IND de cliente grande.
- El tratamiento decimal de NY y OPE_ACT.
- La corrección del ISNULL externo de EAD.
- El segundo término sin CCF en disponible deudor KEEST/KEESU stage 3.
- La precedencia de OR USADO IS NULL en CCF.
- Las asimetrías SFWL de MMC_NY y NOTA_NY.
- El orden de carga del factor LGD que reproduce el legacy.

Me interesa saber cómo ves estas observaciones: cuáles te hacen sentido, si alguna interpretación del SQL está equivocada o incompleta, y si las soluciones propuestas te parecen adecuadas o ves una alternativa mejor.
