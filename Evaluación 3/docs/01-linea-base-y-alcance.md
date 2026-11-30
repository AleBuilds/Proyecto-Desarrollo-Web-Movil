# Etapa 1 — Línea base y alcance (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento
**Documento:** v1.0 · **Fecha de redacción:** 2026-11-29 · **Autoría de esta etapa:** Silenay Sarmiento (cuarto 1 de 4; ver `04-division-del-trabajo.md`)

> Convención de identificadores: R = requisito · F = flujo · CA = criterio de aceptación · P = prueba · RUN = ejecución · E = evidencia · INC = incidencia.
> Los **R** conservan la numeración de la Evaluación 2 (`REQ-01…REQ-09` ⇒ `R01…R09`) y los servicios conservan `S01…S17` (matriz de permisos de la Evaluación 2).

---

## 1.1 Identificación y versión inicial

| Campo | Valor |
|---|---|
| Caso | 22 — Comida mediterránea «El Mediterráneo» |
| Integrantes | Alejandro Narváez · Silenay Sarmiento |
| Versión inicial (línea base) | Evaluación 2 (backend seguro completo) + Avance 1 de la Evaluación 3 (observabilidad y verificación de secretos) |
| Commit de la línea base | `e3935e4` — «observabilidad y verificacion de secretos para video de avance 1 (evaluacion 3)» |
| Frontend | v2.4: sitio responsivo (Evaluación 1) servido por el API Gateway + panel SPA (`/panel`) |
| Fecha de captura de la línea base | 2026-11-29 |
| Comprobación de la línea base | `py -m pytest tests -q` → **41 aprobadas, 0 fallidas** (74,28 s). Es una suite con transportes ASGI en memoria; **no** sustituye la validación con procesos reales (Etapa 4). |
| Cambios sin confirmar en git al registrar | 4 archivos (se espera que el equipo haga commit antes de la primera ejecución formal; ver §1.7) |

> **Regla de versionado para las ejecuciones:** toda ejecución `RUNxx` debe anotar el commit exacto. Si cambia el código, es una **versión nueva** y los resultados no se suman a los de la anterior (Etapa 6, paso 1).

## 1.2 Estado inicial de lo integrado

**Integrado y verificado (con evidencia previa, Evaluación 2 / Avance 1):**
- Gateway ↔ Auth Service (introspección con secreto propio), RBAC en gateway y en el servicio dueño.
- Pedido extremo a extremo: frontend → gateway → auth → orders → inventory (reserva atómica) → payments → SQLite, con `X-Request-ID` propagado a las 5 capas (Avance 1).
- GraphQL privado con agregación orders + inventory + clients, límite de profundidad 6 y `avisoParcial` ante falla parcial; consumido desde la pantalla de confirmación (`mediterraneo.js`, consulta `resumenPedido`).
- Verificación independiente de persistencia: `scripts/verificar_persistencia.py` (solo lectura).

**Incompleto o pendiente (registrado, no se declara como logro):**

| # | Pendiente | Efecto sobre la validación |
|---|---|---|
| L1 | No hay pantalla para cambiar estado de pedidos (S09) ni para leer mensajes de contacto (S16). Existen los endpoints. | Se validan **solo vía API**; no se pueden declarar como flujo de interfaz completo. |
| L2 | gRPC y analítica de cocina **sin pantalla ni consumidor** (R09). | Se valida a nivel de servicio; ver decisión §1.5. |
| L3 | Pasarela de pagos **simulada** (aprueba siempre). | No demuestra interoperabilidad con un proveedor real. El rechazo de pago solo se prueba por falla de comunicación, no por declinación del proveedor. |
| L4 | No hay gestor de secretos dedicado (el «proveedor» es `.env`). | No se puede afirmar integración con un gestor de secretos real; sí «verificación de secreto por componente». |
| L5 | Docker Compose **nunca se ejecutó** en el equipo de desarrollo. | El entorno reproducible verificado es el de scripts PowerShell (procesos, no contenedores). |
| L6 | Sesión de 15 min sin renovación. | La prueba de «sesión expirada» exige un TTL corto de prueba (ver P12). |
| L7 | Rate limit en memoria por proceso. | Válido para entorno de un solo proceso. |
| L8 | Sin TLS/mTLS; HTTP en loopback. | No se concluye sobre confidencialidad en red. |

