"""Genera las capturas de navegador de la Evaluación 3 (C01–C14) con Chrome automatizado (Playwright, canal «chrome»).

Requisitos: plataforma levantada (scripts\\iniciar-todo.ps1) en estado inicial, `pip install playwright` (NO descarga
navegadores: usa el Chrome instalado).
Uso:  py scripts\\capturas_e3.py [CARPETA_SALIDA]        (por defecto docs\\evidencias\\CAPTURAS_A)

Qué es y qué NO es cada captura (se declara en ficha-capturas.json):
  * Las páginas son capturas reales de la interfaz con Chrome (1366×768 escritorio y 390×844 móvil emulado).
  * Las «tarjetas de red» (C01, C04) NO son el panel DevTools: son un registro de la solicitud/respuesta real observada
    por el navegador (método, URL, estado, X-Request-ID, cuerpo enviado, cuerpo recibido), SIN cookies ni cabeceras sensibles.
  * El valor de localStorage (C08) se lee con JavaScript desde la propia página y se muestra en una tarjeta.
  * C07 bloquea SOLO la petición /public/menu (el documento sí carga) para ejercitar el mensaje de error del frontend.
  * El inicio de sesión se hace por API (cookie HttpOnly en el contexto del navegador); el resto del recorrido es por interfaz.
"""
import html
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8000"
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "docs" / "evidencias" / "CAPTURAS_A"
ESCRITORIO = {"width": 1366, "height": 768}
MOVIL = {"width": 390, "height": 844}
registro: dict = {"capturas": [], "p27": {}, "observaciones": []}


def guardar(page, nombre: str, descripcion: str, prueba: str, full=False):
    ruta = SALIDA / nombre
    page.screenshot(path=str(ruta), full_page=full)
    registro["capturas"].append({"archivo": nombre, "descripcion": descripcion, "prueba": prueba,
                                 "hora": datetime.now().astimezone().isoformat(timespec="seconds")})
    print("  +", nombre)


def tarjeta(contexto_pagina, titulo: str, filas: list[tuple[str, str]], nombre: str, descripcion: str, prueba: str):
    """Renderiza una tarjeta de evidencia (HTML) y la captura."""
    celdas = "".join(f"<tr><th>{html.escape(k)}</th><td><pre>{html.escape(v)}</pre></td></tr>" for k, v in filas)
    doc = f"""<html><head><meta charset="utf-8"><style>
      body{{font-family:Segoe UI,Arial;margin:0;background:#f4f6f8}} h1{{font-size:18px;margin:0;padding:14px 18px;background:#1f3864;color:#fff}}
      table{{border-collapse:collapse;width:100%;background:#fff}} th{{text-align:left;width:190px;vertical-align:top;padding:8px 14px;background:#e8eef7;border-bottom:1px solid #cdd6e3;font-size:13px}}
      td{{padding:6px 14px;border-bottom:1px solid #e3e8ef}} pre{{margin:0;font:12.5px Consolas,monospace;white-space:pre-wrap;word-break:break-all}}
      .n{{padding:10px 18px;font-size:12px;color:#555}}</style></head><body><h1>{html.escape(titulo)}</h1><table>{celdas}</table>
      <div class="n">Registro generado por scripts/capturas_e3.py a partir de la respuesta real del navegador. No es el panel DevTools. Sin cookies ni tokens.</div></body></html>"""
    p = contexto_pagina.new_page()
    p.set_viewport_size({"width": 1100, "height": 560})
    p.set_content(doc)
    guardar(p, nombre, descripcion, prueba, full=True)
    p.close()


def login_api(ctx, usuario, clave):
    r = ctx.request.post(f"{BASE}/auth/login", data={"username": usuario, "password": clave})
    assert r.status == 200, f"login {usuario}: {r.status}"


def desbordamiento(page) -> dict:
    return page.evaluate("""() => ({ancho_documento: document.documentElement.scrollWidth, ancho_ventana: window.innerWidth,
        desborda: document.documentElement.scrollWidth > window.innerWidth + 1})""")


def tamano_botones(page, selector: str) -> list:
    return page.evaluate("""(sel) => [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null).slice(0, 6).map(e => {
        const r = e.getBoundingClientRect(); return {texto: (e.textContent || '').trim().slice(0, 22), ancho: Math.round(r.width), alto: Math.round(r.height)}})""", selector)


