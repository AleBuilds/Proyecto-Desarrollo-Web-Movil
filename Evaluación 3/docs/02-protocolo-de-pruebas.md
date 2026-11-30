# Etapa 2 — Criterios de aceptación y protocolo de pruebas (Evaluación 3)

**Caso 22 «El Mediterráneo»** · **Protocolo v1.3** · Redactado: 2026-11-29 · Línea base: commit `e3935e4` (ver `01-linea-base-y-alcance.md`)

> **Regla de oro:** estos criterios se fijan **antes** de ejecutar. Si después de una ejecución hay que cambiar un criterio, se registra en la §2.8 (control de cambios) con su motivo y las pruebas que deben repetirse. **No** se borra un criterio para convertir un fallo en aprobación.
> Cadena de cada afirmación: `Requisito → CA → Prueba (P) → Ejecución (RUN) → Evidencia (E) → Conclusión`.

## 2.1 Convenciones comunes

| Elemento | Definición |
|---|---|
| Base URL | `http://127.0.0.1:8000` (único punto que el navegador toca) |
| Cuentas | `ana` (user, **titular** de los pedidos de prueba) · `silenay` (user, **cuenta ajena**) · `administrador1` (admin). Datos ficticios; contraseñas fuera de este documento |
| Estado inicial «controlado» (EIC) | Plataforma detenida → `py scripts\reiniciar_datos_demo.py` → `iniciar-todo.ps1` → `GET /health` = `ok`. Hummus Especial `stock=50`, 0 pedidos, 0 pagos |
| Correlación | Cada acción relevante lleva `X-Request-ID` (visible en Network y en logs como `rid=`). En la ficha de ejecución se anota el `rid` de la acción principal |
| Verificación independiente de datos | `py scripts\verificar_persistencia.py` (SQLite solo lectura) **y/o** consulta autorizada posterior por la API con otra sesión. Nunca basta con el mensaje de la pantalla que ejecutó la acción |
| Viewports | Escritorio **1366×768** · Móvil **390×844** (emulación de DevTools; se declara como emulación) |
| Protección de datos | Excluir contraseñas, cookie `Cookie`/`Set-Cookie`, tokens y `.env` de cualquier captura, HAR o log entregado |
| Estados de resultado | **Aprobada, Fallida, Bloqueada, No ejecutada**. Se admite **Parcial** solo para una ejecución incompleta o con evidencia insuficiente; debe indicarse que falta. Un rechazo previsto correcto cuenta como **Aprobada**. |

## 2.2 Criterios de aceptación

Redactados de forma observable: comportamiento de la interfaz · contrato · efecto sobre los datos.

### Flujos críticos

