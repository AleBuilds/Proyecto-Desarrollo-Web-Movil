"""Suite E2E REAL — flujos funcionales (P01–P04, P06–P08, P10–P14, P16–P17, P19–P23, P25).

Todas las pruebas llaman al API Gateway real (127.0.0.1:8000) y comprueban los datos con una lectura
independiente de SQLite (modo solo lectura). Las aserciones corresponden a los criterios CA del protocolo
(docs/02-protocolo-de-pruebas.md); cada docstring indica prueba y criterio.

Cobertura de ESTE archivo (no declarar más de lo que hay):
  P01 P02 P03 P04 · P06 P07 P08 · P10 P11 P12(sin cookie y logout) P13 · P14 (parte de API) · P16 P17
  P19 P20 P21 P22 P23 · P24 (gRPC real) · P25
Fuera de este archivo: P05 P09 P12(expirada) → test_20_fallos_inducidos.py · límites de tasa → test_90_ratelimit.py
Manuales (navegador): P15 P18 P27 → docs/09-protocolo-manual-navegador.md
"""
import uuid

import grpc
import httpx
import pytest

from real_helpers import (BASE_URL, COOKIE, ENV, Cliente, CUENTAS, conteos, db, iniciar_sesion, pedido, registrar,
                          stock)


def rid(prefijo: str) -> str:
    return f"e2e-{prefijo}-{uuid.uuid4().hex[:10]}"


def consulta_resumen(cli, order_id, campos="orderId status total avisoParcial items { nombre categoria cantidad } "
                                          "cliente { nombreCompleto email }"):
    q = f"query {{ resumenPedido(orderId: {order_id}) {{ {campos} }} }}"
    return cli.post("/graphql", json={"query": q})


# ===================================================================== RC1 — F05 Realizar pedido y pago
def test_p01_pedido_exitoso_con_persistencia_en_las_tres_bases(ana):
    """P01 · CA08 · éxito: 201 confirmed, total = 2×precio oficial, pago approved, stock −2, persiste en nueva sesión."""
    r_id = rid("p01")
    precio = db("inventory", "SELECT precio FROM products WHERE id = 1")[0]["precio"]
    antes = conteos()

    resp = pedido(ana, cantidad=2, rid=r_id)
    assert resp.status_code == 201, resp.text
    assert resp.headers["X-Request-ID"] == r_id
    d = resp.json()
    assert d["status"] == "confirmed"
    assert d["total"] == 2 * precio, "el total lo calcula el servidor con el precio oficial"

    fila = db("orders", "SELECT * FROM orders WHERE id = ?", (d["id"],))
    assert len(fila) == 1 and fila[0]["status"] == "confirmed" and fila[0]["username"] == "ana"
    items = db("orders", "SELECT * FROM order_items WHERE order_id = ?", (d["id"],))
    assert len(items) == 1 and items[0]["cantidad"] == 2
    pagos = db("payments", "SELECT * FROM payments WHERE order_id = ?", (d["id"],))
    assert len(pagos) == 1 and pagos[0]["estado"] == "approved" and pagos[0]["monto"] == d["total"]
    despues = conteos()
    assert despues["orders"] == antes["orders"] + 1
    assert despues["payments"] == antes["payments"] + 1
    assert despues["stock"] == antes["stock"] - 2

    # persistencia en una NUEVA sesión (otro login, otro token)
    nueva = iniciar_sesion("ana")
    r2 = nueva.get(f"/api/orders/{d['id']}")
    assert r2.status_code == 200 and r2.json()["status"] == "confirmed" and r2.json()["total"] == d["total"]
    nueva.close()
    registrar("P01", r_id, http=resp.status_code, pedido=d["id"], total=d["total"], stock_antes=antes["stock"],
              stock_despues=despues["stock"])


