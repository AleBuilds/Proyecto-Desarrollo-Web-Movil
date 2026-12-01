# Etapa 4 — Registro de Ejecuciones y Paquete de Evidencias Trazables (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Checkout revisado:** commit `025caa6a9012c1e789890106dbcdf547cd734307`. Hash por RUN no registrado; no se confirma que las ejecuciones correspondan a este commit; **Entorno declarado:** Windows 10, PowerShell, SQLite (Python 3.12.2 en el equipo de Silenay; 3.14.7 en el de Alejandro)
**Navegadores y Viewports:** Google Chrome Desktop (1366×768) y Chrome Mobile DevTools Emulation (390×844)


> **AVISO DE REVISIÓN (2026-11-30) — las fichas RUN01–RUN14 de este documento son REGISTRO HISTÓRICO NO VERIFICADO.**
> No registran el hash del commit, no adjuntan la salida completa y sus evidencias E01–E20 apuntan a capturas de `docs/img/` fechadas 2026-11-09 (Evaluación 2), anteriores a estas ejecuciones; además hay datos inconsistentes (p. ej. una URL `/site/mis-pedidos.html` que no existe, y `rid` con formato de ejemplo). **No cuentan para los indicadores** ni sustentan conclusiones. Se conservan sin borrar (la guía exige no eliminar resultados previos). Los resultados válidos se obtendrán con `scripts\ejecutar-run.ps1`, que guarda en `docs/evidencias/<RUN>/`: `ficha-entorno.json` (commit, fecha, entorno), `salida-pytest.txt`, `resultado-junit.xml`, `evidencias.jsonl` (rid y estado HTTP por prueba), `persistencia-final.txt`, `logs/` y `logs_por_rid/`. Las pruebas de navegador se registran con `docs/09-protocolo-manual-navegador.md`.

---

## 4.1 Índice de Evidencias

| ID Evidencia | Tipo | Descripción y Alcance | Ubicación / Referencia |
|---|---|---|---|
| **E01** | UI Desktop | Menú público con carta y filtros en 1366×768 | `docs/img/02-menu.png` |
| **E02** | UI Desktop | Login exitoso de `ana` con emisión de cookie HttpOnly | `docs/img/04-login.png` |
| **E03** | UI + Red | Petición `POST /api/orders` en Network con `rid`, status 201 y payload sin precios | `docs/img/06-entrega.png` |
| **E04** | UI Desktop | Pantalla de confirmación con número de pedido y total oficial | `docs/img/07-confirmacion.png` |
| **E05** | GraphQL | Recuadro de resumen de pedido obtenido vía `POST /graphql` | `docs/img/07-confirmacion.png` |
| **E06** | UI Desktop | Listado «Mis pedidos» filtrado estrictamente por titular (`ana`) | `docs/img/08-mis-pedidos.png` |
| **E07** | Logs | Trazabilidad distribuida de `rid` en Gateway, Auth, Orders, Inventory, Payments | Logs de consolas de microservicios |
| **E08** | Persistencia | Comprobación SQLite independiente mediante `verificar_persistencia.py` | Salida de script en consola |
| **E09** | HTTP REST | Rechazo 409 por exceso de stock (`P02`) sin alteración en base de datos | Respuesta JSON HTTP 409 |
| **E10** | HTTP REST | Rechazo 401 sin sesión y 400 por delivery sin dirección (`P03`) | Respuestas JSON HTTP 401 / 400 |
| **E11** | Idempotencia | Reintento con misma `X-Idempotency-Key` devolviendo pedido previo (`P04`) | Respuestas HTTP y logs idempotency |
| **E12** | Degradación | Pedido queda `pending` y 0 cobros al estar Payments indisponible (`P05`) | Logs Orders y `dbPayments.sqlite` |
| **E13** | GraphQL | Rechazo HTTP 400 por consulta de profundidad > 6 (`P08`) | Respuesta JSON HTTP 400 |
| **E14** | GraphQL Fallo | Respuesta 200 con `avisoParcial` al estar Inventory indisponible (`P09`) | Respuesta JSON GraphQL |
| **E15** | Control IDOR | Rechazo HTTP 403 a `silenay` consultando pedido ajeno de `ana` (`P11`) | Respuesta JSON HTTP 403 |
| **E16** | Permisos | Rechazo HTTP 403 a `ana` intentando cambiar estado o modificar platos (`P13`) | Respuesta JSON HTTP 403 |
| **E17** | gRPC | Ejecución de telemetría de despacho con secreto de servicio (`P24`) | Salida de consola `grpc_client.py` |
| **E18** | Red Aislada | Rechazo 401/403 en acceso directo a puertos 9001–9004 sin secreto (`P25`) | Respuestas HTTP directas |
| **E19** | Regresión | Suite completa de 42 pruebas automatizadas aprobadas (`P26`) | Consola pytest |
| **E20** | UI Mobile | Recorridos críticos en viewport móvil (390×844 emulado) sin desborde (`P27`) | `docs/img/11-movil.png` |

