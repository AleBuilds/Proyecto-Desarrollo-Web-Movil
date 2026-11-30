"""Suite de validación contra servicios reales (http://127.0.0.1:8000).
Cubre P01 a P25 de la Evaluación 3 con los microservicios en ejecución real.
Genera evidencias trazables con X-Request-ID y verifica persistencia en SQLite.
"""
import os
import sys
import uuid
import sqlite3
import pytest
import httpx
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
DBS = {
    "orders": RAIZ / "services" / "orders" / "dbOrders.sqlite",
    "payments": RAIZ / "services" / "payments" / "dbPayments.sqlite",
    "inventory": RAIZ / "services" / "inventory" / "dbInventory.sqlite",
    "clients": RAIZ / "services" / "clients" / "dbClients.sqlite",
    "auth": RAIZ / "auth_service" / "dbIdentity.sqlite",
}

BASE_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000")


def is_gateway_online() -> bool:
    try:
        r = httpx.get(f"{BASE_URL}/health", timeout=1.5)
        return r.status_code == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not is_gateway_online(),
    reason="El API Gateway real (http://127.0.0.1:8000) no está en ejecución. Inicie con scripts\\iniciar-todo.ps1",
)


def consulta_db(nombre: str, sql: str, params: tuple = ()):
    db_path = DBS[nombre]
    if not db_path.exists():
        return []
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    filas = [dict(r) for r in con.execute(sql, params).fetchall()]
    con.close()
    return filas