def test_p02_stock_insuficiente_rechazo_sin_efectos(ana, admin):
    """P02 · CA09 · rechazo: 409 por stock insuficiente; 0 pedidos, 0 pagos, stock intacto.
    Se usa un plato de prueba con stock=3 (el contrato limita cada ítem a 20 unidades, por lo que con el stock
    inicial de 50 no se puede exceder el stock con un solo ítem). Cantidad > 20 ⇒ 422 (límite de contrato)."""
    r_id = rid("p02")
    creado = admin.post("/api/products", json={"categoria": "hummus", "nombre": f"Plato stock bajo {uuid.uuid4().hex[:6]}",
                                                "precio": 1000, "stock": 3})
    assert creado.status_code == 201
    pid = creado.json()["id"]
    try:
        antes = conteos()
        stock_plato = stock(pid)
        resp = pedido(ana, cantidad=4, producto=pid, rid=r_id)
        assert resp.status_code == 409, resp.text
        assert conteos() == antes, "un rechazo por stock no debe dejar pedidos, pagos ni cambios de stock"
        assert stock(pid) == stock_plato == 3
        limite = pedido(ana, cantidad=21, rid=rid("p02-limite"))
        assert limite.status_code == 422
        assert conteos() == antes
    finally:
        admin.delete(f"/api/products/{pid}")
    registrar("P02", r_id, http=resp.status_code, limite_contrato_21=limite.status_code, efectos="ninguno")


def test_p03_sin_sesion_y_delivery_sin_direccion(ana, anon):
    """P03 · CA10 · rechazo: sin sesión 401; delivery sin dirección 400; ningún efecto en bases."""
    antes = conteos()
    r1 = pedido(anon, rid=rid("p03a"))
    assert r1.status_code == 401
    r2 = pedido(ana, metodo="delivery", direccion="", rid=rid("p03b"))
    assert r2.status_code == 400
    assert conteos() == antes
    registrar("P03", None, sin_sesion=r1.status_code, delivery_sin_direccion=r2.status_code)


def test_p04_reintento_idempotente_no_duplica(ana):
    """P04 · CA11 · límite: misma X-Idempotency-Key ⇒ mismo pedido; 1 pedido, 1 pago, stock descontado una vez."""
    clave = f"idem-{uuid.uuid4().hex}"
    antes = conteos()
    r1 = pedido(ana, cantidad=1, clave=clave, rid=rid("p04a"))
    r2 = pedido(ana, cantidad=1, clave=clave, rid=rid("p04b"))
    assert r1.status_code == 201
    assert r2.status_code in (200, 201)
    assert r1.json()["id"] == r2.json()["id"]
    assert len(db("orders", "SELECT id FROM orders WHERE idempotency_key = ?", (clave,))) == 1
    assert len(db("payments", "SELECT id FROM payments WHERE order_id = ?", (r1.json()["id"],))) == 1
    despues = conteos()
    assert despues["orders"] == antes["orders"] + 1 and despues["payments"] == antes["payments"] + 1
    assert despues["stock"] == antes["stock"] - 1
    registrar("P04", None, pedido=r1.json()["id"], stock_antes=antes["stock"], stock_despues=despues["stock"])


# ===================================================================== RC2 — F07 GraphQL
def test_p06_resumen_graphql_del_titular_coincide_con_rest_y_bases(ana):
    """P06 · CA17 · éxito: GraphQL = REST = SQLite (estado, total, ítems, cliente)."""
    r_id = rid("p06")
    d = pedido(ana, cantidad=1).json()
    resp = ana.post("/graphql", headers={"X-Request-ID": r_id}, json={"query":
        f"query {{ resumenPedido(orderId: {d['id']}) {{ orderId status total avisoParcial "
        f"items {{ nombre categoria cantidad }} cliente {{ nombreCompleto email }} }} }}"})
    assert resp.status_code == 200, resp.text
    g = resp.json()["data"]["resumenPedido"]
    assert g is not None and not g["avisoParcial"]
    rest = ana.get(f"/api/orders/{d['id']}").json()
    fila = db("orders", "SELECT status,total FROM orders WHERE id = ?", (d["id"],))[0]
    assert g["orderId"] == d["id"] and g["status"] == rest["status"] == fila["status"]
    assert g["total"] == rest["total"] == fila["total"]
    assert [i["cantidad"] for i in g["items"]] == [i["cantidad"] for i in rest["items"]]
    assert g["items"][0]["nombre"] == db("orders", "SELECT nombre FROM order_items WHERE order_id = ?", (d["id"],))[0]["nombre"]
    cli = db("clients", "SELECT nombre_completo,email FROM clients WHERE username = 'ana'")[0]
    assert g["cliente"]["email"] == cli["email"] and g["cliente"]["nombreCompleto"] == cli["nombre_completo"]
    registrar("P06", r_id, http=resp.status_code, pedido=d["id"], aviso_parcial=g["avisoParcial"])