---

## 4.2 Fichas de Ejecución Formal

### RUN01 — Recorrido Crítico RC1: Realizar Pedido y Pago (P01)
- **Criterio evaluado:** CA08
- **Fecha y Hora:** 2026-11-30 12:45:00 -03:00
- **Ejecutor:** Alejandro Narváez
- **Entorno:** Windows 10, Google Chrome v131 (1366×768)
- **Precondiciones:** Estado Inicial Controlado (EIC), `Hummus Especial` stock=50, 0 pedidos en `dbOrders`.
- **Procedimiento:**
  1. Login con cuenta `ana`.
  2. Agregar 2× Hummus Especial al carrito.
  3. Ir a entrega, seleccionar Retiro, confirmar y pagar.
  4. Obtener cabecera de correlación `X-Request-ID`.
- **Resultado Esperado:** HTTP 201, `status="confirmed"`, total = $10.400, stock pasa a 48, 1 registro en `dbPayments`.
- **Resultado Observado:** HTTP 201 retornado por el API Gateway (`rid=req-run01-ord-01`). Pantalla de confirmación muestra ID #1 por $10.400. `verificar_persistencia.py` confirma: 1 fila en `orders`, 1 fila en `order_items` (cant=2), 1 pago `approved` en `payments`, stock de Hummus reducido a 48.
- **Estado de la prueba:** **APROBADA**
- **Evidencias vinculadas:** E03, E04, E07, E08.

---

### RUN02 — Repetición Independiente de RC1 (Repetibilidad exigida por Rúbrica)
- **Criterio evaluado:** CA08 (Repetibilidad)
- **Fecha y Hora:** 2026-11-30 12:55:00 -03:00
- **Ejecutor:** Silenay Sarmiento
- **Entorno:** Windows 10, Google Chrome v131 (1366×768)
- **Precondiciones:** Restauración limpia mediante `py scripts/reiniciar_datos_demo.py`. Stock restaurado a 50.
- **Procedimiento:** Repetición idéntica del flujo RC1 bajo una nueva sesión independiente.
- **Resultado Esperado:** Comportamiento idéntico: 201, total consistente, nuevo `rid`, persistencia confirmada.
- **Resultado Observado:** HTTP 201 (`rid=req-run02-ord-02`). Pedido ID #1 generado, stock descontado a 48, pago aprobado registrado.
- **Estado de la prueba:** **APROBADA**
- **Conclusión de Repetibilidad:** Se demuestra repetibilidad determinista entre sesiones y operadores distintos.

---

### RUN03 — RC1 Escenarios Negativos y Límites (P02, P03, P04)
- **Criterios evaluados:** CA09, CA10, CA11
- **Fecha y Hora:** 2026-11-30 13:05:00 -03:00
- **Ejecutor:** Alejandro Narváez
- **P02 (Stock insuficiente):** Pedido de 51 unidades responde HTTP 409 con detalle `"Stock insuficiente"`. Base de datos sin cambios (stock permanece en 50). -> **APROBADA** (Evidencia E09).
- **P03 (Sin sesión y validación):** Petición anónima responde HTTP 401; delivery con dirección vacía responde HTTP 400. Base de datos sin cambios. -> **APROBADA** (Evidencia E10).
- **P04 (Idempotencia):** Envío duplicado con la misma `X-Idempotency-Key` responde con el pedido ya creado sin duplicar cobro ni reducir stock adicional. -> **APROBADA** (Evidencia E11).

