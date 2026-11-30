# Guía para sacar las capturas de la Evaluación 3

Orden recomendado: **primero** el RUN automático (`scripts\ejecutar-run.ps1 -Run RUN_A`, que ya deja respuestas, logs y persistencia), **después** las capturas manuales con la plataforma levantada. Guárdalas en `docs\evidencias\RUN_A\manual\` con el nombre indicado (y repite lo necesario para `RUN_B`).

## Preparación común (una vez)
1. `py scripts\reiniciar_datos_demo.py` (plataforma detenida) y luego `powershell scripts\iniciar-todo.ps1`.
2. Chrome o Edge en `http://127.0.0.1:8000`. Abre **DevTools (F12)** → pestaña **Network** → marca **Preserve log** → filtro **Fetch/XHR**.
3. Herramienta de captura: **Win + Shift + S** (recorte) y pega en Paint/guarda como PNG. Mantén visible la barra de direcciones y, en Network, la URL, el estado y las cabeceras.
4. **Seguridad (obligatorio):** no expandas la cabecera `Cookie`/`Set-Cookie`, no abras `.env`, no muestres contraseñas escritas. Si una captura las deja ver, **recórtala o tapa** el valor y anótalo en la ficha («enmascarado»).
5. Anota en la ficha de cada captura: fecha y hora, navegador, tamaño de viewport (en DevTools se ve arriba a la derecha de la vista responsiva) y el `X-Request-ID` de la acción.

## Capturas de escritorio (1366×768)
Para fijar el tamaño: DevTools → ícono de dispositivo (Ctrl+Shift+M) → *Responsive* → escribe **1366 × 768**.

| ID | Cómo sacarla |
|---|---|
| **C01** `C01-network-pedido.png` (P01) | Ingresa como `ana`. Menú → *Hummus Especial* → cantidad 2 → *Agregar* → Carrito → *Continuar* → **Retiro**, nombre «Ana Demo», teléfono `+56911112222` → *Confirmar pedido y pagar*. En Network haz clic en `orders` (POST). Pestaña **Headers**: captura mostrando *Request URL* (`…:8000/api/orders`), *Status 201* y en *Response Headers* el **`X-Request-ID`**. Luego pestaña **Payload**: otra captura (solo `id` y `cantidad`, **sin precios**). Copia el rid a la ficha. |
| **C02** `C02-confirmacion-graphql.png` (P06) | La pantalla de confirmación de esa misma compra: debe verse el número de pedido, el total y el recuadro de **resumen** (titular, estado, ítems). En Network, captura también la petición `graphql` con su respuesta (pestaña **Preview**/**Response**). |
| **C03** `C03-mis-pedidos.png` (P10) | `http://127.0.0.1:8000/panel#/pedidos` con la sesión de `ana`: lista solo con sus pedidos. Opcional: la misma vista tras cerrar sesión y volver a ingresar. |
| **C04** `C04-idor-403.png` (P11) | Con `ana` crea un pedido y anota su número (p. ej. 5). En una **ventana privada** ingresa como `silenay` y, en la barra de direcciones, abre `http://127.0.0.1:8000/api/orders/5`. Captura la respuesta **403** (y en Network el estado 403 con su `X-Request-ID`). |
| **C05** `C05-sin-permiso.png` (P13) | Con `ana` abre `http://127.0.0.1:8000/panel#/admin`: captura el mensaje de «sin permiso» y, en Network, el **403** de la operación. |
| **C06** `C06-filtro-y-vacio.png` (P14) | Anónimo en `/menu.html`: una captura con un filtro activo (p. ej. *Hummus*) y otra con `/menu.html?categoria=inexistente` mostrando «No hay platos en esta categoría». |
| **C07** `C07-menu-offline.png` (P15) | Con el menú abierto: DevTools → Network → desplegable **No throttling → Offline** → recarga (F5). Captura el mensaje «No se pudo cargar el menu…». Después vuelve a **No throttling**, recarga y captura que vuelve a verse. *Indica en la ficha que fue «Offline» del navegador, no una caída del gateway.* |
| **C08** `C08-localstorage.png` (P18) | Agrega 2 platos. DevTools → pestaña **Application** → *Local Storage* → `http://127.0.0.1:8000` → la clave del carrito: captura el valor (solo `id` y `cantidad`). Recarga y captura que el carrito sigue igual. |
| **C09** `C09-sesion-expirada.png` (P12) | La expiración automática ya la prueba el RUN (TTL de 3 s). Para la captura de interfaz: ingresa como `ana`, **cierra sesión desde otra pestaña** (o usa *Salir*), vuelve a la primera pestaña y abre «Mis pedidos»: debe pedir ingresar y no mostrar datos. |

## Capturas móviles (390×844) — P27
1. DevTools → Responsive → **390 × 844** (o *iPhone 12/13/14*). Declara «emulación», no dispositivo físico.
2. Repite el recorrido RC1 (pedido) y toma una captura por pantalla: **C10** menú (con el menú hamburguesa abierto en otra), **C11** carrito, **C12** entrega, **C13** confirmación con resumen, **C14** «Mis pedidos». Nombre: `C10-movil-menu.png`, etc.
3. Haz las mismas pantallas en 1366×768 (puedes reutilizar C01–C03) y completa la lista de verificación de `docs/09-protocolo-manual-navegador.md`.
4. Revisa en cada una: sin scroll horizontal, botones `+/−` y *Confirmar* fáciles de tocar, mensajes de validación visibles.

## Capturas de terminal (opcional, el RUN ya guarda los archivos)
| ID | Cómo |
|---|---|
| T01 | Al terminar `ejecutar-run.ps1`: captura la última pantalla de PowerShell con el resumen `33 passed` (o lo que salga: **conserva los fallos**) y la línea «RUN … terminado». |
| T02 | `py scripts\verificar_persistencia.py` tras el pedido de C01: pedido, ítems, pago `approved` y stock 48. |
| T03 | Un archivo de `docs\evidencias\RUN_A\logs_por_rid\P01_<rid>.txt` abierto: debe mostrar el **mismo rid** en gateway, auth, orders, inventory y payments. |

## Después de tomarlas
1. Reemplaza los `⏳` del `README.md` §11 y confirma que cada archivo existe.
2. Anota en `docs/05-registro-ejecuciones-evidencias.md` (plantilla §4.4) una ficha por RUN con commit, resultado observado y las capturas vinculadas.
3. Revisa que ninguna imagen muestre contraseñas, cookies ni tokens antes de entregar.
