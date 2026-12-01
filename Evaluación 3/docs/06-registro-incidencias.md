# Etapa 5 — Registro de incidencias y correcciones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento
**Revisión:** v3 (2026-11-30, tras RUN_A y RUN_B). Sustituye al registro anterior, que contenía afirmaciones sin respaldo (ver §5.4).

> **Regla de este registro:** una incidencia pasa a «Cerrada» solo cuando existe una **nueva ejecución con evidencia** (RUN, commit y salida adjunta). Una prueba en memoria o una lectura del código sirve para confirmar la **causa**, no para cerrar. Los RUN oficiales RUN_A y RUN_B (commit `0252a6c`) ya existen; el estado de cada incidencia se actualiza con ellos.

## 5.1 Incidencias del producto

### INC-01 — `resumenPedido` omitía en silencio los datos del cliente cuando Clients fallaba
| Campo | Contenido |
|---|---|
| Origen | Revisión del código de `graphql_gateway/schema.py` en el commit `185eda3` (bloque `except Exception: pass` al llamar a Clients). **No existe una ejecución previa registrada** del síntoma (el registro anterior hablaba de un «error 500»: no está respaldado y se retira). |
| Síntoma real | Si Clients no respondía, el resumen se entregaba **sin cliente y sin ningún aviso**: parecía completo y válido (riesgo que pide expresamente la guía, Etapa 3 paso 5). |
| Impacto | Medio. Información incompleta presentada como completa. |
| Causa | **Confirmada por lectura del código:** la excepción se descartaba y no se alimentaba `avisoParcial`. |
| Corrección | `graphql_gateway/schema.py`: se agrega «Datos de cliente no disponibles temporalmente.» a `avisoParcial` (commit `025caa6`). |
| Verificación disponible | En memoria: `tests/test_graphql_aggregation.py`. Real: `test_p09_clients_caido_aviso_parcial_y_recuperacion` (detiene Clients, exige `avisoParcial` con «cliente», levanta Clients y exige respuesta completa). `test_p09_clients_caido_aviso_parcial_y_recuperacion` **aprobada en RUN_A (18:45) y RUN_B (18:53)** con el commit `0252a6c`. |
| Estado | **Cerrada y verificada** (RUN_A y RUN_B). |

### INC-02 — Pedido `pending` retiene stock indefinidamente cuando Payments falla
| Campo | Contenido |
|---|---|
| Origen | Escenario P05 (CA12). Ensayo 2026-11-30: con Payments detenido el pedido queda `pending`, 0 pagos y stock reservado. |
| Impacto | Medio: unidades retenidas sin pago hasta que un administrador anule el pedido. No se declara pagado nada que no lo esté. |
| Causa | **Confirmada como decisión de diseño:** no existe vencimiento automático de reservas ni reintento de cobro programado. |
| Tratamiento | **Limitación declarada, no corregida.** Mitigación manual: `PATCH /api/orders/{id}/status` con `cancelled` devuelve el stock (lo verifican `test_p22…` y `test_p05…`, que anula el pedido pendiente y exige el stock inicial). El efecto del reintento con la misma clave se **registra como observación** en la evidencia de P05. |
| Evidencia de RUN_A y RUN_B | P05 aprobada en ambos: con Payments detenido el pedido responde 201 `pending`, 0 pagos y stock reservado (41); el reintento con la misma clave sigue `pending` y sin pago; la anulación por admin restituyó el stock. |
| Estado | **Abierta (limitación conocida, confirmada con evidencia).** Riesgo pendiente: pedidos abandonados; acción futura: TTL de reserva. |

### INC-03 — GraphQL revelaba la existencia de pedidos ajenos
| Campo | Contenido |
|---|---|
| Origen | Revisión de CA18 contra `schema.py` (commit `185eda3`): un pedido ajeno provocaba `PermissionError` y uno inexistente devolvía `null`; la diferencia permitía averiguar qué IDs existen. |
| Impacto | Medio/alto: enumeración de pedidos de otros clientes. |
| Causa | **Confirmada por lectura del código** (ramas distintas para 403 y 404). |
| Corrección | `schema.py`: el 403 devuelve `None`, igual que un pedido inexistente (commit `ed4606e`). |
| Verificación disponible | En memoria: `test_resumen_de_pedido_ajeno_no_filtra_datos`. Real: `test_p07…` exige respuesta idéntica para ajeno e inexistente y que `admin` sí acceda. `test_p07_pedido_ajeno_es_indistinguible_de_inexistente_y_admin_accede` **aprobada en RUN_A y RUN_B** (commit `0252a6c`). |
| Estado | **Cerrada y verificada** (RUN_A y RUN_B). |

## 5.2 Incidencias del propio proceso de validación (hallazgos de la revisión del 2026-11-30)