| ID | Flujo | Criterio de aceptación |
|---|---|---|
| **CA08** | F05 éxito | Con sesión `ana` y 2× Hummus Especial en retiro, `POST /api/orders` responde **201** con `status="confirmed"` y `total` igual a `2 × precio oficial` (el navegador **no** envía precios). La pantalla de confirmación muestra el mismo número de pedido y total que la respuesta. Efecto: en `dbOrders` existe 1 pedido `confirmed` de `ana` con 1 ítem de cantidad 2; en `dbPayments` 1 pago `approved` por ese monto; en `dbInventory` el stock pasa de 50 a 48. |
| **CA09** | F05 rechazo | Si la cantidad pedida supera el stock, `POST /api/orders` responde **409**; la interfaz muestra un mensaje comprensible y **no** muestra confirmación. Efecto: **0** pedidos nuevos, **0** pagos nuevos y stock **sin cambios**. |
| **CA10** | F05 rechazo | Sin sesión, `POST /api/orders` responde **401** y no ejecuta efecto alguno (0 filas nuevas en las tres bases). Con `metodo="delivery"` y dirección vacía responde **400** sin efectos. |
| **CA11** | F05 límite | Reenviar la **misma** `X-Idempotency-Key` con el mismo cuerpo devuelve el **mismo** pedido (mismo `id`); efecto: 1 solo pedido, 1 solo pago y el stock se descuenta **una sola vez**. |
| **CA12** | F05 recuperación | Con `payments` indisponible, el pedido **no** se declara pagado: queda `pending`, la interfaz informa pago pendiente (no «confirmado») y no se registra pago. Al restablecer `payments` y consultar de nuevo, el sistema no duplica el pedido. *(Qué ocurre al reintentar el cobro se **observa y se registra**; si no existe mecanismo de reintento se informa como limitación, no como aprobación.)* |
| **CA17** | F07 éxito | `resumenPedido(orderId)` del **titular** devuelve estado, total, nombre/correo del cliente e ítems con nombre y categoría, **coincidentes** con `GET /api/orders/{id}` y con `dbOrders/dbInventory/dbClients`. La pantalla de confirmación muestra el recuadro de resumen con esos valores. |
| **CA18** | F07 rechazo | `resumenPedido` de un pedido de **otro** usuario no devuelve ningún dato del pedido ni del cliente (error o `null`), y la respuesta no revela si existe. Un `admin` sí puede consultarlo. |
| **CA19** | F07 límite | Una consulta con profundidad > 6 es rechazada con **400** y detalle de profundidad; no se ejecuta ningún resolver (no hay llamadas a orders/inventory/clients en sus logs para ese `rid`). |
| **CA20** | F07 recuperación | Con `inventory` indisponible, la respuesta incluye `avisoParcial` no vacío y la interfaz **no** presenta el resumen como completo; con `inventory` restablecido, la misma consulta vuelve a devolver el resumen completo sin `avisoParcial`. *(Si falla `orders`, se espera error y no datos inventados; se registra lo observado.)* |
| **CA13** | F06 éxito | `ana` ve en «Mis pedidos» solo pedidos cuyo titular es `ana`; el id/estado/total mostrados coinciden con `GET /api/orders` y con `dbOrders`. Tras recargar y tras abrir una **nueva sesión**, el pedido sigue ahí con el mismo estado. |
| **CA14** | F06 rechazo | `silenay` pidiendo `GET /api/orders/{id_de_ana}` recibe **403**, sin ningún campo del pedido en el cuerpo; el listado de `silenay` no incluye pedidos de `ana`. |
| **CA15** | F06 sesión | Sin cookie, o con sesión expirada/cerrada, `GET /api/orders` responde **401**; la interfaz redirige/pide ingresar y no conserva datos del usuario anterior. Tras `POST /auth/logout`, la cookie anterior ya no es válida (**401**). |
| **CA16** | F06 rol | Un `user` no puede cambiar estados (`PATCH /api/orders/{id}/status` → **403**) ni administrar la carta (`POST /api/products`, `DELETE /api/products/{id}` → **403**); no hay modificación en las bases. Los verbos `PUT`/`DELETE` sobre `/api/orders…` no existen (**404/405**). |

### Resto de flujos

