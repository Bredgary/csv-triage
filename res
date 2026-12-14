RESUMEN DE ESTADO: HOMOLOGACION IFRS9 / PD_ORIG (cierre 2608) CONTRA EL LEGACY DE NELSON
Fecha: 2026-12-14. IFRS9.py en version v13 (cambios aplicados, corrida pendiente).
Convencion: MEDIDO = visto en un log. INFERIDO = leido del codigo o deducido, sin confirmar.

======================================================================
1. QUE ES LO QUE ESTAMOS COMPARANDO
======================================================================
Reproducir en Glue/PySpark (IFRS9.py y PD_ORIG.py) las tablas que genera el proceso
legacy de SQL Server que ejecuta Nelson Munoz: el modelo (TB_MODELO_BRASIL) y los reportes
MMC_CHILE, MMC_NY, NOTA_CHILE y NOTA_NY. Se compara fila a fila y columna a columna contra
los archivos que Nelson comparte (carpeta IFRS9/IFRS9/comparacion/).

======================================================================
2. LO LOGRADO (MEDIDO)
======================================================================
2.1 Stage (clasificacion) del modelo
 - Antes: 2.158 diferencias de stage contra Nelson. Ahora: 0.
 - TB_MODELO_BRASIL: 1.457.401 filas en cada lado, todas cruzan por (RUT, NUMOPE, CARTERA).
 - STAGE, STAGE_PER, NUMOPE_NOMIG, PD_ORIG_NM, MTOGREAL, CHAR_GARANTIA, LGD, FLAG_GTIA y
   LICITACION son identicas. 89 de 108 columnas comunes son identicas (corrida v10).
 - La corrida v11 y v12 no movio el modelo: siguen 126.737 filas con alguna diferencia
   (sobre todo CAE, ver seccion 3).

2.2 Causas ya corregidas en IFRS9.py / PD_ORIG.py
 v6  El acumulado de PD de originacion sale del TB_PD_ORIG historico de Nelson (hasta 2607),
     no del RB de julio. Eso explicaba las 2.158 diferencias.
 v7  PERIODO>2101 sobre T_DEU_CONS: resuelve la ambiguedad de NUMOPE_NOMIG.
 v8-v9-v10 Texto con coma decimal ("5,55E-2", "76470965937,00") convertido a double daba
     NULL. Se corrigio con _double_coma en varios loaders (modelo, OPE_ACT, NY, GARANPRIMA).
     Tambien MTOGREAL/MTOGFINA de IND y CHAR_GARANTIA (queda NULL, no 0).
 v11 MMC_CHILE tenia 133.856 filas menos que Nelson. El cruce con TP_MODELO_RB_CH comparaba
     texto y TP_NCON viene con ceros a la izquierda ("00005549046502954688"). Ahora se cruza
     por numero. Resultado: 2.044.740 filas de Nelson cruzan con las nuestras (nos sobran 3).
 v12 (a) EAD y PROV_RB quedaban NULL en 296.065 filas (CON_NR, HIVIV, FGCOM, CON_RE) por
         falta del ISNULL externo del legacy en el calculo de EAD. Corregido.
     (b) PD_BLENDED de CAE stage 1 y 2 ahora sale de ROUND(PROV_RB/EAD,6), como en Nelson
         (medido: 122.890 de 122.890 filas con PROV_CFWL distinto de cero coinciden).
     Efecto medido: MMC_CHILE pasa de 430.832 a 127.530 filas con diferencia; RATING de
     125.090 a 39 filas distintas; NOTA_CHILE de 124.314 a 96.646.
 v13 (aplicado, SIN ejecutar) CAE: los componentes de la provision se truncan a entero (como
     Nelson) y el total es la suma de enteros. Medido en el diagnostico previo: nuestros
     componentes salian siempre +1 contra Nelson (64.917 filas en PROV_DEUDOR_CFWL, 65.895 en
     PROV_ESTADO_CFWL, 49 en PROV_IES_CFWL, 855 en PROV_DISP_DEUDOR_CFWL).

2.3 Entrega a Nelson
 - 14 CSV con nombre legacy generados, validados y subidos a SharePoint. 13 estan OK en
   contenido. TP_MODELO_ITAU_PD_IFRS_2608 tenia notacion cientifica (rompe la carga en SQL):
   el exportador de PD_ORIG ya la convierte, falta REEXPORTARLO y subirlo (ver 4.1).

======================================================================
3. LO QUE FALTA / NO CUADRA (estado antes de correr v13)
======================================================================
Cifras de la ultima medicion (v12, 2026-12-14). Muchas deberian caer con v13.