## 1.3 Inventario de flujos

Pantallas: **PANxx** = pantallas de la Evaluación 2 (PAN02 menú, PAN03 producto, PAN04 carrito, PAN05 entrega, PAN06 reservas, PAN08 contacto, PAN09 confirmación, PAN10 registro/ingreso, PAN11 mis pedidos/admin). Se renombraron para no confundirlas con las pruebas **Pxx**.

Riesgo = efecto de un fallo sobre **usuarios / datos / negocio** (A alto · M medio · B bajo).
Estado inicial: **I** integrado desde frontend a servicio real · **P** parcial · **S** solo servicio (sin pantalla).

| ID | Flujo | Req. | Rol | Pantalla | Servicios y protocolo | Datos afectados | Riesgo (justificación) | Estado inicial | Resp. | Dep. externa (tipo) | CA |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F01 | Consultar carta y filtrar por categoría | R01 | Anónimo | PAN02, PAN03 | gateway → inventory · REST (`GET /public/menu`, S01) | Lectura de `products` | **B** — solo lectura; fallo = no se ve la carta | I | Alejandro | — | CA01, CA02 |
| F02 | Registrarse | R06 | Anónimo | PAN10 | gateway → auth → clients · REST (`POST /auth/register`, S02) | `identities`, `clients` (+compensación) | **M** — crea cuenta; fallo parcial deja cuenta sin perfil | I | Silenay | — | CA03, CA04 |
| F03 | Iniciar / cerrar sesión, ver sesión | R06 | Anónimo / user / admin | PAN10 | gateway → auth · REST (S03–S05), cookie HttpOnly | `sessions` | **A** — puerta de todo acceso protegido | I | Silenay | — | CA05, CA06 |
| F04 | Armar carrito | R02 | Anónimo / user | PAN04 | Navegador (`{id,cantidad}`) + `GET /public/menu` | Ninguno en servidor | **B** — sin persistencia servidor | I | Alejandro | — | CA07 |
| F05 | **Realizar pedido y pago** (delivery/retiro) | R03 | user / admin | PAN05, PAN09 | gateway → auth → orders → inventory + payments · REST (`POST /api/orders`, S06) | `orders`, `order_items`, `idempotency_records`, `products.stock`, `payments` | **A** — dinero, stock y estado del pedido | I | Silenay | Pasarela de pago (**doble de prueba**) | CA08–CA12 |
| F06 | Consultar mis pedidos / un pedido propio | R04 | user / admin | PAN11 | gateway → orders · REST (`GET /api/orders[/{id}]`, S07–S08) | Lectura de `orders` | **A** — fuga de datos de terceros | I | Alejandro | — | CA13–CA16 |
| F07 | Resumen de pedido (agregación GraphQL) | R04 | user / admin | PAN09 | gateway → graphql_gateway → orders + inventory + clients · GraphQL/HTTP (S14) | Lectura de `orders`, `products`, `clients` | **A** — expone datos personales; agregación puede mostrar datos incompletos como completos | I | Silenay | — | CA17–CA20 |
| F08 | Reservar mesa / ver reservas | R05 | user / admin | PAN06 | gateway → orders · REST (S10–S11) | `reservations` | **M** | I | Alejandro | — | CA21 |
| F09 | Administrar carta (alta/baja de plato) | R07 | admin | PAN11 | gateway → inventory · REST (S12–S13) | `products` | **A** — modifica precios oficiales | I | Alejandro | — | CA22, CA23 |
| F10 | Enviar mensaje de contacto | R08 | Anónimo | PAN08 | gateway → clients · REST (S15) | `contact_messages` | **B/M** — rate limit, datos personales | I | Silenay | — | CA24 |
| F11 | Cambiar estado de pedido / anular (devuelve stock) | R04 | admin | — (sin UI) | gateway → orders → inventory · REST (`PATCH /api/orders/{id}/status`, S09) | `orders.status`, `products.stock` | **A** — transición inválida o stock inconsistente | **S** | Alejandro | — | CA25 |
| F12 | Leer mensajes de contacto | R08 | admin | — (sin UI) | gateway → clients · REST (S16) | Lectura de `contact_messages` | **M** — datos personales | **S** | Silenay | — | CA26 |
| F13 | Perfil propio (`/api/clients/me`) | R06 | user / admin | — | gateway → clients · REST (S17) | `clients` | **M** | **S** | Silenay | — | CA27 |
| F14 | Telemetría y analítica de despacho | R09 | Servicio interno | — | grpc_server ← grpc_client · gRPC (secreto de servicio) | Memoria acotada | **B/M** | **S** | Alejandro | — | CA28 |
| F15 | Acceso directo a servicios privados (control negativo) | transversal | Cualquiera | — | Cliente → :9001–:9004, :8050, :8100 | Ninguno esperado | **A** — salto de la frontera de confianza | I | Silenay | — | CA29 |