| ID | Flujo | Criterio de aceptación |
|---|---|---|
| CA01 | F01 | `GET /public/menu` (anónimo) → **200**; solo campos públicos (sin `stock` interno si el contrato así lo define) y solo productos `disponible=1`; la pantalla de menú muestra los mismos nombres y precios (precio numérico, no texto). |
| CA02 | F01 | El filtro por categoría muestra únicamente platos de esa categoría; categoría sin platos muestra el estado vacío de la interfaz (no pantalla en blanco). Con gateway indisponible la interfaz muestra un mensaje de error comprensible. |
| CA03 | F02 | Registro válido → **201**, cuenta con rol `user` fijado por el servidor (aunque el cliente envíe `roles`), y fila en `identities` y `clients`; la contraseña se almacena con hash (no aparece en claro en `dbIdentity`). |
| CA04 | F02 | Usuario/correo duplicado o datos inválidos → **4xx** sin crear filas; tras 5+ intentos rápidos en la misma IP → **429**. |
| CA05 | F03 | Login válido → **200** y cookie `HttpOnly` (no accesible por JS; nada en `localStorage`); credenciales inválidas → **401** con mensaje genérico (no distingue usuario/clave). |
| CA06 | F03 | Más de 5 logins/min desde la misma IP → **429**. `GET /auth/me` con sesión → datos del usuario sin hash ni token. |
| CA07 | F04 | El carrito persiste solo `{id, cantidad}`; recargar la página conserva el carrito; precios y totales mostrados provienen de `/public/menu`, no del almacenamiento del navegador. |
| CA21 | F08 | Reserva válida (`personas` 1–20, fecha `AAAA-MM-DD`, hora `HH:MM`) → **201** y fila en `reservations` del titular; `personas=21` o `0`, o fecha mal formada → **4xx** sin fila; `user` solo ve las suyas. |
| CA22 | F09 | `admin` crea un plato → **201** y aparece en `/public/menu`; `DELETE` aplica baja lógica (`disponible=0`) y deja de aparecer en el menú, sin borrar la fila. |
| CA23 | F09 | `user` y anónimo reciben **403/401** y el catálogo no cambia. |
| CA24 | F10 | Contacto válido → **201** y fila en `contact_messages`; campos vacíos/largos → **4xx**; rate limit por IP → **429**. |
| CA25 | F11 | `admin`: transición válida (`confirmed→in_preparation`) → **200** y estado actualizado; transición inválida (`completed→confirmed`) → **409** sin cambios; `cancelled` devuelve el stock (stock vuelve al valor previo al pedido). *(Se valida solo por API: no hay UI — L1.)* |
| CA26 | F12 | `GET /api/contact`: `admin` → **200** con mensajes; `user` → **403**; anónimo → **401**. *(Solo API — L1.)* |
| CA27 | F13 | `GET/PUT /api/clients/me` opera solo sobre el titular; no existe forma de indicar otro `id`. |
| CA28 | F14 | RPC unario registra ubicación; streaming de seguimiento entrega etapas; llamada **sin** `x-service-secret` → `UNAUTHENTICATED`; entrada inválida → `INVALID_ARGUMENT`; vencimiento → `DEADLINE_EXCEEDED`. Valores de analítica de cocina son **de demostración** (L2). |
| CA29 | F15 | Llamada directa a `:9001–:9004` y `:8050` **sin** secreto interno → **403/401**; con el secreto de otro servicio → rechazo (en particular, payments **no** acepta el secreto interno del gateway); `/api/payments/*` → **403** para todo rol. |
| CA30 | Responsivo | Los recorridos RC1–RC3 y F01–F04 se completan en 1366×768 y 390×844 con el **mismo backend**; sin desbordamiento horizontal, botones y menú operables y mensajes de validación visibles (ver P27). |

## 2.3 Fichas de prueba — recorridos críticos

Campos: **Identificación · Precondiciones · Procedimiento · Resultado esperado · Verificación · Restauración.**
Las pruebas con ** (F) ** fallo preparado requieren detener un servicio de forma controlada (anotar hora de inicio y fin).

---
### RC1 — F05 Realizar pedido y pago (R03 · S06)

#### P01 — Pedido exitoso (éxito) · CA08
| Campo | Contenido |
|---|---|
| Precondiciones | EIC; sesión `ana`; navegador escritorio 1366×768; DevTools→Network con *Preserve log* |
| Procedimiento | 1) Ingresar como `ana`. 2) Menú → Hummus Especial → cantidad 2 → Agregar al carrito. 3) Carrito → Continuar. 4) Entrega: **Retiro**, nombre «Ana Demo», teléfono `+56911112222` → Confirmar y pagar. 5) Anotar `X-Request-ID` de `POST /api/orders`. 6) Recargar la confirmación; cerrar sesión, volver a ingresar y abrir «Mis pedidos». |
| Resultado esperado | 201 · `confirmed` · total = 2 × precio oficial · stock 50→48 · 1 pago `approved` · el mismo número de pedido en pantalla, respuesta y BD; el pedido persiste tras recargar y tras nueva sesión |
| Verificación | E: captura Network (URL, 201, `X-Request-ID`, payload **sin precios**) · E: respuesta JSON · E: logs de gateway/auth/orders/inventory/payments filtrados por ese `rid` · E: salida de `verificar_persistencia.py` · E: captura de pantalla de confirmación |
| Restauración | Detener plataforma → `py scripts\reiniciar_datos_demo.py` |