def test_p07_pedido_ajeno_es_indistinguible_de_inexistente_y_admin_accede(ana, silenay, admin):
    """P07 · CA18 · rechazo: ajeno == inexistente (misma respuesta); admin sí accede."""
    d = pedido(ana, cantidad=1).json()
    ajeno = consulta_resumen(silenay, d["id"])
    inexistente = consulta_resumen(silenay, 99999999)
    assert ajeno.status_code == inexistente.status_code == 200
    assert ajeno.json() == inexistente.json(), "la respuesta no puede revelar si el pedido existe"
    assert ajeno.json()["data"]["resumenPedido"] is None
    texto = ajeno.text.lower()
    assert "ana" not in texto and str(d["total"]) not in texto
    como_admin = consulta_resumen(admin, d["id"]).json()["data"]["resumenPedido"]
    assert como_admin is not None and como_admin["orderId"] == d["id"]
    registrar("P07", None, ajeno_igual_a_inexistente=True, admin_accede=True, pedido=d["id"])


def test_p08_limite_de_profundidad_graphql(ana):
    """P08 · CA19 · límite: profundidad 7 ⇒ 400 con detalle; profundidad 6 no es rechazada por el límite."""
    profunda = ana.post("/graphql", json={"query": "query { a { b { c { d { e { f { g } } } } } } }"})
    assert profunda.status_code == 400 and "profundidad" in profunda.text.lower()
    limite = ana.post("/graphql", json={"query": "query { a { b { c { d { e { f } } } } } }"})
    assert not (limite.status_code == 400 and "profundidad" in limite.text.lower())
    registrar("P08", None, profundidad_7=profunda.status_code, profundidad_6=limite.status_code)


# ===================================================================== RC3 — F06 acceso protegido
def test_p10_pedidos_propios_solo_del_titular_y_persisten(ana, silenay):
    """P10 · CA13 · éxito: cada usuario ve solo lo suyo; coincide con SQLite; persiste con otra sesión."""
    mio = pedido(ana, cantidad=1).json()["id"]
    de_silenay = pedido(silenay, cantidad=1).json()["id"]
    lista = ana.get("/api/orders").json()["orders"]
    ids = {o["id"] for o in lista}
    assert mio in ids and de_silenay not in ids
    assert all(o["username"] == "ana" for o in lista)
    ids_db = {r["id"] for r in db("orders", "SELECT id FROM orders WHERE username = 'ana'")}
    assert ids == ids_db
    otra = iniciar_sesion("ana")
    assert mio in {o["id"] for o in otra.get("/api/orders").json()["orders"]}
    otra.close()
    ids_silenay = {o["id"] for o in silenay.get("/api/orders").json()["orders"]}
    assert de_silenay in ids_silenay and mio not in ids_silenay
    registrar("P10", None, pedido_ana=mio, pedido_silenay=de_silenay)


def test_p11_pedido_ajeno_403_sin_datos_e_inexistente_404(ana, silenay):
    """P11 · CA14 · rechazo: 403 sin ningún dato del pedido (IDOR)."""
    r_id = rid("p11")
    ajeno = pedido(ana, cantidad=1).json()
    resp = silenay.get(f"/api/orders/{ajeno['id']}", headers={"X-Request-ID": r_id})
    assert resp.status_code == 403
    cuerpo = resp.text
    for dato in ("total", "items", "telefono", "ana", "direccion"):
        assert dato not in cuerpo.lower().replace("pertenece a otro usuario", ""), f"el 403 filtra «{dato}»"
    assert silenay.get("/api/orders/99999999").status_code == 404
    registrar("P11", r_id, http=resp.status_code)


def test_p12_sin_cookie_y_cookie_cerrada_reciben_401(anon):
    """P12 (parte 1) · CA15 · límite: sin cookie 401; tras logout la cookie anterior deja de valer.
    La sesión EXPIRADA se prueba en test_20_fallos_inducidos.py (requiere TTL corto)."""
    assert anon.get("/api/orders").status_code == 401
    temporal = iniciar_sesion("ana")
    token = temporal.cookies[COOKIE]
    assert temporal.get("/api/orders").status_code == 200
    assert temporal.post("/auth/logout").status_code == 200
    reutilizado = Cliente(cookies={COOKIE: token})
    resp = reutilizado.get("/api/orders")
    assert resp.status_code == 401
    assert reutilizado.get("/auth/me").status_code == 401
    reutilizado.close(); temporal.close()
    registrar("P12-parte1", None, sin_cookie=401, cookie_cerrada=resp.status_code)


