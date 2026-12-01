# Etapa 3 — Bitácora de Integración Incremental (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Fecha:** 2026-11-30 · **Línea base:** Commit `e3935e4`

---

## 3.1 Propósito y Enfoque Incremental
La integración se construyó siguiendo una estrategia de avance por etapas acotadas:
1. **Flujo base:** Catálogo público y menú sin autenticación.
2. **Identidad:** Autenticación con cookies `HttpOnly`, introspección centralizada en Auth Service y propagación de identidad.
3. **Flujos transaccionales y de estado:** Pedidos y reservas coordinando Orders, Inventory y Payments.
4. **Agregación GraphQL:** Combinación de entidades de Orders, Inventory y Clients en una única consulta privada.
5. **Observabilidad distribuida:** Inyección y propagación de `X-Request-ID` (`rid`) en todas las capas.

---

## 3.2 Registro de Incrementos de Integración

| Incr. | Fecha | Commit / Versión | Flujo | Diferencia / Desacuerdo de Contrato Encontrada | Cambio / Adaptación Realizada | Prueba Asociada | Estado | Siguiente Acción |
|---|---|---|---|---|---|---|---|---|
| **INCR-01** | 2026-11-28 | `185eda3` | F01 Menú | Frontend enviaba nombres de plato pero backend requería IDs y campos de categoría estrictos. | Se normalizó el contrato de `/public/menu` para entregar `id`, `nombre`, `precio` (numérico) y `categoria`. | P14, P15 | **Resuelto** | Pasar a autenticación. |
| **INCR-02** | 2026-11-29 | `e3935e4` | F03 Sesión | Frontend guardaba sesión en storage local; no cumplía aislamiento seguro de credenciales. | Se configuró emisión de cookie `HttpOnly` (`session_token`) y endpoint `/auth/me` para consulta de sesión. | P17 | **Resuelto** | Proteger rutas transaccionales. |
| **INCR-03** | 2026-11-29 | `e3935e4` | F05 Pedido | Frontend calculaba subtotales y enviaba precio al crear pedido, permitiendo potencial manipulación. | Orders ignora precios del cliente; consulta precios oficiales y reserva stock atómicamente en Inventory (`/inventory/reserve`). | P01, P02 | **Resuelto** | Integrar observabilidad. |
| **INCR-04** | 2026-11-30 | `1bcdb42` | F05 Trazabilidad | Falta de identificador unificado para rastrear una petición desde el navegador hasta SQLite. | Implementación de middleware `X-Request-ID` (`rid`) en Gateway, propagado a Auth, Orders, Inventory y Payments. | P01, P26 | **Resuelto** | Validar agregación GraphQL. |
| **INCR-05** | 2026-11-30 | `02dd920`…`ed4606e` | F07 GraphQL | Al caer el subsistema `Clients`, GraphQL fallaba con excepción no controlada en vez de degradación parcial. | Se añadió captura de error en resolver `resumenPedido` con mensaje en `avisoParcial` cuando Clients o Inventory fallan. | P06, P09 | **Resuelto** | Ejecución formal E2E. |

---

## 3.3 Verificación de Regresión
Antes de continuar a la ejecución formal de pruebas, se ejecutó la suite de regresión completa:
- `py -m pytest tests -q` (suite **en memoria**, sin servicios reales).
- **Resultado reportado por el equipo:** 42 aprobadas y 12 **omitidas** (las E2E reales, por Gateway apagado). Línea base previa (commit `e3935e4`): 41 aprobadas.
- **Corrección posterior:** esa ejecución no ejercitaba los servicios reales. La suite real fue reescrita (`tests/e2e_real/`, ver §3.4) y se ejecuta con `scripts\ejecutar-run.ps1`, que **falla** (no omite) si el Gateway no está activo.

## 3.4 Incrementos de la corrección de la suite real (2026-11-30)

| Incr. | Cambio | Motivo (hallazgo de revisión) | Prueba asociada |
|---|---|---|---|
| **INCR-06** | `tests/e2e_real/` reescrita: un login por rol (fixture de sesión) y cliente que respeta los límites de tasa reales | La versión anterior hacía ~12 logins seguidos y superaba el límite de 5/min: 7 pruebas fallaban por 429/401 en un stack real | toda la suite real |
| **INCR-07** | Nombre de cookie correcto (`session_token`) | La prueba P17 buscaba `mediterraneo_session`, que no existe | P17 |
| **INCR-08** | Aserciones estrictas: P13 exige 403/200/409 exactos; P25 falla si el servicio no responde; P04 verifica 1 pedido, 1 pago y Δstock=1 | Antes aceptaban 200 o 409 y pasaban en silencio ante `ConnectError` | P04, P13, P25 |
| **INCR-09** | Pruebas nuevas P10, P12 (sin cookie, logout y expirada), P14, P16, P17, P19–P24; fallos inducidos P05 y P09 automatizados (detienen y levantan el servicio) | Solo P01–P04, P06–P08, P11, P13, P14, P17 y P25 estaban automatizadas | P05, P09, P10, P12, P16, P19–P24 |
| **INCR-10** | `scripts\ejecutar-run.ps1` y `filtrar_logs_por_rid.py`; `iniciar-todo.ps1` guarda logs si `LOG_DIR` está definido | Los RUN no registraban hash, ni logs filtrados por rid, ni salida completa | todas |
| **INCR-11** | `docs/09-protocolo-manual-navegador.md` | P15, P18 y P27 dependen del navegador y no son automatizables | P15, P18, P27 |
| **INCR-12** | `scripts\capturas_e3.py` (capturas de navegador automatizadas con Chrome/Playwright) y correcciones de `ejecutar-run.ps1` (rutas con espacios), `filtrar_logs_por_rid.py` (logs UTF-16) e `iniciar-todo.ps1` (tildes en logs) | Un primer intento de RUN_A falló porque la ruta `Evaluación 3` tiene un espacio; los logs filtrados salían vacíos; las capturas debían obtenerse sin trabajo manual | RUN_A, RUN_B, RUN_M |