def recorrido(browser, vp, etiqueta, movil: bool, prefijo: str | None):
    """RC1 completo por interfaz en un viewport. Devuelve (id_pedido, página de confirmación)."""
    ctx = browser.new_context(viewport=vp, device_scale_factor=2 if movil else 1, is_mobile=movil, has_touch=movil,
                              locale="es-CL")
    page = ctx.new_page()
    login_api(ctx, "ana", "1234")
    datos = {}
    # catálogo
    page.goto(f"{BASE}/menu.html"); page.wait_for_selector("[data-agregar]")
    datos["menu"] = desbordamiento(page); datos["botones_menu"] = tamano_botones(page, "[data-agregar]")
    if prefijo:
        guardar(page, f"{prefijo}-movil-menu.png" if movil else f"{prefijo}-escritorio-menu.png", f"Menú ({etiqueta})", "P27")
    if movil:  # menú hamburguesa abierto
        page.click("button.navbar-toggler"); page.wait_for_timeout(500)
        guardar(page, "C10b-movil-menu-hamburguesa.png", "Menú de navegación desplegado (móvil)", "P27")
        page.click("button.navbar-toggler"); page.wait_for_timeout(400)
    # agregar 2 unidades del primer plato
    page.locator("[data-agregar]").first.click(); page.locator("[data-agregar]").first.click()
    page.wait_for_timeout(300)
    # carrito
    page.goto(f"{BASE}/carrito.html"); page.wait_for_selector("#contenedor-items")
    page.wait_for_timeout(500)
    datos["carrito"] = desbordamiento(page); datos["botones_carrito"] = tamano_botones(page, "#contenedor-items button, #btn-continuar")
    carrito_ls = page.evaluate("localStorage.getItem('el_mediterraneo_carrito')")
    if prefijo:
        guardar(page, f"{prefijo}-{'movil' if movil else 'escritorio'}-carrito.png", f"Carrito ({etiqueta})", "P27")
    # entrega (retiro)
    page.goto(f"{BASE}/entrega-retiro.html"); page.wait_for_selector("#nombre")
    # el JavaScript de la página (ya cargó menú y sesión) oculta la dirección en «retiro»: esperar a que esté listo
    page.locator("#direccion").wait_for(state="hidden", timeout=15000)   # (la CSP de la app prohíbe wait_for_function)
    page.fill("#nombre", "Ana Demo"); page.fill("#telefono", "+56911112222")
    if page.locator("#email").count():
        page.fill("#email", "ana.demo@example.test")
    datos["entrega"] = desbordamiento(page); datos["botones_entrega"] = tamano_botones(page, "button[type=submit]")
    if prefijo:
        guardar(page, f"{prefijo}-{'movil' if movil else 'escritorio'}-entrega.png", f"Entrega ({etiqueta})", "P27", full=True)
    # confirmar y capturar la solicitud real
    with page.expect_response(lambda r: r.url.endswith("/api/orders") and r.request.method == "POST") as info:
        page.click("button[type=submit]")
    resp = info.value
    req = resp.request
    page.wait_for_url("**/confirmacion.html"); page.wait_for_selector("#resumen-gql-cuerpo", state="visible", timeout=15000)
    # el cuerpo de la respuesta ya no se puede leer tras la navegación: se obtiene el pedido por consulta autorizada posterior
    ultimo = json.loads(page.evaluate("sessionStorage.getItem('ultimo_pedido')"))
    pedido = ctx.request.get(f"{BASE}/api/orders/{ultimo['id']}").json()
    page.wait_for_timeout(600)
    datos["confirmacion"] = desbordamiento(page)
    datos["pedido"] = {"id": pedido["id"], "status": pedido["status"], "total": pedido["total"], "http": resp.status}
    datos["x_request_id"] = resp.headers.get("x-request-id")
    datos["carrito_localstorage_antes_de_confirmar"] = carrito_ls
    if prefijo:
        guardar(page, f"{prefijo}-{'movil' if movil else 'escritorio'}-confirmacion.png", f"Confirmación con resumen GraphQL ({etiqueta})", "P27/P06", full=True)
    if not movil:
        cuerpo = req.post_data or ""
        tarjeta(ctx, "C01 · Solicitud real: POST /api/orders (escritorio 1366×768)", [
            ("Solicitud", f"{req.method} {req.url}"),
            ("Estado de la respuesta", f"{resp.status} {resp.status_text}"),
            ("X-Request-ID (respuesta)", resp.headers.get("x-request-id", "")),
            ("Cuerpo enviado (solo id y cantidad; sin precios)", json.dumps(json.loads(cuerpo), ensure_ascii=False, indent=2)),
            ("Cuerpo recibido", json.dumps({k: pedido[k] for k in ("id", "status", "subtotal", "envio", "total", "metodo")}, ensure_ascii=False, indent=2)),
        ], "C01-solicitud-pedido.png", "Solicitud/respuesta real del pedido", "P01")
        # resumen GraphQL: captura del recuadro
        page.screenshot(path=str(SALIDA / "C02-confirmacion-graphql.png"), full_page=True)
        registro["capturas"].append({"archivo": "C02-confirmacion-graphql.png", "descripcion": "Confirmación con recuadro de resumen GraphQL", "prueba": "P06",
                                     "hora": datetime.now().astimezone().isoformat(timespec="seconds")})
        print("  + C02-confirmacion-graphql.png")
    # mis pedidos (panel)
    page.goto(f"{BASE}/panel#/pedidos"); page.wait_for_selector("text=Pedido #", timeout=10000); page.wait_for_timeout(400)
    datos["mis_pedidos"] = desbordamiento(page)
    if not movil:
        guardar(page, "C03-mis-pedidos.png", "Mis pedidos de ana", "P10", full=True)
    if prefijo:
        guardar(page, f"{prefijo}-{'movil' if movil else 'escritorio'}-mis-pedidos.png", f"Mis pedidos ({etiqueta})", "P27", full=True)
    registro["p27"][etiqueta] = datos
    return ctx, page, pedido["id"]


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        registro["navegador"] = f"Chrome {browser.version} (headless, Playwright)"
        print("Navegador:", registro["navegador"])

        # ---- escritorio: RC1 + C01/C02/C03 + capturas de escritorio de P27
        print("Escritorio 1366×768")
        ctx_a, page_a, id_ana = recorrido(browser, ESCRITORIO, "escritorio 1366x768", False, "C1x")
        # C05 sin permiso: ana abre el panel admin
        page_a.goto(f"{BASE}/panel#/admin"); page_a.wait_for_timeout(1200)
        guardar(page_a, "C05-sin-permiso.png", "Panel de administración visto con una cuenta user", "P13")
        # C08 localStorage: segundo plato en el carrito y lectura del valor
        page_a.goto(f"{BASE}/menu.html"); page_a.wait_for_selector("[data-agregar]")
        page_a.locator("[data-agregar]").nth(0).click(); page_a.locator("[data-agregar]").nth(1).click(); page_a.locator("[data-agregar]").nth(1).click()
        ls = page_a.evaluate("localStorage.getItem('el_mediterraneo_carrito')")
        parsed = json.loads(ls)
        registro["observaciones"].append({"localStorage_carrito": parsed, "claves_por_elemento": sorted({k for e in parsed for k in e})})
        tarjeta(ctx_a, "C08 · localStorage del carrito (valor leído con JavaScript)", [
            ("Origen", f"{BASE}  ·  clave: el_mediterraneo_carrito"),
            ("Valor", json.dumps(parsed, ensure_ascii=False, indent=2)),
            ("Claves por elemento", ", ".join(sorted({k for e in parsed for k in e}))),
        ], "C08-localstorage.png", "Contenido del carrito en localStorage (solo id y cantidad)", "P18")
        page_a.reload(); page_a.wait_for_selector("[data-agregar]")
        ls2 = page_a.evaluate("localStorage.getItem('el_mediterraneo_carrito')")
        registro["observaciones"].append({"P18_persiste_tras_recargar": ls == ls2})
        # C09 sesión cerrada: logout por API y volver a Mis pedidos
        ctx_a.request.post(f"{BASE}/auth/logout")
        page_a.goto(f"{BASE}/panel#/pedidos"); page_a.wait_for_timeout(1200)
        guardar(page_a, "C09-sesion-expirada.png", "Mis pedidos con la sesión cerrada: pide ingresar", "P12")
        ctx_a.close()

        # ---- C04 pedido ajeno: silenay abre el pedido de ana
        print("C04 pedido ajeno")
        ctx_s = browser.new_context(viewport=ESCRITORIO)
        login_api(ctx_s, "silenay", "silenay123")
        ps = ctx_s.new_page()
        with ps.expect_response(lambda r: f"/api/orders/{id_ana}" in r.url) as info:
            ps.goto(f"{BASE}/api/orders/{id_ana}")
        r = info.value
        registro["observaciones"].append({"C04": {"estado": r.status, "x_request_id": r.headers.get("x-request-id"), "cuerpo": r.text()}})
        guardar(ps, "C04-idor-403.png", "Silenay abre el pedido de ana en el navegador: 403", "P11")
        tarjeta(ctx_s, "C04 · Solicitud real: GET /api/orders/{id ajeno} (cuenta silenay)", [
            ("Solicitud", f"GET {BASE}/api/orders/{id_ana}"), ("Estado de la respuesta", f"{r.status}"),
            ("X-Request-ID (respuesta)", r.headers.get("x-request-id", "")), ("Cuerpo recibido", r.text())],
            "C04b-solicitud-ajena.png", "Registro de la respuesta 403", "P11")
        ctx_s.close()

        # ---- C06 filtro y vacío, C07 error de comunicación del menú
        print("C06/C07 menú")
        ctx_m = browser.new_context(viewport=ESCRITORIO)
        pm = ctx_m.new_page()
        pm.goto(f"{BASE}/menu.html?categoria=hummus"); pm.wait_for_selector("[data-agregar]")
        cats = pm.evaluate("[...document.querySelectorAll('.card-body small')].map(e => e.textContent.trim())")
        registro["observaciones"].append({"P14_filtro_hummus_categorias_mostradas": sorted(set(cats))})
        guardar(pm, "C06a-filtro-hummus.png", "Menú filtrado por la categoría Hummus", "P14")
        pm.goto(f"{BASE}/menu.html?categoria=inexistente"); pm.wait_for_timeout(1500)
        guardar(pm, "C06b-estado-vacio.png", "Categoría sin platos: estado vacío", "P14")
        pm.route("**/public/menu", lambda route: route.abort())
        pm.goto(f"{BASE}/menu.html"); pm.wait_for_timeout(1500)
        guardar(pm, "C07a-menu-error-comunicacion.png", "Menú con la petición /public/menu bloqueada: mensaje de error", "P15")
        pm.unroute("**/public/menu")
        pm.goto(f"{BASE}/menu.html"); pm.wait_for_selector("[data-agregar]")
        guardar(pm, "C07b-menu-recuperado.png", "Menú tras quitar el bloqueo: vuelve a mostrarse", "P15")
        ctx_m.close()

        # ---- móvil: RC1 completo
        print("Móvil 390×844")
        time.sleep(2)
        ctx_mv, page_mv, _ = recorrido(browser, MOVIL, "movil 390x844", True, "C1x")
        ctx_mv.close()
        browser.close()

    # nombres finales C10–C14 (móvil) a partir de los generados
    renombres = {"C1x-movil-menu.png": "C10-movil-menu.png", "C1x-movil-carrito.png": "C11-movil-carrito.png",
                 "C1x-movil-entrega.png": "C12-movil-entrega.png", "C1x-movil-confirmacion.png": "C13-movil-confirmacion.png",
                 "C1x-movil-mis-pedidos.png": "C14-movil-mis-pedidos.png"}
    for viejo, nuevo in renombres.items():
        p = SALIDA / viejo
        if p.exists():
            p.replace(SALIDA / nuevo)
    for c in registro["capturas"]:
        c["archivo"] = renombres.get(c["archivo"], c["archivo"])
    for p in SALIDA.glob("C1x-escritorio-*.png"):
        p.replace(SALIDA / p.name.replace("C1x-escritorio", "P27-escritorio"))
    for c in registro["capturas"]:
        c["archivo"] = c["archivo"].replace("C1x-escritorio", "P27-escritorio")

    try:
        commit = subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ""
    registro.update({"generado": datetime.now().astimezone().isoformat(timespec="seconds"), "commit": commit,
                     "metodo": "Chrome automatizado (Playwright); login por API; resto del recorrido por interfaz",
                     "viewports": {"escritorio": ESCRITORIO, "movil": MOVIL, "movil_emulado": True},
                     "limites": ["Las tarjetas de red no son el panel DevTools", "Móvil = emulación, no dispositivo físico",
                                 "C07 bloquea solo /public/menu (no es 'Offline' del navegador)"]})
    (SALIDA / "ficha-capturas.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(registro['capturas'])} capturas en {SALIDA}")


if __name__ == "__main__":
    main()