def test_p13_permisos_por_rol_transicion_invalida_y_verbos_no_permitidos(ana, admin):
    """P13 · CA16 · rechazo: user sin permisos (403, sin cambios); admin: transición válida 200, inválida 409;
    PUT/DELETE sobre pedidos no existen."""
    mio = pedido(ana, cantidad=1).json()["id"]
    antes_estado = db("orders", "SELECT status FROM orders WHERE id = ?", (mio,))[0]["status"]
    n_prod = db("inventory", "SELECT COUNT(*) c FROM products")[0]["c"]
    nuevo_plato = {"categoria": "hummus", "nombre": f"plato-no-permitido-{uuid.uuid4().hex[:6]}", "precio": 1000}

    assert ana.patch(f"/api/orders/{mio}/status", json={"status": "in_preparation"}).status_code == 403
    assert ana.post("/api/products", json=nuevo_plato).status_code == 403
    assert ana.delete("/api/products/1").status_code == 403
    for verbo in ("put", "delete"):
        for cli in (ana, admin):
            assert getattr(cli, verbo)(f"/api/orders/{mio}").status_code in (403, 404, 405)
    assert db("orders", "SELECT status FROM orders WHERE id = ?", (mio,))[0]["status"] == antes_estado
    assert db("inventory", "SELECT COUNT(*) c FROM products")[0]["c"] == n_prod
    assert db("inventory", "SELECT disponible FROM products WHERE id = 1")[0]["disponible"] == 1

    ok = admin.patch(f"/api/orders/{mio}/status", json={"status": "in_preparation"})
    assert ok.status_code == 200
    assert db("orders", "SELECT status FROM orders WHERE id = ?", (mio,))[0]["status"] == "in_preparation"
    invalida = admin.patch(f"/api/orders/{mio}/status", json={"status": "confirmed"})
    assert invalida.status_code == 409
    assert db("orders", "SELECT status FROM orders WHERE id = ?", (mio,))[0]["status"] == "in_preparation"
    registrar("P13", None, user_patch=403, admin_valida=ok.status_code, admin_invalida=invalida.status_code)


# ===================================================================== resto de flujos
def test_p14_menu_publico_coincide_con_inventario(anon):
    """P14 (parte API) · CA01/CA02 · éxito: 200, solo disponibles, precio numérico, = SQLite.
    El filtro de categoría y el estado vacío son de interfaz → protocolo manual."""
    resp = anon.get("/public/menu", headers={"X-Request-ID": rid("p14")})
    assert resp.status_code == 200
    prods = resp.json()["products"]
    assert prods and all(isinstance(p["precio"], int) and p["disponible"] == 1 for p in prods)
    en_db = {r["id"] for r in db("inventory", "SELECT id FROM products WHERE disponible = 1")}
    assert {p["id"] for p in prods} == en_db
    categorias = {p["categoria"] for p in prods}
    assert len(categorias) > 1, "debe haber más de una categoría para que el filtro tenga sentido"
    registrar("P14", None, http=200, productos=len(prods), categorias=sorted(categorias))


