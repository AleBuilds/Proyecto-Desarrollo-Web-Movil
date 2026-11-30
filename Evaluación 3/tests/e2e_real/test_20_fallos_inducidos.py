"""Suite E2E REAL — fallos inducidos (P05, P09, P12-expirada).

Estas pruebas DETIENEN y vuelven a LEVANTAR servicios reales (Payments :9004, Inventory :9001, Clients :9003,
Orders :9002, Auth :8100) de forma automática, y siempre los restauran al terminar (bloque finally).
Los servicios levantados por la prueba escriben su salida en docs/evidencias/_ultima_ejecucion/servicio_<puerto>.log.

IMPORTANTE (interpretación): lo que el sistema hace ante la caída se REGISTRA como observación. Las aserciones
solo exigen lo que el criterio CA ya fijaba (no declarar pagado, no duplicar, avisar parcialidad, 401 al expirar).
"""
import time
import uuid

import pytest

from real_helpers import (Cliente, COOKIE, CUENTAS, db, detener_servicio, iniciar_sesion, levantar_servicio,
                          pedido, registrar, stock)


def rid(p):
    return f"e2e-{p}-{uuid.uuid4().hex[:10]}"


def resumen(cli, oid, r_id=None):
    q = (f"query {{ resumenPedido(orderId: {oid}) {{ orderId status total avisoParcial "
         f"items {{ nombre categoria }} cliente {{ email }} }} }}")
    return cli.post("/graphql", json={"query": q}, headers={"X-Request-ID": r_id} if r_id else {})


# ============================================================ P05 — Payments indisponible (RC1)
def test_p05_payments_caido_pedido_pendiente_sin_pago_y_recuperacion(ana, admin):
    """P05 · CA12 · recuperación: con Payments caído el pedido NO queda pagado (pending, 0 pagos, stock reservado);
    tras restablecer Payments no se duplica nada; se observa el efecto del reintento y la anulación devuelve el stock."""
    s0 = stock()
    clave = f"idem-p05-{uuid.uuid4().hex}"
    r_id = rid("p05")
    detener_servicio(9004)
    try:
        resp = pedido(ana, cantidad=1, clave=clave, rid=r_id)
        assert resp.status_code in (200, 201, 202, 502, 503), resp.text
        assert resp.status_code != 500
        fila = db("orders", "SELECT id, status FROM orders WHERE idempotency_key = ?", (clave,))
        assert len(fila) == 1, "debe existir exactamente un pedido registrado para la clave"
        oid = fila[0]["id"]
        assert fila[0]["status"] == "pending", "con Payments caído el pedido jamás debe figurar confirmado/pagado"
        assert resp.json().get("status", "pending") != "confirmed"
        assert db("payments", "SELECT COUNT(*) c FROM payments WHERE order_id = ?", (oid,))[0]["c"] == 0
        assert stock() == s0 - 1, "el stock queda reservado mientras el pedido está pendiente"
    finally:
        levantar_servicio(9004)

    # recuperación: consulta posterior, sin duplicación
    consulta = ana.get(f"/api/orders/{oid}")
    assert consulta.status_code == 200 and consulta.json()["status"] == "pending"
    assert len(db("orders", "SELECT id FROM orders WHERE idempotency_key = ?", (clave,))) == 1

    # OBSERVACIÓN (no aprobación): ¿el reintento con la misma clave cobra el pedido pendiente?
    reintento = pedido(ana, cantidad=1, clave=clave, rid=rid("p05-reintento"))
    estado_tras_reintento = db("orders", "SELECT status FROM orders WHERE id = ?", (oid,))[0]["status"]
    pagos_tras_reintento = db("payments", "SELECT COUNT(*) c FROM payments WHERE order_id = ?", (oid,))[0]["c"]
    assert len(db("orders", "SELECT id FROM orders WHERE idempotency_key = ?", (clave,))) == 1
    assert pagos_tras_reintento <= 1

    # el administrador puede liberar la reserva (INC-02 / limitación declarada)
    if estado_tras_reintento == "pending":
        anular = admin.patch(f"/api/orders/{oid}/status", json={"status": "cancelled"})
        assert anular.status_code == 200
        assert stock() == s0, "anular un pedido pendiente debe devolver la reserva de stock"
    registrar("P05", r_id, pedido=oid, http_con_payments_caido=resp.status_code,
              observacion_reintento_misma_clave={"http": reintento.status_code, "estado": estado_tras_reintento,
                                                 "pagos": pagos_tras_reintento},
              stock_inicial=s0, stock_final=stock())