*Los responsables propuestos reparten la ejecución entre ambos integrantes; ajústelos si lo prefieren, pero que quede un responsable por flujo.*

## 1.4 Recorridos críticos seleccionados (validación profunda)

Criterio de selección: cubrir **lectura**, **cambio persistente de estado** y **acceso protegido**, e incluir **inventory, orders, clients y payments**.

| Recorrido | Flujo | Tipo | Servicios cubiertos | Por qué es crítico |
|---|---|---|---|---|
| **RC1** | F05 Realizar pedido y pago | Cambio persistente de estado | inventory, orders, payments (+auth, gateway) | Afecta dinero y stock; es el único flujo que modifica 3 bases de datos y exige consistencia entre ellas e idempotencia. |
| **RC2** | F07 Resumen de pedido por GraphQL | Lectura agregada | orders, inventory, **clients** (+graphql, gateway) | Combina datos personales de tres sistemas; el riesgo es filtrar datos ajenos o presentar una agregación incompleta como completa. |
| **RC3** | F06 Consultar pedidos propios / ajenos y acciones por rol | Acceso protegido | orders (+auth, gateway) | Es el control de propiedad de recursos (IDOR) y de roles; un fallo expone pedidos de otros clientes. |

*Los demás flujos (F01–F04, F08–F15) **siguen en el alcance** y se validan con pruebas de menor profundidad (un éxito y un rechazo como mínimo) — ver `02-protocolo-de-pruebas.md`.*

## 1.5 Clasificación de componentes

| Componente | Puerto | Clasificación | Observación |
|---|---|---|---|
| Frontend (sitio + panel) | servido por :8000 | **Real** | |
| API Gateway | 8000 | **Real** | |
| Auth Service (`dbIdentity`) | 8100 | **Real** | |
| Inventory (`dbInventory`) | 9001 | **Real** | |
| Orders (`dbOrders`) | 9002 | **Real** | |
| Clients (`dbClients`) | 9003 | **Real** | |
| Payments (`dbPayments`) | 9004 | **Real el servicio / Doble de prueba el proveedor de pago** | El adaptador aprueba siempre. Limita las conclusiones al contrato simulado. |
| GraphQL Gateway | 8050 | **Real** | |
| Gestor de secretos | — | **Sustituto parcial** (`.env` + variables de entorno, fail-fast) | No es un gestor dedicado: no se concluye interoperabilidad con uno. |
| gRPC Delivery (analítica/telemetría) | 50051 | **Real el servicio; sin consumidor de interfaz** | Ver decisión siguiente. |
| Base de datos | — | **Real** (SQLite por servicio) | Aislamiento por archivo, no por servidor. |
| Docker Compose | — | **No ejecutado** | Declarado en L5. |
| Navegador móvil | — | **Emulación** (DevTools) | No equivale a dispositivo físico. |

**Decisión sobre analítica y gRPC (actualizada respecto de la Unidad 2):**
Se **mantiene** la decisión de la Unidad 2: gRPC aplica **solo a telemetría de despacho y analítica de cocina** (alta frecuencia, streaming), no al flujo transaccional del cliente. Para la Evaluación 3 se **incluye** como flujo F14 validado **a nivel de servicio** (resultado, error y recuperación mediante `tests/test_grpc_delivery.py` y ejecución real con procesos). **No se declara** integración desde la interfaz porque no existe consumidor en el frontend (L2): cualquier conclusión sobre «resultado visible» o «frescura» de analítica queda **no demostrada** y se informa como tal. *(Si el equipo decide construir un panel de analítica, F14 pasa a «integrado» y debe repetirse la Etapa 2 para ese flujo.)*

