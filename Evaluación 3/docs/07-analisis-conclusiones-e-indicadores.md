# Etapa 6 — Análisis de Resultados, Indicadores y Conclusiónes (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Checkout revisado:** commit `025caa6a9012c1e789890106dbcdf547cd734307`. Hash por RUN no registrado; no se confirma que las ejecuciones correspondan a este commit; **Fecha de consolidación:** 2026-11-30

---

## 6.1 Resumen de resultados con trazabilidad

- Requisitos en alcance: **11** (R01-R09 y 2 transversales).
- Pruebas planificadas: **27** (P01-P27).
- Con ficha RUN: **14** (P01-P13 y P27): **9 aprobadas** y **5 parciales** tras revisar lo efectivamente registrado.
- Sin ficha RUN: **12** (P14-P25). Se marcan **No ejecutada** en la matriz porque no hay constancia verificable en esta entrega.
- P26: Etapa 3 y E19 reportan 42 aprobadas, pero falta ficha RUN con fecha/hash y salida completa adjunta; queda **Parcial**, no como ejecución trazable.
- El checkout revisado es `025caa6a9012c1e789890106dbcdf547cd734307`; los RUN históricos no registran hash individual.

## 6.2 Indicadores cuantitativos revisados

Los indicadores de ejecución se limitan a lo que puede reconstruirse desde las fichas y evidencias del expediente.

| Indicador | Cálculo | Resultado | Interpretación |
|---|---:|---:|---|
| Cobertura del diseño | 11 requisitos con criterios/pruebas asignados / 11 | **100 %** | Cobertura de planificacion, no de ejecución. |
| Ejecución con RUN trazable | 14 pruebas con ficha RUN / 27 planificadas | **51,9 %** | P26 se reporta aparte; no tiene RUN/hash/salida adjunta. |
| Aprobación en pruebas con RUN | 9 aprobadas / 14 con RUN | **64,3 %** | Cinco quedaron parciales por alcance o evidencia incompletos. |
| Requisitos completamente demostrados | 1 completo / 11 | **9,1 %** | Solo responsividad se conserva como demostrada; el resto queda parcial o sin demostrar. |

## 6.3 Matriz de conclusiones revisada

| Requisito / flujo | Conclusión | Base documental y límite principal |
|---|---|---|
| R01 / F01 | **No demostrada** | P14/P15 no tienen ficha RUN ni evidencia del filtro/fallo offline. |
| R02 / F04 | **No demostrada** | P18 no tiene evidencia de persistencia del carrito; E03 es la petición de pedido. |
| R03 / F05 | **Parcial** | P01-P04 registrados; P05 no documenta recuperación y consulta posterior. Pagos usa doble de prueba. |
| R04 / F06 | **Parcial** | P10/P11 registrados; P12 no prueba expiracion y P13 no cubre todos los rechazos/transiciones. |
| R04 / F07 | **Parcial** | RUN05 registra consultas, pero E15 es evidencia REST y P09 no documenta recuperación completa. |
| R04 / F11 | **No demostrada** | P22 no tiene RUN; RUN03 cubre P02-P04. |
| R05 / F08 | **No demostrada** | P19 no tiene RUN ni evidencia específica. |
| R06 / F02 | **No demostrada** | P16 no tiene RUN; E02 muestra login, no registro. |
| R06 / F03 | **Parcial** | E02 apoya login válido; P12 solo registra logout. P17 no tiene ficha RUN. |
| R06 / F13 | **No demostrada** | P23 no tiene RUN/evidencia de GET/PUT de perfil propio. |
| R07 / F09 | **No demostrada** | P20 no tiene RUN; E16 pertenece a P13 y no demuestra alta/baja como admin. |
| R08 / F10, F12 | **No demostrada** | P21/P23 carecen de RUN y respuestas específicas adjuntas. |
| R09 / F14 | **Parcial a nivel de servicio** | E17 se identifica como salida gRPC, pero no tiene RUN asociado ni salida adjunta. |
| Transversal: seguridad | **Parcial** | E18 se identifica como respuestas directas, pero no hay RUN ni evidencia desglosada de secretos ausentes/equivocados. |
| Transversal: responsividad | **Demostrada** | RUN07 y E20; móvil emulado en DevTools, no dispositivo físico. |

La ausencia de registro no demuestra que una prueba nunca se realizara; indica que esta entrega no permite verificarla.

## 6.4 Amenazas a la validez

1. **Doble de prueba en pagos:** no acredita interoperabilidad con un proveedor real.
2. **Emulacion móvil:** no representa un dispositivo físico ni su conectividad/teclado nativo.
3. **SQLite y loopback:** no permiten concluir sobre latencia de red ni concurrencia distribuida.
4. **gRPC:** no hay consumidor de interfaz; E17 se menciona, pero falta adjuntarla y asociarla a un RUN.
5. **Versiones y artefactos:** los RUN no registran hash de código y varias evidencias de consola/log son referencias, no archivos adjuntos. No se confirma que cada resultado pertenezca al checkout revisado.