| ID | Hallazgo | Evidencia de origen | Causa | Corrección (incremento) | Estado |
|---|---|---|---|---|---|
| INC-04 | La suite real fallaba 7 pruebas al ejecutarse contra servicios reales | Ejecución de revisión con el stack real: `7 failed, 47 passed` | (a) buscaba la cookie `mediterraneo_session`, pero es `session_token`; (b) ~12 logins seguidos superaban el límite real de 5/min ⇒ 429 ⇒ 401 en cascada | INCR-06, INCR-07: un login por rol, cliente con presupuesto de tasa, cookie correcta | **Cerrada**: 33/33 en RUN_A y RUN_B |
| INC-05 | P02 no podía generar un 409 real | Ensayo: `422 less_than_equal 20` (el contrato limita cada ítem a 20 u. y el stock inicial es 50) | Prueba mal diseñada | Plato de prueba con `stock=3` y pedido de 4; se comprueba además el 422 del límite | **Cerrada**: P02 aprobada en RUN_A y RUN_B |
| INC-06 | Aserciones débiles y omisión silenciosa | Suite anterior: P13 aceptaba 200 o 409; P25 pasaba ante `ConnectError`; P04 no verificaba stock; 12 pruebas omitidas sin avisar | Aserciones permisivas | INCR-08; `E2E_REAL_OBLIGATORIO=1` hace que el runner **falle** si el gateway no responde | **Cerrada**: RUN_A y RUN_B corrieron las 33 sin omitir |
| INC-07 | Documentación afirmaba resultados no respaldados | Contradicciones entre `06` anterior, `05` y la matriz (ver §5.4) | Redacción previa a la ejecución | Esta revisión | **Corregida** |
| INC-08 | RUN sin hash, sin salida completa y sin logs por rid | `05`: «Hash por RUN no registrado» | Falta de herramienta | INCR-10: `ejecutar-run.ps1` registra commit, entorno, salida, JUnit, persistencia y logs filtrados por rid | **Cerrada**: RUN_A y RUN_B dejaron commit, salida, JUnit, persistencia y logs por rid |
| INC-09 | Bases SQLite versionadas con datos de pruebas anteriores | `git status`: `.sqlite` modificados con pedidos de prueba | Commit tras ejecutar | Restauradas con `reiniciar_datos_demo.py` (0 pedidos, stock 50); el runner las restaura al terminar | **Corregida**; repetir antes del commit final (`git restore` de los `.sqlite`) |

## 5.2b Incidencia detectada en las ejecuciones oficiales

### INC-10 — Botones del carrito demasiado pequeños para uso táctil en móvil
| Campo | Contenido |
|---|---|
| Origen | RUN_M (19:10 -03:00), prueba P27, medición con `capturas_e3.py` (`ficha-capturas.json` → `p27`). Capturas C11 (móvil) y `P27-escritorio-carrito.png`. |
| Síntoma | En el carrito, los botones `−` y `+` miden 23×31 y 26×31 px y el de eliminar 24×32 px, **iguales en escritorio y en móvil**; la lista de verificación (`docs/09`) exige ≥ 44 px de área táctil. Los botones «Continuar a la Entrega» y «Confirmar Pedido y Pagar» sí cumplen (60–84 px de alto). |
| Impacto | Bajo/medio: usabilidad en móvil (pulsaciones erróneas); **no afecta** a la integración, el backend ni los datos. |
| Causa | **Hipótesis (no confirmada):** botones pequeños de Bootstrap sin tamaño mínimo táctil en `style.css`/`carrito.html`. |
| Corrección | **No aplicada.** Se declara como limitación y se deja P27 como **Parcial**; no se relaja el criterio. Propuesta: `min-width/min-height: 44px` en los controles de cantidad. |
| Estado | **Abierta.** Efecto sobre las conclusiones: el requisito «responsivo» queda *parcialmente demostrado*. |

## 5.3 Controles negativos y búsqueda de fallos

Los controles negativos están **automatizados** y se ejecutan con la suite real: credenciales inválidas (P17), escalada de rol por registro (P16), IDOR REST y GraphQL (P11, P07), roles sin permiso (P13), acceso directo a servicios privados y secreto equivocado (P25), límites de tasa (P16, P17, P21), sesión inexistente, cerrada y expirada (P12), fallo de Payments, Inventory, Clients y Orders (P05, P09). **Resultado oficial:** aprobados en RUN_A y RUN_B (33/33 cada uno, commit `0252a6c`).

## 5.4 Correcciones de contenido respecto de la versión anterior
- Se retiró «P22: aprobada, stock 48→50» como resultado de ejecución: la matriz indicaba que P22 no tenía RUN. Ahora lo respalda una prueba concreta, pendiente de RUN oficial.
- Se retiró la afirmación de que los controles de §5.3 «se ejecutaron» (P16 y P25 no tenían evidencia).
- INC-01 se reescribió: el defecto era la omisión silenciosa, no un «error 500»; la prueba citada como corrección era de Inventory, no de Clients.
- La corrección de privacidad de GraphQL (ahora INC-03) no tenía incidencia propia.