# ============================================================ P09 — dependencias caídas en GraphQL (RC2)
def test_p09_inventory_caido_aviso_parcial_y_recuperacion(ana):
    """P09 · CA20 · con Inventory caído `avisoParcial` es no vacío; al restablecerlo, la misma consulta vuelve completa."""
    oid = pedido(ana, cantidad=1).json()["id"]
    r_id = rid("p09-inv")
    detener_servicio(9001)
    try:
        caido = resumen(ana, oid, r_id)
        assert caido.status_code == 200
        datos = caido.json()["data"]["resumenPedido"]
        assert datos is not None, "el pedido sigue siendo legible aunque falle inventory"
        assert datos["avisoParcial"], "falta avisoParcial: la respuesta parcial se presentaría como completa"
    finally:
        levantar_servicio(9001)
    ok = resumen(ana, oid).json()["data"]["resumenPedido"]
    assert ok is not None and not ok["avisoParcial"] and ok["items"][0]["categoria"]
    registrar("P09-inventory", r_id, aviso=datos["avisoParcial"], tras_recuperacion="completo")


def test_p09_clients_caido_aviso_parcial_y_recuperacion(ana):
    """P09 · CA20 (INC-01) · con Clients caído, avisoParcial menciona los datos de cliente; luego se recupera."""
    oid = pedido(ana, cantidad=1).json()["id"]
    r_id = rid("p09-cli")
    detener_servicio(9003)
    try:
        caido = resumen(ana, oid, r_id)
        assert caido.status_code == 200
        datos = caido.json()["data"]["resumenPedido"]
        assert datos is not None and datos["avisoParcial"] and "cliente" in datos["avisoParcial"].lower()
    finally:
        levantar_servicio(9003)
    ok = resumen(ana, oid).json()["data"]["resumenPedido"]
    assert ok is not None and not ok["avisoParcial"] and ok["cliente"]["email"]
    registrar("P09-clients", r_id, aviso=datos["avisoParcial"], tras_recuperacion="completo")


def test_p09_orders_caido_no_presenta_datos_como_completos(ana):
    """P09 · CA20 · con Orders caído el resumen NO se presenta como información completa y válida (error o null)."""
    oid = pedido(ana, cantidad=1).json()["id"]
    r_id = rid("p09-ord")
    detener_servicio(9002)
    try:
        caido = resumen(ana, oid, r_id)
        cuerpo = caido.json() if caido.headers.get("content-type", "").startswith("application/json") else {}
        resumen_ok = (cuerpo.get("data") or {}).get("resumenPedido")
        assert caido.status_code >= 400 or cuerpo.get("errors") or resumen_ok is None or resumen_ok.get("avisoParcial"), \
            "con Orders caído el sistema devolvió un resumen aparentemente completo"
        observado = {"http": caido.status_code, "resumen": None if resumen_ok is None else "parcial"}
    finally:
        levantar_servicio(9002)
    assert resumen(ana, oid).json()["data"]["resumenPedido"]["orderId"] == oid
    registrar("P09-orders", r_id, **observado)


# ============================================================ P12 — sesión expirada
def test_p12_sesion_expirada_devuelve_401_con_ttl_corto():
    """P12 (parte 2) · CA15 · entorno de prueba DECLARADO: Auth reiniciado con SESSION_TTL=3 s (el resto de pruebas usa
    el TTL por defecto). La sesión creada expira y el acceso protegido responde 401."""
    detener_servicio(8100)
    levantar_servicio(8100, extra_env={"SESSION_TTL": "3"})
    try:
        usuario, clave = CUENTAS["ana"]
        c = Cliente()
        assert c.post("/auth/login", json={"username": usuario, "password": clave}).status_code == 200
        assert COOKIE in c.cookies
        assert c.get("/api/orders").status_code == 200, "con sesión vigente el acceso funciona"
        time.sleep(5)
        despues = c.get("/api/orders")
        assert despues.status_code == 401
        assert c.get("/auth/me").status_code == 401
        c.close()
    finally:
        detener_servicio(8100)
        levantar_servicio(8100)  # TTL por defecto
    registrar("P12-expirada", None, ttl_prueba_segundos=3, tras_expirar=despues.status_code,
              nota="entorno distinto: SESSION_TTL=3 solo durante esta prueba")