3.1 MMC_CHILE: 127.530 filas con diferencia de 2.044.740
 A. Provision CAE 1 a 3 pesos sobre Nelson (PROV_CFWL 115.770 filas, PROV_RB 117.656).
    Arrastra PD_BLENDED (22.045), PD_BAS (10.457), PD_OPT/PES (4.258), RATING (39) y
    PROV_DELTA_EFECT de CAE. CAUSA MEDIDA: Nelson trunca cada componente. Corregido en v13,
    pendiente de verificar.
 B. PROV_DISP_CFWL / PROV_DISP_SFWL: ~3.700 filas, diferencia hasta 169 pesos.
    En el modelo son 2.607 filas. Por modelo: KECED stage 1 (1.056), KEEST (670), KEDES (324),
    KECCC (220), KEESU (163), KEESP (74)... CAUSA NO CONOCIDA. Es distinta del truncado.
    Ejemplo: Nelson 384.734 vs nuestro 384.903 (RUT 15513137).
 C. PROV_DELTA_EFECT 78.382 filas, diferencia maxima 17,6 millones.
    Una parte (CAE) debiera caer al corregir A. Otra parte es IND: RUT 61704000, NUMOPE
    60592579: Nelson 115,98 M vs nuestro 133,6 M; NUMOPE 60606982: 79,29 M vs 91,33 M.
    Relacion ~0,87. CAUSA NO CONOCIDA (INFERIDO: regla de "cliente grande" de IND en la
    generacion de TB_MODELO_RB, que usa PROV+PROV_DISP en vez del calculo normal).
 D. PD_SEM_CENARIO 21.703 filas (max 0,09). Ejemplo CAE, SECUENCIA 9:
    Nelson 0,113345 vs nuestro 0,023427. CAUSA NO CONOCIDA. INFERIDO: depende de
    PROV_SFWL (afectado por A) y de la regla PD_REF cuando la PD queda en 0.
 E. PROV_DELTA_CTGTE y variantes (~2.300 filas, max 8,3 millones) y 3 filas con nulos.
 F. LGD y LGD_SEM_CENARIO: 403 filas, diferencia hasta 0,99999. CAUSA NO CONOCIDA.
 G. COMEX (LGD_COMEX, PROV_DELTA_EFECT_COMEX): 8 filas, diferencia hasta 2,4 millones.
 H. 3 filas que existen solo en nuestro lado: IND, RUT 61704000, CONTADOR 2, SECUENCIA nula.
    En Nelson el mismo contrato tiene SECUENCIA con valor. Nuestro cruce 2 encuentra varios
    valores distintos y deja nulo; SQL Server toma uno al azar. Dan las diferencias gigantes
    de EAD_DELTA_EFECT (16.707 millones) y EAD_EFECT (157 millones). Son solo 3 filas.
 I. MARCA_STANDBY (60 filas) y MARCA_LC (4): nuestro lado nulo donde Nelson tiene valor.
 J. Columna extra nuestra: CRUCE_DELTA_ACREDITACION (auditoria; Nelson no la tiene).

3.2 NOTA_CHILE: 96.646 filas con diferencia de 1.457.149 (mismas filas que Nelson).
    Son las mismas columnas de provision. Se espera que baje junto con 3.1-A.

3.3 MMC_NY y NOTA_NY: 252 filas cada uno, mismas filas que Nelson; 235 y 214 con diferencia.
    Diferencias pequenas de IND/NY: CCF_DISPONIBLE 182, PROV 161 (hasta 0,99), PROV_DISP 60,
    GRUPO_EC 3, MADURACION 467 (nulos), PROV_DISP_ESTADO 15 (nulos). No analizado todavia.

3.4 TB_MODELO_BRASIL (modelo): 126.737 filas con diferencia de 1.457.401.
    CAE aporta 126.025; IND 712. Mismo origen que 3.1-A y 3.1-B.
    Nuestro modelo tiene 5 columnas extra de auditoria que Nelson no tiene:
    MAPPING_CONFLICTO, MARCA_ALTA_PROVISIONAL, PD_ORIG_ESTADO, CURA_STAGE, INGRESO.
    Falta decidir si se quitan de los CSV que se entregan.

======================================================================
4. PENDIENTES DE ACCION (ORDEN SUGERIDO)
======================================================================
 1. Reexportar solo TP_MODELO_ITAU_PD_IFRS (parametro --SOLO tp_modelo_itau_pd_ifrs),
    validar con diagnostico_csv_exportados.py (esperado: 14 OK, 0 con notacion cientifica),
    subir a SharePoint y avisar a Nelson. Quitar --SOLO del job despues.
 2. Correr IFRS9 v13 y verificar que el log arranque con
    version=v13_cae_componentes_truncados.
 3. Correr diagnostico_columnas_nelson.py (modelo) y diagnostico_reportes_nelson.py (MMC y NOTA).
    Comparar contra los numeros de la seccion 3.
 4. Investigar lo que quede, en este orden de impacto: 3.1-B (169 pesos), 3.1-C (IND),
    3.1-D (PD_SEM_CENARIO), 3.1-F (LGD), 3.3 (NY), 3.1-H (3 filas).
 5. Decidir con Nelson: (a) si exige cuadre al peso en todo; (b) que hacer con las columnas
    extra de auditoria en los CSV; (c) la regla de SECUENCIA cuando el cruce 2 es ambiguo.
 6. Riesgo no revisado: _double_coma en loaders PRT801, PRM600, PRM595, CONTINGENTE_COMEX y
    T_DEU_CONS (DIASMORA), que alimentan MMC y NOTA.
 7. Tras validacion de Nelson: pase a produccion y parametrizacion de rutas (hoy hardcodeadas
    por ser un smoke).

======================================================================
5. COMO RETOMAR
======================================================================
 - Estado tecnico completo: CONTEXTO_TRASPASO.md, secciones 11 a 21 (leer la 19 primero).
 - Diagnosticos vigentes (solo lectura, correr en Glue; cada uno tiene prefijo de log propio):
   diagnostico_columnas_nelson.py (DIAG_COL), diagnostico_reportes_nelson.py (DIAG_REP),
   diagnostico_mmc_chile_causas.py (DIAG_CAUSA), diagnostico_cae_pd.py (DIAG_CAE),
   diagnostico_cae_prov.py (DIAG_PROV), diagnostico_csv_exportados.py (DIAG_CSV).
 - Regla de trabajo: separar lo medido de lo inferido; pedir confirmacion antes de cambiar
   IFRS9.py o PD_ORIG.py; no afirmar exito sin ver un log.
