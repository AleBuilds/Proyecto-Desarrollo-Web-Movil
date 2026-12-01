# Etapa 6 — Análisis de resultados, indicadores y conclusiones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento
**Versión evaluada:** commit `0252a6c2da30f317cb83e5b4221d40adb8af6ee2` · **Consolidación:** 2026-11-30 · Estado: **v3, con resultados de RUN_A, RUN_B, RUN_P26 y RUN_M** (fichas y evidencias en `docs/05`).

> Las fichas históricas RUN01–RUN14 **no cuentan** (no verificables, ver `docs/05`). Todos los números de este documento salen de los RUN oficiales del commit anterior. No se suman ejecuciones de versiones distintas.

## 6.1 Resultados consolidados (sin mezclar versiones)

| RUN | Qué ejecutó | Resultado observado |
|---|---|---|
| RUN_A (18:45 -03:00) | 33 pruebas reales contra procesos y puertos reales | **33 aprobadas**, 0 fallidas, 0 bloqueadas, 0 omitidas (309,74 s) |
| RUN_B (18:53 -03:00) | Repetición independiente desde estado inicial | **33 aprobadas**, 0 fallidas, 0 bloqueadas, 0 omitidas (307,99 s) |
| RUN_P26 (19:11 -03:00) | Regresión en memoria (`tests/`) | **42 aprobadas**, 0 fallidas, 33 omitidas a propósito (son las reales de RUN_A/B) |
| RUN_M (19:10 -03:00) | P14-interfaz, P15, P18 y P27 con Chrome 158 (headless), 1366×768 y 390×844 emulado | P14, P15, P18 **aprobadas**; P27 **parcial** (INC-10) |

**Pruebas distintas (27 planificadas):** P01–P25 y P26 ejecutadas y aprobadas = **26**; P27 ejecutada con resultado **parcial** (cuenta como *no aprobada*); bloqueadas 0; no ejecutadas 0.
**Repetibilidad:** los recorridos críticos P01–P13 pasaron en RUN_A y en RUN_B; **no hubo resultados intermitentes**. Esto acredita repetibilidad básica, no disponibilidad ni confiabilidad de producción.
**Evolución respecto de la línea base (`e3935e4`, 41 pruebas en memoria):** de 41 pruebas en memoria sin servicios reales a 42 en memoria + 33 contra procesos reales en dos ejecuciones; se corrigieron INC-01 y INC-03 (producto) y INC-04…INC-09 (proceso).

## 6.2 Indicadores

| Indicador | Cálculo | Resultado | Interpretación |
|---|---|---:|---|
| Cobertura del diseño | 11 requisitos con criterios y pruebas / 11 | **100 %** | Mide planificación, no logro. |
| Ejecución del plan | 27 pruebas distintas aprobadas o fallidas (P27 parcial cuenta como ejecutada) / 27 planificadas | **100 %** (27/27) | 0 bloqueadas y 0 no ejecutadas. |
| Aprobación observada | 26 aprobadas / 27 ejecutadas | **96,3 %** | P27 parcial no se cuenta como aprobada. |
| Logro demostrado | 9 requisitos con criterios cumplidos y evidencia suficiente / 11 | **81,8 %** | R09 (gRPC) y «responsivo» son parciales y no cuentan completos. |

Los porcentajes no equivalen a probabilidad de éxito en producción. Regla de intermitencia (fijada antes): aprobada solo si pasa en todas las repeticiones — se cumplió en las pruebas repetidas (RUN_A y RUN_B).

## 6.3 Matriz de conclusiones