#### P02 — Stock insuficiente (rechazo) · CA09
| Campo | Contenido |
|---|---|
| Precondiciones | EIC; sesión `ana`; stock Hummus = 50 |
| Procedimiento | Enviar desde la interfaz (o, si la UI limita la cantidad, desde la consola del navegador con `fetch` autenticado, **declarándolo**) un pedido con cantidad **51** de Hummus |
| Resultado esperado | 409 con detalle de stock; la UI no muestra confirmación; 0 pedidos, 0 pagos, stock = 50 |
| Verificación | E: respuesta 409 + `rid` · E: log de inventory (rechazo) · E: `verificar_persistencia.py` antes/después (sin diferencias) |
| Restauración | No requerida (sin efectos); ejecutar `reiniciar` si P01 se corrió antes |

#### P03 — Sin sesión y dirección inválida (rechazo) · CA10
| Campo | Contenido |
|---|---|
| Precondiciones | EIC; navegador sin sesión (ventana privada) |
| Procedimiento | a) `POST /api/orders` sin cookie. b) Con sesión `ana`: `metodo=delivery`, dirección vacía |
| Resultado esperado | a) 401, b) 400; ningún cambio de datos; el gateway no enruta a orders en (a) (verificar en su log) |
| Verificación | E: respuestas y `rid` · E: log del gateway (corte antes del enrutamiento) · E: persistencia sin cambios |
| Restauración | No requerida |

#### P04 — Reintento idempotente (límite) · CA11
| Campo | Contenido |
|---|---|
| Precondiciones | EIC; sesión `ana` |
| Procedimiento | Enviar dos veces el mismo `POST /api/orders` con la **misma** `X-Idempotency-Key` (doble clic rápido en la UI y, además, repetición manual conservando la clave) |
| Resultado esperado | Ambas respuestas devuelven el mismo `id`; 1 pedido, 1 pago; stock descontado una sola vez (50→48 para 2 u.) |
| Verificación | E: ambas respuestas · E: logs `idempotency_records` · E: `verificar_persistencia.py` |
| Restauración | `reiniciar` |

#### P05 — Payments indisponible (recuperación) (F) · CA12
| Campo | Contenido |
|---|---|
| Precondiciones | EIC; sesión `ana`; detener **solo** la ventana *Payments :9004* y anotar la hora |
| Procedimiento | 1) Realizar el pedido de P01. 2) Observar mensaje de la UI. 3) Reiniciar Payments. 4) Consultar «Mis pedidos» y repetir la consulta. 5) Anotar si existe algún mecanismo de reintento |
| Resultado esperado | Pedido `pending` (no `confirmed`); UI informa pago pendiente; 0 pagos; stock reservado; sin duplicación al consultar después |
| Verificación | E: respuesta (estado) · E: log de orders (falla de comunicación) · E: `verificar_persistencia.py` · **registrar como observación** el destino del stock reservado y la ausencia/presencia de reintento |
| Restauración | Reiniciar Payments → `reiniciar` |

---
### RC2 — F07 Resumen de pedido por GraphQL (R04 · S14)

#### P06 — Resumen del titular (éxito) · CA17
| Campo | Contenido |
|---|---|
| Precondiciones | Pedido creado por `ana` (reutilizar el de P01 **solo si es de la misma ejecución**; si no, repetir P01 dentro de este RUN) |
| Procedimiento | Tras confirmar el pedido, observar el recuadro de resumen en la confirmación. En Network, localizar `POST /graphql` (`resumenPedido`). Contrastar con `GET /api/orders/{id}` y con `verificar_persistencia.py` |
| Resultado esperado | Estado, total, cliente e ítems idénticos entre pantalla, respuesta GraphQL, respuesta REST y bases |
| Verificación | E: captura del recuadro · E: respuesta GraphQL · E: respuesta REST · E: logs del graphql_gateway con llamadas a orders+inventory+clients bajo el mismo `rid` |
| Restauración | `reiniciar` |