## 1.6 Diagrama del recorrido de las solicitudes

```mermaid
flowchart LR
  B[Navegador<br/>sitio + panel] -->|HTTP + cookie HttpOnly<br/>X-Request-ID| G[API Gateway :8000]
  G -->|POST /introspect<br/>X-Introspection-Secret| A[Auth Service :8100<br/>dbIdentity]
  G -->|RBAC + X-Internal-Secret<br/>X-Authenticated-*| O[Orders :9002<br/>dbOrders]
  G --> I[Inventory :9001<br/>dbInventory]
  G --> C[Clients :9003<br/>dbClients]
  G -->|POST /graphql| Q[GraphQL privado :8050]
  Q --> O
  Q --> I
  Q --> C
  O -->|reserve / release| I
  O -->|PAYMENTS_SERVICE_SECRET| P[Payments :9004<br/>dbPayments<br/>proveedor simulado]
  T[gRPC Delivery :50051<br/>x-service-secret] -.sin consumidor de UI.- G
  G -. nunca enruta .-x P
```

El modelo C4 completo sigue en `architecture/PlataformaComercial_Despliegue.dsl`. **Cambios de arquitectura respecto de la Evaluación 2:** ninguno funcional; solo observabilidad (logs con `rid` en las 5 capas, propagación de `X-Request-ID` a Auth y entre servicios, scripts `verificar_persistencia.py` y `reiniciar_datos_demo.py`) — motivo: poder correlacionar un clic con sus efectos (Avance 1).

## 1.7 Entorno reproducible

| Elemento | Valor |
|---|---|
| Sistema | Windows 10 + PowerShell |
| Python | 3.12.2 (lanzador `py`) |
| Dependencias | `requirements.txt` (fastapi, uvicorn, httpx, pydantic, strawberry-graphql, grpcio, grpcio-tools, pytest, psutil) — *recomendación: fijar versiones exactas con `py -m pip freeze > docs/entorno-versiones.txt` antes de la primera ejecución formal* |
| Configuración | `.env.example` (sin valores reales). `scripts\cargar-env.ps1` genera `.env` con secretos aleatorios; `.env` está en `.gitignore` |
| Migraciones / siembra | `scripts\sembrar_datos.py` (invocado por `iniciar-todo.ps1`) |
| Cuentas por rol (ficticias) | `ana` (user) · `administrador1` (admin). Una segunda cuenta `user` (`silenay`) sirve como **cuenta ajena** para las pruebas de propiedad. Las contraseñas están en el manual de video / `db_auth.py`, no en este documento |
| Inicio | `powershell -ExecutionPolicy Bypass -File scripts\iniciar-todo.ps1` (8 ventanas) → <http://127.0.0.1:8000> |
| Parada | `scripts\detener-todo.ps1` |
| **Restauración del estado inicial** | Con la plataforma **detenida**: `py scripts\reiniciar_datos_demo.py` → sin pedidos ni pagos, stock original (Hummus Especial = 50), cuentas intactas |
| Comprobación de persistencia (independiente de la UI) | `py scripts\verificar_persistencia.py` (SQLite en solo lectura) |
| Suite automática | `powershell scripts\probar-todo.ps1` o `py -m pytest tests -q` |

**Criterio para avanzar (Etapa 1):** otra persona debe poder (a) identificar qué se evaluará (§1.3–1.4), (b) iniciar la versión del commit declarado, y (c) restaurar los datos con un único comando, sin configuración conocida solo por un integrante.

**Pendientes antes de la primera ejecución formal (Etapa 4):**
1. Hacer commit de los cambios actuales y anotar el hash como «versión de ejecución».
2. Generar `docs/entorno-versiones.txt` con las versiones exactas.
3. Confirmar que existe una cuenta `user` adicional para las pruebas de recurso ajeno.