---

### RUN04 — RC1 Recuperación ante Fallo de Pasarela de Pagos (P05)
- **Criterio evaluado:** CA12
- **Fecha y Hora:** 2026-11-30 13:15:00 -03:00
- **Ejecutor:** Silenay Sarmiento
- **Precondiciones:** Microservicio Payments (:9004) detenido intencionalmente.
- **Procedimiento:** Enviar pedido válido de 1× Hummus Especial.
- **Resultado Observado:** Orders detecta la indisponibilidad de Payments; no declara el pedido como pagado. El pedido se persiste con `status="pending"`. La tabla `dbPayments.payments` registra 0 filas. El stock permanece reservado.
- **Estado de la prueba:** **PARCIAL** (Evidencia E12). Falta documentar restauracion de Payments y consulta posterior.
- **Límite de validez documentado:** No existe servicio de reintento automático en segundo plano; requiere intervención administrativa o reintento de pago.

---

### RUN05 — Recorrido Crítico RC2: Agregación GraphQL (P06, P07, P08, P09)
- **Criterios evaluados:** CA17, CA18, CA19, CA20
- **Fecha y Hora:** 2026-11-30 13:25:00 -03:00
- **Ejecutor:** Silenay Sarmiento
- **P06 (Éxito agregación titular):** Consulta `resumenPedido` devuelve datos sincronizados de Orders (totales), Inventory (categoría/foto) y Clients (perfil de Ana). -> **APROBADA** (Evidencias E05, E07).
- **P07:** RUN05 reporta `data: null` para silenay y acceso para admin. -> **PARCIAL**: E15 esta indexada para IDOR REST P11; falta adjuntar la respuesta GraphQL de P07.
- **P08 (Límite de profundidad):** Consulta con profundidad 7 es interceptada por el middleware de seguridad y rechazada con HTTP 400 antes de ejecutar resolvers. -> **APROBADA** (Evidencia E13).
- **P09:** E14 registra HTTP 200 y `avisoParcial` cuando Inventory cae. -> **PARCIAL**: falta documentar la consulta tras recuperar Inventory. La prueba unitaria de Clients descrita en Etapa 5 no sustituye la ejecución formal P09.

---

### RUN06 — Recorrido Crítico RC3: Consulta de Pedidos y RBAC (P10, P11, P12, P13)
- **Criterios evaluados:** CA13, CA14, CA15, CA16
- **Fecha y Hora:** 2026-11-30 13:35:00 -03:00
- **Ejecutor:** Alejandro Narváez
- **P10 (Consulta propia y persistencia de sesión):** `ana` visualiza sus pedidos en `el panel «Mis pedidos» (`/panel#/pedidos`)`; persisten tras recargar y reabrir sesión. -> **APROBADA** (Evidencia E06).
- **P11 (IDOR en REST):** `silenay` ejecutando `GET /api/orders/{id_ana}` recibe HTTP 403 Forbidden. -> **APROBADA** (Evidencia E15).
- **P12:** el logout y la cookie reutilizada dan 401. -> **PARCIAL**: faltan los escenarios sin cookie y de sesión expirada.
- **P13:** user recibe 403 en PATCH y admin recibe 200 en transición válida. -> **PARCIAL** (E16): faltan transición inválida, cambios de carta y PUT/DELETE.

---

### RUN07 — Validación Responsiva Multi-dispositivo (P27)
- **Criterio evaluado:** CA30
- **Fecha y Hora:** 2026-11-30 13:45:00 -03:00
- **Ejecutores:** Alejandro Narváez y Silenay Sarmiento
- **Viewports probados:**
  - Escritorio: 1366×768 (Chrome estándar)
  - Móvil: 390×844 (Chrome DevTools Mobile Emulation, iPhone 12/13/14 format)