#### P07 — Resumen de pedido ajeno (rechazo) · CA18
| Campo | Contenido |
|---|---|
| Precondiciones | Pedido de `ana` existente; sesión `silenay` |
| Procedimiento | Como `silenay`, ejecutar `resumenPedido(orderId = <id de ana>)`. Repetir como `administrador1`. Repetir con un `orderId` inexistente |
| Resultado esperado | `silenay`: sin datos (error/`null`); respuesta idéntica en forma a «inexistente» (no revela existencia); `admin`: datos completos |
| Verificación | E: tres respuestas comparadas · E: log del graphql/orders con la decisión de autorización |
| Restauración | `reiniciar` |

#### P08 — Consulta demasiado profunda (límite) · CA19
| Campo | Contenido |
|---|---|
| Precondiciones | Sesión `ana` |
| Procedimiento | Enviar a `/graphql` una consulta anidada de profundidad 7 (o mayor) y otra de profundidad 6 |
| Resultado esperado | Profundidad 7 → **400** con detalle del límite; profundidad 6 → procesada |
| Verificación | E: respuestas · E: log del graphql_gateway sin resolvers para la rechazada |
| Restauración | No requerida |

#### P09 — Inventory indisponible (recuperación) (F) · CA20
| Campo | Contenido |
|---|---|
| Precondiciones | Pedido de `ana` existente; detener **solo** *Inventory :9001* |
| Procedimiento | Recargar la confirmación / repetir `resumenPedido`; reiniciar Inventory; repetir |
| Resultado esperado | Con inventory caído: `avisoParcial` no vacío y UI no afirma «resumen completo»; tras restablecer: sin aviso y datos completos |
| Verificación | E: respuesta con `avisoParcial` · E: captura de UI · E: respuesta tras recuperación |
| Restauración | Reiniciar Inventory → `reiniciar` |

---
### RC3 — F06 Consulta de pedidos y acceso protegido (R04 · S07–S09)

#### P10 — Pedidos propios (éxito) · CA13
| Campo | Contenido |
|---|---|
| Precondiciones | `ana` y `silenay` con 1 pedido cada una (crear dentro del RUN) |
| Procedimiento | Como `ana`: «Mis pedidos»; `GET /api/orders/{id propio}`; recargar; cerrar sesión, ingresar de nuevo y repetir |
| Resultado esperado | Solo aparecen los pedidos de `ana`; valores iguales a `dbOrders`; persisten tras recargar y nueva sesión |
| Verificación | E: captura de la lista · E: respuesta · E: `verificar_persistencia.py` |
| Restauración | `reiniciar` |

#### P11 — Pedido ajeno (rechazo) · CA14
| Campo | Contenido |
|---|---|
| Precondiciones | Igual que P10 |
| Procedimiento | Como `silenay`: `GET /api/orders/{id de ana}` y listado |
| Resultado esperado | 403 sin campos del pedido; el listado de `silenay` no incluye pedidos de `ana` |
| Verificación | E: respuesta 403 (cuerpo completo) · E: log de orders (denegación por propiedad) |
| Restauración | `reiniciar` |

#### P12 — Sin sesión / sesión expirada / logout (límite) · CA15
| Campo | Contenido |
|---|---|
| Precondiciones | Para la expiración, iniciar la plataforma con `SESSION_TTL=30` (segundos, variable ya soportada por `auth_service.py`) en un **entorno de prueba declarado**; el resto de pruebas usa 900 |
| Procedimiento | a) `GET /api/orders` sin cookie. b) Ingresar como `ana`, esperar > 30 s y recargar «Mis pedidos». c) Ingresar, `POST /auth/logout`, reutilizar la cookie anterior |
| Resultado esperado | a), b), c) → **401**; la UI pide ingresar y no muestra datos previos |
| Verificación | E: respuestas con `rid` · E: log de auth (`sesión expirada/revocada`) · **anotar el TTL usado** (cambia el entorno ⇒ limita la comparación) |
| Restauración | Reiniciar con TTL por defecto |

#### P13 — Rol sin permiso (rechazo) · CA16
| Campo | Contenido |
|---|---|
| Precondiciones | Sesión `ana` (user) y `administrador1` (admin); un pedido existente; catálogo con N platos |
| Procedimiento | Como `ana`: `PATCH /api/orders/{id}/status`, `POST /api/products`, `DELETE /api/products/{id}`, `PUT`/`DELETE /api/orders/{id}`. Como `administrador1`: transición válida y una inválida |
| Resultado esperado | `ana`: 403 (y 404/405 en PUT/DELETE) con 0 cambios en bases; `administrador1`: válida → 200, inválida → 409 |
| Verificación | E: respuestas · E: `verificar_persistencia.py` antes/después · E: captura del panel admin visto con `ana` |
| Restauración | `reiniciar` |