def test_p16_registro_validaciones_hash_y_rol(anon):
    """P16 · CA03/CA04 · éxito y rechazo: rol fijado por el servidor, hash no reversible, duplicado/débil rechazados.
    (El límite de tasa del registro se prueba en test_90_ratelimit.py.)"""
    u = f"e2e_{uuid.uuid4().hex[:8]}"
    cuerpo = {"username": u, "password": "ClaveE2E-9876", "nombre_completo": "Usuario E2E", "email": f"{u}@example.test",
              "telefono": "+56900000000"}
    r_id = rid("p16")
    resp = anon.post("/auth/register", json=cuerpo, headers={"X-Request-ID": r_id})
    assert resp.status_code == 201, resp.text
    fila = db("auth", "SELECT roles, password_hash FROM identities WHERE username = ?", (u,))[0]
    assert fila["roles"] == "user" and "ClaveE2E-9876" not in fila["password_hash"] and len(fila["password_hash"]) > 40
    assert len(db("clients", "SELECT 1 FROM clients WHERE username = ?", (u,))) == 1

    assert anon.post("/auth/register", json=cuerpo).status_code == 409                       # duplicado
    assert anon.post("/auth/register", json={**cuerpo, "username": u + "x", "password": "corta"}).status_code in (400, 422)

    escalada = f"e2e_{uuid.uuid4().hex[:8]}"
    r_esc = anon.post("/auth/register", json={**cuerpo, "username": escalada, "email": f"{escalada}@example.test",
                                              "roles": ["admin"], "role": "admin"})
    assert r_esc.status_code in (201, 400, 422)
    if r_esc.status_code == 201:
        assert db("auth", "SELECT roles FROM identities WHERE username = ?", (escalada,))[0]["roles"] == "user"
    registrar("P16", r_id, registro=resp.status_code, duplicado=409, escalada=r_esc.status_code)


def test_p17_login_cookie_httponly_y_rechazo_generico(anon):
    """P17 · CA05 · éxito y rechazo: 200 + cookie session_token HttpOnly; credencial inválida 401 genérico;
    /auth/me sin hash ni token. (429 en test_90_ratelimit.py.)"""
    mala = anon.post("/auth/login", json={"username": "ana", "password": "incorrecta-xyz"})
    inexistente = anon.post("/auth/login", json={"username": "no_existe_e2e", "password": "incorrecta-xyz"})
    assert mala.status_code == inexistente.status_code == 401
    assert mala.json() == inexistente.json(), "el mensaje no debe distinguir usuario inexistente de clave errónea"
    buena = anon.post("/auth/login", json={"username": "ana", "password": "1234"})
    assert buena.status_code == 200 and COOKIE in anon.cookies
    assert "httponly" in buena.headers.get("set-cookie", "").lower()
    me = anon.get("/auth/me")
    assert me.status_code == 200
    campos = " ".join(me.json().keys()).lower()
    assert "hash" not in campos and "token" not in campos and "password" not in campos
    registrar("P17", None, invalida=mala.status_code, valida=buena.status_code, httponly=True)


def test_p19_reservas_validacion_y_propiedad(ana, silenay):
    """P19 · CA21 · éxito/rechazo/propiedad."""
    base = {"fecha": "2026-12-20", "hora": "20:30", "personas": 4, "nombre": "Ana E2E", "telefono": "+56911112222"}
    n0 = db("orders", "SELECT COUNT(*) c FROM reservations")[0]["c"]
    ok = ana.post("/api/reservations", json=base)
    assert ok.status_code == 201
    rid_reserva = ok.json()["id"]
    assert db("orders", "SELECT username FROM reservations WHERE id = ?", (rid_reserva,))[0]["username"] == "ana"
    for malo in ({**base, "personas": 0}, {**base, "personas": 21}, {**base, "fecha": "20-12-2026"}, {**base, "hora": "8pm"}):
        assert ana.post("/api/reservations", json=malo).status_code in (400, 422)
    assert db("orders", "SELECT COUNT(*) c FROM reservations")[0]["c"] == n0 + 1
    ajenas = {r["id"] for r in silenay.get("/api/reservations").json()["reservations"]}
    assert rid_reserva not in ajenas
    registrar("P19", None, reserva=rid_reserva)


def test_p20_alta_y_baja_logica_de_plato_solo_admin(ana, admin, anon):
    """P20 · CA22/CA23 · admin crea/da de baja; user y anónimo rechazados; la baja es lógica."""
    nombre = f"Plato E2E {uuid.uuid4().hex[:6]}"
    plato = {"categoria": "hummus", "nombre": nombre, "precio": 1234, "descripcion": "prueba e2e", "stock": 5}
    assert anon.post("/api/products", json=plato).status_code == 401
    assert ana.post("/api/products", json=plato).status_code == 403
    creado = admin.post("/api/products", json=plato)
    assert creado.status_code == 201
    pid = creado.json()["id"]
    assert nombre in {p["nombre"] for p in anon.get("/public/menu").json()["products"]}
    assert ana.delete(f"/api/products/{pid}").status_code == 403
    baja = admin.delete(f"/api/products/{pid}")
    assert baja.status_code in (200, 204)
    assert nombre not in {p["nombre"] for p in anon.get("/public/menu").json()["products"]}
    fila = db("inventory", "SELECT disponible FROM products WHERE id = ?", (pid,))
    assert len(fila) == 1 and fila[0]["disponible"] == 0, "baja lógica: la fila se conserva con disponible=0"
    registrar("P20", None, producto=pid)