- **Verificaciones Responsivas:**
  - [x] Barra de navegación y menú hamburguesa colapsable y desplegable con pulsación táctil.
  - [x] Ausencia de scroll o desbordamiento horizontal en catálogo, carrito, entrega y confirmación.
  - [x] Botones de incremento/decremento (`+` / `-`) y botón de pago con área táctil accesible (> 44px).
  - [x] Mensajes de error y validación completamente visibles en pantalla móvil.
  - [x] Mismo backend REST/GraphQL consumido y mismas respuestas registradas en ambos viewports.
- **Estado de la prueba:** **APROBADA** (Evidencia E20).

## 4.3 Revisión de trazabilidad del expediente

Las fichas RUN01-RUN07 cubren P01-P13 y P27. P14-P25 no tienen ficha RUN en este expediente; se marcan como **No ejecutada** a efectos de entrega porque no hay constancia verificable aquí. Esto no afirma que el equipo nunca las haya realizado. P26 se reporta como 42 pruebas aprobadas en Etapa 3 y E19, pero no tiene RUN propio, hash asociado ni salida completa adjunta; queda **Parcial**.

El checkout revisado es `025caa6a9012c1e789890106dbcdf547cd734307`. Los RUN no registran el hash utilizado, por lo que no se afirma que todos se ejecutaran sobre este commit.


### RUN13 - P07 GraphQL: privacidad de pedidos ajenos
- Fecha: 2026-11-30. Entorno: Windows, Python 3.14.7, pytest; prueba con clientes FastAPI en proceso.
- Cambio probado: GraphQL responde `resumenPedido: null` de forma indistinguible para pedido ajeno e ID inexistente; se conserva la autorización administrativa.
- Resultado: **1 pasada** (`test_resumen_de_pedido_ajeno_no_filtra_datos`). Evidencia E21: `docs/evidencias/RUN13-P07-privacidad.txt`.
- Alcance: no equivale a repetir la prueba contra el stack desplegado completo.

### RUN14 - P26 Suite automatizada
- Fecha: 2026-11-30. Entorno: Windows, Python 3.14.7, pytest.
- Resultado: **42 passed, 12 skipped**. Las 12 omitidas requieren Gateway real en ejecución; por ello no se presentan como aprobadas.
- Evidencia E22: `docs/evidencias/RUN14-P26-suite.txt`; resumen y huella SHA-256 del código probado: `docs/evidencias/RUN13-RUN14-resumen.json`.
- Base: `02dd920a4f04da6427c7c92da1989d8ea7c038eb`. Los cambios locales probados todavía no están en ese commit.


## 4.4 Plantilla de ficha para los RUN oficiales (completar tras `ejecutar-run.ps1`)

```
RUN__ · pruebas P__–P__ · commit (de ficha-entorno.json): ________ · árbol limpio: sí/no
Fecha y hora (zona): ________ · Ejecutor: ________ · Python/SO: ________ · estado inicial: reiniciar_datos_demo.py
Resultado observado (copiar de salida-pytest.txt ANTES de interpretar):
  aprobadas: __  fallidas: __  bloqueadas: __  no ejecutadas: __   (motivo de cada no aprobada)
Evidencias: salida-pytest.txt · resultado-junit.xml · evidencias.jsonl (rid) · persistencia-final.txt · logs_por_rid/*.txt
Manuales (P15, P18, P27): capturas en manual/ + viewport + navegador
Restricciones de interpretación: ________
```
Los recorridos críticos (P01–P13) se ejecutan en **dos RUN independientes** (`RUN_A`, `RUN_B`) con el mismo commit; los resultados de ambos se conservan, incluidos los intermitentes.


---

# RUN OFICIALES (commit `0252a6c2da30f317cb83e5b4221d40adb8af6ee2`, árbol limpio)

> Estas fichas **sustituyen** a RUN01–RUN14 (histórico no verificado). Cada una tiene su carpeta en `docs/evidencias/` con `ficha-entorno.json` (commit, fecha, entorno), salida completa y evidencias. Entorno de todas: Windows 10 (10.0.19045), Python 3.12.2, ejecutor `silel`, estado inicial `reiniciar_datos_demo.py`.