## 2.4 Fichas de prueba — resto de flujos (alcance completo)

Una ficha compacta por prueba: **precondiciones** EIC + rol indicado; **verificación** = respuesta + `rid` + (log o consulta de datos); **restauración** = `reiniciar` salvo que no haya efectos.

| ID | Flujo | CA | Procedimiento (secuencia exacta) | Resultado esperado | Fuente de evidencia |
|---|---|---|---|---|---|
| P14 | F01 | CA01, CA02 | Anónimo: abrir `/menu.html`; filtrar por una categoría con platos y por una vacía; comparar con `GET /public/menu` | 200; mismos nombres/precios (precio numérico); estado vacío correcto | Captura, JSON, consulta a `dbInventory` |
| P15 | F01 (fallo) | CA02 | Con DevTools→*Network→Offline* (el gateway sirve el propio sitio, por lo que no se puede detener solo), recargar el menú y filtrar | Mensaje de error comprensible, sin pantalla en blanco | Captura de UI |
| P16 | F02 | CA03, CA04 | Registrar usuario ficticio nuevo (`prueba_e3`); repetir con el mismo usuario; enviar `roles:["admin"]` en el cuerpo; 6 registros rápidos | 201 con rol `user`; duplicado 4xx; rol no escalable; 429 al exceder | Respuestas, `dbIdentity`/`dbClients`, log de auth |
| P17 | F03 | CA05, CA06 | Login `ana`; login con clave errónea; 6 logins/min; revisar `localStorage` y la cookie en DevTools (sin expandir su valor) | 200 + cookie HttpOnly, `localStorage` vacío; 401 genérico; 429 | Captura Network (sin cookie), log del gateway |
| P18 | F04 | CA07 | Agregar 2 platos, recargar, inspeccionar `localStorage` | Solo `{id,cantidad}`; totales coinciden con menú | Captura de `localStorage` |
| P19 | F08 | CA21 | `ana`: reserva válida; `personas=0`, `personas=21`, fecha inválida; `silenay` consulta reservas | 201 / 4xx sin filas / solo las propias | Respuestas, `reservations` |
| P20 | F09 | CA22, CA23 | `administrador1` agrega y luego da de baja un plato; `ana` intenta lo mismo | 201 → visible en menú; baja lógica; `ana` 403 | Respuestas, `products`, menú público |
| P21 | F10 | CA24 | Enviar contacto válido; vacío; 11+ envíos rápidos | 201 / 4xx / 429 | Respuestas, `contact_messages` |
| P22 | F11 | CA25 | Admin: `confirmed→in_preparation`; `completed→confirmed`; anular pedido de P01 y comparar stock | 200 / 409 / stock restituido | Respuestas, `dbOrders`, `dbInventory` |
| P23 | F12, F13 | CA26, CA27 | Contacto: admin/user/anónimo; `GET/PUT /api/clients/me` con `ana` y `silenay` | 200/403/401; solo titular | Respuestas |
| P24 | F14 | CA28 | Ejecutar `tests/test_grpc_delivery.py` **y** `grpc_server.py` + `grpc_client.py` con procesos reales: llamada correcta, sin secreto, entrada inválida | Códigos gRPC esperados; analítica **de demostración** (declarado) | Salida de consola, log del servidor |
| P25 | F15 | CA29 | `curl.exe` a :9001–:9004 y :8050 sin secreto, con secreto equivocado, y con el secreto interno contra payments; `GET /api/payments/x` con cada rol | 401/403 en todos | Salidas de `curl`, logs «SECRETO … RECHAZADO» |
| P26 | Regresión | todos | `py -m pytest tests -q` antes y después de cada incremento/corrección | 41/41 (o el nuevo total, anotado) | Salida de pytest (copia íntegra) |
| P27 | CA30 | CA30 | Repetir RC1, RC2 y RC3 en **390×844** (DevTools, emulación declarada) y en 1366×768; marcar la lista de verificación responsiva (§2.6) | Mismos resultados de backend; UI usable | Capturas por viewport, HAR depurado |

