# Evaluación 3 — Integración frontend–backend y validación basada en evidencias · Caso 22 «El Mediterráneo»

| | |
|---|---|
 Desarrollo Web y Móvil — Evaluación 3 
| **Caso de negocio** | **22. Comida mediterránea «El Mediterráneo»** |
| **Integrantes** | Alejandro Narváez · Silenay Sarmiento |
| **Producto evaluado** | Aplicación integrada (frontend v2.4 + API Gateway, Auth, Inventory, Orders, Clients, Payments, GraphQL y gRPC) **y** expediente verificable de su validación |
| **Versión evaluada** | Commit del RUN oficial: `0252a6c2da30f317cb83e5b4221d40adb8af6ee2` (línea base: `e3935e4`) |
| **Fecha de entrega** | `⏳ por comunicar por el docente` |

> **Cómo leer este informe.** Cada afirmación sigue la cadena *requisito → criterio → prueba → ejecución → evidencia → conclusión*. Todos los resultados salen de los RUN oficiales del commit `0252a6c` (fichas y evidencias en `docs/05` y `docs/evidencias/`). Las fichas históricas RUN01–RUN14 no cuentan.

## Índice
0. [Cómo ejecutarlo](#0-cómo-ejecutarlo) · 1. [Caso y alcance](#1-caso-y-alcance) · 2. [Línea base](#2-línea-base) · 3. [Criterios y protocolos](#3-criterios-y-protocolos-de-prueba) · 4. [Estrategia incremental](#4-estrategia-incremental) · 5. [Resultados](#5-resultados-de-las-ejecuciones) · 6. [Incidencias y correcciones](#6-incidencias-y-correcciones) · 7. [Indicadores](#7-indicadores) · 8. [Conclusiones](#8-conclusiones-por-flujo-y-global) · 9. [Componentes condicionales y limitaciones](#9-componentes-condicionales-limitaciones-y-amenazas-a-la-validez) · 10. [Contribuciones](#10-bitácora-y-contribuciones) · 11. [Capturas](#11-capturas-de-pantalla) · 12. [Entregables y control final](#12-entregables-y-control-final)

---

## 0. Cómo ejecutarlo

**Requisitos:** Windows + PowerShell, Python 3.12+ (usa `python` o el lanzador `py`).

```powershell
pip install -r requirements.txt                              # dependencias (versiones usadas: docs\entorno-versiones.txt)
powershell scripts\iniciar-todo.ps1                          # genera .env con secretos aleatorios, siembra datos y levanta los 8 procesos
# → http://127.0.0.1:8000  (sitio)      http://127.0.0.1:8000/panel  (registro, pedidos, administración)
py scripts\reiniciar_datos_demo.py                           # estado inicial controlado (plataforma DETENIDA): 0 pedidos, stock Hummus = 50
py scripts\verificar_persistencia.py                         # lectura independiente (solo lectura) de las bases SQLite
powershell scripts\detener-todo.ps1
```

**Ejecución formal de la validación (un RUN completo, ~6 min):**
```powershell
git add -A ; git commit -m "version evaluada"                # un RUN formal exige árbol limpio (o -PermitirCambios, que queda anotado)
powershell -ExecutionPolicy Bypass -File scripts\ejecutar-run.ps1 -Run RUN_A
powershell -ExecutionPolicy Bypass -File scripts\ejecutar-run.ps1 -Run RUN_B   # segunda ejecución independiente (repetibilidad)
```
El script restaura los datos, inicia los servicios guardando sus logs, corre `tests\e2e_real` contra los **procesos reales** (falla si el Gateway no responde, no omite) y guarda en `docs\evidencias\<RUN>\`: `ficha-entorno.json` (commit, fecha, entorno), `salida-pytest.txt`, `resultado-junit.xml`, `evidencias.jsonl` (X-Request-ID y estado HTTP por prueba), `persistencia-final.txt`, `logs\` y `logs_por_rid\`. Las pruebas de navegador (P15, P18, P27) se hacen con [`docs/09-protocolo-manual-navegador.md`](docs/09-protocolo-manual-navegador.md).

* **Secretos:** `.env` no se versiona ni se entrega; no hay valores por defecto (los servicios no arrancan sin ellos).
* **Cuentas ficticias:** `ana` (user), `silenay` (user, usada como cuenta **ajena**), `administrador1` (admin). Las contraseñas están en el manual del video y en `auth_service/db_auth.py`, no en este informe.
* **Suite en memoria (regresión):** `py -m pytest tests -q` (no necesita servicios; las pruebas reales aparecen como *omitidas*).
* **Pruebas de navegador:** `py scripts\capturas_e3.py` (Chrome automatizado) o a mano con `docs/09`.

### Estructura
```
Evaluación 3/
├─ gateway/ auth_service/ graphql_gateway/ services/{inventory,orders,clients,payments,delivery_telemetry}/
├─ tests/                  suite en memoria (41+1) · tests/e2e_real/  suite contra servicios reales (33 pruebas)
├─ scripts/                iniciar · detener · reiniciar_datos_demo · verificar_persistencia · ejecutar-run · filtrar_logs_por_rid
├─ architecture/PlataformaComercial_Despliegue.dsl     modelo C4 (Structurizr DSL)
└─ docs/  01 línea base · 02 protocolo · 03 matriz (.csv) · 04 bitácora · 05 ejecuciones · 06 incidencias
          07 indicadores · 08 defensa · 09 protocolo manual · 10 guía de capturas · evidencias/<RUN>/ · img/
```

---

## 1. Caso y alcance

Integración completa del frontend responsivo de la Evaluación 1 con el backend seguro de la Evaluación 2, **con componentes reales** (API Gateway, Auth Service, gestor de secretos por entorno, GraphQL privado y los subsistemas privados `inventory`, `orders`, `clients` y `payments`; gRPC para telemetría y analítica de despacho). El objetivo no es solo que funcione, sino **poder demostrar** qué flujos funcionan de extremo a extremo, bajo qué condiciones, con qué límites y con qué evidencias.

### Inventario de flujos y riesgo

| ID | Flujo | Req. | Rol | Servicios | Riesgo | Estado inicial | Pruebas |
|---|---|---|---|---|---|---|---|
| F01 | Consultar carta y filtrar | R01 | Anónimo | gateway→inventory | Bajo | Integrado | P14, P15 |
| F02 | Registrarse | R06 | Anónimo | gateway→auth→clients | Medio | Integrado | P16 |
| F03 | Ingresar / salir / sesión | R06 | Todos | gateway→auth | **Alto** | Integrado | P17, P12 |
| F04 | Carrito | R02 | Anónimo/user | navegador + menú | Bajo | Integrado | P18 |
| **F05** | **Realizar pedido y pago** | R03 | user/admin | gateway→auth→orders→inventory+payments | **Alto** | Integrado | **P01–P05** |
| **F06** | **Consultar pedidos propios/ajenos** | R04 | user/admin | gateway→orders | **Alto** | Integrado | **P10–P13** |
| **F07** | **Resumen de pedido (GraphQL)** | R04 | user/admin | gateway→graphql→orders+inventory+clients | **Alto** | Integrado | **P06–P09** |
| F08 | Reservar mesa | R05 | user/admin | gateway→orders | Medio | Integrado | P19 |
| F09 | Administrar carta | R07 | admin | gateway→inventory | **Alto** | Integrado | P20 |
| F10 | Enviar contacto | R08 | Anónimo | gateway→clients | Bajo/Medio | Integrado | P21 |
| F11 | Cambiar estado / anular pedido | R04 | admin | gateway→orders→inventory | **Alto** | Solo API (sin pantalla) | P22 |
| F12 | Leer mensajes de contacto | R08 | admin | gateway→clients | Medio | Solo API (sin pantalla) | P23 |
| F13 | Perfil propio | R06 | user/admin | gateway→clients | Medio | Solo API (sin pantalla) | P23 |
| F14 | Telemetría/analítica de despacho | R09 | Servicio interno | gRPC | Bajo/Medio | Solo servicio (sin pantalla) | P24 |
| F15 | Acceso directo a servicios privados (control negativo) | Seguridad | Cualquiera | puertos 9001–9004, 8050 | **Alto** | Integrado | P25 |

**Recorridos críticos (validación profunda):** **RC1** = F05 (cambio persistente de estado; inventory + orders + payments) · **RC2** = F07 (lectura agregada; orders + inventory + clients) · **RC3** = F06 (acceso protegido; orders). Cada uno tiene un escenario de éxito, uno de rechazo y uno de límite o recuperación. Detalle y justificación en [`docs/01-linea-base-y-alcance.md`](docs/01-linea-base-y-alcance.md).

---

## 2. Línea base

| Elemento | Estado |
|---|---|
| Código base | Evaluación 2 + Avance 1 (observabilidad, `X-Request-ID` en las 5 capas, `verificar_persistencia.py`) — commit `e3935e4` |
| Verificación inicial | 41 pruebas en memoria aprobadas (2026-11-29, Python 3.12.2) |
| Integrado | pedido de extremo a extremo, GraphQL desde la confirmación, sesión por cookie `HttpOnly`, RBAC en gateway y en el servicio dueño |
| Incompleto | sin pantalla para F11–F14; analítica gRPC sin consumidor; sin gestor de secretos dedicado; Docker Compose nunca ejecutado |

```mermaid
flowchart LR
  B[Navegador<br/>sitio + panel] -->|HTTP + cookie HttpOnly<br/>X-Request-ID| G[API Gateway :8000]
  G -->|POST /introspect<br/>X-Introspection-Secret| A[Auth Service :8100<br/>dbIdentity]
  G -->|RBAC + X-Internal-Secret| O[Orders :9002<br/>dbOrders]
  G --> I[Inventory :9001<br/>dbInventory]
  G --> C[Clients :9003<br/>dbClients]
  G -->|POST /graphql| Q[GraphQL privado :8050]
  Q --> O & I & C
  O -->|reserve / release| I
  O -->|PAYMENTS_SERVICE_SECRET| P[Payments :9004<br/>proveedor simulado]
  T[gRPC Delivery :50051] -.sin consumidor de UI.- G
  G -. nunca enruta .-x P
```

**Clasificación de componentes:** reales — frontend, gateway, auth, inventory, orders, clients, payments (servicio), GraphQL, gRPC (servicio) y las 5 bases SQLite · **doble de prueba** — el proveedor de pago (aprueba siempre; limita las conclusiones al contrato simulado) · **sustituto parcial** — el gestor de secretos (`.env` + variables, fail-fast) · **emulación** — navegador móvil · **no ejecutado** — Docker Compose.
**Decisión sobre analítica y gRPC:** se mantiene la decisión de la Evaluación 2 (aplica solo a telemetría de despacho y analítica de cocina, no al flujo transaccional); se valida **a nivel de servicio** y no se concluye nada sobre «resultado visible» o «frescura» en la interfaz.
**Cambios de arquitectura:** ninguno funcional. Solo observabilidad (logs con `rid` y propagación de `X-Request-ID`) para correlacionar un clic con sus efectos.

---

## 3. Criterios y protocolos de prueba

Los criterios (**CA01–CA30**) y las fichas (**P01–P27**) se fijaron **antes** de ejecutar y se versionan en [`docs/02-protocolo-de-pruebas.md`](docs/02-protocolo-de-pruebas.md) (v1.3; el control de cambios registra que ningún criterio se modificó para convertir un fallo en aprobado). Cada ficha define precondiciones, procedimiento, resultado esperado, verificación y restauración.

| Recorrido | Prueba | Escenario | Criterio | Resultado esperado (resumen) |
|---|---|---|---|---|
| RC1 · F05 | P01 | Éxito | CA08 | 201 `confirmed`; total = 2×precio oficial; 1 pago `approved`; stock −2; persiste en nueva sesión |
| | P02 | Rechazo | CA09 | Stock insuficiente ⇒ 409; 0 pedidos, 0 pagos, stock intacto |
| | P03 | Rechazo | CA10 | Sin sesión 401; delivery sin dirección 400; sin efectos |
| | P04 | Límite | CA11 | Misma `X-Idempotency-Key` ⇒ mismo pedido; 1 pago; stock descontado una vez |
| | P05 | Recuperación | CA12 | Con Payments caído: `pending`, 0 pagos, nunca «pagado»; sin duplicados al recuperar |
| RC2 · F07 | P06 | Éxito | CA17 | GraphQL = REST = SQLite (estado, total, ítems, cliente) |
| | P07 | Rechazo | CA18 | Pedido ajeno **indistinguible** de inexistente; admin sí accede |
| | P08 | Límite | CA19 | Profundidad 7 ⇒ 400; profundidad 6 no se rechaza por el límite |
| | P09 | Recuperación | CA20 | Con Inventory/Clients caídos ⇒ `avisoParcial`; con Orders caído no se presenta como completo; luego se recupera |
| RC3 · F06 | P10 | Éxito | CA13 | Cada usuario ve solo lo suyo; = SQLite; persiste en nueva sesión |
| | P11 | Rechazo | CA14 | Pedido ajeno ⇒ 403 sin datos; inexistente ⇒ 404 |
| | P12 | Límite | CA15 | Sin cookie, cookie cerrada y sesión expirada ⇒ 401 |
| | P13 | Rechazo | CA16 | `user`: 403 sin cambios; `admin`: transición válida 200, inválida 409; `PUT/DELETE` no permitidos |

**Verificación de datos:** lectura de SQLite en modo solo lectura, independiente de la pantalla; pruebas de no efecto (conteos antes/después); consistencia `orders.total = payments.monto` y Δstock = cantidad.
**Rendimiento:** *no se mide*, por decisión previa (SQLite, un equipo, datos sintéticos); por lo tanto este informe **no formula conclusiones de rendimiento**.

---

## 4. Estrategia incremental

Se integró por capas, de lo más acotado a lo más dependiente (detalle en [`docs/04-bitacora-incrementos.md`](docs/04-bitacora-incrementos.md)):

1. Catálogo público (lectura) → 2. Identidad (cookie `HttpOnly`, introspección) → 3. Pedidos y reservas (orders + inventory + payments) → 4. Agregación GraphQL → 5. Observabilidad distribuida (`X-Request-ID`) → 6. Suite real, fallos inducidos y herramienta de RUN.

| Incremento | Cambio | Motivo |
|---|---|---|
| INCR-01…05 | Contrato del menú, cookie `HttpOnly`, precios solo en servidor, `rid`, `avisoParcial` | Diferencias de contrato y trazabilidad (ver bitácora) |
| INCR-06…09 | Suite real reescrita (login único por rol, límites de tasa, cookie correcta, aserciones estrictas, P05/P09/P12 automáticos) | La suite anterior fallaba 7 pruebas contra servicios reales |
| INCR-10, 11 | `ejecutar-run.ps1`, logs por `rid`, protocolo manual | Los RUN no registraban commit ni salida completa |

**Regresión:** `py -m pytest tests -q` tras cada incremento. Línea base 41; con la prueba adicional del equipo, 42 aprobadas y las 33 pruebas reales *omitidas* si el Gateway está apagado (en el RUN oficial se **exige** que corran).

---

## 5. Resultados de las ejecuciones

Todas las ejecuciones corrieron sobre el commit `0252a6c2da30f317cb83e5b4221d40adb8af6ee2` (árbol limpio), Windows 10, Python 3.12.2, desde estado inicial restaurado. Fichas completas en [`docs/05-registro-ejecuciones-evidencias.md`](docs/05-registro-ejecuciones-evidencias.md).

| RUN | Fecha/hora | Qué ejecutó | Aprobadas | Fallidas | Bloqueadas | Omitidas |
|---|---|---|---|---|---|---|
| RUN_A | 2026-11-30 18:45 -03:00 | 33 pruebas contra procesos y puertos reales (309,74 s) | **33** | 0 | 0 | 0 |
| RUN_B (repetición) | 2026-11-30 18:53 -03:00 | Igual, desde estado inicial restaurado (307,99 s) | **33** | 0 | 0 | 0 |
| RUN_P26 (regresión) | 2026-11-30 19:11 -03:00 | `py -m pytest tests -q` (en memoria) | **42** | 0 | 0 | 33 (las reales, que corren en RUN_A/B) |
| RUN_M (navegador) | 2026-11-30 19:10 -03:00 | P14-interfaz, P15, P18, P27 con Chrome 158 (1366×768 y 390×844 emulado) | P14, P15, P18 | P27 **parcial** | 0 | 0 |

**Repetibilidad:** P01–P13 pasaron en RUN_A y en RUN_B; no hubo resultados intermitentes.

### Observaciones relevantes (registradas antes de interpretar)
- **P05 (Payments caído):** `POST /api/orders` respondió 201 con `status=pending`, 0 pagos y el stock reservado; el reintento con la misma `X-Idempotency-Key` siguió `pending` y sin pago (no se reintenta el cobro); la anulación por admin devolvió el stock. → **INC-02**.
- **P09:** con Inventory o Clients caídos, `avisoParcial` apareció y al recuperarlos la respuesta volvió completa; con Orders caído, `resumenPedido: null` (sin datos falsos, sin aviso explícito).
- **P12-expirada:** con `SESSION_TTL=3 s`, 401 al expirar. **P01:** pedido #1 por $10.400, stock 50 → 48, mismo `X-Request-ID` en las 5 capas.
- **P27:** sin desbordamiento horizontal en 5 pantallas × 2 viewports; **botones `+/−` y eliminar del carrito de 23–26×31 px**, por debajo de los 44 px de la lista de verificación → **INC-10**.

### 5.1 Matriz de trazabilidad
Requisito → flujo → pantalla → rol → servicio → criterio → prueba → ejecución → evidencia → conclusión: [`docs/03-matriz-trazabilidad.csv`](docs/03-matriz-trazabilidad.csv) (editable en Excel, separador `;`).

### 5.2 Ejemplo de cadena probatoria (P01)
`P01` → `RUN_A` (rid `e2e-p01-efd308d80b`) y `RUN_B` (rid `e2e-p01-2dcf5cdaaa`) → `evidencias.jsonl` (201, pedido #1, total 10400, stock 50→48) · `logs_por_rid/P01_<rid>.txt` (gateway, auth, orders, inventory y payments con el mismo rid) · `persistencia-final.txt` · capturas C01 y C02 → comparado con **CA08**: se cumple.

---

## 6. Incidencias y correcciones

Detalle completo en [`docs/06-registro-incidencias.md`](docs/06-registro-incidencias.md). Una incidencia se cierra **solo** con una nueva ejecución con evidencia.

| ID | Resumen | Causa | Corrección | Estado |
|---|---|---|---|---|
| INC-01 | `resumenPedido` omitía en silencio los datos del cliente si Clients fallaba (parecía completo) | `except: pass` sin `avisoParcial` (confirmada por lectura de código) | `avisoParcial` con aviso de datos de cliente (`025caa6`) | **Cerrada**: P09-clients aprobada en RUN_A y RUN_B |
| INC-02 | Pedido `pending` retiene stock si Payments falla; el reintento no cobra | Sin TTL de reservas ni reintento de cobro (decisión de diseño) | Limitación declarada; mitigación: la anulación por admin devuelve el stock | **Abierta** (confirmada con evidencia de RUN_A y RUN_B) |
| INC-03 | GraphQL revelaba qué pedidos ajenos existen (error distinto de `null`) | Ramas distintas para 403 y 404 | El 403 devuelve `null`, igual que el inexistente (`ed4606e`) | **Cerrada**: P07 aprobada en RUN_A y RUN_B |
| INC-04 a 09 | Fallos del proceso de validación: suite que fallaba 7 pruebas, P02 mal diseñada, aserciones débiles, documentación sin respaldo, RUN sin hash, bases con datos de pruebas | Ver registro | INCR-06…12 | **Cerradas** (33/33 en RUN_A y RUN_B); INC-09: restaurar bases antes del commit final |
| INC-10 | Botones `+/−` y eliminar del carrito de 23–26×31 px (< 44 px táctiles) | Hipótesis: botones pequeños sin tamaño mínimo táctil | No aplicada; se declara y P27 queda parcial | **Abierta** |

**Incidencias abiertas y su efecto sobre las conclusiones:** INC-02 limita el uso en producción (pedidos pendientes abandonados) pero no invalida las conclusiones de integridad de pago; INC-10 deja el requisito «responsivo» como parcialmente demostrado.

---

## 7. Indicadores

Fórmulas fijadas antes de ejecutar (guía, Etapa 6). Regla de intermitencia: una prueba es **aprobada** solo si pasa en **todas** sus repeticiones (se cumplió en RUN_A y RUN_B).

| Indicador | Fórmula | Valor |
|---|---|---:|
| Cobertura del diseño | requisitos con criterios y pruebas / requisitos en alcance | **11/11 = 100 %** |
| Ejecución del plan | pruebas distintas aprobadas o fallidas / 27 planificadas | **27/27 = 100 %** (0 bloqueadas, 0 no ejecutadas) |
| Aprobación observada | aprobadas / ejecutadas | **26/27 = 96,3 %** (P27 parcial no cuenta como aprobada) |
| Logro demostrado | requisitos con criterios cumplidos y evidencia suficiente / 11 | **9/11 = 81,8 %** (R09 gRPC y «responsivo» son parciales) |

Los porcentajes no equivalen a probabilidad de éxito en producción. Detalle en [`docs/07-analisis-conclusiones-e-indicadores.md`](docs/07-analisis-conclusiones-e-indicadores.md).

---

## 8. Conclusiones por flujo y global

| Flujo | Conclusión | Límite de validez | Riesgo pendiente / próxima acción |
|---|---|---|---|
| F05 Pedido y pago | **Demostrada** en el entorno evaluado (RUN_A y RUN_B) | Pagos con doble de prueba (solo contrato simulado) | INC-02: TTL de reservas y reintento de cobro |
| F07 Resumen GraphQL | **Demostrada** | Con Orders caído devuelve `null` sin aviso explícito | Aviso explícito |
| F06 Acceso a pedidos | **Demostrada** | No se probó concurrencia | — |
| F01–F04, F08–F10 | **Demostradas** (F01 y F04 con navegador automatizado) | Chrome headless; no dispositivo físico | — |
| F11–F13 | **Demostradas solo a nivel de API** | Sin pantalla | Construir pantallas de administración |
| F14 gRPC | **Parcial** (nivel de servicio) | Analítica de demostración; sin consumidor | Panel de analítica |
| Seguridad (F15) | **Demostrada** en el entorno evaluado | No es una auditoría; sin TLS/mTLS | TLS/mTLS |
| Responsivo (P27) | **Parcial** | Emulación; validación y rotación no verificadas; INC-10 | Corregir tamaño táctil |
| **Global** | En el commit `0252a6c` y en el entorno evaluado, los flujos de pedido, consulta protegida, agregación GraphQL, registro y sesión, administración de carta y rechazos de seguridad se comportaron según sus criterios en dos ejecuciones independientes, con resultados coherentes entre interfaz, respuestas, logs y bases de datos. | No se concluye sobre rendimiento, concurrencia, proveedor de pago real, dispositivos físicos ni disponibilidad | INC-02 e INC-10 abiertas |

---

## 9. Componentes condicionales, limitaciones y amenazas a la validez

| # | Limitación / amenaza | Efecto sobre las conclusiones |
|---|---|---|
| 1 | Pasarela de pagos **simulada** (aprueba siempre, sin webhooks) | No acredita interoperabilidad con un proveedor real; solo el contrato |
| 2 | Sin gestor de secretos dedicado (`.env`) | Solo «verificación de secreto por componente», no integración con un gestor |
| 3 | Sin TLS/mTLS (HTTP en loopback) | No se concluye sobre confidencialidad en red |
| 4 | gRPC/analítica sin pantalla; valores de cocina de demostración | Solo nivel de servicio |
| 5 | Docker Compose nunca ejecutado | La reproducibilidad verificada es la de scripts PowerShell |
| 6 | Rate limit en memoria por proceso e IP | Válido para un solo gateway |
| 7 | Sesiones de 15 min sin renovación; P12 usa `SESSION_TTL=3 s` solo en esa prueba | Entorno distinto, declarado |
| 8 | Emulación móvil (DevTools) | No representa un dispositivo físico |
| 9 | SQLite, loopback, datos pequeños y ficticios, un solo equipo | Sin conclusiones de rendimiento, latencia ni concurrencia |
| 10 | Observador = implementador; Python 3.12.2 y 3.14.7 en cada equipo | Cada RUN anota su entorno; no se mezclan como una sola muestra |
| 11 | Sin pantallas para F11–F14 | Solo validación por API |

---

## 10. Bitácora y contribuciones

| Integrante | Aportes (respaldados por commits y documentos) |
|---|---|
| **Silenay Sarmiento** | Línea base y alcance (Etapa 1), protocolo CA01–CA30 y P01–P27 (Etapa 2), manual del video de Avance 1, reescritura de la suite real (`tests/e2e_real`), herramientas de RUN y de capturas, corrección de la documentación y ejecución de RUN_A, RUN_B, RUN_P26 y RUN_M. Commits `185eda3`, `1bcdb42`, `6e1ecda`, `0252a6c` (autor git `Silsuerenller`). |
| **Alejandro Narváez** | Observabilidad y verificación de secretos (`e3935e4`), revisión cruzada del protocolo, primera suite real y fallos inducidos (`025caa6`), `avisoParcial` y privacidad en `graphql_gateway/schema.py` (`02dd920`, `ed4606e`), bitácora, incidencias y matriz. |

*(Fuente: `git log --format="%h %an %s" -- "Evaluación 3"`. Cada integrante debe poder explicar cualquier parte en la defensa.)* Guion de defensa: [`docs/08-guion-defensa-y-contribuciones.md`](docs/08-guion-defensa-y-contribuciones.md).

---

## 11. Capturas de pantalla

Generadas el 2026-11-30 19:10 -03:00 con `scripts/capturas_e3.py` (Chrome 158 automatizado; commit `0252a6c`), en `docs/evidencias/CAPTURAS_A/` junto con `ficha-capturas.json`. **Declaración:** C01, C01b, C04, C04b y C08 son **capturas manuales del panel DevTools de Chrome** (sesión manual del 2026-11-30, 20:16–20:39 -03:00, sin restaurar el estado inicial: el pedido de C01 es el #4); las demás se generaron con Chrome automatizado (el inicio de sesión se hace por API y el resto por interfaz); el móvil es emulación (390×844).

| ID | Qué muestra | Prueba | Archivo |
|---|---|---|---|
| C01 / C01b | DevTools: `POST /api/orders` 201, `X-Request-ID`; cuerpo enviado sin precios | P01 | `C01-network-pedido-headers.png`, `C01b-network-pedido-payload.png` |
| C02 | Confirmación con resumen GraphQL | P06 | `C02-confirmacion-graphql.png` |
| C03 | Mis pedidos de `ana` | P10 | `C03-mis-pedidos.png` |
| C04 / C04b | DevTools: pedido ajeno → 403 y cuerpo de la respuesta | P11 | `C04-idor-403-headers.png`, `C04b-idor-403-response.png` |
| C05 | Panel admin visto por un `user` | P13 | `C05-sin-permiso.png` |
| C06a / C06b | Filtro Hummus y estado vacío | P14 | `C06a-filtro-hummus.png`, `C06b-estado-vacio.png` |
| C07a / C07b | Error de comunicación del menú y recuperación | P15 | `C07a-…`, `C07b-…` |
| C08 | DevTools: `localStorage` del carrito (solo `id` y `cantidad`) | P18 | `C08-localstorage-devtools.png` |
| C09 | Sesión cerrada: pide ingresar | P12 | `C09-sesion-expirada.png` |
| C10–C14, C10b | Móvil: menú, hamburguesa, carrito, entrega, confirmación, mis pedidos | P27 | `C1*-movil-*.png` |
| P27-escritorio-* | Escritorio 1366×768 | P27 | `P27-escritorio-*.png` |

---

## 12. Entregables y control final

| Entregable (guía, Etapa 7) | Dónde está |
|---|---|
| 1. Aplicación integrada y despliegue reproducible | Esta carpeta; `scripts/`, `requirements.txt`, `.env.example`, `docker-compose.yml` (no ejecutado) |
| 2. Informe | Este `README.md` + `docs/01`…`docs/08` |
| 3. Matriz de trazabilidad | `docs/03-matriz-trazabilidad.csv` |
| 4. Paquete de evidencias | `docs/evidencias/RUN_A/`, `RUN_B/`, `RUN_P26/`, `CAPTURAS_A/` |
| 5. Pruebas y reproducción | `tests/e2e_real/`, `scripts/ejecutar-run.ps1`, `docs/09-protocolo-manual-navegador.md`, restauración con `reiniciar_datos_demo.py` |
| 6. Bitácora y contribuciones | `docs/04`, `docs/06`, `docs/08`, `git log` |

**Control final del equipo:** ☐ ¿Se inicia con las instrucciones? ☐ ¿Los servicios propios operan realmente? ☐ ¿Cada conclusión tiene pruebas y evidencias localizables? ☐ ¿Se conservaron fallos y limitaciones? ☐ ¿La matriz cubre todos los requisitos? ☐ ¿Las capturas y logs están libres de credenciales? ☐ ¿Los resultados corresponden al commit declarado?