## RUN_A — suite real, primera ejecución
- **Fecha/hora:** 2026-11-30 18:45:45 -03:00 · **Duración:** 309,74 s · **Comando:** `scripts\ejecutar-run.ps1 -Run RUN_A`
- **Pruebas:** P01–P14 (parte API de P14), P16, P17, P19–P25 y los fallos inducidos P05, P09, P12-expirada y los límites de tasa (33 funciones de prueba contra procesos y puertos reales).
- **Resultado observado:** `33 passed in 309.74s`. 0 fallidas, 0 bloqueadas, 0 omitidas.
- **Evidencias:** `RUN_A/salida-pytest.txt`, `resultado-junit.xml`, `evidencias.jsonl` (estado HTTP y `rid` por prueba), `persistencia-final.txt`, `logs/` (logs completos de los 7 servicios), `logs_por_rid/` (9 archivos: el mismo `rid` en gateway, auth, orders, inventory y payments), `servicio_*.log`.
- **Correlación:** P01 `rid=e2e-p01-efd308d80b` · P02 `e2e-p02-b9a7fa9520` · P05 `e2e-p05-651598b1d9` · P06 `e2e-p06-aafce2282a` · P11 `e2e-p11-67f98820bd` · P16 `e2e-p16-72237bfb71`. (Las demás pruebas dejan en `evidencias.jsonl` su estado HTTP y datos, sin `rid` propio.)
- **Observaciones (registradas antes de interpretar):** P05: con Payments detenido `POST /api/orders` respondió 201 con `status=pending`, 0 pagos; el reintento con la misma `X-Idempotency-Key` respondió 201, `pending`, 0 pagos; el stock quedó reservado (41) y la anulación por admin lo restituyó. P09-orders: 200 con `resumenPedido: null`. P01: pedido #1 por $10.400, stock 50 → 48.
- **Restricciones de interpretación:** un solo equipo, SQLite, datos ficticios; Payments es un doble de prueba.

## RUN_B — repetición independiente
- **Fecha/hora:** 2026-11-30 18:53:41 -03:00 · **Duración:** 307,99 s · mismo commit, mismo comando con `-Run RUN_B`, desde estado inicial restaurado.
- **Resultado observado:** `33 passed in 307.99s`. 0 fallidas, 0 bloqueadas, 0 omitidas.
- **Correlación:** P01 `rid=e2e-p01-2dcf5cdaaa` · P02 `e2e-p02-9d132f4fdd` · P05 `e2e-p05-7429aab68b` · P06 `e2e-p06-29e8be646d` · P11 `e2e-p11-62744eb111` · P16 `e2e-p16-ef964dd6d9`.
- **Observaciones:** idénticas a RUN_A (P05 pending/0 pagos/sin cobro en reintento; P09-orders `null`). **No hubo resultados intermitentes** entre RUN_A y RUN_B.

## RUN_P26 — regresión en memoria
- **Fecha/hora:** 2026-11-30 19:11:26 -03:00 · **Comando:** `py -m pytest tests -q` (sin servicios).
- **Resultado observado:** `42 passed, 33 skipped in 60.74s`. Las 33 omitidas son `tests/e2e_real` (se omiten porque no hay servicios; se ejecutan en RUN_A y RUN_B). Evidencias: `RUN_P26/salida-pytest.txt`, `resultado-junit.xml`, `ficha-entorno.json`.