> *Nota P15:* la prueba de «gateway caído» no es realizable porque el gateway sirve el propio sitio; la simulación *Offline* del navegador cubre únicamente el mensaje de fallo de comunicación del frontend y se declara como tal.

## 2.5 Verificación de datos (independiente de la pantalla)

1. **Persistencia:** `py scripts\verificar_persistencia.py` antes y después de la acción; se compara la diferencia (filas y stock).
2. **Consulta posterior autorizada:** `GET /api/orders/{id}` con **otra sesión del mismo titular** (ventana privada).
3. **Consistencia entre bases (RC1):** `orders.total` = suma de `order_items` (+ envío en delivery) = `payments.monto`; `Δ stock` = `cantidad` del pedido.
4. **Prueba de no efecto (rechazos):** misma consulta antes y después ⇒ **cero diferencia**.

## 2.6 Lista de verificación responsiva (protocolo manual, P27)

Marcar por viewport (anotar dimensiones y navegador) — escritorio 1366×768 · móvil 390×844:
- [ ] Menú de navegación operable (colapsa/expande en móvil).
- [ ] Sin desbordamiento horizontal en menú, carrito, entrega, confirmación y «Mis pedidos».
- [ ] Botones `+/−`, «Agregar», «Confirmar y pagar» accionables con el dedo (área táctil suficiente).
- [ ] Mensajes de error de validación visibles sin hacer scroll oculto.
- [ ] Mismo `POST /api/orders` y mismas respuestas que en escritorio (`X-Request-ID` distinto).
- [ ] La sesión no se pierde al rotar/redimensionar.

## 2.7 Objetivos de tiempo o carga

**Decisión (fijada antes de ejecutar): en esta evaluación NO se medirá rendimiento de la integración** (latencia ni carga concurrente) y, por tanto, **no se formulará ninguna conclusión de rendimiento**. Justificación: la rúbrica evalúa corrección, trazabilidad y reproducibilidad; el entorno es un solo equipo con SQLite y datos sintéticos, que no permite extrapolar. *Excepción documentada:* `services/delivery_telemetry/load_test.py` (Evaluación 2) se conserva como antecedente de gRPC; si se vuelve a ejecutar se reporta aparte, con su propio entorno y muestra, y no se usa para concluir sobre los flujos REST.

## 2.8 Revisión y control de cambios del protocolo

| Versión | Fecha | Autor | Cambio | Motivo | Pruebas a repetir |
|---|---|---|---|---|---|
| v1.0 | 2026-11-29 | Silenay Sarmiento | Versión inicial (CA01–CA30, P01–P27) | — | — |
| v1.1 | 2026-11-30 | Alejandro Narváez | Revisión cruzada aprobada. Incorporación de suite E2E real y control de fallo parcial Clients en GraphQL | Etapa 2, paso 6 | P06–P09 |
| v1.2 | 2026-11-30 | Alejandro Narváez | Se incorpora estado Parcial para ejecuciones incompletas/evidencia insuficiente; no cambia los criterios | Auditoría de trazabilidad del expediente | Completar P05, P07, P09, P12, P13 y registrar P14-P26 |
| v1.3 | 2026-11-30 | Revisión de código y trazabilidad | **No cambia ningún criterio CA.** Aclara: P02 usa un plato con `stock=3` (el contrato limita cada ítem a 20 u., 422); PUT/DELETE sobre pedidos devuelven 403/404/405 (RBAC); P12-expirada con `SESSION_TTL=3` (entorno declarado); P14/P15/P18/P27 son manuales (`09-protocolo-manual-navegador.md`); resultado oficial solo vía `scripts\ejecutar-run.ps1` | Hallazgos INC-04…INC-08 | Todas las de `tests/e2e_real` |

**Pendiente de la etapa:** que la **otra persona del equipo ejecute las instrucciones de al menos un recorrido** (RC1) sin ayuda, y anote si un criterio le resultó ambiguo. Cualquier ajuste se registra arriba.