| Requisito / flujo | Conclusión | Pruebas, ejecuciones y evidencias | Límite de validez | Riesgo pendiente / próxima acción |
|---|---|---|---|---|
| R01 / F01 Carta | **Demostrada** en el entorno evaluado | P14 (RUN_A, RUN_B, C06a/b), P15 (C07a/b) | P15 bloquea solo `/public/menu`; Chrome headless | — |
| R02 / F04 Carrito | **Demostrada** | P18 (C08; persiste al recargar) | No se ejecutó la manipulación manual del valor | — |
| R03 / F05 Pedido y pago | **Demostrada** | P01–P05 en RUN_A y RUN_B; C01, C02; `rid` e2e-p01-… | Pagos = doble de prueba (solo contrato simulado) | **INC-02 abierta:** pedido pendiente retiene stock; el reintento no cobra |
| R04 / F06 Pedidos propios/ajenos | **Demostrada** | P10–P13 en RUN_A y RUN_B; C03, C04, C05, C09 | Sin pruebas de concurrencia | — |
| R04 / F07 Resumen GraphQL | **Demostrada** | P06–P09 en RUN_A y RUN_B; C02 | Con Orders caído devuelve `null` sin aviso explícito (observación) | Aviso explícito ante fallo de Orders |
| R04 / F11 Estados y anulación | **Demostrada solo a nivel de API** | P22 en RUN_A y RUN_B | Sin pantalla de administración | Construir pantalla |
| R05 / F08 Reservas | **Demostrada** | P19 | Interfaz de reservas no ejercitada en navegador | — |
| R06 / F02, F03 Registro y sesión | **Demostrada** | P16, P17, P12 (incl. expirada con TTL=3 s) | Entorno distinto en P12-expirada (declarado) | Renovación de sesión |
| R06 / F13 Perfil | **Demostrada solo a nivel de API** | P23 | Sin pantalla | — |
| R07 / F09 Administración de carta | **Demostrada** | P20 (baja lógica en SQLite) | — | — |
| R08 / F10 Contacto | **Demostrada** | P21 (+429) | — | — |
| R08 / F12 Mensajes | **Demostrada solo a nivel de API** | P23 | Sin pantalla | Construir pantalla |
| R09 / F14 gRPC | **Parcialmente demostrada** (nivel de servicio) | P24: stream de 4 eventos; `UNAUTHENTICATED`; `INVALID_ARGUMENT` | Analítica de demostración; sin consumidor de interfaz | Panel de analítica |
| Transversal: seguridad | **Demostrada** en el entorno evaluado | P25: 401/403 en todos los servicios privados | No es una auditoría de seguridad; sin TLS/mTLS | TLS/mTLS |
| Transversal: responsivo | **Parcialmente demostrada** | P27 (RUN_M): sin desbordamiento, hamburguesa operable, POST 201 en ambos viewports; `+/−` de 23–26×31 px < 44 px (INC-10) | Emulación, no dispositivo físico; validación y rotación no verificadas | Corregir tamaño táctil (INC-10) |

**Conclusión global.** En el commit `0252a6c`, en el entorno evaluado (un equipo Windows, procesos reales, SQLite, datos ficticios), los flujos de pedido, consulta protegida, agregación GraphQL, registro y sesión, administración de carta y rechazos de seguridad se comportaron según sus criterios en dos ejecuciones independientes, y los resultados fueron coherentes entre interfaz, respuestas, logs y bases de datos. **No se concluye** sobre rendimiento, concurrencia, interoperabilidad con un proveedor de pago real, dispositivos físicos ni disponibilidad. Quedan abiertas INC-02 (retención de stock en pedidos pendientes) e INC-10 (tamaño táctil), y las funciones F11–F14 solo están demostradas a nivel de API o de servicio.

## 6.4 Amenazas a la validez

1. **Doble de prueba en pagos:** no acredita interoperabilidad con un proveedor real.
2. **Emulación móvil** (Chrome headless, 390×844): no representa un dispositivo físico ni su teclado.
3. **SQLite y loopback, un solo equipo, datos ficticios y pequeños:** sin conclusiones de latencia, concurrencia ni disponibilidad.
4. **Observador = implementador:** las mismas personas escribieron el sistema y las pruebas; la suite real fue revisada y corregida tras fallar contra servicios reales (INC-04…INC-06).
5. **Capturas automatizadas:** el inicio de sesión de RUN_M se hace por API y las «tarjetas de red» no son el panel DevTools.
6. **gRPC:** sin consumidor de interfaz; analítica de demostración.
7. **Entornos:** ambos RUN y la regresión se ejecutaron en el mismo equipo (Python 3.12.2); el otro integrante usa 3.14.7 y no se mezclan resultados.
8. **P12-expirada** usa `SESSION_TTL=3 s` solo en esa prueba; Docker Compose nunca se ejecutó.
9. Las pruebas `test_90_ratelimit` agotan los límites de tasa del gateway real (por IP) y se ejecutan al final.
