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
| **INC-01** | 2026-11-28 | `185eda3` | F01 Menú | Frontend enviaba nombres de plato pero backend requería IDs y campos de categoría estrictos. | Se normalizó el contrato de `/public/menu` para entregar `id`, `nombre`, `precio` (numérico) y `categoria`. | P14, P15 | **Resuelto** | Pasar a autenticación. |
| **INC-02** | 2026-11-29 | `e3935e4` | F03 Sesión | Frontend guardaba sesión en storage local; no cumplía aislamiento seguro de credenciales. | Se configuró emisión de cookie `HttpOnly` (`mediterraneo_session`) y endpoint `/auth/me` para consulta de sesión. | P17 | **Resuelto** | Proteger rutas transaccionales. |
| **INC-03** | 2026-11-29 | `e3935e4` | F05 Pedido | Frontend calculaba subtotales y enviaba precio al crear pedido, permitiendo potencial manipulación. | Orders ignora precios del cliente; consulta precios oficiales y reserva stock atómicamente en Inventory (`/inventory/reserve`). | P01, P02 | **Resuelto** | Integrar observabilidad. |
| **INC-04** | 2026-11-30 | `1bcdb42` | F05 Trazabilidad | Falta de identificador unificado para rastrear una petición desde el navegador hasta SQLite. | Implementación de middleware `X-Request-ID` (`rid`) en Gateway, propagado a Auth, Orders, Inventory y Payments. | P01, P26 | **Resuelto** | Validar agregación GraphQL. |
| **INC-05** | 2026-11-30 | `HEAD` | F07 GraphQL | Al caer el subsistema `Clients`, GraphQL fallaba con excepción no controlada en vez de degradación parcial. | Se añadió captura de error en resolver `resumenPedido` con mensaje en `avisoParcial` cuando Clients o Inventory fallan. | P06, P09 | **Resuelto** | Ejecución formal E2E. |

---

## 3.3 Verificación de Regresión
Antes de continuar a la ejecución formal de pruebas, se ejecutó la suite de regresión completa:
- `py -m pytest tests -q`
- **Resultado:** **42 aprobadas** (100% éxito, 0 fallos).