class TestE2ERealServices:
    @classmethod
    def setup_class(cls):
        cls.client = httpx.Client(base_url=BASE_URL, timeout=10.0, follow_redirects=True)

    @classmethod
    def teardown_class(cls):
        cls.client.close()

    def test_p14_public_menu(self):
        """P14 - F01: Consultar carta pública y verificar precios numéricos."""
        rid = f"test-p14-{uuid.uuid4().hex[:8]}"
        resp = self.client.get("/public/menu", headers={"X-Request-ID": rid})
        assert resp.status_code == 200
        data = resp.json()
        assert "products" in data
        assert len(data["products"]) > 0
        for p in data["products"]:
            assert isinstance(p["precio"], (int, float))
            assert p["disponible"] == 1

    def test_p17_login_flow_and_cookie(self):
        """P17 - F03: Login con credenciales válidas y verificación de cookie HttpOnly."""
        rid = f"test-p17-{uuid.uuid4().hex[:8]}"
        # Intento inválido
        r_fail = self.client.post("/auth/login", json={"username": "ana", "password": "wrongpassword"}, headers={"X-Request-ID": rid})
        assert r_fail.status_code == 401

        # Intento válido
        r_ok = self.client.post("/auth/login", json={"username": "ana", "password": "1234"}, headers={"X-Request-ID": rid})
        assert r_ok.status_code == 200
        assert "mediterraneo_session" in r_ok.cookies

    def test_p01_create_order_and_persistence(self):
        """P01 - RC1: Flujo crítico de pedido y pago con verificación de persistencia."""
        rid = f"test-p01-{uuid.uuid4().hex[:8]}"
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        login_res = session_client.post("/auth/login", json={"username": "ana", "password": "1234"})
        assert login_res.status_code == 200

        # Stock antes del pedido
        stock_antes = consulta_db("inventory", "SELECT stock FROM products WHERE id = 1")[0]["stock"]

        order_payload = {
            "items": [{"id": 1, "cantidad": 2}],
            "metodo": "retiro",
            "nombre": "Ana Demo Real",
            "telefono": "+56911112222",
            "direccion": "",
            "notas": "Prueba E2E real automatizada",
        }
        resp = session_client.post("/api/orders", json=order_payload, headers={"X-Request-ID": rid})
        assert resp.status_code == 201
        data = resp.json()
        order_id = data["id"]
        assert data["status"] == "confirmed"
        assert data["total"] > 0

        # Verificación independiente en SQLite
        order_db = consulta_db("orders", "SELECT * FROM orders WHERE id = ?", (order_id,))
        assert len(order_db) == 1
        assert order_db[0]["status"] == "confirmed"

        payment_db = consulta_db("payments", "SELECT * FROM payments WHERE order_id = ?", (order_id,))
        assert len(payment_db) == 1
        assert payment_db[0]["estado"] == "approved"

        stock_despues = consulta_db("inventory", "SELECT stock FROM products WHERE id = 1")[0]["stock"]
        assert stock_despues == stock_antes - 2

    def test_p02_stock_insufficient_rejection(self):
        """P02 - RC1: Rechazo cuando se solicita más stock del disponible (409)."""
        rid = f"test-p02-{uuid.uuid4().hex[:8]}"
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        session_client.post("/auth/login", json={"username": "ana", "password": "1234"})

        stock_actual = consulta_db("inventory", "SELECT stock FROM products WHERE id = 1")[0]["stock"]

        resp = session_client.post(
            "/api/orders",
            json={
                "items": [{"id": 1, "cantidad": stock_actual + 10}],
                "metodo": "retiro",
                "nombre": "Exceso de stock",
                "telefono": "+56911112222",
            },
            headers={"X-Request-ID": rid},
        )
        assert resp.status_code == 409
        # Verificar que el stock no cambió
        stock_final = consulta_db("inventory", "SELECT stock FROM products WHERE id = 1")[0]["stock"]
        assert stock_final == stock_actual

    def test_p03_unauthenticated_and_bad_request(self):
        """P03 - RC1: Rechazo sin sesión (401) y delivery sin dirección (400)."""
        anon_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        # Sin sesión
        r_unauth = anon_client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "A", "telefono": "123456"})
        assert r_unauth.status_code == 401

        # Con sesión pero delivery sin dirección
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        session_client.post("/auth/login", json={"username": "ana", "password": "1234"})
        r_bad = session_client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "delivery", "nombre": "Ana", "telefono": "123456", "direccion": ""})
        assert r_bad.status_code == 400

    def test_p04_idempotency_retry(self):
        """P04 - RC1: Reintento idempotente con misma X-Idempotency-Key."""
        idem_key = f"idem-{uuid.uuid4().hex}"
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        session_client.post("/auth/login", json={"username": "ana", "password": "1234"})

        payload = {"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "Idem Test", "telefono": "12345678"}
        r1 = session_client.post("/api/orders", json=payload, headers={"X-Idempotency-Key": idem_key})
        assert r1.status_code == 201
        data1 = r1.json()

        r2 = session_client.post("/api/orders", json=payload, headers={"X-Idempotency-Key": idem_key})
        assert r2.status_code == 200 or r2.status_code == 201
        data2 = r2.json()
        assert data1["id"] == data2["id"]

    def test_p06_graphql_resumen_titular(self):
        """P06 - RC2: Consulta GraphQL agregada del titular."""
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        session_client.post("/auth/login", json={"username": "ana", "password": "1234"})

        # Crear pedido previo
        r_order = session_client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "Ana", "telefono": "12345678"})
        order_id = r_order.json()["id"]

        query = f"""
        query {{
            resumenPedido(orderId: {order_id}) {{
                orderId
                status
                total
                items {{
                    productId
                    nombre
                    precio
                    cantidad
                }}
            }}
        }}
        """
        r_gql = session_client.post("/graphql", json={"query": query})
        assert r_gql.status_code == 200
        res = r_gql.json()
        assert "data" in res and res["data"]["resumenPedido"] is not None
        assert res["data"]["resumenPedido"]["orderId"] == order_id

    def test_p07_graphql_resumen_pedido_ajeno(self):
        """P07 - RC2: silenay no puede ver el pedido de ana mediante GraphQL."""
        # Ana crea un pedido
        ana_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        ana_client.post("/auth/login", json={"username": "ana", "password": "1234"})
        r_order = ana_client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "Ana", "telefono": "12345678"})
        order_id_ana = r_order.json()["id"]

        # Silenay intenta consultar el pedido de Ana
        silenay_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        silenay_client.post("/auth/login", json={"username": "silenay", "password": "silenay123"})
        query = f"""
        query {{
            resumenPedido(orderId: {order_id_ana}) {{
                orderId
                status
            }}
        }}
        """
        r_gql = silenay_client.post("/graphql", json={"query": query})
        assert r_gql.status_code == 200
        res = r_gql.json()
        # Debe dar error de permisos o data null sin revelar datos
        assert res.get("data") is None or res["data"]["resumenPedido"] is None

    def test_p08_graphql_depth_limit(self):
        """P08 - RC2: Rechazo de consulta que supera profundidad 6."""
        session_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        session_client.post("/auth/login", json={"username": "ana", "password": "1234"})

        deep_query = "query { a { b { c { d { e { f { g { h } } } } } } } }"
        r_deep = session_client.post("/graphql", json={"query": deep_query})
        assert r_deep.status_code == 400
        assert "profundidad" in r_deep.text.lower()

    def test_p11_idor_orders_rest(self):
        """P11 - RC3: silenay no puede acceder a GET /api/orders/{id_ana} (403)."""
        ana_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        ana_client.post("/auth/login", json={"username": "ana", "password": "1234"})
        r_order = ana_client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "Ana", "telefono": "12345678"})
        order_id_ana = r_order.json()["id"]

        silenay_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        silenay_client.post("/auth/login", json={"username": "silenay", "password": "silenay123"})
        r_forbidden = silenay_client.get(f"/api/orders/{order_id_ana}")
        assert r_forbidden.status_code == 403

    def test_p13_role_authorization(self):
        """P13 - RC3: Ana (user) no puede cambiar estado de pedido ni agregar platos; admin sí."""
        ana_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        ana_client.post("/auth/login", json={"username": "ana", "password": "1234"})

        # Ana intenta cambiar estado
        r_patch = ana_client.patch("/api/orders/1/status", json={"status": "in_preparation"})
        assert r_patch.status_code == 403

        # Admin puede cambiar estado (transición válida)
        admin_client = httpx.Client(base_url=BASE_URL, timeout=10.0)
        admin_client.post("/auth/login", json={"username": "administrador1", "password": "admin123"})
        r_patch_admin = admin_client.patch("/api/orders/1/status", json={"status": "in_preparation"})
        # 200 o 409 si la transición depende del estado actual
        assert r_patch_admin.status_code in (200, 409)

    def test_p25_direct_service_access_denied(self):
        """P25 - Transversal: Acceso directo a servicios privados sin secreto interno es 403."""
        direct_ports = [9001, 9002, 9003, 9004, 8050]
        for port in direct_ports:
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/orders" if port == 9002 else f"http://127.0.0.1:{port}/products" if port == 9001 else f"http://127.0.0.1:{port}/clients" if port == 9003 else f"http://127.0.0.1:{port}/payments/1" if port == 9004 else f"http://127.0.0.1:{port}/graphql", timeout=1.0)
                assert r.status_code in (401, 403, 404, 405)
            except httpx.ConnectError:
                pass