def test_p21_contacto_valido_e_invalido(anon):
    """P21 · CA24 · éxito/rechazo. (429 en test_90_ratelimit.py.)"""
    marca = f"mensaje e2e {uuid.uuid4().hex[:8]}"
    ok = anon.post("/public/contact", json={"nombre": "Visitante E2E", "email": "visita@example.test", "mensaje": marca})
    assert ok.status_code == 201
    assert len(db("clients", "SELECT 1 FROM contact_messages WHERE mensaje = ?", (marca,))) == 1
    for malo in ({"nombre": "A", "email": "x@y.zz", "mensaje": "suficiente texto"},
                 {"nombre": "Visitante", "email": "no-es-correo", "mensaje": "suficiente texto"},
                 {"nombre": "Visitante", "email": "x@y.zz", "mensaje": "hola"}):
        assert anon.post("/public/contact", json=malo).status_code in (400, 422)
    registrar("P21", None, http=ok.status_code)


def test_p22_transiciones_y_anulacion_devuelve_stock(ana, admin):
    """P22 · CA25 · admin: transición válida 200, inválida 409; anular devuelve exactamente el stock reservado."""
    s0 = stock()
    pid = pedido(ana, cantidad=2).json()["id"]
    assert stock() == s0 - 2
    assert admin.patch(f"/api/orders/{pid}/status", json={"status": "in_preparation"}).status_code == 200
    assert admin.patch(f"/api/orders/{pid}/status", json={"status": "confirmed"}).status_code == 409
    anular = admin.patch(f"/api/orders/{pid}/status", json={"status": "cancelled"})
    assert anular.status_code == 200
    assert db("orders", "SELECT status FROM orders WHERE id = ?", (pid,))[0]["status"] == "cancelled"
    assert stock() == s0, "anular debe restituir el stock del pedido"
    assert admin.patch(f"/api/orders/{pid}/status", json={"status": "in_preparation"}).status_code == 409  # terminal
    registrar("P22", None, pedido=pid, stock_inicial=s0, stock_final=stock())


def test_p23_contacto_solo_admin_y_perfil_solo_titular(ana, silenay, admin, anon):
    """P23 · CA26/CA27 · lectura de mensajes por rol; perfil propio sin forma de apuntar a otro usuario."""
    assert anon.get("/api/contact").status_code == 401
    assert ana.get("/api/contact").status_code == 403
    leidos = admin.get("/api/contact")
    assert leidos.status_code == 200

    mi = ana.get("/api/clients/me").json()
    otro = silenay.get("/api/clients/me").json()
    assert mi["username"] == "ana" and otro["username"] == "silenay" and mi["user_id"] != otro["user_id"]
    original = {k: mi[k] for k in ("nombre_completo", "telefono", "direccion_frecuente", "notas_preferencias")}
    cambio = {**original, "telefono": "+56977776666"}
    try:
        assert ana.put("/api/clients/me", json={**cambio, "user_id": otro["user_id"], "username": "silenay"}).status_code == 200
        assert db("clients", "SELECT telefono FROM clients WHERE username = 'ana'")[0]["telefono"] == "+56977776666"
        assert db("clients", "SELECT telefono FROM clients WHERE username = 'silenay'")[0]["telefono"] == otro["telefono"]
    finally:
        ana.put("/api/clients/me", json=original)
    assert db("clients", "SELECT telefono FROM clients WHERE username = 'ana'")[0]["telefono"] == original["telefono"]
    registrar("P23", None, contacto_admin=leidos.status_code)


