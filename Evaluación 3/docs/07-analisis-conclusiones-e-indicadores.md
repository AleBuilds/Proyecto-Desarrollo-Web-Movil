# Etapa 6 — Análisis de resultados, indicadores y conclusiones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento
**Estado del documento:** v2 (2026-11-30), **antes del RUN oficial**. Se completará con los resultados de `scripts\ejecutar-run.ps1` sobre el commit final.

> **Por qué no hay conclusiones de logro todavía.** Las fichas RUN01–RUN07 del expediente anterior no se pueden verificar (sin hash, sin salida adjunta y con evidencias que apuntan a capturas de la Evaluación 2 fechadas 2026-11-09, anteriores a esos RUN). Según la guía, «las pruebas no ejecutadas no respaldan afirmaciones de logro». Esas fichas se conservan como **registro histórico** (no se borran) pero **no cuentan** para los indicadores. Los resultados se reconstruyen con un RUN oficial reproducible.

## 6.1 Inventario de pruebas planificadas (27)

| Tipo | Pruebas | Cantidad |
|---|---|---|
| Automatizadas contra servicios reales (`tests/e2e_real`) | P01–P14, P16, P17, P19–P25 (P14: solo la parte de API) | 23 |
| Regresión en memoria (`tests/`) | P26 | 1 |
| Manuales de navegador (`docs/09-protocolo-manual-navegador.md`) | P15, P18, P27 | 3 |

Requisitos en alcance: **11** (R01–R09 + «seguridad» y «responsivo» transversales; «regresión» es control, no requisito).

## 6.2 Ensayo previo al RUN oficial (NO es una ejecución del expediente)
Ejecutado el 2026-11-30 en una **copia aislada** del código (sin commit, base `ed4606e` más cambios locales), con el stack real iniciado desde cero:
- `tests/e2e_real`: **32 aprobadas, 1 fallida** (P02: prueba mal diseñada, INC-05). Corregida y repetida **por separado**: aprobada. No se suman como una sola muestra.
- Suite en memoria (`py -m pytest tests -q`, gateway apagado): **42 aprobadas, 33 omitidas** (las 33 son `e2e_real`, ahora visibles como omitidas).
- Uso: validar que la herramienta funciona y detectar defectos de las pruebas. **No acredita nada del sistema ante el docente.**

## 6.3 Indicadores (fórmulas fijadas antes de ejecutar)

| Indicador | Fórmula | Valor actual | Interpretación |
|---|---|---:|---|
| Cobertura del diseño | requisitos con criterios y pruebas / requisitos en alcance | **11/11 = 100 %** | Mide planificación, no logro. |
| Ejecución del plan | pruebas distintas aprobadas o fallidas / 27 | **0/27 = 0 %** (RUN oficial pendiente) | No se descuentan bloqueadas ni no ejecutadas. |
| Aprobación observada | aprobadas / ejecutadas | **no calculable** (denominador 0) | Se calculará con el RUN oficial. |
| Logro demostrado | requisitos con criterios cumplidos y evidencia suficiente / 11 | **0/11 = 0 %** (RUN oficial pendiente) | Parcial no cuenta. |

**Regla para resultados intermitentes (fijada antes):** una prueba es **aprobada** solo si pasa en **todas** sus repeticiones; si falla en alguna, se informa como intermitente y cuenta como fallida. Los recorridos críticos (P01–P13) se repiten en **dos RUN independientes** (`RUN_A`, `RUN_B`), cada uno desde estado inicial controlado.

## 6.4 Matriz de conclusiones (estado antes del RUN oficial)

| Requisito / flujo | Conclusión actual | Qué falta para concluir |
|---|---|---|
| R01 / F01 | No demostrada | RUN oficial (P14) + manual P14/P15 |
| R02 / F04 | No demostrada | Manual P18 (localStorage) |
| R03 / F05 | No demostrada | RUN P01–P05 ×2. Pagos: doble de prueba (limita a contrato simulado) |
| R04 / F06 | No demostrada | RUN P10–P13 ×2 |
| R04 / F07 | No demostrada | RUN P06–P09 ×2 |
| R04 / F11 | No demostrada | RUN P22 (solo API: sin UI) |
| R05 / F08 | No demostrada | RUN P19 |
| R06 / F02, F03, F13 | No demostrada | RUN P16, P17, P12, P23 |
| R07 / F09 | No demostrada | RUN P20 |
| R08 / F10, F12 | No demostrada | RUN P21, P23 (F12 solo API) |
| R09 / F14 | No demostrada | RUN P24 — máximo posible: «demostrada a nivel de servicio» |
| Transversal: seguridad | No demostrada | RUN P25 |
| Transversal: responsivo | No demostrada | Manual P27 con capturas propias del RUN |

Las conclusiones solo podrán ser «demostrada en el entorno evaluado» cuando exista RUN con commit, resultado observado y evidencias vinculadas.

## 6.5 Amenazas a la validez (ya conocidas)
1. **Pasarela de pagos simulada:** no acredita interoperabilidad con un proveedor real.
2. **Emulación móvil** (DevTools): no representa un dispositivo físico.
3. **SQLite, loopback y un solo equipo:** no permiten concluir sobre latencia, concurrencia ni disponibilidad de producción (no se mide rendimiento).
4. **gRPC sin consumidor de interfaz:** solo nivel de servicio; la analítica es de demostración.
5. **Observador = implementador:** las mismas personas escribieron el sistema y las pruebas.
6. **Entornos distintos entre integrantes** (Python 3.12.2 vs 3.14.7): el RUN oficial anota versión por ejecución; no se mezclan resultados de entornos distintos como una sola muestra.
7. **P12 expirada** usa `SESSION_TTL=3 s` solo durante esa prueba (entorno distinto declarado).
8. **Datos pequeños y ficticios;** `docker-compose` nunca se ejecutó.
