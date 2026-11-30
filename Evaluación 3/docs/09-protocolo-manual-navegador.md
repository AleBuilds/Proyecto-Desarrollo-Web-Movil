# Protocolo manual de navegador (P15, P18, P27 y partes de interfaz de P14/P12)

Estas comprobaciones **no se pueden automatizar con la suite `tests\e2e_real`** (dependen del DOM, `localStorage` o la emulación móvil). Son parte del protocolo (`02-protocolo-de-pruebas.md`) y generan evidencias **manuales**. Cada ejecución lleva su ficha (plantilla en `04-division-del-trabajo.md`) con commit, fecha/hora, navegador y viewport.

Preparación común: ejecutar `scripts\iniciar-todo.ps1` (o `scripts\ejecutar-run.ps1` y detenerse tras el arranque), restaurar datos con `reiniciar_datos_demo.py`, abrir DevTools con *Preserve log*. **No expandir la cabecera `Cookie` ni mostrar `.env`** en las capturas.

## P14 (interfaz) — filtro de categoría y estado vacío · CA01/CA02
1. Anónimo → `/menu.html`. Clic en cada filtro (`?categoria=`). **Esperado:** solo platos de esa categoría.
2. Abrir `/menu.html?categoria=inexistente`. **Esperado:** mensaje «No hay platos en esta categoría», no pantalla en blanco.
3. Captura por filtro + captura del estado vacío. *(La parte de API de P14 ya está en `test_p14_menu_publico_coincide_con_inventario`.)*

## P15 — fallo de comunicación del menú · CA02
1. Con el menú cargado, DevTools → Network → **Offline**; recargar `/menu.html`.
2. **Esperado:** mensaje «No se pudo cargar el menu…» (no pantalla en blanco ni platos antiguos).
3. Volver a **No throttling**, recargar: el menú vuelve a mostrarse. Captura de ambos estados.
4. **Declarar:** *Offline* del navegador, no caída del gateway (el gateway sirve el propio sitio).

## P18 — carrito: persistencia y contenido · CA07
1. Agregar 2 platos distintos (uno con cantidad 2). Application → Local Storage → clave del carrito.
2. **Esperado:** cada elemento contiene **solo** `id` y `cantidad` (sin nombre, precio ni foto). Captura del valor.
3. Recargar la página: el carrito conserva los platos y cantidades; los precios y el total mostrados coinciden con `GET /public/menu`.
4. Manipular el valor en `localStorage` (por ejemplo agregar un campo `precio: 1`) y recargar: **el total mostrado y el que calcula el pedido NO deben cambiar** (el servidor usa el precio oficial; ver P01).

## P12 (interfaz) — sesión expirada
Tras la prueba automática de expiración (`test_p12_sesion_expirada…`), con la sesión vencida abrir «Mis pedidos»: **esperado** que la interfaz pida ingresar y no muestre datos del usuario anterior. Captura.

## P27 — responsivo (escritorio 1366×768 y móvil 390×844 emulado) · CA30
Repetir RC1 (pedido), RC2 (resumen en la confirmación) y RC3 («Mis pedidos») en **ambos** viewports y marcar:
- [ ] Menú de navegación operable (colapsa/expande en móvil).
- [ ] Sin desbordamiento horizontal en menú, carrito, entrega, confirmación y «Mis pedidos».
- [ ] Botones `+/−`, «Agregar» y «Confirmar y pagar» accionables con el dedo (área táctil ≥ 44 px).
- [ ] Mensajes de validación visibles sin scroll oculto.
- [ ] El `POST /api/orders` móvil y el de escritorio dan las mismas respuestas (cada uno con su `X-Request-ID`).
- [ ] La sesión no se pierde al redimensionar/rotar.

**Declarar siempre:** la emulación de DevTools no equivale a un dispositivo físico.

## Dónde guardar las evidencias
`docs/evidencias/<RUN>/manual/` con nombre `<prueba>-<descripción>.png` y una línea por captura en la ficha de ejecución. Las capturas antiguas de `docs/img/` son de la Evaluación 2 (fechas anteriores) y **no son evidencia de estos RUN**.