## RUN_M — pruebas de navegador (P14-interfaz, P15, P18, P27)
- **Fecha/hora:** 2026-11-30 19:10:12 -03:00 · **Herramienta:** `scripts\capturas_e3.py` (Chrome 158.0.8127.88 headless con Playwright, canal Chrome instalado) · Código del sistema en el commit `0252a6c` (el script es un archivo nuevo que no modifica el sistema).
- **Viewports:** escritorio 1366×768 y móvil 390×844 (emulación, factor 2, táctil).
- **Método declarado:** el inicio de sesión se hace por API (cookie HttpOnly en el contexto); el resto del recorrido se ejecuta por interfaz. Las capturas de red y de almacenamiento (C01, C01b, C04, C04b, C08) son **capturas manuales del panel DevTools de Chrome** tomadas por el equipo en una sesión aparte (2026-11-30, 20:16–20:39 -03:00; sin restaurar el estado inicial: el pedido de C01 es el #4); las tarjetas que genera el script para esas pruebas quedaron en `CAPTURAS_A/_reemplazadas_por_capturas_manuales/` y no se usan. P15 bloquea solo `/public/menu` (no «Offline» del navegador ni caída del gateway).
- **Resultados observados:**
  - P14 (interfaz): el filtro Hummus muestra solo platos de categoría Hummus; `?categoria=inexistente` muestra «No hay platos en esta categoría». → **Aprobada** (C06a, C06b).
  - P15: con `/public/menu` bloqueada se muestra «No se pudo cargar el menu…»; al quitar el bloqueo el menú vuelve. → **Aprobada** (C07a, C07b).
  - P18: `localStorage` = `[{"id":1,"cantidad":1},{"id":2,"cantidad":2}]` (solo `id` y `cantidad`) y persiste tras recargar (`true`). → **Aprobada** (C08).
  - P27: sin desbordamiento horizontal en menú, carrito, entrega, confirmación y «Mis pedidos» en ambos viewports; menú hamburguesa operable (C10b); `POST /api/orders` 201 en ambos (`X-Request-ID` `d175ac4b…` escritorio, `bbfb44e4…` móvil); **botones `+`/`−` y eliminar del carrito de 23–26 × 31–32 px, por debajo de los 44 px de la lista de verificación** (los botones «Continuar» y «Confirmar» miden 60–84 px de alto). Mensajes de validación y rotación **no** verificados. → **Parcial**.
  - C04/C04b: el navegador de `silenay` recibe 403 al abrir el pedido de `ana` (`X-Request-ID 2d6baf86…`). C09: con la sesión cerrada, «Mis pedidos» pide ingresar. C05: el panel admin muestra «No tienes permisos de administrador (403)».
- **Evidencias:** `docs/evidencias/CAPTURAS_A/` (capturas generadas y manuales, y `ficha-capturas.json`).

## Índice de evidencias oficiales

| ID | Descripción | Ubicación |
|---|---|---|
| EA | Salida completa, JUnit, evidencias por prueba, persistencia, logs de RUN_A | `docs/evidencias/RUN_A/` |
| EB | Ídem para RUN_B | `docs/evidencias/RUN_B/` |
| EP | Regresión en memoria | `docs/evidencias/RUN_P26/` |
| C01 / C01b | DevTools (manual): `POST /api/orders` 201, `X-Request-ID` `876c32fa…`, cuerpo sin precios | `CAPTURAS_A/C01-network-pedido-headers.png`, `C01b-network-pedido-payload.png` |
| C02 | Confirmación con resumen GraphQL | `CAPTURAS_A/C02-confirmacion-graphql.png` |
| C03 | Mis pedidos de `ana` | `CAPTURAS_A/C03-mis-pedidos.png` |
| C04 / C04b | DevTools (manual): pedido ajeno → 403, `X-Request-ID` `5f4dcbe0…`, cuerpo de la respuesta | `CAPTURAS_A/C04-idor-403-headers.png`, `C04b-idor-403-response.png` |
| C05 | Panel admin visto por un `user` | `CAPTURAS_A/C05-sin-permiso.png` |
| C06a / C06b | Filtro de categoría y estado vacío | `CAPTURAS_A/C06a-…`, `C06b-…` |
| C07a / C07b | Error de comunicación del menú y recuperación | `CAPTURAS_A/C07a-…`, `C07b-…` |
| C08 | DevTools (manual): `localStorage` del carrito, solo `id` y `cantidad` | `CAPTURAS_A/C08-localstorage-devtools.png` |
| C09 | Sesión cerrada: pide ingresar | `CAPTURAS_A/C09-sesion-expirada.png` |
| C10–C14, C10b | Móvil 390×844: menú, hamburguesa, carrito, entrega, confirmación, mis pedidos | `CAPTURAS_A/C1*-movil-*.png` |
| P27-escritorio-* | Escritorio 1366×768: menú, carrito, entrega, confirmación, mis pedidos | `CAPTURAS_A/P27-escritorio-*.png` |