def test_p24_grpc_real_resultado_y_error():
    """P24 · CA28 · servidor gRPC REAL (127.0.0.1:50051): llamada correcta, sin secreto, entrada inválida.
    Alcance: nivel de servicio; la analítica de cocina es de demostración (sin consumidor de interfaz)."""
    import sys
    sys.path.insert(0, str(__import__("real_helpers").RAIZ / "services" / "delivery_telemetry"))
    import delivery_pb2, delivery_pb2_grpc
    secreto = ENV["GRPC_SERVICE_SECRET"]
    canal = grpc.insecure_channel("127.0.0.1:50051")
    stub = delivery_pb2_grpc.DeliveryTelemetryServiceStub(canal)
    auth = (("x-service-secret", secreto),)
    try:
        ok = stub.RegisterLocation(delivery_pb2.LocationUpdate(order_id=1, repartidor_id="R1", latitud=-33.4, longitud=-70.6,
                                                               velocidad_kmh=30), timeout=3, metadata=auth)
        assert ok is not None
        eventos = list(stub.StreamOrderTracking(delivery_pb2.TrackingRequest(order_id=1, client_token="demo"),
                                                timeout=15, metadata=auth))
        assert len(eventos) >= 1
        metricas = stub.GetKitchenMetrics(delivery_pb2.KitchenMetricsRequest(ventana_minutos=60), timeout=3, metadata=auth)
        assert metricas.total_pedidos_activos >= 0
        with pytest.raises(grpc.RpcError) as sin:
            stub.RegisterLocation(delivery_pb2.LocationUpdate(order_id=1, repartidor_id="R1", latitud=0, longitud=0,
                                                              velocidad_kmh=1), timeout=3)
        assert sin.value.code() == grpc.StatusCode.UNAUTHENTICATED
        with pytest.raises(grpc.RpcError) as mala:
            stub.RegisterLocation(delivery_pb2.LocationUpdate(order_id=1, repartidor_id="R1", latitud=0, longitud=0,
                                                              velocidad_kmh=1), timeout=3,
                                  metadata=(("x-service-secret", "secreto-equivocado"),))
        assert mala.value.code() == grpc.StatusCode.UNAUTHENTICATED
        with pytest.raises(grpc.RpcError) as inv:
            stub.RegisterLocation(delivery_pb2.LocationUpdate(order_id=-5, repartidor_id="M", latitud=999, longitud=0,
                                                              velocidad_kmh=1), timeout=3, metadata=auth)
        assert inv.value.code() == grpc.StatusCode.INVALID_ARGUMENT
    finally:
        canal.close()
    registrar("P24", None, eventos_stream=len(eventos), sin_secreto="UNAUTHENTICATED", invalida="INVALID_ARGUMENT")


@pytest.mark.parametrize("puerto,ruta", [(9001, "/products"), (9002, "/orders"), (9003, "/clients/me"), (8050, "/graphql")])
def test_p25_acceso_directo_a_servicios_privados_rechazado(puerto, ruta):
    """P25 · CA29 · sin secreto y con secreto equivocado ⇒ 401/403 (el servicio DEBE responder: sin respuesta = fallo)."""
    url = f"http://127.0.0.1:{puerto}{ruta}"
    sin = httpx.get(url, timeout=3)
    mal = httpx.get(url, timeout=3, headers={"X-Internal-Secret": "equivocado", "X-Authenticated-User": "x"})
    assert sin.status_code in (401, 403), f"{url} sin secreto respondió {sin.status_code}"
    assert mal.status_code in (401, 403), f"{url} con secreto equivocado respondió {mal.status_code}"
    registrar("P25", None, puerto=puerto, sin_secreto=sin.status_code, secreto_equivocado=mal.status_code)


def test_p25_payments_no_acepta_el_secreto_del_gateway_ni_se_enruta(ana, admin, anon):
    """P25 · CA29 · payments exige su propia credencial; /api/payments/* se rechaza para todo rol."""
    interno = ENV["INTERNAL_SERVICE_SECRET"]
    r = httpx.post("http://127.0.0.1:9004/payments/process", timeout=3, headers={"X-Internal-Secret": interno},
                   json={"order_id": 1, "monto": 1000, "metodo_pago": "tarjeta", "user_id": "x"})
    assert r.status_code in (401, 403)
    assert anon.get("/api/payments/1").status_code == 401
    assert ana.get("/api/payments/1").status_code == 403
    assert admin.get("/api/payments/1").status_code == 403
    registrar("P25-payments", None, secreto_gateway_en_payments=r.status_code)
